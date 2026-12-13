# Operations Runbook

## Local Development
- Start services: `docker compose up --build`
- Run migrations: `docker compose exec api alembic upgrade head`
- Run backend tests: `pytest` (inside `apps/api`)

## Production Operations (To be completed in Phase 9-10)
- Re-run a GitHub Actions workflow manually via `workflow_dispatch`.
- Restore an encrypted `pg_dump` backup.
- Rotate secrets (`SECRET_KEY`, `INTERNAL_TOKEN`, `ADMIN_PASSWORD_HASH`).
- Add a new source adapter.
- Failover to Neon fallback Postgres.
