"""Adds records_reachable_from to personas (AC-008).

The point before which no records are reachable for a persona's timeline. Null means
the whole history is reachable, so the timeline carries no gap entry. synth-hero-02's
supplied bundle only reaches back to 1 June 2022 (TC-043); every other seeded persona
stays fully reachable (TC-044).

Revision ID: 0007
Revises: 0006
"""

from datetime import UTC, datetime

import sqlalchemy as sa
from alembic import op

revision: str = "0007"
down_revision: str | None = "0006"
branch_labels: str | None = None
depends_on: str | None = None

_SYNTH_HERO_02_REACHABLE_FROM = datetime(2022, 6, 1, tzinfo=UTC)

_PERSONAS_TABLE = sa.table(
    "personas",
    sa.column("id", sa.String),
    sa.column("records_reachable_from", sa.DateTime(timezone=True)),
)


def upgrade() -> None:
    op.add_column(
        "personas", sa.Column("records_reachable_from", sa.DateTime(timezone=True), nullable=True)
    )
    connection = op.get_bind()
    connection.execute(
        _PERSONAS_TABLE.update()
        .where(_PERSONAS_TABLE.c.id == "synth-hero-02")
        .values(records_reachable_from=_SYNTH_HERO_02_REACHABLE_FROM)
    )


def downgrade() -> None:
    op.drop_column("personas", "records_reachable_from")
