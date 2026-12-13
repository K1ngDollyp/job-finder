import uuid

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.auth import User
from app.models.job import Job
from app.models.settings import UserSettings
from app.routers.auth import get_current_user
from app.services.scoring import score_fit

router = APIRouter(prefix="/settings", tags=["settings"])


class SettingsOut(BaseModel):
    target_titles: list[str]
    include_keywords: list[str]
    exclude_keywords: list[str]
    blocked_companies: list[str]
    tech_stack_priority: list[str]
    min_salary: int
    salary_currency: str
    strict_pay: bool
    require_nigeria_eligible: bool
    daily_application_cap: int
    scoring_weights: dict[str, int]
    digest_time: str
    digest_timezone: str
    ttl_days_stale: int
    ttl_days_expire: int


class SettingsUpdate(SettingsOut):
    pass


class RescoreResponse(BaseModel):
    rescored: int


async def _get_or_create_settings(db: AsyncSession, user_id: uuid.UUID) -> UserSettings:
    s = (
        await db.execute(select(UserSettings).where(UserSettings.user_id == user_id).limit(1))
    ).scalar_one_or_none()
    if not s:
        s = UserSettings(user_id=user_id)
        db.add(s)
        await db.commit()
        await db.refresh(s)
    return s


@router.get("", response_model=SettingsOut)
async def get_settings(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SettingsOut:
    s = await _get_or_create_settings(db, current_user.id)
    return SettingsOut(
        target_titles=s.target_titles,
        include_keywords=s.include_keywords,
        exclude_keywords=s.exclude_keywords,
        blocked_companies=s.blocked_companies,
        tech_stack_priority=s.tech_stack_priority,
        min_salary=s.min_salary,
        salary_currency=s.salary_currency,
        strict_pay=s.strict_pay,
        require_nigeria_eligible=s.require_nigeria_eligible,
        daily_application_cap=s.daily_application_cap,
        scoring_weights=s.scoring_weights,
        digest_time=s.digest_time,
        digest_timezone=s.digest_timezone,
        ttl_days_stale=s.ttl_days_stale,
        ttl_days_expire=s.ttl_days_expire,
    )


@router.put("", response_model=SettingsOut)
async def update_settings(
    payload: SettingsUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SettingsOut:
    s = await _get_or_create_settings(db, current_user.id)
    for field, value in payload.model_dump().items():
        setattr(s, field, value)
    await db.commit()
    await db.refresh(s)
    return payload


@router.post("/rescore", response_model=RescoreResponse)
async def rescore_jobs(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> RescoreResponse:
    """Rescore all active/stale jobs using current user_settings."""
    s = await _get_or_create_settings(db, current_user.id)
    stmt = select(Job).where(Job.status.in_(["active", "stale"]))
    jobs = list((await db.execute(stmt)).scalars())
    for job in jobs:
        fit = score_fit(
            title=job.title,
            company_name=job.company_name,
            description_html=job.description_html,
            tech_stack=job.tech_stack,
            salary_usd_annual_est=job.salary_usd_annual_est,
            nigeria_eligibility=job.nigeria_eligibility,
            posted_at=job.posted_at,
            target_titles=s.target_titles,
            exclude_keywords=s.exclude_keywords,
            blocked_companies=s.blocked_companies,
            tech_stack_priority=s.tech_stack_priority,
            min_salary=s.min_salary,
            strict_pay=s.strict_pay,
            require_nigeria_eligible=s.require_nigeria_eligible,
            weights=s.scoring_weights,
        )
        job.fit_score = fit.score
        job.fit_breakdown = fit.breakdown
    await db.commit()
    return RescoreResponse(rescored=len(jobs))
