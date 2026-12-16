"""Adds the evidence_items table (AC-022, AC-023).

One row per persona per piece of evidence for or against axSpA shown on the case
summary, each traceable to the source timeline entry (a record, a claim or an intake
answer) it came from. The case summary re-evaluates and replaces a persona's rows
each time it runs.

Revision ID: 0017
Revises: 0016
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0017"
down_revision: str | None = "0016"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if "evidence_items" in inspector.get_table_names():
        return
    op.create_table(
        "evidence_items",
        sa.Column("id", sa.String(length=36), primary_key=True, nullable=False),
        sa.Column(
            "persona_id",
            sa.String(length=64),
            sa.ForeignKey("personas.id"),
            nullable=False,
        ),
        sa.Column("direction", sa.String(length=16), nullable=False),
        sa.Column("description", sa.String(length=500), nullable=False),
        sa.Column("date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("source", sa.String(length=500), nullable=False),
        sa.Column("provenance", sa.String(length=32), nullable=False),
        sa.Column("evaluated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_evidence_items_persona_id",
        "evidence_items",
        ["persona_id"],
    )


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if "evidence_items" not in inspector.get_table_names():
        return
    op.drop_index("ix_evidence_items_persona_id", table_name="evidence_items")
    op.drop_table("evidence_items")
