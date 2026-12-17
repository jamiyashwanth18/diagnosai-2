"""Adds simulated_diagnosis_date and copilot_flag_date to personas (AC-048, AC-049).

The demo's odyssey replay shows the real journey against the copilot journey and the
lead time between them: how much earlier the copilot would have flagged the persona
(copilot_flag_date) than the persona's simulated diagnosis date
(simulated_diagnosis_date). Seeds both for synth-hero-03 (diagnosed 15 June 2024,
flagged 1 March 2024: a 106-day lead time) and synth-hero-05 (diagnosed 10 April 2023,
flagged 24 February 2023: a 45-day lead time); every other seeded persona is left null.

Revision ID: 0021
Revises: 0020
"""

from datetime import UTC, datetime

import sqlalchemy as sa
from alembic import op

revision: str = "0021"
down_revision: str | None = "0020"
branch_labels: str | None = None
depends_on: str | None = None

_PERSONAS_TABLE = sa.table(
    "personas",
    sa.column("id", sa.String),
    sa.column("simulated_diagnosis_date", sa.DateTime(timezone=True)),
    sa.column("copilot_flag_date", sa.DateTime(timezone=True)),
)

_PERSONA_DATES = (
    {
        "id": "synth-hero-03",
        "simulated_diagnosis_date": datetime(2024, 6, 15, tzinfo=UTC),
        "copilot_flag_date": datetime(2024, 3, 1, tzinfo=UTC),
    },
    {
        "id": "synth-hero-05",
        "simulated_diagnosis_date": datetime(2023, 4, 10, tzinfo=UTC),
        "copilot_flag_date": datetime(2023, 2, 24, tzinfo=UTC),
    },
)


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    columns = {c["name"] for c in inspector.get_columns("personas")}
    if "simulated_diagnosis_date" not in columns:
        op.add_column("personas", sa.Column("simulated_diagnosis_date", sa.DateTime(timezone=True)))
    if "copilot_flag_date" not in columns:
        op.add_column("personas", sa.Column("copilot_flag_date", sa.DateTime(timezone=True)))
    connection = op.get_bind()
    for row in _PERSONA_DATES:
        connection.execute(
            _PERSONAS_TABLE.update()
            .where(_PERSONAS_TABLE.c.id == row["id"])
            .values(
                simulated_diagnosis_date=row["simulated_diagnosis_date"],
                copilot_flag_date=row["copilot_flag_date"],
            )
        )


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    columns = {c["name"] for c in inspector.get_columns("personas")}
    if "copilot_flag_date" in columns:
        op.drop_column("personas", "copilot_flag_date")
    if "simulated_diagnosis_date" in columns:
        op.drop_column("personas", "simulated_diagnosis_date")
