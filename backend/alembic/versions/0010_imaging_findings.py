"""Adds the imaging_findings table (AC-026, AC-027).

One row per interpreted radiology report entry: the sacroiliitis/erosion findings the
hosted LLM read from its text, or a placeholder marked unavailable when no LLM API key
was configured when the report was processed.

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
            "fhir_resource_id",
            sa.String(length=36),
            sa.ForeignKey("fhir_resources.id"),
            nullable=False,
        ),
        sa.Column("findings", sa.JSON(), nullable=False),
        sa.Column("llm_available", sa.Boolean(), nullable=False),
        sa.Column("cited_text", sa.String(length=2000), nullable=True),
    )
    op.create_index("ix_imaging_findings_persona", "imaging_findings", ["persona_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_imaging_findings_persona", table_name="imaging_findings")
    op.drop_table("imaging_findings")
