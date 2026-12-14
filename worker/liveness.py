import asyncio
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

API_DIR = Path(__file__).resolve().parent.parent / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from sqlalchemy import select  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession  # noqa: E402

from app.core.database import async_session_factory  # noqa: E402
from app.models.job import Job, JobEvent, Source  # noqa: E402
from app.services.liveness import check_url_liveness  # noqa: E402

DEFAULT_BATCH_SIZE = 300
DEFAULT_TTL_STALE_DAYS = 21
DEFAULT_TTL_EXPIRE_DAYS = 45
UNVERIFIABLE_SLUGS = {"hackernews", "linkedin-alert", "indeed-alert"}
UNVERIFIABLE_TTL_DAYS = 14


async def run_liveness_batch(
    db: AsyncSession,
    batch_size: int = DEFAULT_BATCH_SIZE,
    ttl_stale_days: int = DEFAULT_TTL_STALE_DAYS,
    ttl_expire_days: int = DEFAULT_TTL_EXPIRE_DAYS,
) -> dict[str, int]:
    """Run Layer 2 (HTTP liveness) and Layer 3 (TTL stale/expire) on a batch of jobs."""
    now = datetime.now(UTC)
    stmt = (
        select(Job, Source.slug)
        .join(Source, Job.source_id == Source.id)
        .where(Job.status.in_(["active", "stale"]))
        .order_by(Job.last_verified_at.asc().nulls_first())
        .limit(batch_size)
        .with_for_update(skip_locked=True)
    )
    rows = list((await db.execute(stmt)).all())

    stats = {"checked": 0, "verified": 0, "expired": 0, "unverified": 0, "stale": 0}
    for job, source_slug in rows:
        stats["checked"] += 1

        # Unverifiable sources (e.g. HN comments, Gmail alert links) never become "verified"
        if source_slug in UNVERIFIABLE_SLUGS:
            job.verification_state = "unverified"
            last_touch = job.last_seen_at.replace(tzinfo=UTC)
            if now - last_touch >= timedelta(days=UNVERIFIABLE_TTL_DAYS):
                job.status = "expired"
                job.status_reason = "unverifiable_ttl_expired"
                job.expired_at = now
                stats["expired"] += 1
                db.add(JobEvent(job_id=job.id, event_type="expired", at=now))
            else:
                stats["unverified"] += 1
            continue

        # Check valid_through first
        if job.valid_through and job.valid_through.replace(tzinfo=UTC) < now:
            job.status = "expired"
            job.status_reason = "valid_through_passed"
            job.expired_at = now
            stats["expired"] += 1
            db.add(JobEvent(job_id=job.id, event_type="expired", at=now))
            continue

        result = await check_url_liveness(job.canonical_url)
        if result.alive is True:
            job.last_verified_at = now
            job.verification_state = "verified"
            job.verify_fail_count = 0
            if job.status == "stale":
                job.status = "active"
                job.status_reason = None
            stats["verified"] += 1
            db.add(JobEvent(job_id=job.id, event_type="verified", at=now))
        elif result.alive is False:
            job.status = "expired"
            job.status_reason = result.reason
            job.expired_at = now
            stats["expired"] += 1
            db.add(
                JobEvent(
                    job_id=job.id,
                    event_type="expired",
                    at=now,
                    meta={"reason": result.reason},
                )
            )
        else:
            job.verify_fail_count += 1
            job.verification_state = "blocked" if job.verify_fail_count >= 5 else "unverified"
            stats["unverified"] += 1

        # Layer 3: TTL stale / expire
        last_touch = (job.last_verified_at or job.last_seen_at).replace(tzinfo=UTC)
        age = now - last_touch
        if job.status != "expired":
            if age >= timedelta(days=ttl_expire_days):
                job.status = "expired"
                job.status_reason = "ttl_expired"
                job.expired_at = now
                stats["expired"] += 1
                db.add(JobEvent(job_id=job.id, event_type="expired", at=now))
            elif age >= timedelta(days=ttl_stale_days) and job.status == "active":
                job.status = "stale"
                job.status_reason = "ttl_stale"
                stats["stale"] += 1
                db.add(JobEvent(job_id=job.id, event_type="marked_stale", at=now))

    await db.commit()
    return stats


async def main() -> None:
    async with async_session_factory() as db:
        stats = await run_liveness_batch(db)
        print(f"Liveness batch complete: {stats}")


if __name__ == "__main__":
    asyncio.run(main())
