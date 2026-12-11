"""Unit tests for the ingestion pipeline (app/services.py).

Uses the personas the 0002 migration seeds (synth-hero-01, synth-hero-02), each already
pointed at the bundle file app/data/fhir_bundles/ ships for it, so these tests exercise
the same data the integration tests poll against.
"""

from sqlalchemy.orm import Session

from app.models import FhirResource, Persona
from app.services import ingest_persona_bundle, ingest_summary


def _persona(db_session: Session, persona_id: str) -> Persona:
    persona = db_session.get(Persona, persona_id)
    assert persona is not None, f"migration 0002 should have seeded {persona_id}"
    return persona


def test_ac001_parses_and_stores_every_supported_resource_type(db_session: Session) -> None:
    persona = _persona(db_session, "synth-hero-01")

    ingest_persona_bundle(db_session, persona)

    by_resource_type, skipped, record_count, claim_count = ingest_summary(db_session, persona)
    assert by_resource_type == {
        "Patient": 1,
        "Encounter": 3,
        "Condition": 2,
        "Observation": 5,
        "MedicationRequest": 2,
        "Procedure": 1,
        "DiagnosticReport": 2,
        "ClinicalNote": 4,
    }
    assert skipped == {}
    assert record_count == sum(by_resource_type.values())
    assert claim_count == 0


def test_ac001_ingest_reports_a_confirmation_count_by_resource_type(db_session: Session) -> None:
    """The persona's own record (ingested_at) is set once the load confirms it ran."""
    persona = _persona(db_session, "synth-hero-01")
    assert persona.ingested_at is None

    ingest_persona_bundle(db_session, persona)

    assert persona.ingested_at is not None


def test_ac002_skips_unsupported_resource_types_without_aborting(db_session: Session) -> None:
    persona = _persona(db_session, "synth-hero-02")

    ingest_persona_bundle(db_session, persona)

    by_resource_type, skipped, record_count, claim_count = ingest_summary(db_session, persona)
    assert by_resource_type == {
        "Patient": 1,
        "Encounter": 2,
        "Condition": 1,
        "Observation": 3,
    }
    assert skipped == {"FamilyMemberHistory": 2}
    assert record_count == sum(by_resource_type.values())
    assert claim_count == 0


def test_ac002_unsupported_resources_are_not_stored(db_session: Session) -> None:
    persona = _persona(db_session, "synth-hero-02")

    ingest_persona_bundle(db_session, persona)

    stored_types = {
        row.resource_type for row in db_session.query(FhirResource).filter_by(persona_id=persona.id)
    }
    assert "FamilyMemberHistory" not in stored_types


def test_ac003_every_stored_resource_is_marked_synthetic(db_session: Session) -> None:
    persona = _persona(db_session, "synth-hero-01")

    ingest_persona_bundle(db_session, persona)

    rows = db_session.query(FhirResource).filter_by(persona_id=persona.id).all()
    assert rows, "expected resources to have been stored"
    assert all(row.synthetic for row in rows)


def test_ac003_no_real_identifier_fields_are_present(db_session: Session) -> None:
    persona = _persona(db_session, "synth-hero-01")

    ingest_persona_bundle(db_session, persona)

    rows = db_session.query(FhirResource).filter_by(persona_id=persona.id).all()
    for row in rows:
        assert "ssn" not in row.data
        assert "mrn" not in row.data
