# Deploying Tala safely

Tala contains private behavioral and health-adjacent data. The browser, REST API, and MCP
endpoint must never be exposed as an unauthenticated public application.

## Active deployment

The active instance is `https://tala.example.com`. It is deployed from `deploy/` as:

- `tala`: a single container running FastAPI, Alembic, SQLAlchemy, SQLite,
  and MCP, and serving the built Vite web client from the same process;
- `tala-data`: persistent Docker volume mounted at `/var/lib/tala`;
- one Traefik Docker-label router matching the host and forwarding
  everything to port `8000`.

This instance is an explicitly unauthenticated test environment. Its Traefik labels contain
only routing/service configuration, and the API runs with `TALA_DISABLE_AUTH=true`.
Do not reuse that flag for a deployment containing real personal data.

Redeploy from the repository root with:

```bash
./deploy/deploy.sh
```

Check health and recent API logs with:

```bash
./deploy/status.sh
```

## Required boundary

Use a trusted access proxy in front of both the static web client and API. The proxy must:

1. Authenticate the human before serving the web client or its `/api/*` requests.
2. Replace any inbound `Authorization` header on authenticated browser requests with the
   server-side proxy bearer credential.
3. Forward `/mcp` without substituting the proxy credential. MCP clients authenticate with
   their separate bearer credential.
4. Forward any `/api/*` request carrying `Authorization: Bearer ...` without interactive proxy
   authentication. Tala validates UI-managed API tokens for the full REST surface.
5. Terminate TLS and redirect plaintext HTTP to HTTPS.
6. Restrict the API service and SQLite file to the private application network/host.

The browser bundle contains no credential. Local development sets `TALA_DISABLE_AUTH=true`;
production leaves authentication enabled and lets the trusted proxy inject the internal bearer
credential after access authentication.

## Required configuration

Every API setting is required and startup fails when one is absent:

```dotenv
TALA_DATABASE_URL=sqlite:////var/lib/tala/tala.db
TALA_PROXY_BEARER_TOKEN=<long random internal token>
TALA_MCP_BEARER_TOKEN=<different long random revocable token>
TALA_CORS_ORIGINS=["https://tala.example.com"]
TALA_PROFILE_TIMEZONE=America/Chicago
```

The container image builds the browser bundle with an empty
`VITE_API_BASE_URL`, so every frontend request is a relative same-origin
`/api/...` URL. Set `TALA_STATIC_DIR` to the built web bundle directory to
have the API serve it (the image sets `/app/static`); leave it unset in
development, where the Vite dev server runs separately.

Run migrations before starting the API:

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

## Reverse-proxy shape

The exact syntax depends on the access proxy, but the routing contract is:

```text
authenticated browser → static web client
authenticated browser → /api/* → replace Authorization with proxy bearer credential → API
REST API client       → /api/* → preserve Authorization bearer credential           → API
MCP client            → /mcp   → preserve Authorization bearer credential           → API
public health probe   → /health (optional; contains no personal data)
```

Do not expose port `8000` directly to the public network. Rate-limit authentication
failures and retain access logs without recording authorization headers or request bodies.

## Operational checks

- `GET /health` returns `{"status":"ok"}`.
- An unauthenticated `GET /api/context` returns `401`.
- An unauthenticated `GET /mcp` returns `401`.
- An unauthenticated `GET /api/home-assistant/snapshot` returns `401`.
- The browser can load Overview, Timeline, and Dashboard through the access proxy.
- A named token created in Settings can access `/api/context` and the Home Assistant snapshot.
- A configured MCP client can initialize and list exactly the V1 tools.

Rotate the MCP bearer token independently whenever a client is retired or a token may have
been disclosed.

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
`vYYYY.MM.DD`; later releases that day append `-1`, `-2`, and so on. When the
OpenAPI contract also changes, the Python client shares the same Git calendar
release tag and maps it to a PEP 440 package version.
