"""Adds the supplied claims file for synth-hero-01 (AC-004, TC-008).

synth-hero-01 already has a FHIR bundle (seeded by 0002); this migration points it at
its supplied claims file too, claims-synth-hero-01.csv, twelve valid claim lines each
carrying a US ICD-10 diagnosis code and a claim date between 10 Jan 2024 and 15 Jun
2024, including one dated 12 Mar 2024 coded M54.5 ("Low back pain, unspecified").

Revision ID: 0008
Revises: 64989b2b80b8
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0008"
down_revision: str | None = "64989b2b80b8"
branch_labels: str | None = None
depends_on: str | None = None

_PERSONAS_TABLE = sa.table(
    "personas",
    sa.column("id", sa.String),
    sa.column("claims_file", sa.String),
)


def upgrade() -> None:
    connection = op.get_bind()
    connection.execute(
        _PERSONAS_TABLE.update()
        .where(_PERSONAS_TABLE.c.id == "synth-hero-01")
        .values(claims_file="claims-synth-hero-01.csv")
    )


def downgrade() -> None:
    connection = op.get_bind()
    connection.execute(
        _PERSONAS_TABLE.update()
        .where(_PERSONAS_TABLE.c.id == "synth-hero-01")
        .values(claims_file=None)
    )
