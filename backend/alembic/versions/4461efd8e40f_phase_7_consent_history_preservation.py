"""phase 7 consent history preservation

Revision ID: 4461efd8e40f
Revises: c6c40bdf8b4e
Create Date: 2026-12-26 18:10:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "4461efd8e40f"
down_revision: str | Sequence[str] | None = "c6c40bdf8b4e"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema - preserve consent history on deletion."""
    with op.batch_alter_table("consent_records", schema=None) as batch_op:
        batch_op.alter_column(
            "patient_id", existing_type=sa.VARCHAR(length=36), nullable=True
        )
        batch_op.create_foreign_key(
            "fk_consent_records_patient_id",
            "patient_profiles",
            ["patient_id"],
            ["id"],
            ondelete="SET NULL",
        )
        # Drop and recreate report_id FK with SET NULL
        batch_op.create_foreign_key(
            "fk_consent_records_report_id",
            "medical_reports",
            ["report_id"],
            ["id"],
            ondelete="SET NULL",
        )


def downgrade() -> None:
    """Downgrade schema - restore cascade deletion."""
    with op.batch_alter_table("consent_records", schema=None) as batch_op:
        batch_op.drop_constraint("fk_consent_records_report_id", type_="foreignkey")
        batch_op.drop_constraint("fk_consent_records_patient_id", type_="foreignkey")
        batch_op.create_foreign_key(
            "fk_consent_records_patient_id",
            "patient_profiles",
            ["patient_id"],
            ["id"],
            ondelete="CASCADE",
        )
        batch_op.create_foreign_key(
            "fk_consent_records_report_id",
            "medical_reports",
            ["report_id"],
            ["id"],
            ondelete="CASCADE",
        )
        batch_op.alter_column(
            "patient_id", existing_type=sa.VARCHAR(length=36), nullable=False
        )
