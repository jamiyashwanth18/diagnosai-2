"""Seeds synth-hero-05's NSAID non-response result (AC-055).

synth-hero-05's case-summary journey (TC-209) always completes intake through the
shared demo answer set, which reports a marked NSAID response regardless of persona;
so the lack of NSAID benefit this look-alike persona is scripted to show is recorded
as a static lab-style Observation instead, the same way its CRP and HLA-B27 results
are (0020), rather than depending on a live intake answer.

Revision ID: 0024
Revises: a5052445fd7b
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0024"
down_revision: str | None = "a5052445fd7b"
branch_labels: str | None = None
depends_on: str | None = None

_FHIR_RESOURCES_TABLE = sa.table(
    "fhir_resources",
    sa.column("id", sa.String),
    sa.column("persona_id", sa.String),
    sa.column("resource_type", sa.String),
    sa.column("source", sa.String),
    sa.column("synthetic", sa.Boolean),
    sa.column("data", sa.JSON),
)

_LAB_SOURCE = "lab_seed"

_OBSERVATION_ID = "obs-nsaid-05"


def upgrade() -> None:
    connection = op.get_bind()
    connection.execute(
        _FHIR_RESOURCES_TABLE.insert().values(
            id=_OBSERVATION_ID,
            persona_id="synth-hero-05",
            resource_type="Observation",
            source=_LAB_SOURCE,
            synthetic=True,
            data={
                "resourceType": "Observation",
                "id": "OBS-NSAID-05",
                "code": {"text": "NSAID response"},
                "valueString": "No noticeable improvement",
                "effectiveDateTime": "2024-09-20T09:00:00Z",
            },
        )
    )


def downgrade() -> None:
    connection = op.get_bind()
    connection.execute(
        _FHIR_RESOURCES_TABLE.delete().where(_FHIR_RESOURCES_TABLE.c.id == _OBSERVATION_ID)
    )
