"""Unit tests for claims ingestion (app/services.py).

Uses the personas the 0003 migration seeds: synth-hero-03 (a FHIR bundle and a claims
file) and synth-hero-05 (claims only, with one malformed line), so these tests exercise
the same data the integration tests poll against.
"""

from sqlalchemy.orm import Session

from app.models import FhirResource, Persona
from app.services import CLAIM_RESOURCE_TYPE, ingest_persona, ingest_summary, train_model


def _persona(db_session: Session, persona_id: str) -> Persona:
    """The seeded persona, with a model trained (AC-019: ingest's scoring step
    requires a trained model artifact before it will parse anything).
    """
    persona = db_session.get(Persona, persona_id)
    assert persona is not None, f"migration 0003 should have seeded {persona_id}"
    train_model(db_session, "v0.1")
    return persona


def test_ac004_stores_each_valid_claim_line_with_date_code_and_description(
    db_session: Session,
) -> None:
    persona = _persona(db_session, "synth-hero-03")

    ingest_persona(db_session, persona)

    claims = (
        db_session.query(FhirResource)
        .filter_by(persona_id=persona.id, resource_type=CLAIM_RESOURCE_TYPE)
        .all()
    )
    assert len(claims) == 10
    for claim in claims:
        assert claim.source == "claim"
        assert claim.synthetic is True
        assert claim.data["date"]
        assert claim.data["code"]
        assert claim.data["description"]


def test_ac004_confirms_the_loaded_claim_count(db_session: Session) -> None:
    persona = _persona(db_session, "synth-hero-03")

    ingest_persona(db_session, persona)

    _, _, _, claim_count = ingest_summary(db_session, persona)
    assert claim_count == 10


def test_ac004_malformed_claim_line_is_skipped_and_excluded_from_the_count(
    db_session: Session,
) -> None:
    persona = _persona(db_session, "synth-hero-05")

    ingest_persona(db_session, persona)

    _, skipped, _, claim_count = ingest_summary(db_session, persona)
    assert claim_count == 8
    assert skipped == {CLAIM_RESOURCE_TYPE: 1}


def test_ac004_malformed_claim_line_is_not_stored(db_session: Session) -> None:
    persona = _persona(db_session, "synth-hero-05")

    ingest_persona(db_session, persona)

    claims = (
        db_session.query(FhirResource)
        .filter_by(persona_id=persona.id, resource_type=CLAIM_RESOURCE_TYPE)
        .all()
    )
    assert len(claims) == 8
    for claim in claims:
        assert claim.data["code"]
        assert claim.data["date"]


def test_ac005_record_and_claim_sourced_entries_are_counted_separately(
    db_session: Session,
) -> None:
    persona = _persona(db_session, "synth-hero-03")

    ingest_persona(db_session, persona)

    by_resource_type, _, record_count, claim_count = ingest_summary(db_session, persona)
    assert record_count == 20
    assert claim_count == 10
    assert by_resource_type[CLAIM_RESOURCE_TYPE] == 10


def test_ac005_a_claims_only_persona_reports_zero_records(db_session: Session) -> None:
    persona = _persona(db_session, "synth-hero-05")

    ingest_persona(db_session, persona)

    _, _, record_count, claim_count = ingest_summary(db_session, persona)
    assert record_count == 0
    assert claim_count == 8
