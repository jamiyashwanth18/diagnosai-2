"""The backing services this application is configured to reach.

Each entry maps a service to the environment variable that addresses it. The value
comes from docker-compose.yml through .env.example, so the health check reports
what the running deployment can actually reach.
"""

import json
import os
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import FhirResource, Persona

SERVICES = {
    "redis-queue": "REDIS_URL",
}


def configured_services() -> dict[str, bool]:
    """Each service mapped to whether its connection variable is set."""
    return {name: bool(os.getenv(var)) for name, var in SERVICES.items()}


# Where the supplied dataset v0.1 FHIR bundles live, one JSON file per persona.
BUNDLES_DIR = Path(__file__).resolve().parent / "data" / "fhir_bundles"

# FHIR resourceType -> the resource-type label the ingest summary reports it under
# (AC-001). A resourceType not in this map is unsupported and is skipped (AC-002).
SUPPORTED_RESOURCE_TYPES: dict[str, str] = {
    "Patient": "Patient",
    "Encounter": "Encounter",
    "Condition": "Condition",
    "Observation": "Observation",
    "MedicationRequest": "MedicationRequest",
    "Procedure": "Procedure",
    "DiagnosticReport": "DiagnosticReport",
    "DocumentReference": "ClinicalNote",
}

# Entries parsed from the persona's own supplied bundle, as opposed to a claims feed
# (a later story). This story only ever produces "record" entries.
RECORD_SOURCE = "record"


def load_bundle(bundle_file: str) -> dict:
    """The persona's FHIR bundle, parsed from its JSON file."""
    with (BUNDLES_DIR / bundle_file).open() as f:
        return json.load(f)


def ingest_persona_bundle(session: Session, persona: Persona) -> None:
    """Parse the persona's FHIR bundle, store every supported resource and record the
    unsupported ones as skipped (AC-002), without aborting the load. Every stored
    resource is marked synthetic (NFR-008), whatever its own data says.
    """
    bundle = load_bundle(persona.bundle_file)
    skipped: dict[str, int] = {}
    for entry in bundle.get("entry", []):
        resource = entry.get("resource") or {}
        resource_type = resource.get("resourceType", "")
        label = SUPPORTED_RESOURCE_TYPES.get(resource_type)
        if label is None:
            skipped[resource_type] = skipped.get(resource_type, 0) + 1
            continue
        session.add(
            FhirResource(
                id=str(uuid4()),
                persona_id=persona.id,
                resource_type=label,
                source=RECORD_SOURCE,
                synthetic=True,
                data=resource,
            )
        )
    persona.skipped_resource_counts = skipped
    persona.ingested_at = datetime.now(UTC)
    session.flush()


def ingest_summary(
    session: Session, persona: Persona
) -> tuple[dict[str, int], dict[str, int], int, int]:
    """Counts by resource type, skipped unsupported resources, and record- vs
    claim-sourced entries counted separately, for the persona's last ingest.
    """
    rows = session.execute(
        select(FhirResource.resource_type, FhirResource.source, func.count())
        .where(FhirResource.persona_id == persona.id)
        .group_by(FhirResource.resource_type, FhirResource.source)
    ).all()
    by_resource_type: dict[str, int] = {}
    record_count = 0
    claim_count = 0
    for resource_type, source, count in rows:
        by_resource_type[resource_type] = by_resource_type.get(resource_type, 0) + count
        if source == RECORD_SOURCE:
            record_count += count
        else:
            claim_count += count
    return by_resource_type, dict(persona.skipped_resource_counts or {}), record_count, claim_count
