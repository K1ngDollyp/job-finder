import argparse
import asyncio
import sys
from datetime import UTC, datetime
from pathlib import Path

# Ensure apps/api is importable when running `python -m worker.ingest`
API_DIR = Path(__file__).resolve().parent.parent / "apps" / "api"
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

from sqlalchemy import select  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession  # noqa: E402

from app.core.database import async_session_factory  # noqa: E402
from app.models.job import (  # noqa: E402
    Company,
    IngestionRun,
    Job,
    JobEvent,
    JobTombstone,
    Source,
)
from app.models.settings import UserSettings  # noqa: E402
from app.services.enrichment import enrich_job  # noqa: E402
from app.services.normalizer import (  # noqa: E402
    compute_content_hash,
    compute_dedupe_key,
    normalize_company,
    normalize_text,
)
from app.services.salary import parse_salary  # noqa: E402
from app.services.sanitizer import sanitize_html  # noqa: E402
from app.services.scoring import score_fit, score_scam  # noqa: E402
from worker.adapters.arbeitnow import ArbeitnowAdapter  # noqa: E402
from worker.adapters.ats import (  # noqa: E402
    AshbyAdapter,
    GreenhouseAdapter,
    LeverAdapter,
    SmartRecruitersAdapter,
    WorkableAdapter,
)
from worker.adapters.base import SourceAdapter  # noqa: E402
from worker.adapters.himalayas import HimalayasAdapter  # noqa: E402
from worker.adapters.hn import HackerNewsAdapter  # noqa: E402
from worker.adapters.jobicy import JobicyAdapter  # noqa: E402
from worker.adapters.remoteok import RemoteOKAdapter  # noqa: E402
from worker.adapters.remotive import RemotiveAdapter  # noqa: E402
from worker.adapters.workingnomads import WorkingNomadsAdapter  # noqa: E402
from worker.adapters.wwr import WeWorkRemotelyAdapter  # noqa: E402

ADAPTERS: dict[str, SourceAdapter] = {
    "remoteok": RemoteOKAdapter(),
    "remotive": RemotiveAdapter(),
    "weworkremotely": WeWorkRemotelyAdapter(),
    "arbeitnow": ArbeitnowAdapter(),
    "hackernews": HackerNewsAdapter(),
    "himalayas": HimalayasAdapter(),
    "jobicy": JobicyAdapter(),
    "workingnomads": WorkingNomadsAdapter(),
}

ATS_MAP = {
    "greenhouse": GreenhouseAdapter,
    "lever": LeverAdapter,
    "ashby": AshbyAdapter,
    "workable": WorkableAdapter,
    "smartrecruiters": SmartRecruitersAdapter,
}


async def ensure_source(db: AsyncSession, adapter: SourceAdapter) -> Source:
    result = await db.execute(select(Source).where(Source.slug == adapter.slug))
    source = result.scalar_one_or_none()
    if not source:
        source = Source(
            slug=adapter.slug,
            name=adapter.slug.title(),
            type="api" if adapter.slug != "weworkremotely" else "rss",
            enabled=True,
            supports_full_listing=adapter.supports_full_listing,
        )
        db.add(source)
        await db.flush()
    return source


async def get_or_create_company(db: AsyncSession, name: str) -> Company:
    norm = normalize_company(name) or "unknown"
    result = await db.execute(select(Company).where(Company.normalized_name == norm))
    company = result.scalar_one_or_none()
    if not company:
        company = Company(name=name[:255], normalized_name=norm[:255])
        db.add(company)
        await db.flush()
    return company


async def ingest_source(db: AsyncSession, adapter: SourceAdapter) -> IngestionRun:
    """Run idempotent ingestion for a single source adapter."""
    source = await ensure_source(db, adapter)
    now = datetime.now(UTC)
    run = IngestionRun(source_id=source.id, started_at=now, status="running")
    db.add(run)
    await db.flush()

    try:
        raw_jobs = await adapter.fetch()
        run.fetched = len(raw_jobs)

        # Circuit breaker: if a full-listing source returns < 50% of previous count, abort
        if (
            adapter.supports_full_listing
            and source.last_job_count > 0
            and run.fetched < source.last_job_count * 0.5
        ):
            run.status = "aborted_by_guard"
            run.error_detail = (
                f"Circuit breaker: fetched {run.fetched} < 50% of {source.last_job_count}"
            )
            run.finished_at = datetime.now(UTC)
            source.last_run_at = now
            await db.commit()
            return run

        user_settings = (await db.execute(select(UserSettings).limit(1))).scalar_one_or_none()
        target_titles = user_settings.target_titles if user_settings else ["Backend", "Python"]
        exclude_kw = user_settings.exclude_keywords if user_settings else []
        blocked_cos = user_settings.blocked_companies if user_settings else []
        tech_prio = (
            user_settings.tech_stack_priority
            if user_settings
            else ["Python", "TypeScript", "FastAPI", "PostgreSQL", "React"]
        )
        min_sal = user_settings.min_salary if user_settings else 60000
        strict_pay = user_settings.strict_pay if user_settings else False
        req_ng = user_settings.require_nigeria_eligible if user_settings else False
        weights = user_settings.scoring_weights if user_settings else None

        seen_external_ids: set[str] = set()
        for raw in raw_jobs:
            seen_external_ids.add(raw.external_id)
            parsed = adapter.parse(raw)
            if not parsed:
                continue

            # Check tombstone
            tomb_res = await db.execute(
                select(JobTombstone).where(
                    JobTombstone.source_id == source.id,
                    JobTombstone.external_id == parsed.external_id,
                )
            )
            if tomb_res.scalar_one_or_none():
                continue

            clean_html = sanitize_html(parsed.description_html)
            content_hash = compute_content_hash(
                parsed.title, parsed.company_name, clean_html, parsed.apply_url
            )
            dedupe_key = compute_dedupe_key(
                parsed.company_name, parsed.title, parsed.location_raw
            )
            salary = parse_salary(parsed.salary_text or clean_html[:1000])
            enriched = enrich_job(
                parsed.title, parsed.location_raw, clean_html, parsed.employment_type
            )
            scam = score_scam(parsed.title, parsed.company_name, clean_html)
            fit = score_fit(
                title=parsed.title,
                company_name=parsed.company_name,
                description_html=clean_html,
                tech_stack=enriched.tech_stack,
                salary_usd_annual_est=salary.usd_annual_est,
                nigeria_eligibility=enriched.nigeria_eligibility,
                posted_at=parsed.posted_at,
                target_titles=target_titles,
                exclude_keywords=exclude_kw,
                blocked_companies=blocked_cos,
                tech_stack_priority=tech_prio,
                min_salary=min_sal,
                strict_pay=strict_pay,
                require_nigeria_eligible=req_ng,
                weights=weights,
            )
            company = await get_or_create_company(db, parsed.company_name)

            existing_res = await db.execute(
                select(Job).where(
                    Job.source_id == source.id,
                    Job.external_id == parsed.external_id,
                )
            )
            existing = existing_res.scalar_one_or_none()

            if existing:
                existing.last_seen_at = now
                existing.missed_runs = 0
                if existing.status == "expired":
                    existing.status = "active"
                    existing.status_reason = None
                    existing.expired_at = None
                    db.add(JobEvent(job_id=existing.id, event_type="reactivated", at=now))

                if existing.content_hash != content_hash:
                    existing.title = parsed.title[:255]
                    existing.normalized_title = normalize_text(parsed.title)[:255]
                    existing.description_html = clean_html
                    existing.apply_url = parsed.apply_url[:1024]
                    existing.content_hash = content_hash
                    existing.dedupe_key = dedupe_key
                    run.updated += 1
                    db.add(JobEvent(job_id=existing.id, event_type="updated", at=now))
            else:
                job = Job(
                    source_id=source.id,
                    external_id=parsed.external_id[:255],
                    canonical_url=parsed.canonical_url[:1024],
                    apply_url=parsed.apply_url[:1024],
                    content_hash=content_hash,
                    dedupe_key=dedupe_key,
                    title=parsed.title[:255],
                    normalized_title=normalize_text(parsed.title)[:255],
                    company_id=company.id,
                    company_name=parsed.company_name[:255],
                    description_html=clean_html,
                    raw_payload=parsed.raw_payload,
                    location_raw=parsed.location_raw[:255] if parsed.location_raw else None,
                    remote_type=parsed.remote_type,
                    employment_type=enriched.employment_type,
                    seniority=enriched.seniority,
                    tech_stack=enriched.tech_stack,
                    nigeria_eligibility=enriched.nigeria_eligibility,
                    eligibility_evidence=enriched.eligibility_evidence,
                    tags=parsed.tags,
                    fit_score=fit.score,
                    fit_breakdown=fit.breakdown,
                    scam_score=scam.score,
                    scam_flags=scam.flags,
                    salary_min=salary.salary_min,
                    salary_max=salary.salary_max,
                    salary_currency=salary.currency,
                    salary_period=salary.period,
                    salary_usd_annual_est=salary.usd_annual_est,
                    salary_is_estimated=salary.is_estimated,
                    posted_at=parsed.posted_at,
                    first_seen_at=now,
                    last_seen_at=now,
                    status="active",
                )
                db.add(job)
                await db.flush()
                run.new += 1
                db.add(JobEvent(job_id=job.id, event_type="discovered", at=now))

        # Layer 1 expiry pass for full-listing sources
        if adapter.supports_full_listing:
            active_res = await db.execute(
                select(Job).where(Job.source_id == source.id, Job.status == "active")
            )
            for active_job in active_res.scalars():
                if active_job.external_id not in seen_external_ids:
                    active_job.missed_runs += 1
                    if active_job.missed_runs >= 2:
                        active_job.status = "expired"
                        active_job.status_reason = "removed_from_source"
                        active_job.expired_at = now
                        run.expired += 1
                        db.add(
                            JobEvent(
                                job_id=active_job.id,
                                event_type="expired",
                                at=now,
                                meta={"reason": "removed_from_source"},
                            )
                        )

        run.status = "success"
        run.finished_at = datetime.now(UTC)
        source.last_run_at = now
        source.last_success_at = now
        source.consecutive_failures = 0
        source.last_job_count = run.fetched
        await db.commit()
    except Exception as exc:
        await db.rollback()
        run.status = "failed"
        run.error_detail = str(exc)[:1000]
        run.finished_at = datetime.now(UTC)
        source.last_run_at = now
        source.consecutive_failures += 1
        await db.commit()

    return run


async def main() -> None:
    parser = argparse.ArgumentParser(description="Run job ingestion for a source.")
    parser.add_argument("--source", required=True, help="Source slug or 'all'")
    args = parser.parse_args()

    targets = list(ADAPTERS.values()) if args.source == "all" else [ADAPTERS[args.source]]
    for adapter in targets:
        async with async_session_factory() as db:
            run = await ingest_source(db, adapter)
            print(
                f"[{adapter.slug}] status={run.status} fetched={run.fetched} "
                f"new={run.new} updated={run.updated}"
            )

    if args.source == "all":
        async with async_session_factory() as db:
            from worker.seed_companies import seed_companies_if_empty

            await seed_companies_if_empty(db)
            cos = [
                (co.name, co.ats_type, co.ats_token)
                for co in (
                    await db.execute(
                        select(Company).where(
                            Company.is_blocked.is_(False),
                            Company.ats_type.is_not(None),
                            Company.ats_token.is_not(None),
                        )
                    )
                ).scalars()
            ]
        for co_name, co_ats_type, co_ats_token in cos:
            cls = ATS_MAP.get((co_ats_type or "").lower())
            if cls and co_ats_token:
                ats_adapter = cls(token=co_ats_token, company_name=co_name)  # type: ignore[call-arg]
                async with async_session_factory() as db:
                    run = await ingest_source(db, ats_adapter)
                    print(
                        f"[{co_name}:{co_ats_type}] status={run.status} fetched={run.fetched} "
                        f"new={run.new} updated={run.updated}"
                    )


if __name__ == "__main__":
    asyncio.run(main())
