import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import and_, asc, desc, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.auth import User
from app.models.job import Job, JobEvent, Source
from app.models.settings import UserCompanyBlock, UserSettings, UserSourcePreference
from app.routers.auth import get_current_user, get_current_user_email
from app.services.liveness import check_url_liveness
from app.services.scoring import score_fit

router = APIRouter(prefix="/jobs", tags=["jobs"])


class JobCardOut(BaseModel):
    id: uuid.UUID
    title: str
    company_name: str
    location_raw: str | None
    remote_type: str
    nigeria_eligibility: str
    eligibility_evidence: str | None
    salary_min: float | None
    salary_max: float | None
    salary_currency: str | None
    salary_period: str | None
    salary_usd_annual_est: int | None
    salary_is_estimated: bool
    employment_type: str | None
    seniority: str | None
    tech_stack: list[str]
    tags: list[str]
    fit_score: int
    scam_score: int
    status: str
    verification_state: str
    posted_at: datetime | None
    last_verified_at: datetime | None
    source_slug: str
    attribution_text: str | None


class JobDetailOut(JobCardOut):
    canonical_url: str
    apply_url: str
    description_html: str
    regions_allowed: list[str]
    regions_excluded: list[str]
    tz_min: int | None
    tz_max: int | None
    eligibility_evidence: str | None
    department: str | None
    valid_through: datetime | None
    first_seen_at: datetime
    last_seen_at: datetime
    fit_breakdown: dict[str, Any]
    scam_flags: list[str]
    also_listed_on: list[dict[str, str]]


class JobListResponse(BaseModel):
    items: list[JobCardOut]
    total: int
    next_cursor: str | None


@router.get("", response_model=JobListResponse)
async def list_jobs(
    q: str | None = Query(default=None, max_length=200),
    remote_type: str | None = Query(default=None),
    nigeria_only: bool = Query(default=False),
    seniority: str | None = Query(default=None),
    employment_type: str | None = Query(default=None),
    salary_min: int | None = Query(default=None, ge=0),
    salary_disclosed_only: bool = Query(default=False),
    posted_within: str | None = Query(default=None, pattern="^(24h|3d|7d|30d)$"),
    source: str | None = Query(default=None),
    fit_min: int | None = Query(default=None, ge=0, le=100),
    scam_max: int | None = Query(default=None, ge=0, le=100),
    include_stale: bool = Query(default=False),
    sort: str = Query(
        default="best_fit",
        pattern="^(best_fit|newest|highest_salary|recently_verified|company_az)$",
    ),
    cursor: str | None = Query(default=None),
    limit: int = Query(default=25, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> JobListResponse:
    """List active jobs with search, filtering, sorting, and cursor pagination."""
    disabled_sources = [
        p.source_id
        for p in (
            await db.execute(
                select(UserSourcePreference).where(
                    UserSourcePreference.user_id == current_user.id,
                    UserSourcePreference.enabled.is_(False),
                )
            )
        ).scalars()
    ]
    blocked_companies = [
        b.company_id
        for b in (
            await db.execute(
                select(UserCompanyBlock).where(
                    UserCompanyBlock.user_id == current_user.id,
                    UserCompanyBlock.is_blocked.is_(True),
                )
            )
        ).scalars()
    ]

    allowed_statuses = ["active", "stale"] if include_stale else ["active"]
    stmt = (
        select(Job, Source.slug, Source.attribution_text)
        .join(Source, Job.source_id == Source.id)
        .where(Job.status.in_(allowed_statuses))
    )
    if disabled_sources:
        stmt = stmt.where(Job.source_id.not_in(disabled_sources))
    if blocked_companies:
        stmt = stmt.where(or_(Job.company_id.is_(None), Job.company_id.not_in(blocked_companies)))

    if q:
        term = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                Job.title.ilike(term),
                Job.company_name.ilike(term),
                Job.description_html.ilike(term),
            )
        )

    if remote_type:
        stmt = stmt.where(Job.remote_type == remote_type)
    if nigeria_only:
        stmt = stmt.where(Job.nigeria_eligibility.in_(["yes", "likely"]))
    if seniority:
        stmt = stmt.where(Job.seniority == seniority)
    if employment_type:
        stmt = stmt.where(Job.employment_type == employment_type)
    if salary_min is not None:
        stmt = stmt.where(Job.salary_usd_annual_est >= salary_min)
    if salary_disclosed_only:
        stmt = stmt.where(Job.salary_min.is_not(None))
    if posted_within:
        hours_map = {"24h": 24, "3d": 72, "7d": 168, "30d": 720}
        cutoff = datetime.now(UTC) - timedelta(hours=hours_map[posted_within])
        stmt = stmt.where(and_(Job.posted_at.is_not(None), Job.posted_at >= cutoff))
    if source:
        stmt = stmt.where(Source.slug == source)
    if fit_min is not None:
        stmt = stmt.where(Job.fit_score >= fit_min)
    if scam_max is not None:
        stmt = stmt.where(Job.scam_score <= scam_max)

    total = await db.scalar(select(func.count()).select_from(stmt.subquery())) or 0

    offset = 0
    if cursor:
        try:
            offset = max(0, int(cursor))
        except ValueError:
            offset = 0

    if sort == "newest":
        stmt = stmt.order_by(desc(Job.posted_at), desc(Job.first_seen_at))
    elif sort == "highest_salary":
        stmt = stmt.order_by(desc(Job.salary_usd_annual_est), desc(Job.fit_score))
    elif sort == "recently_verified":
        stmt = stmt.order_by(desc(Job.last_verified_at), desc(Job.first_seen_at))
    elif sort == "company_az":
        stmt = stmt.order_by(asc(Job.company_name), desc(Job.fit_score))
    else:
        stmt = stmt.order_by(desc(Job.fit_score), desc(Job.posted_at), desc(Job.first_seen_at))

    stmt = stmt.offset(offset).limit(limit + 1)
    rows = (await db.execute(stmt)).all()

    has_more = len(rows) > limit
    page_rows = rows[:limit]
    user_settings = (
        await db.execute(
            select(UserSettings).where(UserSettings.user_id == current_user.id).limit(1)
        )
    ).scalar_one_or_none()

    def _user_fit(job: Job) -> int:
        if not user_settings:
            return job.fit_score
        return score_fit(
            title=job.title,
            company_name=job.company_name,
            description_html=job.description_html,
            tech_stack=job.tech_stack,
            salary_usd_annual_est=job.salary_usd_annual_est,
            nigeria_eligibility=job.nigeria_eligibility,
            posted_at=job.posted_at,
            target_titles=user_settings.target_titles,
            exclude_keywords=user_settings.exclude_keywords,
            blocked_companies=user_settings.blocked_companies,
            tech_stack_priority=user_settings.tech_stack_priority,
            min_salary=user_settings.min_salary,
            strict_pay=user_settings.strict_pay,
            require_nigeria_eligible=user_settings.require_nigeria_eligible,
            weights=user_settings.scoring_weights,
        ).score

    items = [
        JobCardOut(
            id=job.id,
            title=job.title,
            company_name=job.company_name,
            location_raw=job.location_raw,
            remote_type=job.remote_type,
            nigeria_eligibility=job.nigeria_eligibility,
            eligibility_evidence=job.eligibility_evidence,
            salary_min=float(job.salary_min) if job.salary_min is not None else None,
            salary_max=float(job.salary_max) if job.salary_max is not None else None,
            salary_currency=job.salary_currency,
            salary_period=job.salary_period,
            salary_usd_annual_est=job.salary_usd_annual_est,
            salary_is_estimated=job.salary_is_estimated,
            employment_type=job.employment_type,
            seniority=job.seniority,
            tech_stack=job.tech_stack,
            tags=job.tags,
            fit_score=_user_fit(job),
            scam_score=job.scam_score,
            status=job.status,
            verification_state=job.verification_state,
            posted_at=job.posted_at,
            last_verified_at=job.last_verified_at,
            source_slug=source_slug,
            attribution_text=attribution_text,
        )
        for job, source_slug, attribution_text in page_rows
    ]
    next_cursor = str(offset + limit) if has_more else None
    return JobListResponse(items=items, total=total, next_cursor=next_cursor)


@router.get("/{job_id}", response_model=JobDetailOut)
async def get_job(
    job_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: str = Depends(get_current_user_email),
) -> JobDetailOut:
    """Return full details for a single job."""
    stmt = (
        select(Job, Source.slug, Source.attribution_text)
        .join(Source, Job.source_id == Source.id)
        .where(Job.id == job_id)
    )
    row = (await db.execute(stmt)).first()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")

    job, source_slug, attribution_text = row
    return JobDetailOut(
        id=job.id,
        title=job.title,
        company_name=job.company_name,
        location_raw=job.location_raw,
        remote_type=job.remote_type,
        nigeria_eligibility=job.nigeria_eligibility,
        salary_min=float(job.salary_min) if job.salary_min is not None else None,
        salary_max=float(job.salary_max) if job.salary_max is not None else None,
        salary_currency=job.salary_currency,
        salary_period=job.salary_period,
        salary_usd_annual_est=job.salary_usd_annual_est,
        salary_is_estimated=job.salary_is_estimated,
        employment_type=job.employment_type,
        seniority=job.seniority,
        tech_stack=job.tech_stack,
        tags=job.tags,
        fit_score=job.fit_score,
        scam_score=job.scam_score,
        status=job.status,
        verification_state=job.verification_state,
        posted_at=job.posted_at,
        last_verified_at=job.last_verified_at,
        source_slug=source_slug,
        attribution_text=attribution_text,
        canonical_url=job.canonical_url,
        apply_url=job.apply_url,
        description_html=job.description_html,
        regions_allowed=job.regions_allowed,
        regions_excluded=job.regions_excluded,
        tz_min=job.tz_min,
        tz_max=job.tz_max,
        eligibility_evidence=job.eligibility_evidence,
        department=job.department,
        valid_through=job.valid_through,
        first_seen_at=job.first_seen_at,
        last_seen_at=job.last_seen_at,
        fit_breakdown=job.fit_breakdown,
        scam_flags=job.scam_flags,
        also_listed_on=job.also_listed_on,
    )


class LivenessActionResponse(BaseModel):
    status: str
    verification_state: str
    reason: str | None = None


@router.post("/{job_id}/report-dead", response_model=LivenessActionResponse)
async def report_dead_job(
    job_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: str = Depends(get_current_user_email),
) -> LivenessActionResponse:
    """Layer 4: user reports dead link; triggers immediate re-check, marks stale if inconclusive."""
    job = (await db.execute(select(Job).where(Job.id == job_id))).scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")

    now = datetime.now(UTC)
    db.add(JobEvent(job_id=job.id, event_type="user_reported_dead", at=now))

    result = await check_url_liveness(job.canonical_url)
    if result.alive is False:
        job.status = "expired"
        job.status_reason = result.reason
        job.expired_at = now
        db.add(
            JobEvent(job_id=job.id, event_type="expired", at=now, meta={"reason": result.reason})
        )
    elif result.alive is None:
        job.status = "stale"
        job.status_reason = "user_reported_inconclusive"
        db.add(JobEvent(job_id=job.id, event_type="marked_stale", at=now))
    else:
        job.last_verified_at = now
        job.verification_state = "verified"

    await db.commit()
    return LivenessActionResponse(
        status=job.status,
        verification_state=job.verification_state,
        reason=result.reason,
    )


@router.post("/{job_id}/reverify", response_model=LivenessActionResponse)
async def reverify_job(
    job_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: str = Depends(get_current_user_email),
) -> LivenessActionResponse:
    """Re-verify a job's URL immediately."""
    job = (await db.execute(select(Job).where(Job.id == job_id))).scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")

    now = datetime.now(UTC)
    result = await check_url_liveness(job.canonical_url)
    if result.alive is True:
        job.last_verified_at = now
        job.verification_state = "verified"
        job.verify_fail_count = 0
        if job.status == "stale":
            job.status = "active"
            job.status_reason = None
        db.add(JobEvent(job_id=job.id, event_type="verified", at=now))
    elif result.alive is False:
        job.status = "expired"
        job.status_reason = result.reason
        job.expired_at = now
        db.add(
            JobEvent(job_id=job.id, event_type="expired", at=now, meta={"reason": result.reason})
        )
    else:
        job.verify_fail_count += 1
        job.verification_state = "blocked" if job.verify_fail_count >= 5 else "unverified"

    await db.commit()
    return LivenessActionResponse(
        status=job.status,
        verification_state=job.verification_state,
        reason=result.reason,
    )
