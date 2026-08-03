# Moving from SQLite to PostgreSQL

Tala V1 supports and tests SQLite only. SQLAlchemy and Alembic preserve a
practical path to PostgreSQL, but compatibility is not guaranteed until that
migration is scheduled and validated.

## Procedure

1. Stop writes to the old instance and take a file-level backup of the SQLite
   database on the `tala-data` volume.
2. Add and configure a PostgreSQL driver, then fix any model, migration, or
   query incompatibilities.
3. Add PostgreSQL integration coverage before moving real data.
4. Provision an empty PostgreSQL database and a least-privilege Tala role.
5. Set `database_url` in `config.yaml` using the selected SQLAlchemy
   PostgreSQL driver.
6. Run `bun run db:upgrade` against the empty PostgreSQL database to create the
   schema.
7. Copy the data directly from SQLite into PostgreSQL with a SQLAlchemy-based
   script that reads each table from the SQLite engine and inserts it into the
   PostgreSQL engine in foreign-key-dependency order (profiles, sections, habits
   and their options/bands, entries and their selected options, charts).
8. Start Tala behind the same trusted access boundary.
9. Compare the profile, section, habit, entry, and chart row counts between the
   two databases.
10. Verify recent Timeline values, entry notes, Select choices, streaks, and
    each saved chart.
11. Keep the SQLite backup read-only until the PostgreSQL instance has passed
    normal use and backup verification.

Do not bulk-copy raw SQLite table files: SQLite date/time coercion, JSON
encoding, and association rows must be re-materialized through SQLAlchemy so
PostgreSQL receives correctly typed values.

This is a future migration playbook, not a current compatibility promise.
CI intentionally tests only SQLite until PostgreSQL becomes an active
product requirement.
</content>
