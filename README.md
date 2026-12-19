# Tala

Self-hosted, single-user, web-only habit and personal-metrics tracker with a REST API,
an MCP endpoint, a typed Python client, and a Home Assistant integration.

## V1 status

All planned V1 phases are implemented:

- React/Vite Timeline and Overview grids.
- Mobile-first Today view with scheduled-only habit cards and daily progress.
- Shared date-range controls with 7D, 14D, 1M, 3M, 6M, 1Y, and custom presets.
- Boolean, numeric, time, and single/multi-Select entry editing.
- Skip, excluded, pending, error, note, goal, today, and weekend states.
- Optimistic writes persisted through FastAPI.
- SQLite storage through SQLAlchemy and Alembic.
- Habit/section creation, editing, ordering, archive, and restore.
- Separate tracking and goal streaks, rates, perfect days, averages, and daily points.
- Saved summary, heatmap, line, and paired-time Span charts with range filtering and ordering.
- File-level SQLite backup and restore on the `tala-data` volume.
- Eleven authenticated MCP tools with an additive-only write boundary and audit logging.
- Deterministic 28-day fixtures and a 200-habit × 2,000-day scale test.
- Separate REST and MCP access boundaries.
- HACS-compatible Home Assistant integration with habit devices, current-day sensors, windowed
  statistics, and device-targeted entry actions.
- Desktop and Pixel-sized browser coverage.

Dashboard, management, and settings code are lazy-loaded so the charting dependency does
not inflate the daily logging route.

## Requirements

- Bun 1.3+
- uv
- Python 3.12+ (uv provisions the pinned runtime automatically)

## Quick start

```bash
git clone https://github.com/carlos-sarmiento/tala.git
cd tala
cp config.example.yaml config.yaml
bun install
bun run db:upgrade
bun run db:seed
bun run dev
```

Configuration lives in `config.yaml`, located by the `TALA_CONFIG`
environment variable (default `./config.yaml`). The dev scripts point the API
at the repository-root `config.yaml`. Its defaults trust the loopback
interface, so the local browser is authenticated by the trusted-proxy path
with no token. Replace `auth.mcp_bearer_token` with a long random value before
the first start: Tala refuses the example placeholders and low-entropy tokens.
The dev servers listen on 127.0.0.1 only.

The web client runs on `http://localhost:5173`; the API runs on
`http://localhost:8000`. The web build reads `VITE_API_BASE_URL` (a build-time
Vite variable, not application config); copy `apps/web/.env.example` to
`apps/web/.env` to override it for local development.

`db:upgrade` creates the schema only — it leaves the database empty apart
from the single default profile the API needs to start. The deterministic
28-day demo fixtures live in the seed script, so run `db:seed` to load them
(skip it for an empty database). To seed at another anchor date:

```bash
bun run db:seed -- --base-date 2026-07-27
```

## Verification

```bash
bun run lint
bun run typecheck
bun run test
bun run test:e2e
bun run build
```

## Python API client

The publishable `tala-api-client` package lives in `packages/python-client`. It is generated
from the canonical FastAPI OpenAPI snapshot and provides typed synchronous and asynchronous
operations for the complete Tala HTTP API.

```bash
bun run client:generate
bun run client:check
bun run client:test
bun run client:build
```

CI rejects contract or generated-source drift. Releases are cut from calendar tags
(`vYYYY.MM.DD`, then `-1`, `-2`, and so on for later releases on the same day); a tag
publishes the client to PyPI as `tala-api-client` and the container image to
`ghcr.io/carlos-sarmiento/tala`. Every `main` push also publishes the image as
`latest` and under its full commit SHA. See [the Python client guide](docs/python-client.md).

Playwright's Chromium runtime can be installed with:

```bash
bunx playwright install chromium
```

## Security boundary

Tala authenticates requests two ways, with no auth kill-switch:

- **Trusted proxy.** A request that arrives from a configured proxy network
  (`auth.trusted_proxies`) is authenticated without a token. Tala trusts the
  true socket peer address alone: it does not honor `X-Forwarded-For`, and it
  does not consult the Host behind the proxy. On the direct development listener
  a loopback peer must also use a loopback Host, against DNS rebinding. The
  access proxy authenticates the human, then forwards; the browser bundle
  carries no secret.
- **Managed API tokens.** Direct REST clients that do not match a trusted proxy
  send a named bearer token created in Tala Settings. These reach the full REST
  surface and can be revoked independently. Managing tokens is reserved for the
  trusted proxy (the web UI).

MCP keeps its own dedicated bearer token, which trusted-proxy requests never
satisfy. Bearer auth is modeled as an OpenAPI `HTTPBearer` security scheme.

Operational guides:

- [Safe deployment and trusted-proxy contract](docs/deployment.md)
- [SQLite to PostgreSQL migration](docs/sqlite-to-postgresql.md)

The OpenAPI document is served without authentication at `GET /.well-known/openapi.json`
(and `HEAD`), for example `https://tala.example.com/.well-known/openapi.json`. It is the same
document as the checked-in client snapshot. There are no `/api/docs`, `/api/redoc` or
`/api/openapi.json` routes.

## Running with Docker

The published image `ghcr.io/carlos-sarmiento/tala` serves the API, MCP, and web client
from one container, keeps the SQLite database and `config.yaml` on a volume at
`/var/lib/tala`, and must sit behind an authenticating reverse proxy. Start from
`deploy/config.production.example.yaml` and follow [the deployment guide](docs/deployment.md).
To build the image yourself:

```bash
docker build -f deploy/Dockerfile -t tala .
```

## Repository layout

```text
apps/api  FastAPI, SQLAlchemy, Alembic, and MCP transport
apps/web  React, TanStack Query/Router, grid UI, and browser tests
packages/python-client  Generated typed Python SDK and canonical OpenAPI snapshot
custom_components/tala HACS-compatible Home Assistant custom integration
deploy    Container image definition and production configuration example
```

## Home Assistant

Install the integration from `custom_components/tala`, either by adding this repository to
HACS as a custom repository (category: Integration) or by copying the directory into your
Home Assistant `config/custom_components`. Then add the **Tala** integration and enter
your Tala URL and a named API token created in Tala Settings.

## Security

Please report vulnerabilities privately; see [SECURITY.md](SECURITY.md).

## License

Copyright (C) 2026 Carlos G. Sarmiento.

Tala is free software: you can redistribute it and/or modify it under the terms of the
GNU Affero General Public License as published by the Free Software Foundation, either
version 3 of the License, or (at your option) any later version. See [LICENSE](LICENSE).

The Python client in `packages/python-client` (`tala-api-client`) is licensed under the
GNU Lesser General Public License, version 3 or later; see
[its COPYING.LESSER](packages/python-client/COPYING.LESSER).
