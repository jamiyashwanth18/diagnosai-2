"""Gives synth-hero-04 its supplied FHIR bundle and claims file (AC-053).

synth-hero-04's back care is invisible in its claims (no back-pain diagnosis code
among its 6 claim lines); its FHIR bundle carries a Condition entry (COND-UVE-04) for
uveitis dated 14 Feb 2023, an extra-articular manifestation associated with axSpA that
the claims feed alone would not surface. Completing the intake and scoring is expected
to flag the patient with uveitis cited as top evidence, joined to the intake answers.

Revision ID: 0021
Revises: 0020
"""

import sqlalchemy as sa
from alembic import op

revision: str = "a5052445fd7b"
down_revision: str | None = "0023"
branch_labels: str | None = None
depends_on: str | None = None

_PERSONAS_TABLE = sa.table(
    "personas",
    sa.column("id", sa.String),
    sa.column("bundle_file", sa.String),
    sa.column("claims_file", sa.String),
)


def upgrade() -> None:
    connection = op.get_bind()
    connection.execute(
        _PERSONAS_TABLE.update()
        .where(_PERSONAS_TABLE.c.id == "synth-hero-04")
        .values(
            bundle_file="synth-hero-04-bundle-v0.1.json",
            claims_file="claims-synth-hero-04.csv",
        )
    )


def downgrade() -> None:
    connection = op.get_bind()
    connection.execute(
        _PERSONAS_TABLE.update()
        .where(_PERSONAS_TABLE.c.id == "synth-hero-04")
        .values(bundle_file=None, claims_file=None)
    )
