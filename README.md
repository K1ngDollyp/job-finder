# Remote Job Aggregator

A single-user remote job aggregator built on a **$0/month free-tier** architecture (Vercel Hobby + Render Free + Supabase Free Postgres + GitHub Actions).

## Honest Limits
- **Closed-job detection is best-effort**, with up to roughly a day of lag.
- Some sites block automated verification; those jobs are labelled **"unverified"**.
- Free tiers change without notice; see [docs/FREE-TIERS.md](docs/FREE-TIERS.md) for assumed limits and fallbacks.

## Local Development (Docker Compose)

1. Copy `.env.example` to `.env` and fill in `SECRET_KEY`, `ADMIN_EMAIL`, and `ADMIN_PASSWORD_HASH`.
2. Start the stack:
   ```bash
   docker compose up --build
   ```
3. Run migrations:
   ```bash
   docker compose exec api alembic upgrade head
   ```
4. Open `http://localhost:3000`.
