## Ops notes (PR5)

- Compose sets `SECRET_KEY=dev-secret-key` and `FLASK_ENV=development`.
- Outside development, the API refuses to start without `SECRET_KEY`.
- Existing DB volumes: run `database_indexes_migration.sql` or recreate the volume (`docker compose down -v`).
- Todo list supports `limit` (default 20, max 100) and `offset`; response includes `total` and `next_offset`.
