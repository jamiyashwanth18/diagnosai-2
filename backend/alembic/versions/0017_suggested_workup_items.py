"""Adds the suggested_workup_items table (AC-042, AC-043).

One row per persona per suggested workup item shown on the case summary (CRP, ESR,
HLA-B27, SI-joint MRI, rheumatology referral), each with the reasoning behind
suggesting it. Advisory only: the table carries no order, scheduling or billing
columns. The case summary re-evaluates and replaces a persona's rows each time it
runs for a scored persona outside the Insufficient history state.

Revision ID: 0018
Revises: 0017
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0018"
down_revision: str | None = "0017"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if "suggested_workup_items" in inspector.get_table_names():
        return
    op.create_table(
        "suggested_workup_items",
        sa.Column("id", sa.String(length=36), primary_key=True, nullable=False),
        sa.Column(
            "persona_id",
            sa.String(length=64),
            sa.ForeignKey("personas.id"),
            nullable=False,
        ),
        sa.Column("item", sa.String(length=100), nullable=False),
        sa.Column("reasoning", sa.String(length=500), nullable=False),
        sa.Column("evaluated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_suggested_workup_items_persona_id",
        "suggested_workup_items",
        ["persona_id"],
    )


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if "suggested_workup_items" not in inspector.get_table_names():
        return
    op.drop_index("ix_suggested_workup_items_persona_id", table_name="suggested_workup_items")
    op.drop_table("suggested_workup_items")
