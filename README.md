# Tala

Private, web-only habit and personal-metrics tracker. `habit-ledger` remains the stable
technical identifier while the product is named **Tala**.

The authoritative V1 specification is [the implementation brief](../docs/implementation-brief.md).

## Current milestone

The first logging vertical slice is implemented:

- React/Vite Timeline and Overview grids.
- Boolean, numeric, and time entry editing.
- Skip, excluded, pending, error, note, goal, today, and weekend states.
- Optimistic writes persisted through FastAPI.
- SQLite storage through SQLAlchemy and Alembic.
- Deterministic 28-day fixture dataset.
- Separate browser and MCP access boundaries.
- Desktop and Pixel-sized browser coverage.

Select editing, streak computation, Dashboard charts, full MCP tools, and import/export are
subsequent V1 milestones.

## Requirements

- Bun 1.3+
- uv
- Python 3.12+ (uv provisions the pinned runtime automatically)

## Local setup

```bash
cp .env.example .env
bun install
bun run db:upgrade
bun run dev
```

The web client runs on `http://localhost:5173`; the API runs on
`http://localhost:8000`. Replace every placeholder token in `.env` before starting.

The initial migration creates the schema and deterministic demo history. To reseed a new
database at another date:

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

Playwright's Chromium runtime can be installed with:

```bash
bunx playwright install chromium
```

## Security boundary

The browser API requires `X-Habit-Ledger-Token`. MCP uses a separate bearer token.
The Vite token is appropriate only for local development; production must place Tala
behind a trusted access proxy and must not expose an embedded browser secret as the sole
security control.

## Repository layout

```text
apps/api  FastAPI, SQLAlchemy, Alembic, and MCP transport
apps/web  React, TanStack Query/Router, grid UI, and browser tests
```
