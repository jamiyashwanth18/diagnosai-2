"""Seeds synth-hero-05's normal/negative lab results (AC-055).

synth-hero-05 is a claims-only persona (no FHIR bundle, so it keeps reporting zero
records on its ingest summary); this migration seeds its two lab results directly so
the rules engine can list them as counter-evidence against axSpA: OBS-CRP-05 (CRP
within normal range) and OBS-HLAB27-05 (HLA-B27 negative). Their source is kept
distinct from both "record" and "claim" so the existing record/claim counts on
synth-hero-05's ingest summary are unaffected.

Revision ID: 0023
Revises: 0022
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0023"
down_revision: str | None = "0022"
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

_OBSERVATIONS = (
    {
        "id": "obs-crp-05",
        "resourceType": "Observation",
        "id_field": "OBS-CRP-05",
        "code": {"text": "CRP"},
        "valueString": "Normal",
        "effectiveDateTime": "2024-09-01T09:00:00Z",
    },
    {
        "id": "obs-hlab27-05",
        "resourceType": "Observation",
        "id_field": "OBS-HLAB27-05",
        "code": {"text": "HLA-B27"},
        "valueString": "Negative",
        "effectiveDateTime": "2024-09-15T09:00:00Z",
    },
)


def upgrade() -> None:
    connection = op.get_bind()
    for observation in _OBSERVATIONS:
        connection.execute(
            _FHIR_RESOURCES_TABLE.insert().values(
                id=observation["id"],
                persona_id="synth-hero-05",
                resource_type="Observation",
                source=_LAB_SOURCE,
                synthetic=True,
                data={
                    "resourceType": "Observation",
                    "id": observation["id_field"],
                    "code": observation["code"],
                    "valueString": observation["valueString"],
                    "effectiveDateTime": observation["effectiveDateTime"],
                },
            )
        )


def downgrade() -> None:
    connection = op.get_bind()
    connection.execute(
        _FHIR_RESOURCES_TABLE.delete().where(
            _FHIR_RESOURCES_TABLE.c.id.in_([o["id"] for o in _OBSERVATIONS])
        )
    )
