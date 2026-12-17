"""Gives synth-hero-02 its supplied claims file (AC-051).

synth-hero-02 already has a FHIR bundle (seeded by 0002) whose Condition entry now
carries a Fibromyalgia label; this migration adds its claims file, eight lines
including one coded F41.9 ("Anxiety disorder"), so both conflicting labels (AC-041)
are available to be named on the case summary alongside the fibromyalgia caveat.

Revision ID: 0022
Revises: 0021
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0022"
down_revision: str | None = "0021"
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
        .where(_PERSONAS_TABLE.c.id == "synth-hero-02")
        .values(claims_file="claims-synth-hero-02.csv")
    )


def downgrade() -> None:
    connection = op.get_bind()
    connection.execute(
        _PERSONAS_TABLE.update()
        .where(_PERSONAS_TABLE.c.id == "synth-hero-02")
        .values(claims_file=None)
    )
