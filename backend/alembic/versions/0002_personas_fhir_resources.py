"""Personas and the FHIR resources ingested from their bundles.

Seeds the two synthetic personas the integration tests ingest, each pointing at the
bundle file app/data/fhir_bundles/ ships for it.

Revision ID: 0002
Revises: 0001
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | None = None
depends_on: str | None = None

_PERSONAS_TABLE = sa.table(
    "personas",
    sa.column("id", sa.String),
    sa.column("bundle_file", sa.String),
    sa.column("ingested_at", sa.DateTime(timezone=True)),
    sa.column("skipped_resource_counts", sa.JSON),
)

_SEED_PERSONAS = (
    {"id": "synth-hero-01", "bundle_file": "synth-hero-01-bundle-v0.1.json"},
    {"id": "synth-hero-02", "bundle_file": "synth-hero-02-bundle-v0.1.json"},
)


def upgrade() -> None:
    op.create_table(
        "personas",
        sa.Column("id", sa.String(64), primary_key=True, nullable=False),
        sa.Column("bundle_file", sa.String(255), nullable=False),
        sa.Column("ingested_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("skipped_resource_counts", sa.JSON, nullable=False),
    )
    op.create_table(
        "fhir_resources",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column(
            "persona_id",
            sa.String(64),
            sa.ForeignKey("personas.id"),
            nullable=False,
        ),
        sa.Column("resource_type", sa.String(64), nullable=False),
        sa.Column("source", sa.String(16), nullable=False),
        sa.Column("synthetic", sa.Boolean, nullable=False),
        sa.Column("data", sa.JSON, nullable=False),
    )
    op.bulk_insert(
        _PERSONAS_TABLE,
        [{**row, "ingested_at": None, "skipped_resource_counts": {}} for row in _SEED_PERSONAS],
    )


def downgrade() -> None:
    op.drop_table("fhir_resources")
    op.drop_table("personas")
