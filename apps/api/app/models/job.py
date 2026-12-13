import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, TSVECTOR, UUID
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON

from app.core.database import Base

JSON_VARIANT = JSONB().with_variant(JSON(), "sqlite")
STR_ARRAY_VARIANT = ARRAY(String).with_variant(JSON(), "sqlite")
TSVECTOR_VARIANT = TSVECTOR().with_variant(Text(), "sqlite")


class Source(Base):
    """Configured job source (API, RSS, ATS, email, manual)."""

    __tablename__ = "sources"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    slug: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    type: Mapped[str] = mapped_column(String(32), nullable=False)  # api|rss|ats|email|manual
    base_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    interval_minutes: Mapped[int] = mapped_column(Integer, default=60, nullable=False)
    config: Mapped[dict[str, Any]] = mapped_column(JSON_VARIANT, default=dict, nullable=False)
    terms_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    attribution_required: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    attribution_text: Mapped[str | None] = mapped_column(String(256), nullable=True)
    supports_full_listing: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    last_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_success_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    consecutive_failures: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_job_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )


class Company(Base):
    """Normalized company record."""

    __tablename__ = "companies"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    normalized_name: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False, index=True
    )
    domain: Mapped[str | None] = mapped_column(String(255), nullable=True)
    website: Mapped[str | None] = mapped_column(String(512), nullable=True)
    logo_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    ats_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    ats_token: Mapped[str | None] = mapped_column(String(128), nullable=True)
    is_blocked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )


class Job(Base):
    """Normalized job listing."""

    __tablename__ = "jobs"
    __table_args__ = (
        UniqueConstraint("source_id", "external_id", name="uq_jobs_source_external"),
        Index("ix_jobs_status", "status"),
        Index("ix_jobs_posted_at", "posted_at"),
        Index("ix_jobs_fit_score", "fit_score"),
        Index("ix_jobs_dedupe_key", "dedupe_key"),
        Index("ix_jobs_last_verified_at", "last_verified_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sources.id", ondelete="CASCADE"), nullable=False
    )
    external_id: Mapped[str] = mapped_column(String(255), nullable=False)
    canonical_url: Mapped[str] = mapped_column(String(1024), nullable=False)
    apply_url: Mapped[str] = mapped_column(String(1024), nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    dedupe_key: Mapped[str] = mapped_column(String(64), nullable=False)

    # Content
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    normalized_title: Mapped[str] = mapped_column(String(255), nullable=False)
    company_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("companies.id", ondelete="SET NULL"), nullable=True
    )
    company_name: Mapped[str] = mapped_column(String(255), nullable=False)
    description_html: Mapped[str] = mapped_column(Text, default="", nullable=False)
    raw_payload: Mapped[dict[str, Any] | None] = mapped_column(JSON_VARIANT, nullable=True)
    also_listed_on: Mapped[list[dict[str, str]]] = mapped_column(
        JSON_VARIANT, default=list, nullable=False
    )

    # Remote / location
    location_raw: Mapped[str | None] = mapped_column(String(255), nullable=True)
    remote_type: Mapped[str] = mapped_column(
        String(32), default="unknown", nullable=False
    )  # fully_remote|hybrid|onsite|unknown
    regions_allowed: Mapped[list[str]] = mapped_column(
        STR_ARRAY_VARIANT, default=list, nullable=False
    )
    regions_excluded: Mapped[list[str]] = mapped_column(
        STR_ARRAY_VARIANT, default=list, nullable=False
    )
    tz_min: Mapped[int | None] = mapped_column(Integer, nullable=True)
    tz_max: Mapped[int | None] = mapped_column(Integer, nullable=True)
    nigeria_eligibility: Mapped[str] = mapped_column(
        String(16), default="unknown", nullable=False
    )  # yes|likely|unknown|no
    eligibility_evidence: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Role
    employment_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
    seniority: Mapped[str | None] = mapped_column(String(32), nullable=True)
    department: Mapped[str | None] = mapped_column(String(128), nullable=True)
    tags: Mapped[list[str]] = mapped_column(STR_ARRAY_VARIANT, default=list, nullable=False)
    tech_stack: Mapped[list[str]] = mapped_column(STR_ARRAY_VARIANT, default=list, nullable=False)

    # Pay
    salary_min: Mapped[float | None] = mapped_column(Numeric(12, 2), nullable=True)
    salary_max: Mapped[float | None] = mapped_column(Numeric(12, 2), nullable=True)
    salary_currency: Mapped[str | None] = mapped_column(String(8), nullable=True)
    salary_period: Mapped[str | None] = mapped_column(String(16), nullable=True)
    salary_usd_annual_est: Mapped[int | None] = mapped_column(Integer, nullable=True)
    salary_is_estimated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Dates
    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    valid_through: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    first_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )
    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )
    last_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    expired_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # State
    status: Mapped[str] = mapped_column(
        String(16), default="active", nullable=False
    )  # active|stale|expired
    status_reason: Mapped[str | None] = mapped_column(String(128), nullable=True)
    verification_state: Mapped[str] = mapped_column(
        String(16), default="unverified", nullable=False
    )  # verified|unverified|blocked
    missed_runs: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    verify_fail_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Scoring
    fit_score: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    fit_breakdown: Mapped[dict[str, Any]] = mapped_column(
        JSON_VARIANT, default=dict, nullable=False
    )
    scam_score: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    scam_flags: Mapped[list[str]] = mapped_column(JSON_VARIANT, default=list, nullable=False)

    # Search
    search_vector: Mapped[str | None] = mapped_column(TSVECTOR_VARIANT, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )


class JobTombstone(Base):
    """Indexes-only tombstone to prevent re-ingesting purged jobs as new."""

    __tablename__ = "job_tombstones"
    __table_args__ = (
        UniqueConstraint("source_id", "external_id", name="uq_tombstone_source_external"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    external_id: Mapped[str] = mapped_column(String(255), nullable=False)
    dedupe_key: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    expired_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class JobEvent(Base):
    """Audit trail of job lifecycle events."""

    __tablename__ = "job_events"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    event_type: Mapped[str] = mapped_column(String(32), nullable=False)
    at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )
    meta: Mapped[dict[str, Any]] = mapped_column(JSON_VARIANT, default=dict, nullable=False)


class IngestionRun(Base):
    """Tracks per-source ingestion run metrics."""

    __tablename__ = "ingestion_runs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sources.id", ondelete="CASCADE"), nullable=False, index=True
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(
        String(32), default="running", nullable=False
    )  # success|partial|failed|aborted_by_guard
    fetched: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    new: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    updated: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    expired: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_detail: Mapped[str | None] = mapped_column(Text, nullable=True)
