"""Claims ingestion: claims_file on personas, and the files for synth-hero-03 (a FHIR
bundle and a claims file) and synth-hero-05 (claims only).

synth-hero-03 and synth-hero-05 already exist by the time this migration runs, seeded
by 0003 (invites_sessions_persona_pick_fields) with their persona-pick fields but no
bundle or claims file; this migration adds the claims_file column and fills in both
personas' supplied files, so the ingest pipeline's unit and integration tests have
personas to poll (AC-004, AC-005).

Revision ID: 0004
Revises: f37fbbd42d6e
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: str | None = "f37fbbd42d6e"
branch_labels: str | None = None
depends_on: str | None = None

_PERSONAS_TABLE = sa.table(
    "personas",
    sa.column("id", sa.String),
    sa.column("bundle_file", sa.String),
    sa.column("claims_file", sa.String),
)

_PERSONA_FILES = (
    {
        "id": "synth-hero-03",
        "bundle_file": "fhir-synth-hero-03.json",
        "claims_file": "claims-synth-hero-03.csv",
    },
    {
        "id": "synth-hero-05",
        "bundle_file": None,
        "claims_file": "claims-synth-hero-05.csv",
    },
)


def upgrade() -> None:
    op.add_column("personas", sa.Column("claims_file", sa.String(255), nullable=True))
    connection = op.get_bind()
    for row in _PERSONA_FILES:
        connection.execute(
            _PERSONAS_TABLE.update()
            .where(_PERSONAS_TABLE.c.id == row["id"])
            .values(bundle_file=row["bundle_file"], claims_file=row["claims_file"])
        )


def downgrade() -> None:
    connection = op.get_bind()
    for row in _PERSONA_FILES:
        connection.execute(
            _PERSONAS_TABLE.update()
            .where(_PERSONAS_TABLE.c.id == row["id"])
            .values(bundle_file=None, claims_file=None)
        )
    op.drop_column("personas", "claims_file")
