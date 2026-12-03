# Deploying Tala safely

Tala contains private behavioral and health-adjacent data. The browser, REST
API, and MCP endpoint must never be exposed as an unauthenticated public
application.

## Active deployment

The active instance is `https://tala.example.com`. It is deployed from
`deploy/` as:

- `tala`: a single container running FastAPI, Alembic, SQLAlchemy, SQLite,
  and MCP, and serving the built Vite web client from the same process;
- `tala-data`: persistent Docker volume mounted at `/var/lib/tala`, holding
  both the SQLite database and `config.yaml`;
- one Traefik Docker-label router matching the host and forwarding
  everything to port `8000`.

Redeploy from the repository root with:

```bash
./deploy/deploy.sh
```

Check health and recent API logs with:

```bash
./deploy/status.sh
```

## Configuration

All configuration lives in a YAML file located by the `TALA_CONFIG` environment
variable (default `./config.yaml`). The container image sets
`TALA_CONFIG=/var/lib/tala/config.yaml`, so the config rides alongside the
database on the `tala-data` volume. `deploy.sh` bind-mounts
`deploy/config.production.yaml` (gitignored) there read-only; start from
`deploy/config.production.example.yaml`.

```yaml
database_url: "sqlite:////var/lib/tala/tala.db"
cors_origins:
  - "https://tala.example.com"
static_dir: "/app/static"
auth:
  mcp_bearer_token: "<long random revocable token>"
  trusted_proxies:
    - networks:
        - "192.0.2.2/32"   # Traefik's exact address on the shared network
```

`static_dir` points the API at the built web bundle the image copies to
`/app/static`; leave it `null` in development, where the Vite dev server serves
the client. The container builds the browser bundle with an empty
`VITE_API_BASE_URL`, so every frontend request is a relative same-origin
`/api/...` URL.

`deploy.sh` refuses to start unless the config file exists and defines
`auth.mcp_bearer_token`.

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
   Behind Traefik the request Host header is not consulted, since Traefik
   has already routed on it, and `X-Forwarded-For` is never read. Name
   Traefik's exact address rather than the bridge network. A zoned network
   is refused at
   startup, an IPv4-mapped peer is unmapped, and a zoned peer is never
   trusted. An exact mapped entry such as `::ffff:192.0.2.2/128` and an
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

Every push to `main` publishes one image to the container registry:

- `ghcr.io/carlos-sarmiento/tala`

The image receives three tags: `latest`, the full Git commit SHA, and the
shared calendar release tag. The first release on a Chicago-local date is
`vYYYY.MM.DD`; later releases that day append `-1`, `-2`, and so on. The build
stamps that calendar tag into the image (`TALA_VERSION` build arg →
`TALA_APP_VERSION`), so `/.well-known/openapi.json` and MCP `serverInfo`
report the real version; unstamped local builds report `dev`. When the OpenAPI
contract also changes, the Python client shares the same Git calendar release
tag and maps it to a PEP 440 package version.
