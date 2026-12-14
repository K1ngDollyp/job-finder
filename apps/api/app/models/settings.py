import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, LargeBinary, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.job import JSON_VARIANT, STR_ARRAY_VARIANT

DEFAULT_SCORING_WEIGHTS = {
    "title_match": 25,
    "tech_stack": 25,
    "pay_vs_min": 15,
    "region_nigeria": 15,
    "timezone": 5,
    "seniority": 5,
    "recency": 5,
    "company_quality": 5,
}


class UserSettings(Base):
    """Single-user criteria, weights, notification, and TTL settings."""

    __tablename__ = "user_settings"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True
    )
    target_titles: Mapped[list[str]] = mapped_column(
        STR_ARRAY_VARIANT,
        default=lambda: ["Backend Engineer", "Python", "Full Stack"],
        nullable=False,
    )
    include_keywords: Mapped[list[str]] = mapped_column(
        STR_ARRAY_VARIANT, default=list, nullable=False
    )
    exclude_keywords: Mapped[list[str]] = mapped_column(
        STR_ARRAY_VARIANT, default=list, nullable=False
    )
    blocked_companies: Mapped[list[str]] = mapped_column(
        STR_ARRAY_VARIANT, default=list, nullable=False
    )
    tech_stack_priority: Mapped[list[str]] = mapped_column(
        STR_ARRAY_VARIANT,
        default=lambda: ["Python", "TypeScript", "FastAPI", "PostgreSQL", "React", "Next.js"],
        nullable=False,
    )
    min_salary: Mapped[int] = mapped_column(Integer, default=60000, nullable=False)
    salary_currency: Mapped[str] = mapped_column(String(8), default="USD", nullable=False)
    strict_pay: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    require_nigeria_eligible: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    daily_application_cap: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    scoring_weights: Mapped[dict[str, int]] = mapped_column(
        JSON_VARIANT, default=lambda: dict(DEFAULT_SCORING_WEIGHTS), nullable=False
    )
    digest_time: Mapped[str] = mapped_column(String(8), default="07:00", nullable=False)
    digest_timezone: Mapped[str] = mapped_column(String(64), default="Africa/Lagos", nullable=False)
    channels: Mapped[dict[str, Any]] = mapped_column(
        JSON_VARIANT, default=lambda: {"telegram": True, "email": False}, nullable=False
    )
    ttl_days_stale: Mapped[int] = mapped_column(Integer, default=21, nullable=False)
    ttl_days_expire: Mapped[int] = mapped_column(Integer, default=45, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )


class UserSourcePreference(Base):
    """Per-user source enable/disable preference."""

    __tablename__ = "user_source_preferences"
    __table_args__ = (UniqueConstraint("user_id", "source_id", name="uq_user_source_pref"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sources.id", ondelete="CASCADE"), nullable=False
    )
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class UserCompanyBlock(Base):
    """Per-user company block preference."""

    __tablename__ = "user_company_blocks"
    __table_args__ = (UniqueConstraint("user_id", "company_id", name="uq_user_company_block"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False
    )
    is_blocked: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class SavedSearch(Base):
    """Per-user saved search filter."""

    __tablename__ = "saved_searches"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    filters: Mapped[dict[str, Any]] = mapped_column(JSON_VARIANT, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )


class Resume(Base):
    """Per-user uploaded resume (PDF/DOCX/TXT, capped at 2 MB)."""

    __tablename__ = "resumes"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    label: Mapped[str] = mapped_column(String(128), nullable=False)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str] = mapped_column(String(128), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    file_data: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )
