"""Adds the workup_outcomes table (AC-046, AC-047).

One row per recorded post-workup outcome (HLA-B27, CRP, MRI) against a persona's
case: whether it came back negative or positive, and the clinical detail behind
it. A negative outcome lowers the persona's combined risk tier one step and makes
a plain, non-alarming update available on the patient side. The persona's most
recently recorded row is the one applied.

Revision ID: 0020
Revises: 0019
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0020"
down_revision: str | None = "0019"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if "workup_outcomes" in inspector.get_table_names():
        return
    op.create_table(
        "workup_outcomes",
        sa.Column("id", sa.String(length=36), primary_key=True, nullable=False),
        sa.Column(
            "persona_id",
            sa.String(length=64),
            sa.ForeignKey("personas.id"),
            nullable=False,
        ),
        sa.Column("outcome", sa.String(length=16), nullable=False),
        sa.Column("details", sa.String(length=2000), nullable=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_workup_outcomes_persona_id",
        "workup_outcomes",
        ["persona_id"],
    )


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if "workup_outcomes" not in inspector.get_table_names():
        return
    op.drop_index("ix_workup_outcomes_persona_id", table_name="workup_outcomes")
    op.drop_table("workup_outcomes")
