import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.auth import User
from app.models.settings import SavedSearch
from app.routers.auth import get_current_user

router = APIRouter(prefix="/searches", tags=["searches"])


class SavedSearchCreate(BaseModel):
    name: str
    filters: dict[str, Any]


class SavedSearchOut(BaseModel):
    id: uuid.UUID
    name: str
    filters: dict[str, Any]


@router.get("", response_model=list[SavedSearchOut])
async def list_saved_searches(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[SavedSearchOut]:
    rows = (
        await db.execute(
            select(SavedSearch)
            .where(SavedSearch.user_id == current_user.id)
            .order_by(desc(SavedSearch.created_at))
        )
    ).scalars()
    return [SavedSearchOut(id=r.id, name=r.name, filters=r.filters) for r in rows]


@router.post("", response_model=SavedSearchOut, status_code=status.HTTP_201_CREATED)
async def create_saved_search(
    payload: SavedSearchCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SavedSearchOut:
    s = SavedSearch(user_id=current_user.id, name=payload.name[:128], filters=payload.filters)
    db.add(s)
    await db.commit()
    await db.refresh(s)
    return SavedSearchOut(id=s.id, name=s.name, filters=s.filters)


@router.delete("/{search_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_saved_search(
    search_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    s = (
        await db.execute(
            select(SavedSearch).where(
                SavedSearch.id == search_id, SavedSearch.user_id == current_user.id
            )
        )
    ).scalar_one_or_none()
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Saved search not found")
    await db.delete(s)
    await db.commit()
