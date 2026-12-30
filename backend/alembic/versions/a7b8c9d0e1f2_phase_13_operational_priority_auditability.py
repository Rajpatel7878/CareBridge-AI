"""phase 13 operational priority auditability

Revision ID: a7b8c9d0e1f2
Revises: f1a2b3c4d5e6
Create Date: 2026-12-28 10:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "a7b8c9d0e1f2"
down_revision: Union[str, Sequence[str], None] = "f1a2b3c4d5e6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Extend operational_priority_assessments for append-only history."""
    with op.batch_alter_table(
        "operational_priority_assessments", schema=None
    ) as batch_op:
        batch_op.add_column(
            sa.Column("previous_priority_level", sa.String(length=20), nullable=True)
        )
        batch_op.add_column(
            sa.Column("previous_assessment_id", sa.String(length=36), nullable=True)
        )
        batch_op.add_column(sa.Column("rule_id", sa.String(length=100), nullable=True))
        batch_op.add_column(
            sa.Column("rule_version", sa.String(length=50), nullable=True)
        )
        batch_op.add_column(
            sa.Column("triggering_event", sa.String(length=60), nullable=True)
        )
        batch_op.add_column(
            sa.Column(
                "assessment_status",
                sa.String(length=20),
                nullable=False,
                server_default="active",
            )
        )
        batch_op.add_column(
            sa.Column(
                "is_override",
                sa.Boolean(),
                nullable=False,
                server_default=sa.false(),
            )
        )
        batch_op.add_column(sa.Column("override_reason", sa.Text(), nullable=True))
        batch_op.add_column(
            sa.Column("overridden_by", sa.String(length=36), nullable=True)
        )
        batch_op.create_foreign_key(
            "fk_operational_priority_assessments_overridden_by",
            "users",
            ["overridden_by"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_index(
            batch_op.f("ix_operational_priority_assessments_overridden_by"),
            ["overridden_by"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix_operational_priority_assessments_assessment_status"),
            ["assessment_status"],
            unique=False,
        )
    # Existing rows were system assessments without an explicit lifecycle status.
    op.execute(
        "UPDATE operational_priority_assessments SET assessment_status = 'active' "
        "WHERE assessment_status IS NULL"
    )


def downgrade() -> None:
    """Remove Phase 13 auditability columns."""
    with op.batch_alter_table(
        "operational_priority_assessments", schema=None
    ) as batch_op:
        batch_op.drop_index(
            batch_op.f("ix_operational_priority_assessments_assessment_status")
        )
        batch_op.drop_index(
            batch_op.f("ix_operational_priority_assessments_overridden_by")
        )
        batch_op.drop_constraint(
            "fk_operational_priority_assessments_overridden_by", type_="foreignkey"
        )
        batch_op.drop_column("overridden_by")
        batch_op.drop_column("override_reason")
        batch_op.drop_column("is_override")
        batch_op.drop_column("assessment_status")
        batch_op.drop_column("triggering_event")
        batch_op.drop_column("rule_version")
        batch_op.drop_column("rule_id")
        batch_op.drop_column("previous_assessment_id")
        batch_op.drop_column("previous_priority_level")
