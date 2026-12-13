# Free-Tier Limits & Fallbacks

Assumed free-tier limits at build time:

| Role | Service | Assumed Limit | Fallback |
| --- | --- | --- | --- |
| Frontend | Vercel Hobby | Personal, non-commercial use | Cloudflare Pages / self-host |
| API | Render Free | Sleeps after ~15m idle, 30-60s cold start, monthly instance hours | Fly.io / local |
| Database | Supabase Free Postgres | ~500 MB storage, pauses after inactivity, IPv4 pooler required for GitHub Actions | Neon Free Postgres |
| Background jobs | GitHub Actions | Free for public repos, ~60d inactivity pauses schedules | cron-job.org `workflow_dispatch` |
| Keep-alive | cron-job.org | Free HTTP pings | UptimeRobot |
| Monitoring | Healthchecks.io / UptimeRobot | Free tier checks | Telegram alerts |
