"""phase 20 privacy deletion requests and retention holds

Revision ID: b8c9d0e1f2a3
Revises: a7b8c9d0e1f2
Create Date: 2027-01-01 10:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b8c9d0e1f2a3"
down_revision: str | Sequence[str] | None = "a7b8c9d0e1f2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "deletion_requests",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("patient_id", sa.String(length=36), nullable=True),
        sa.Column("user_id", sa.String(length=36), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("requested_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("reviewed_by", sa.String(length=36), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("review_note", sa.String(length=500), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_summary", sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(
            ["patient_id"], ["patient_profiles.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["reviewed_by"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_deletion_requests_patient_id"),
        "deletion_requests",
        ["patient_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_deletion_requests_user_id"),
        "deletion_requests",
        ["user_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_deletion_requests_status"),
        "deletion_requests",
        ["status"],
        unique=False,
    )
    op.create_index(
        op.f("ix_deletion_requests_requested_at"),
        "deletion_requests",
        ["requested_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_deletion_requests_reviewed_by"),
        "deletion_requests",
        ["reviewed_by"],
        unique=False,
    )

    op.create_table(
        "retention_holds",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("patient_id", sa.String(length=36), nullable=True),
        sa.Column("report_id", sa.String(length=36), nullable=True),
        sa.Column("reason", sa.String(length=500), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.Column("created_by", sa.String(length=36), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("released_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["patient_id"], ["patient_profiles.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["report_id"], ["medical_reports.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(["created_by"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_retention_holds_patient_id"),
        "retention_holds",
        ["patient_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_retention_holds_report_id"),
        "retention_holds",
        ["report_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_retention_holds_active"),
        "retention_holds",
        ["active"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_retention_holds_active"), table_name="retention_holds")
    op.drop_index(op.f("ix_retention_holds_report_id"), table_name="retention_holds")
    op.drop_index(op.f("ix_retention_holds_patient_id"), table_name="retention_holds")
    op.drop_table("retention_holds")
    op.drop_index(
        op.f("ix_deletion_requests_reviewed_by"), table_name="deletion_requests"
    )
    op.drop_index(
        op.f("ix_deletion_requests_requested_at"), table_name="deletion_requests"
    )
    op.drop_index(op.f("ix_deletion_requests_status"), table_name="deletion_requests")
    op.drop_index(op.f("ix_deletion_requests_user_id"), table_name="deletion_requests")
    op.drop_index(
        op.f("ix_deletion_requests_patient_id"), table_name="deletion_requests"
    )
    op.drop_table("deletion_requests")
