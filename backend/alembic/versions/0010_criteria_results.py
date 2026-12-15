"""Adds the criteria_results table (AC-016, AC-017).

One row per persona per ASAS/SPARTAN criterion, replaced each time the persona is
ingested and the rules engine re-evaluates it, so the case summary can always show
every defined criterion, met (linked to the timeline entries that satisfied it) or
missing, with none silently omitted.

Revision ID: 0011
Revises: 0010
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0011"
down_revision: str | None = "0010"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "criteria_results",
        sa.Column("id", sa.String(length=36), primary_key=True, nullable=False),
        sa.Column(
            "persona_id",
            sa.String(length=64),
            sa.ForeignKey("personas.id"),
            nullable=False,
        ),
        sa.Column("criterion_key", sa.String(length=100), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("timeline_entry_ids", sa.JSON, nullable=False),
        sa.Column("evaluated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_criteria_results_persona_criterion",
        "criteria_results",
        ["persona_id", "criterion_key"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("ix_criteria_results_persona_criterion", table_name="criteria_results")
    op.drop_table("criteria_results")
