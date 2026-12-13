import asyncio
import sys
from datetime import UTC, datetime
from pathlib import Path

API_DIR = Path(__file__).resolve().parent.parent / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from sqlalchemy import desc, select  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession  # noqa: E402

from app.core.database import async_session_factory  # noqa: E402
from app.models.job import Job, JobEvent  # noqa: E402
from app.services.liveness import check_url_liveness  # noqa: E402
from app.services.notifications import send_telegram_message  # noqa: E402


async def build_and_send_digest(db: AsyncSession, top_n: int = 10) -> list[Job]:
    """Re-verify top active jobs and send daily Telegram digest. Never sends expired jobs."""
    now = datetime.now(UTC)
    candidates = list(
        (
            await db.execute(
                select(Job)
                .where(Job.status == "active", Job.scam_score < 60)
                .order_by(desc(Job.fit_score), desc(Job.posted_at))
                .limit(top_n * 2)
            )
        ).scalars()
    )

    verified_jobs: list[Job] = []
    for job in candidates:
        if len(verified_jobs) >= top_n:
            break
        res = await check_url_liveness(job.canonical_url)
        if res.alive is False:
            job.status = "expired"
            job.status_reason = res.reason
            job.expired_at = now
            db.add(JobEvent(job_id=job.id, event_type="expired", at=now))
            continue
        if res.alive is True:
            job.last_verified_at = now
            job.verification_state = "verified"
        verified_jobs.append(job)

    await db.commit()

    if verified_jobs:
        lines = ["Daily Remote Jobs Digest:"]
        for i, j in enumerate(verified_jobs, 1):
            lines.append(
                f"{i}. {j.title} @ {j.company_name} (Fit {j.fit_score}, NG: {j.nigeria_eligibility})\n"
                f"   {j.apply_url}"
            )
        await send_telegram_message("\n".join(lines))

    return verified_jobs


async def main() -> None:
    async with async_session_factory() as db:
        sent = await build_and_send_digest(db)
        print(f"Digest complete: {len(sent)} jobs")


if __name__ == "__main__":
    asyncio.run(main())
