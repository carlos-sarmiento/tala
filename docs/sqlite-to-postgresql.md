# Moving from SQLite to PostgreSQL

Tala's SQLAlchemy models and migrations are PostgreSQL-compatible, but V1 intentionally
uses SQLite. The supported migration path is an application-level JSON transfer so UUIDs,
local dates, Select relationships, notes, and chart configuration preserve their meaning.

## Procedure

1. Export a fresh JSON backup from the SQLite-backed instance.
2. Stop writes to the old instance.
3. Provision an empty PostgreSQL database and a least-privilege Tala role.
4. Set `HABIT_LEDGER_DATABASE_URL` using the `postgresql+psycopg://` driver.
5. Run `bun run db:upgrade` against the empty PostgreSQL database.
6. Start Tala behind the same trusted access boundary.
7. Import the JSON backup through Settings.
8. Compare the reported profile, section, habit, entry, and chart counts with the snapshot.
9. Verify recent Timeline values, entry notes, Select choices, streaks, and each saved chart.
10. Keep the SQLite database and export read-only until the PostgreSQL instance has passed
    normal use and backup verification.

Do not bulk-copy raw SQLite tables: SQLite date/time coercion, JSON encoding, and association
rows are deliberately normalized by Tala's import service.

## CI compatibility

The test suite compiles every table for PostgreSQL, and the CI workflow runs the API
suite against PostgreSQL 17 in addition to SQLite. Schema changes must continue using
Alembic and must pass both jobs before release.
