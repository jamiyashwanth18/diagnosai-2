"""Adds the imaging_findings table (AC-026, AC-027, AC-028).

One row per radiology report entry that has been interpreted: the hosted-LLM's
extracted sacroiliitis/erosion findings, linked to the report entry (fhir_resources
row) it came from. `llm_available` is False, `findings` empty and
`weighs_against_axspa` null when no LLM API key was configured when the engine ran.

Revision ID: 0010
Revises: 0009
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0010"
down_revision: str | None = "0009"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "imaging_findings",
        sa.Column("id", sa.String(length=36), primary_key=True, nullable=False),
        sa.Column(
            "persona_id",
            sa.String(length=64),
            sa.ForeignKey("personas.id"),
            nullable=False,
        ),
        sa.Column(
            "report_resource_id",
            sa.String(length=36),
            sa.ForeignKey("fhir_resources.id"),
            nullable=False,
        ),
        sa.Column("findings", sa.JSON(), nullable=False),
        sa.Column("llm_available", sa.Boolean(), nullable=False),
        sa.Column("cited_text", sa.String(), nullable=True),
        sa.Column("weighs_against_axspa", sa.Boolean(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_imaging_findings_report_resource",
        "imaging_findings",
        ["report_resource_id"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("ix_imaging_findings_report_resource", table_name="imaging_findings")
    op.drop_table("imaging_findings")
