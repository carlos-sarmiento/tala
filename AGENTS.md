# Habit Ledger repository instructions

Read `../docs/implementation-brief.md` before changing code. It is the product and architecture contract.

## Package management

- Use `bun` for all JavaScript/TypeScript dependencies and scripts.
- Use `uv` for all Python dependencies and commands.
- Never use npm, yarn, pnpm, or pip.

## Architecture constraints

- Browser client: React + TypeScript.
- Server: FastAPI + Pydantic v2.
- Persistence: SQLAlchemy 2 + Alembic.
- V1 database: SQLite.
- Keep models and queries PostgreSQL-compatible.
- The server database is the source of truth; do not add offline/local-first persistence.
- REST and MCP must call the same application services.
- Do not expose the app without an access boundary.

## Product constraints

- Web only.
- Single user.
- MCP is part of V1.
- Four habit types.
- Tracking streak and goal streak are distinct.
- Notes are part of V1.
- Preserve the HabitPocket interaction/layout target without copying brand assets, product copy, or source.

## Engineering expectations

- Prefer a vertical slice over broad stubs.
- Use Alembic for every schema change, including the initial schema.
- Add tests with behavior changes.
- Keep dates as local calendar dates and timestamps as timezone-aware UTC.
- Treat numeric zero as a real value.
- Do not rely on color alone for state.
- Preserve unrelated/user changes in the worktree.

