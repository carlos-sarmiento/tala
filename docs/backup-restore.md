# Backup and restore

Tala supports a versioned JSON backup for portable restores and a CSV export for human
inspection. JSON is authoritative for application-level recovery; CSV is not importable.

## Create a portable backup

In Settings, choose **Export JSON**. The snapshot contains:

- profile preferences;
- sections and ordering;
- habits, goals, weekdays, Select options, and conditional bands;
- every typed entry and note;
- saved chart configuration and ordering.

Keep the file in encrypted storage. It contains the same personal data as the live database.

## Restore a JSON snapshot

1. Export a fresh JSON backup of the current instance before restoring anything.
2. Open Settings and choose **Import JSON**.
3. Select a Tala backup with a supported `version`.
4. Confirm the reported habit and entry counts.
5. Reload Timeline and Dashboard and spot-check recent values, notes, and saved charts.

Import is a full replacement, not a merge. Validation and persistence run in one database
transaction; a malformed snapshot rolls back without replacing the existing data.

## SQLite file backup

The portable JSON export is preferred. For a byte-for-byte disaster-recovery copy, stop the
API first and copy the configured SQLite database file plus its filesystem permissions.
Never copy a live WAL-mode database by copying only the main `.db` file.

Restore a file backup only while the API is stopped, then run:

```bash
bun run db:upgrade
```

Start the API and perform the operational checks in [deployment.md](deployment.md).

## CSV export

The CSV contains one row per entry with habit metadata, local date, state, typed values,
Select labels, goal result, and note. Use it for analysis or audit—not as the only backup.
