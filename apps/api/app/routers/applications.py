import csv
import io
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.auth import User
from app.models.job import Job
from app.models.tracker import Application, ApplicationEvent
from app.routers.auth import get_current_user

router = APIRouter(prefix="/applications", tags=["applications"])


class ApplicationCreate(BaseModel):
    job_id: uuid.UUID | None = None
    company_name: str | None = None
    title: str | None = None
    url: str | None = None
    status: str = "saved"
    notes: str | None = None


class ApplicationUpdate(BaseModel):
    status: str | None = None
    notes: str | None = None
    resume_version: str | None = None
    salary_expectation: int | None = None


class ApplicationOut(BaseModel):
    id: uuid.UUID
    job_id: uuid.UUID | None
    company_name: str
    title: str
    url: str | None
    status: str
    applied_at: datetime | None
    follow_up_at: datetime | None
    notes: str | None
    job_snapshot: dict[str, Any]
    job_is_closed: bool = False


@router.get("", response_model=list[ApplicationOut])
async def list_applications(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[ApplicationOut]:
    rows = (
        await db.execute(
            select(Application, Job.status)
            .outerjoin(Job, Application.job_id == Job.id)
            .where(Application.user_id == current_user.id)
            .order_by(desc(Application.updated_at))
        )
    ).all()
    return [
        ApplicationOut(
            id=app.id,
            job_id=app.job_id,
            company_name=app.company_name,
            title=app.title,
            url=app.url,
            status=app.status,
            applied_at=app.applied_at,
            follow_up_at=app.follow_up_at,
            notes=app.notes,
            job_snapshot=app.job_snapshot,
            job_is_closed=(job_status == "expired") if job_status else False,
        )
        for app, job_status in rows
    ]


@router.post("", response_model=ApplicationOut, status_code=status.HTTP_201_CREATED)
async def create_application(
    payload: ApplicationCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ApplicationOut:
    now = datetime.now(UTC)
    snapshot: dict[str, Any] = {}
    company_name = payload.company_name or ""
    title = payload.title or ""
    url = payload.url

    if payload.job_id:
        existing_app = (
            await db.execute(
                select(Application).where(
                    Application.user_id == current_user.id,
                    Application.job_id == payload.job_id,
                )
            )
        ).scalar_one_or_none()
        if existing_app:
            if payload.status != existing_app.status:
                existing_app.status = payload.status
                if payload.status == "applied" and not existing_app.applied_at:
                    existing_app.applied_at = now
                    existing_app.follow_up_at = now + timedelta(days=5)
                db.add(
                    ApplicationEvent(
                        application_id=existing_app.id, event_type=f"status_{payload.status}"
                    )
                )
                await db.commit()
                await db.refresh(existing_app)
            return ApplicationOut(
                id=existing_app.id,
                job_id=existing_app.job_id,
                company_name=existing_app.company_name,
                title=existing_app.title,
                url=existing_app.url,
                status=existing_app.status,
                applied_at=existing_app.applied_at,
                follow_up_at=existing_app.follow_up_at,
                notes=existing_app.notes,
                job_snapshot=existing_app.job_snapshot,
                job_is_closed=False,
            )

        job = (await db.execute(select(Job).where(Job.id == payload.job_id))).scalar_one_or_none()
        if not job:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
        company_name = job.company_name
        title = job.title
        url = job.apply_url
        snapshot = {
            "title": job.title,
            "company_name": job.company_name,
            "apply_url": job.apply_url,
            "salary_usd_annual_est": job.salary_usd_annual_est,
        }

    if not company_name or not title:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="company_name and title are required",
        )

    applied_at = now if payload.status == "applied" else None
    follow_up_at = now + timedelta(days=5) if payload.status == "applied" else None

    app_obj = Application(
        user_id=current_user.id,
        job_id=payload.job_id,
        company_name=company_name[:255],
        title=title[:255],
        url=url,
        status=payload.status,
        applied_at=applied_at,
        follow_up_at=follow_up_at,
        notes=payload.notes,
        job_snapshot=snapshot,
    )
    db.add(app_obj)
    await db.flush()
    db.add(ApplicationEvent(application_id=app_obj.id, event_type=f"status_{payload.status}"))
    await db.commit()
    await db.refresh(app_obj)

    return ApplicationOut(
        id=app_obj.id,
        job_id=app_obj.job_id,
        company_name=app_obj.company_name,
        title=app_obj.title,
        url=app_obj.url,
        status=app_obj.status,
        applied_at=app_obj.applied_at,
        follow_up_at=app_obj.follow_up_at,
        notes=app_obj.notes,
        job_snapshot=app_obj.job_snapshot,
        job_is_closed=False,
    )


@router.patch("/{app_id}", response_model=ApplicationOut)
async def update_application(
    app_id: uuid.UUID,
    payload: ApplicationUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ApplicationOut:
    app_obj = (
        await db.execute(
            select(Application).where(
                Application.id == app_id, Application.user_id == current_user.id
            )
        )
    ).scalar_one_or_none()
    if not app_obj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found")

    now = datetime.now(UTC)
    if payload.status and payload.status != app_obj.status:
        app_obj.status = payload.status
        if payload.status == "applied" and not app_obj.applied_at:
            app_obj.applied_at = now
            app_obj.follow_up_at = now + timedelta(days=5)
        db.add(ApplicationEvent(application_id=app_obj.id, event_type=f"status_{payload.status}"))

    if payload.notes is not None:
        app_obj.notes = payload.notes
    if payload.resume_version is not None:
        app_obj.resume_version = payload.resume_version
    if payload.salary_expectation is not None:
        app_obj.salary_expectation = payload.salary_expectation

    await db.commit()
    await db.refresh(app_obj)
    return ApplicationOut(
        id=app_obj.id,
        job_id=app_obj.job_id,
        company_name=app_obj.company_name,
        title=app_obj.title,
        url=app_obj.url,
        status=app_obj.status,
        applied_at=app_obj.applied_at,
        follow_up_at=app_obj.follow_up_at,
        notes=app_obj.notes,
        job_snapshot=app_obj.job_snapshot,
        job_is_closed=False,
    )


@router.get("/export")
async def export_applications_csv(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    apps = (
        await db.execute(
            select(Application)
            .where(Application.user_id == current_user.id)
            .order_by(desc(Application.created_at))
        )
    ).scalars()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["company_name", "title", "status", "applied_at", "url", "notes"])
    for a in apps:
        writer.writerow(
            [a.company_name, a.title, a.status, a.applied_at or "", a.url or "", a.notes or ""]
        )
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=applications.csv"},
    )


class ApplicationEventOut(BaseModel):
    id: uuid.UUID
    event_type: str
    note: str | None
    at: datetime


@router.get("/{app_id}/events", response_model=list[ApplicationEventOut])
async def list_application_events(
    app_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[ApplicationEventOut]:
    app_obj = (
        await db.execute(
            select(Application).where(
                Application.id == app_id, Application.user_id == current_user.id
            )
        )
    ).scalar_one_or_none()
    if not app_obj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found")
    rows = (
        await db.execute(
            select(ApplicationEvent)
            .where(ApplicationEvent.application_id == app_id)
            .order_by(desc(ApplicationEvent.at))
        )
    ).scalars()
    return [
        ApplicationEventOut(id=e.id, event_type=e.event_type, note=e.note, at=e.at) for e in rows
    ]
