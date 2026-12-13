import asyncio
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

API_DIR = Path(__file__).resolve().parent.parent / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from sqlalchemy import delete, select, update  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession  # noqa: E402

from app.core.database import async_session_factory  # noqa: E402
from app.models.job import Job, JobEvent, JobTombstone  # noqa: E402


async def run_cleanup(db: AsyncSession) -> dict[str, int]:
    """Enforce 500 MB storage budget: drop raw_payload >7d, tombstone >30d, purge >90d."""
    now = datetime.now(UTC)

    # 1. Drop raw_payload older than 7 days
    await db.execute(
        update(Job)
        .where(Job.raw_payload.is_not(None), Job.last_seen_at < now - timedelta(days=7))
        .values(raw_payload=None)
    )

    # 2. Tombstone expired jobs older than 30 days & strip heavy fields
    tomb_res = await db.execute(
        select(Job).where(
            Job.status == "expired",
            Job.expired_at.is_not(None),
            Job.expired_at < now - timedelta(days=30),
        )
    )
    tombstoned = 0
    for job in tomb_res.scalars():
        existing = (
            await db.execute(
                select(JobTombstone).where(
                    JobTombstone.source_id == job.source_id,
                    JobTombstone.external_id == job.external_id,
                )
            )
        ).scalar_one_or_none()
        if not existing:
            db.add(
                JobTombstone(
                    source_id=job.source_id,
                    external_id=job.external_id,
                    dedupe_key=job.dedupe_key,
                    expired_at=job.expired_at or now,
                )
            )
            tombstoned += 1
        job.description_html = ""
        job.raw_payload = None

    # 3. Hard-purge expired jobs older than 90 days
    purge_res = await db.execute(
        delete(Job).where(
            Job.status == "expired",
            Job.expired_at.is_not(None),
            Job.expired_at < now - timedelta(days=90),
        )
    )

    # 4. Prune job_events older than 60 days
    await db.execute(delete(JobEvent).where(JobEvent.at < now - timedelta(days=60)))

    await db.commit()
    return {"tombstoned": tombstoned, "purged": purge_res.rowcount or 0}  # type: ignore[attr-defined]


async def main() -> None:
    async with async_session_factory() as db:
        stats = await run_cleanup(db)
        print(f"Cleanup complete: {stats}")


if __name__ == "__main__":
    asyncio.run(main())
