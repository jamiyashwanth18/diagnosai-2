"""Adds the criteria_results table (AC-016, AC-017).

One row per persona per recognised ASAS/SPARTAN criterion, recording whether it is
met or missing and, when met, the timeline entries that satisfied it. The rules
engine re-evaluates and replaces a persona's rows each time it runs.

Revision ID: 0012
Revises: 0011
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0012"
down_revision: str | None = "0011"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    # A stray earlier run already created this table on the shared test database
    # under a since-renumbered revision id (see 0011_bridge_revision.py); guard
    # against recreating it so `upgrade head` stays idempotent on that database.
    inspector = sa.inspect(op.get_bind())
    if "criteria_results" in inspector.get_table_names():
        return
    op.create_table(
        "criteria_results",
        sa.Column("id", sa.String(length=36), primary_key=True, nullable=False),
        sa.Column(
            "persona_id",
            sa.String(length=64),
            sa.ForeignKey("personas.id"),
            nullable=False,
        ),
        sa.Column("criterion_name", sa.String(length=100), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("linked_entries", sa.JSON(), nullable=False),
        sa.Column("evaluated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_criteria_results_persona_criterion",
        "criteria_results",
        ["persona_id", "criterion_name"],
        unique=True,
    )


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if "criteria_results" not in inspector.get_table_names():
        return
    op.drop_index("ix_criteria_results_persona_criterion", table_name="criteria_results")
    op.drop_table("criteria_results")
