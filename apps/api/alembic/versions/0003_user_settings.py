"""user settings table

Revision ID: 0003_user_settings
Revises: 0002_core_job_tables
Create Date: 2026-12-13

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0003_user_settings"
down_revision: str | None = "0002_core_job_tables"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "user_settings",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("target_titles", postgresql.ARRAY(sa.String()), nullable=False),
        sa.Column("include_keywords", postgresql.ARRAY(sa.String()), nullable=False),
        sa.Column("exclude_keywords", postgresql.ARRAY(sa.String()), nullable=False),
        sa.Column("blocked_companies", postgresql.ARRAY(sa.String()), nullable=False),
        sa.Column("tech_stack_priority", postgresql.ARRAY(sa.String()), nullable=False),
        sa.Column("min_salary", sa.Integer(), nullable=False),
        sa.Column("salary_currency", sa.String(length=8), nullable=False),
        sa.Column("strict_pay", sa.Boolean(), nullable=False),
        sa.Column("require_nigeria_eligible", sa.Boolean(), nullable=False),
        sa.Column("daily_application_cap", sa.Integer(), nullable=False),
        sa.Column("scoring_weights", postgresql.JSONB(), nullable=False),
        sa.Column("digest_time", sa.String(length=8), nullable=False),
        sa.Column("digest_timezone", sa.String(length=64), nullable=False),
        sa.Column("channels", postgresql.JSONB(), nullable=False),
        sa.Column("ttl_days_stale", sa.Integer(), nullable=False),
        sa.Column("ttl_days_expire", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("user_settings")
