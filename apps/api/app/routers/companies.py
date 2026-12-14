import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import asc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.job import Company, Job
from app.routers.auth import get_current_user_email
from app.services.ats_discovery import discover_ats_from_url
from app.services.normalizer import normalize_company

router = APIRouter(prefix="/companies", tags=["companies"])


class CompanyOut(BaseModel):
    id: uuid.UUID
    name: str
    ats_type: str | None
    ats_token: str | None
    is_blocked: bool
    website: str | None
    open_jobs: int = 0


class CompanyCreate(BaseModel):
    name: str
    ats_type: str | None = None
    ats_token: str | None = None
    website: str | None = None


class DiscoverRequest(BaseModel):
    url: str


class DiscoverResponse(BaseModel):
    ats_type: str | None
    ats_token: str | None


@router.get("", response_model=list[CompanyOut])
async def list_companies(
    q: str | None = Query(default=None),
    filter_by: str | None = Query(default=None, pattern="^(has_ats|no_ats|blocked)$"),
    db: AsyncSession = Depends(get_db),
    _user: str = Depends(get_current_user_email),
) -> list[CompanyOut]:
    stmt = select(Company).order_by(asc(Company.name))
    if q:
        stmt = stmt.where(Company.name.ilike(f"%{q.strip()}%"))
    if filter_by == "has_ats":
        stmt = stmt.where(Company.ats_token.is_not(None))
    elif filter_by == "no_ats":
        stmt = stmt.where(Company.ats_token.is_(None))
    elif filter_by == "blocked":
        stmt = stmt.where(Company.is_blocked.is_(True))

    rows = (await db.execute(stmt)).scalars().all()
    counts = dict(
        (
            await db.execute(
                select(Job.company_id, func.count(Job.id))
                .where(Job.status == "active", Job.company_id.is_not(None))
                .group_by(Job.company_id)
            )
        ).all()
    )
    return [
        CompanyOut(
            id=c.id,
            name=c.name,
            ats_type=c.ats_type,
            ats_token=c.ats_token,
            is_blocked=c.is_blocked,
            website=c.website,
            open_jobs=int(counts.get(c.id, 0)),
        )
        for c in rows
    ]


@router.post("", response_model=CompanyOut, status_code=status.HTTP_201_CREATED)
async def create_company(
    payload: CompanyCreate,
    db: AsyncSession = Depends(get_db),
    _user: str = Depends(get_current_user_email),
) -> CompanyOut:
    norm = normalize_company(payload.name) or payload.name.lower()
    existing = (
        await db.execute(select(Company).where(Company.normalized_name == norm))
    ).scalar_one_or_none()
    if existing:
        existing.ats_type = payload.ats_type or existing.ats_type
        existing.ats_token = payload.ats_token or existing.ats_token
        existing.website = payload.website or existing.website
        await db.commit()
        c = existing
    else:
        c = Company(
            name=payload.name[:255],
            normalized_name=norm[:255],
            ats_type=payload.ats_type,
            ats_token=payload.ats_token,
            website=payload.website,
        )
        db.add(c)
        await db.commit()
        await db.refresh(c)

    return CompanyOut(
        id=c.id,
        name=c.name,
        ats_type=c.ats_type,
        ats_token=c.ats_token,
        is_blocked=c.is_blocked,
        website=c.website,
    )


@router.post("/discover", response_model=DiscoverResponse)
async def discover_ats(
    payload: DiscoverRequest,
    _user: str = Depends(get_current_user_email),
) -> DiscoverResponse:
    found = discover_ats_from_url(payload.url)
    if not found:
        return DiscoverResponse(ats_type=None, ats_token=None)
    return DiscoverResponse(ats_type=found.ats_type, ats_token=found.ats_token)


@router.post("/{company_id}/block", response_model=CompanyOut)
async def block_company(
    company_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: str = Depends(get_current_user_email),
) -> CompanyOut:
    c = (await db.execute(select(Company).where(Company.id == company_id))).scalar_one_or_none()
    if not c:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Company not found")
    c.is_blocked = True
    await db.commit()
    return CompanyOut(
        id=c.id,
        name=c.name,
        ats_type=c.ats_type,
        ats_token=c.ats_token,
        is_blocked=c.is_blocked,
        website=c.website,
    )


@router.post("/{company_id}/unblock", response_model=CompanyOut)
async def unblock_company(
    company_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: str = Depends(get_current_user_email),
) -> CompanyOut:
    c = (await db.execute(select(Company).where(Company.id == company_id))).scalar_one_or_none()
    if not c:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Company not found")
    c.is_blocked = False
    await db.commit()
    return CompanyOut(
        id=c.id,
        name=c.name,
        ats_type=c.ats_type,
        ats_token=c.ats_token,
        is_blocked=c.is_blocked,
        website=c.website,
    )
