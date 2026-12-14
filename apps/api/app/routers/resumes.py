import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile, status
from pydantic import BaseModel
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.auth import User
from app.models.settings import Resume
from app.routers.auth import get_current_user

router = APIRouter(prefix="/resumes", tags=["resumes"])

MAX_RESUME_BYTES = 2 * 1024 * 1024  # 2 MB
ALLOWED_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "text/plain",
}


class ResumeOut(BaseModel):
    id: uuid.UUID
    label: str
    filename: str
    content_type: str
    size_bytes: int
    created_at: datetime


@router.get("", response_model=list[ResumeOut])
async def list_resumes(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[ResumeOut]:
    rows = (
        await db.execute(
            select(Resume)
            .where(Resume.user_id == current_user.id)
            .order_by(desc(Resume.created_at))
        )
    ).scalars()
    return [
        ResumeOut(
            id=r.id,
            label=r.label,
            filename=r.filename,
            content_type=r.content_type,
            size_bytes=r.size_bytes,
            created_at=r.created_at,
        )
        for r in rows
    ]


@router.post("", response_model=ResumeOut, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    label: str = Form(...),
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ResumeOut:
    content_type = file.content_type or "application/octet-stream"
    if content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF, DOCX, or TXT files are allowed.",
        )

    data = await file.read()
    if len(data) > MAX_RESUME_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Resume file must be 2 MB or smaller.",
        )

    r = Resume(
        user_id=current_user.id,
        label=label[:128],
        filename=(file.filename or "resume.pdf")[:255],
        content_type=content_type[:128],
        size_bytes=len(data),
        file_data=data,
    )
    db.add(r)
    await db.commit()
    await db.refresh(r)
    return ResumeOut(
        id=r.id,
        label=r.label,
        filename=r.filename,
        content_type=r.content_type,
        size_bytes=r.size_bytes,
        created_at=r.created_at,
    )


@router.get("/{resume_id}/download")
async def download_resume(
    resume_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    r = (
        await db.execute(
            select(Resume).where(Resume.id == resume_id, Resume.user_id == current_user.id)
        )
    ).scalar_one_or_none()
    if not r:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found")

    return Response(
        content=r.file_data,
        media_type=r.content_type,
        headers={"Content-Disposition": f'attachment; filename="{r.filename}"'},
    )


@router.delete("/{resume_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_resume(
    resume_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    r = (
        await db.execute(
            select(Resume).where(Resume.id == resume_id, Resume.user_id == current_user.id)
        )
    ).scalar_one_or_none()
    if not r:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found")
    await db.delete(r)
    await db.commit()
