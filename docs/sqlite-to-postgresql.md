# Moving from SQLite to PostgreSQL

Tala V1 supports and tests SQLite only. SQLAlchemy, Alembic, and application-level JSON
backup/restore preserve a practical path to PostgreSQL, but compatibility is not guaranteed
until that migration is scheduled and validated.

## Procedure

1. Export a fresh JSON backup from the SQLite-backed instance.
2. Stop writes to the old instance.
3. Add and configure a PostgreSQL driver, then fix any model, migration, or query incompatibilities.
4. Add PostgreSQL integration coverage before moving real data.
5. Provision an empty PostgreSQL database and a least-privilege Tala role.
6. Set `HABIT_LEDGER_DATABASE_URL` using the selected SQLAlchemy PostgreSQL driver.
7. Run `bun run db:upgrade` against the empty PostgreSQL database.
8. Start Tala behind the same trusted access boundary.
9. Import the JSON backup through Settings.
10. Compare the reported profile, section, habit, entry, and chart counts with the snapshot.
11. Verify recent Timeline values, entry notes, Select choices, streaks, and each saved chart.
12. Keep the SQLite database and export read-only until the PostgreSQL instance has passed
    normal use and backup verification.

Do not bulk-copy raw SQLite tables: SQLite date/time coercion, JSON encoding, and association
rows are deliberately normalized by Tala's import service.

This is a future migration playbook, not a current compatibility promise. CI intentionally
tests only SQLite until PostgreSQL becomes an active product requirement.
