"""multi-user scoping

Revision ID: 0005_multi_user_scoping
Revises: 0004_tracker_tables
Create Date: 2026-12-13

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0005_multi_user_scoping"
down_revision: str | None = "0004_tracker_tables"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "applications", sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=True)
    )
    op.create_foreign_key(
        "fk_applications_user_id", "applications", "users", ["user_id"], ["id"], ondelete="CASCADE"
    )
    op.create_index("ix_applications_user_id", "applications", ["user_id"])

    op.add_column(
        "user_settings", sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=True)
    )
    op.create_foreign_key(
        "fk_user_settings_user_id",
        "user_settings",
        "users",
        ["user_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_index("ix_user_settings_user_id", "user_settings", ["user_id"])

    op.create_table(
        "user_source_preferences",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("source_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(["source_id"], ["sources.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "source_id", name="uq_user_source_pref"),
    )
    op.create_index("ix_user_source_prefs_user_id", "user_source_preferences", ["user_id"])

    op.create_table(
        "user_company_blocks",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("company_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("is_blocked", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "company_id", name="uq_user_company_block"),
    )
    op.create_index("ix_user_company_blocks_user_id", "user_company_blocks", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_user_company_blocks_user_id", table_name="user_company_blocks")
    op.drop_table("user_company_blocks")
    op.drop_index("ix_user_source_prefs_user_id", table_name="user_source_preferences")
    op.drop_table("user_source_preferences")
    op.drop_index("ix_user_settings_user_id", table_name="user_settings")
    op.drop_constraint("fk_user_settings_user_id", "user_settings", type_="foreignkey")
    op.drop_column("user_settings", "user_id")
    op.drop_index("ix_applications_user_id", table_name="applications")
    op.drop_constraint("fk_applications_user_id", "applications", type_="foreignkey")
    op.drop_column("applications", "user_id")
