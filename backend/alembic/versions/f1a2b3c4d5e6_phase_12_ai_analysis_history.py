"""phase 12 ai analysis history and metadata

Revision ID: f1a2b3c4d5e6
Revises: 8f33355c0ccf
Create Date: 2026-12-27 10:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "f1a2b3c4d5e6"
down_revision: str | Sequence[str] | None = "8f33355c0ccf"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Allow multiple analysis records per report and add audit metadata."""
    op.drop_index("ix_ai_analysis_records_report_id", table_name="ai_analysis_records")
    op.create_index(
        "ix_ai_analysis_records_report_id",
        "ai_analysis_records",
        ["report_id"],
        unique=False,
    )
    with op.batch_alter_table("ai_analysis_records", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column("patient_id", sa.String(length=36), nullable=True)
        )
        batch_op.add_column(
            sa.Column("requested_by", sa.String(length=36), nullable=True)
        )
        batch_op.add_column(
            sa.Column("error_category", sa.String(length=50), nullable=True)
        )
        batch_op.add_column(sa.Column("duration_ms", sa.Integer(), nullable=True))
        batch_op.add_column(
            sa.Column("prompt_version", sa.String(length=50), nullable=True)
        )
        batch_op.add_column(
            sa.Column("schema_version", sa.String(length=50), nullable=True)
        )
        batch_op.create_foreign_key(
            "fk_ai_analysis_records_patient_id",
            "patient_profiles",
            ["patient_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_foreign_key(
            "fk_ai_analysis_records_requested_by",
            "users",
            ["requested_by"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_index(
            batch_op.f("ix_ai_analysis_records_patient_id"),
            ["patient_id"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix_ai_analysis_records_requested_by"),
            ["requested_by"],
            unique=False,
        )
    # Existing rows used a lowercase default; normalise to the Phase 12 states.
    op.execute(
        "UPDATE ai_analysis_records SET analysis_status = 'COMPLETED' "
        "WHERE analysis_status IN ('completed', 'success')"
    )
    op.execute(
        "UPDATE ai_analysis_records SET analysis_status = 'FAILED' "
        "WHERE analysis_status IN ('failed', 'error')"
    )
    op.execute(
        "UPDATE ai_analysis_records SET analysis_status = 'PENDING_CONSENT' "
        "WHERE analysis_status = 'pending'"
    )


def downgrade() -> None:
    """Restore the 1:1 report/analysis constraint."""
    with op.batch_alter_table("ai_analysis_records", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_ai_analysis_records_requested_by"))
        batch_op.drop_index(batch_op.f("ix_ai_analysis_records_patient_id"))
        batch_op.drop_constraint(
            "fk_ai_analysis_records_requested_by", type_="foreignkey"
        )
        batch_op.drop_constraint(
            "fk_ai_analysis_records_patient_id", type_="foreignkey"
        )
        batch_op.drop_column("schema_version")
        batch_op.drop_column("prompt_version")
        batch_op.drop_column("duration_ms")
        batch_op.drop_column("error_category")
        batch_op.drop_column("requested_by")
        batch_op.drop_column("patient_id")
    op.drop_index("ix_ai_analysis_records_report_id", table_name="ai_analysis_records")
    op.create_index(
        "ix_ai_analysis_records_report_id",
        "ai_analysis_records",
        ["report_id"],
        unique=True,
    )
