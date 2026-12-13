import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import asc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.job import Job, Source
from app.models.tracker import Application
from app.routers.auth import get_current_user_email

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


class StatsOverviewOut(BaseModel):
    active_jobs: int
    stale_jobs: int
    expired_jobs: int
    total_applications: int
    sources_enabled: int


@router.get("/sources", response_model=list[SourceOut])
async def list_sources(
    db: AsyncSession = Depends(get_db),
    _user: str = Depends(get_current_user_email),
) -> list[SourceOut]:
    rows = (await db.execute(select(Source).order_by(asc(Source.slug)))).scalars()
    return [
        SourceOut(
            id=s.id,
            slug=s.slug,
            name=s.name,
            type=s.type,
            enabled=s.enabled,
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
    _user: str = Depends(get_current_user_email),
) -> SourceOut:
    s = (await db.execute(select(Source).where(Source.id == source_id))).scalar_one_or_none()
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source not found")
    if payload.enabled is not None:
        s.enabled = payload.enabled
    if payload.interval_minutes is not None:
        s.interval_minutes = payload.interval_minutes
    await db.commit()
    await db.refresh(s)
    return SourceOut(
        id=s.id,
        slug=s.slug,
        name=s.name,
        type=s.type,
        enabled=s.enabled,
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
    _user: str = Depends(get_current_user_email),
) -> StatsOverviewOut:
    active_jobs = await db.scalar(select(func.count(Job.id)).where(Job.status == "active")) or 0
    stale_jobs = await db.scalar(select(func.count(Job.id)).where(Job.status == "stale")) or 0
    expired_jobs = await db.scalar(select(func.count(Job.id)).where(Job.status == "expired")) or 0
    total_apps = await db.scalar(select(func.count(Application.id))) or 0
    sources_enabled = (
        await db.scalar(select(func.count(Source.id)).where(Source.enabled.is_(True))) or 0
    )
    return StatsOverviewOut(
        active_jobs=active_jobs,
        stale_jobs=stale_jobs,
        expired_jobs=expired_jobs,
        total_applications=total_apps,
        sources_enabled=sources_enabled,
    )
