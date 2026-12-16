"""Adds the clinician_decisions table (AC-044, AC-045).

One row per recorded clinician decision (agree/disagree/need more info) with its
reason, against a persona's case. Retained for later engine tuning; nothing here
triggers an automated retraining pipeline (NFR-013). The case summary reads the
persona's most recently recorded row.

Revision ID: 0019
Revises: 0018
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0019"
down_revision: str | None = "0018"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if "clinician_decisions" in inspector.get_table_names():
        return
    op.create_table(
        "clinician_decisions",
        sa.Column("id", sa.String(length=36), primary_key=True, nullable=False),
        sa.Column(
            "persona_id",
            sa.String(length=64),
            sa.ForeignKey("personas.id"),
            nullable=False,
        ),
        sa.Column("decision", sa.String(length=32), nullable=False),
        sa.Column("reason", sa.String(length=2000), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_clinician_decisions_persona_id",
        "clinician_decisions",
        ["persona_id"],
    )


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if "clinician_decisions" not in inspector.get_table_names():
        return
    op.drop_index("ix_clinician_decisions_persona_id", table_name="clinician_decisions")
    op.drop_table("clinician_decisions")
