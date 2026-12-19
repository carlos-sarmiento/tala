# Deploying Tala safely

Tala contains private behavioral and health-adjacent data. The browser, REST
API, and MCP endpoint must never be exposed as an unauthenticated public
application.

## Deployment shape

Tala ships as one container image, `ghcr.io/carlos-sarmiento/tala`, built from
`deploy/Dockerfile`. A typical deployment at `https://tala.example.com` has:

- `tala`: a single container running FastAPI, Alembic, SQLAlchemy, SQLite,
  and MCP, and serving the built Vite web client from the same process;
- `tala-data`: a persistent volume mounted at `/var/lib/tala`, holding the
  SQLite database and `config.yaml`;
- an authenticating reverse proxy (for example Caddy or nginx with an
  identity-aware forward-auth layer) that matches the host and forwards
  everything to port `8000` on a private network.

A minimal Docker example, run from a directory holding your
`config.production.yaml`:

```bash
docker volume create tala-data
docker run -d --name tala \
  --network your-proxy-network \
  -v tala-data:/var/lib/tala \
  -v "$PWD/config.production.yaml:/var/lib/tala/config.yaml:ro" \
  ghcr.io/carlos-sarmiento/tala:latest
```

Do not publish port `8000` on the host; only the access proxy should reach it.
Check health with `docker inspect --format '{{.State.Health.Status}}' tala` and
read recent logs with `docker logs --tail 100 tala`.

## Configuration

All configuration lives in a YAML file located by the `TALA_CONFIG` environment
variable (default `./config.yaml`). The container image sets
`TALA_CONFIG=/var/lib/tala/config.yaml`, so the config rides alongside the
database on the `tala-data` volume. Mount your configuration file there
read-only, starting from `deploy/config.production.example.yaml` (copies named
`deploy/config.production.yaml` are gitignored).

```yaml
database_url: "sqlite:////var/lib/tala/tala.db"
cors_origins:
  - "https://tala.example.com"
static_dir: "/app/static"
auth:
  mcp_bearer_token: "<long random revocable token>"
  trusted_proxies:
    - networks:
        - "192.0.2.10/32"   # the access proxy's exact address on the shared network
```

`static_dir` points the API at the built web bundle the image copies to
`/app/static`; leave it `null` in development, where the Vite dev server serves
the client. The container builds the browser bundle with an empty
`VITE_API_BASE_URL`, so every frontend request is a relative same-origin
`/api/...` URL.

The API refuses to start unless the config file exists and defines
`auth.mcp_bearer_token`. The token must be at least 16 characters, must not be
one of the example values or contain placeholder words such as `replace-with`
or `changeme`, and must carry at least 64 bits of entropy. Generate one with
`python -c 'import secrets; print(secrets.token_urlsafe(32))'`. The startup
error never echoes the token.

Run migrations before starting the API (the container entrypoint already runs
`alembic upgrade head`):

```bash
bun run db:upgrade
```

`db:upgrade` provisions the schema and the single default profile the API
needs; it seeds no demo data. Production deployments run only `db:upgrade` —
never `db:seed`, which loads the local demo fixtures.

### Rebaselined migration history

The migration history was squashed to a single clean baseline
(`20260803_0001`). The old multi-step chain — which seeded demo history
directly in the initial migration — no longer exists, so Alembic cannot
upgrade a database created under it. An existing `tala-data` volume from the
old chain must be reset before deploying: because that volume held only the
demo fixtures, wipe it (delete the volume so a fresh `db:upgrade` recreates
the schema). If a volume holds real data, stamp it to the new baseline
instead (`alembic stamp 20260803_0001`) after confirming its schema already
matches.

## Required boundary

Tala authenticates every request one of two ways — there is no auth
kill-switch:

1. **Trusted-proxy authentication.** A request is authenticated without any
   bearer token when its direct socket peer address is inside the `networks`
   of an `auth.trusted_proxies` entry. The access proxy authenticates the
   human and then forwards the request; Tala trusts it by socket peer alone.
   Behind the proxy the request Host header is not consulted, since the
   proxy has already routed on it, and `X-Forwarded-For` is never read. Name
   the proxy's exact address rather than the whole bridge network: every
   other container or host inside a trusted network is treated as an
   authenticated user. A zoned network
   is refused at
   startup, an IPv4-mapped peer is unmapped, and a zoned peer is never
   trusted. An exact mapped entry such as `::ffff:192.0.2.10/128` and an
   IPv4 entry each match both spellings of their peer. A legacy `hosts` key
   still loads and is ignored with a warning.

   A loopback peer is the exception: it is the direct development listener
   (`bun run dev:api`, trusting `127.0.0.1/32` and `::1/128` with no proxy
   in front), where a page under another DNS name also arrives from loopback.
   From a loopback peer the Host must be `localhost`, `127.0.0.1` or `::1`
   (any port), or the request is not trusted. The browser bundle carries no
   credential.

2. **Managed API tokens.** A direct REST client that does not match a trusted
   proxy authenticates with a named bearer token created in Tala Settings.
   These reach the full REST surface and are individually revocable. Direct
   clients use the same public host as the browser.

Managing API tokens (`/api/access-tokens`) is reserved for trusted-proxy
requests — the web UI is the only manager. A managed token cannot mint or
revoke other tokens.

MCP (`/mcp`) keeps its own dedicated bearer token; trusted-proxy requests never
satisfy it.

The access proxy must additionally:

- Terminate TLS and redirect plaintext HTTP to HTTPS.
- Authenticate every request it forwards to Tala, including `/api/*`:
  any request arriving from the proxy's address without a bearer token is
  treated as the owner.
- Restrict the API service and SQLite file to the private application
  network/host.
- Preserve the true client connection so Tala sees the real peer address.
  Run uvicorn with `--no-proxy-headers` and without `--forwarded-allow-ips`,
  and do not let anything rewrite `request.client` from `X-Forwarded-For`: the
  peer address is the trust signal, so an honored forwarded header would let
  any client spoof proxy authentication. Uvicorn's default trusts forwarded
  headers from loopback, so the image command and `bun run dev:api` both pass
  `--no-proxy-headers`.

## Reverse-proxy shape

The exact syntax depends on the access proxy, but the routing contract is:

```text
authenticated browser → static web client
authenticated browser → /api/* → forward from the trusted proxy peer → API (no token)
REST API client       → /api/* → forward Authorization: Bearer <managed token> → API
MCP client            → /mcp   → forward Authorization: Bearer <MCP token>     → API
public health probe   → /health (optional; contains no personal data)
```

Do not expose port `8000` directly to the public network. Rate-limit
authentication failures and retain access logs without recording authorization
headers or request bodies.

## Operational checks

- `GET /health` returns `{"status":"ok"}`.
- A direct (non-proxy) `GET /api/context` without a token returns `401` with
  `WWW-Authenticate: Bearer`.
- A request through the trusted proxy (its socket peer, under any Host) reaches
  `/api/context` with no token.
- `GET /mcp` without the MCP token returns `401`; a managed API token on `/mcp`
  also returns `401`.
- `GET /api/access-tokens` with a managed token (non-proxy client) returns
  `401`.
- The browser can load Overview, Timeline, and Dashboard through the proxy.
- A named token created in Settings can access `/api/context` and the Home
  Assistant snapshot.
- A configured MCP client can initialize and list exactly the V1 tools.

Rotate the MCP bearer token independently whenever a client is retired or a
token may have been disclosed.

Create named API tokens in Tala Settings, copy each secret when it is shown,
and revoke the token when its client is retired or its credentials may have been
disclosed. Only token hashes—never the reusable secrets—are stored in the Tala
database; a plaintext token is shown once at creation and never persisted, so a
file-level backup of the SQLite database cannot leak a usable token.

## Published images

The CI workflow publishes the container image to
`ghcr.io/carlos-sarmiento/tala`:

- every push to `main` is tagged `latest` and with the full Git commit SHA;
- every calendar release tag (`vYYYY.MM.DD`, then `vYYYY.MM.DD-1`, `-2`, and
  so on for later releases on the same day) is also published under that tag.

The build stamps the calendar tag into the image (`TALA_VERSION` build arg →
`TALA_APP_VERSION`), so `/.well-known/openapi.json` and MCP `serverInfo`
report the real version; `main` and local builds report `dev`. The same tag
publishes the Python client; see [the Python client guide](python-client.md).
