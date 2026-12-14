import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import asc, desc, func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.auth import User
from app.models.job import Job, Source
from app.models.settings import UserSourcePreference
from app.models.tracker import Application
from app.routers.auth import get_current_user

router = APIRouter(tags=["ops"])


class SourceOut(BaseModel):
    id: uuid.UUID
    slug: str
    name: str
    type: str
    enabled: bool
    interval_minutes: int
    last_run_at: datetime | None
    last_success_at: datetime | None
    consecutive_failures: int
    last_job_count: int
    terms_url: str | None
    attribution_text: str | None


class SourcePatch(BaseModel):
    enabled: bool | None = None
    interval_minutes: int | None = None


class TopJobOut(BaseModel):
    id: uuid.UUID
    title: str
    company_name: str
    fit_score: int


class StatsOverviewOut(BaseModel):
    active_jobs: int
    stale_jobs: int
    expired_jobs: int
    new_today: int
    follow_ups_due: int
    total_applications: int
    sources_enabled: int
    db_size_mb: float
    top_jobs: list[TopJobOut]


@router.get("/sources", response_model=list[SourceOut])
async def list_sources(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[SourceOut]:
    rows = (await db.execute(select(Source).order_by(asc(Source.slug)))).scalars()
    prefs = {
        p.source_id: p.enabled
        for p in (
            await db.execute(
                select(UserSourcePreference).where(UserSourcePreference.user_id == current_user.id)
            )
        ).scalars()
    }
    return [
        SourceOut(
            id=s.id,
            slug=s.slug,
            name=s.name,
            type=s.type,
            enabled=prefs.get(s.id, s.enabled),
            interval_minutes=s.interval_minutes,
            last_run_at=s.last_run_at,
            last_success_at=s.last_success_at,
            consecutive_failures=s.consecutive_failures,
            last_job_count=s.last_job_count,
            terms_url=s.terms_url,
            attribution_text=s.attribution_text,
        )
        for s in rows
    ]


@router.patch("/sources/{source_id}", response_model=SourceOut)
async def patch_source(
    source_id: uuid.UUID,
    payload: SourcePatch,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SourceOut:
    s = (await db.execute(select(Source).where(Source.id == source_id))).scalar_one_or_none()
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source not found")
    enabled_val = s.enabled
    if payload.enabled is not None:
        pref = (
            await db.execute(
                select(UserSourcePreference).where(
                    UserSourcePreference.user_id == current_user.id,
                    UserSourcePreference.source_id == s.id,
                )
            )
        ).scalar_one_or_none()
        if pref:
            pref.enabled = payload.enabled
        else:
            pref = UserSourcePreference(
                user_id=current_user.id, source_id=s.id, enabled=payload.enabled
            )
            db.add(pref)
        enabled_val = payload.enabled
    if payload.interval_minutes is not None:
        s.interval_minutes = payload.interval_minutes
    await db.commit()
    await db.refresh(s)
    return SourceOut(
        id=s.id,
        slug=s.slug,
        name=s.name,
        type=s.type,
        enabled=enabled_val,
        interval_minutes=s.interval_minutes,
        last_run_at=s.last_run_at,
        last_success_at=s.last_success_at,
        consecutive_failures=s.consecutive_failures,
        last_job_count=s.last_job_count,
        terms_url=s.terms_url,
        attribution_text=s.attribution_text,
    )


@router.get("/stats/overview", response_model=StatsOverviewOut)
async def stats_overview(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> StatsOverviewOut:
    now = datetime.now(UTC)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    active_jobs = await db.scalar(select(func.count(Job.id)).where(Job.status == "active")) or 0
    stale_jobs = await db.scalar(select(func.count(Job.id)).where(Job.status == "stale")) or 0
    expired_jobs = await db.scalar(select(func.count(Job.id)).where(Job.status == "expired")) or 0
    new_today = (
        await db.scalar(
            select(func.count(Job.id)).where(Job.first_seen_at >= today_start)
        )
        or 0
    )
    follow_ups_due = (
        await db.scalar(
            select(func.count(Application.id)).where(
                Application.user_id == current_user.id,
                Application.status == "applied",
                Application.follow_up_at.is_not(None),
                Application.follow_up_at <= now,
            )
        )
        or 0
    )
    total_apps = (
        await db.scalar(
            select(func.count(Application.id)).where(Application.user_id == current_user.id)
        )
        or 0
    )
    sources_enabled = (
        await db.scalar(select(func.count(Source.id)).where(Source.enabled.is_(True))) or 0
    )
    db_size_mb = 0.0
    try:
        size_bytes = await db.scalar(text("SELECT pg_database_size(current_database())"))
        if size_bytes:
            db_size_mb = round(float(size_bytes) / (1024 * 1024), 2)
    except Exception:
        pass

    top_rows = (
        await db.execute(
            select(Job)
            .where(Job.status == "active")
            .order_by(desc(Job.fit_score), desc(Job.posted_at))
            .limit(5)
        )
    ).scalars()
    top_jobs = [
        TopJobOut(id=j.id, title=j.title, company_name=j.company_name, fit_score=j.fit_score)
        for j in top_rows
    ]
    return StatsOverviewOut(
        active_jobs=active_jobs,
        stale_jobs=stale_jobs,
        expired_jobs=expired_jobs,
        new_today=new_today,
        follow_ups_due=follow_ups_due,
        total_applications=total_apps,
        sources_enabled=sources_enabled,
        db_size_mb=db_size_mb,
        top_jobs=top_jobs,
    )
