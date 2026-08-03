# Tala

Private, web-only habit and personal-metrics tracker. The product and all technical
identifiers use **Tala**.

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

## Local setup

```bash
cp .env.example .env
bun install
bun run db:upgrade
bun run db:seed
bun run dev
```

The web client runs on `http://localhost:5173`; the API runs on
`http://localhost:8000`. Replace every placeholder token in `.env` before starting.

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

CI rejects contract or generated-source drift. When `openapi.json` changes on `main`, CI
Actions automatically builds and publishes a calendar-versioned release to the Python
registry. See [the Python client guide](docs/python-client.md).

Every `main` push also publishes the `tala` container image tagged with
`latest`, the full commit SHA, and the shared `vYYYY.MM.DD` calendar release
tag (with `-1`, `-2`, and so on for later releases on the same day).

Playwright's Chromium runtime can be installed with:

```bash
bunx playwright install chromium
```

## Security boundary

Every authenticated HTTP client uses the standard `Authorization: Bearer ...` header. A trusted
access proxy injects an internal proxy credential for browser requests after authenticating the
human. Named bearer tokens created in Tala Settings access the full REST API and can be revoked
independently. MCP keeps a separate restricted bearer credential.

The browser bundle contains no authentication secret. Production must place Tala behind the
trusted access proxy and keep the API service off the public network.

Operational guides:

- [Safe deployment and access-proxy contract](docs/deployment.md)
- [SQLite to PostgreSQL migration](docs/sqlite-to-postgresql.md)

Public API documentation for the active test deployment is available at
`https://tala.example.com/api/docs`, with the OpenAPI schema at
`https://tala.example.com/api/openapi.json`.

The active test deployment for `tala.example.com` is defined in `deploy/`.
It uses a single container serving the API, MCP, and web client, a persistent
`tala-data` volume, routing-only Traefik Docker labels, and an explicit
deployment flag that disables application auth in this test environment.

## Repository layout

```text
apps/api  FastAPI, SQLAlchemy, Alembic, and MCP transport
apps/web  React, TanStack Query/Router, grid UI, and browser tests
packages/python-client  Generated typed Python SDK and canonical OpenAPI snapshot
custom_components/tala HACS-compatible Home Assistant custom integration
```
