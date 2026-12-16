"""Gives synth-hero-06 a sparse, ten-month reachable history (AC-024).

synth-hero-06 already exists as a persona-pick row (seeded by 0003) with no bundle to
ingest. This migration points it at its own FHIR bundle, covering only 1 January 2024
to 31 October 2024, and sets its reachable-from cutoff to that same start so the case
summary scores it as Insufficient history rather than Low (TC-120, TC-122).

Revision ID: 0016
Revises: 0015
"""

from datetime import UTC, datetime

import sqlalchemy as sa
from alembic import op

revision: str = "0016"
down_revision: str | None = "0015"
branch_labels: str | None = None
depends_on: str | None = None

_SYNTH_HERO_06_REACHABLE_FROM = datetime(2024, 1, 1, tzinfo=UTC)

_PERSONAS_TABLE = sa.table(
    "personas",
    sa.column("id", sa.String),
    sa.column("bundle_file", sa.String),
    sa.column("records_reachable_from", sa.DateTime(timezone=True)),
)


def upgrade() -> None:
    connection = op.get_bind()
    connection.execute(
        _PERSONAS_TABLE.update()
        .where(_PERSONAS_TABLE.c.id == "synth-hero-06")
        .values(
            bundle_file="synth-hero-06-bundle-v0.1.json",
            records_reachable_from=_SYNTH_HERO_06_REACHABLE_FROM,
        )
    )


def downgrade() -> None:
    connection = op.get_bind()
    connection.execute(
        _PERSONAS_TABLE.update()
        .where(_PERSONAS_TABLE.c.id == "synth-hero-06")
        .values(bundle_file=None, records_reachable_from=None)
    )
