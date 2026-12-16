"""Unit tests for the clinician worklist (US-017) in app/services.py.

Proves patients are listed sorted by risk status, each row carrying its tier, a
one-line reason and a reachable-history indicator (AC-036), and that a patient in
the Insufficient history state is shown as such and never as Low (AC-037).
"""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

from sqlalchemy.orm import Session

from app import services
from app.models import FhirResource, ModelArtifact, Persona, RiskResult
from app.schemas import RiskTier


def _persona(db_session: Session, id: str) -> Persona:
    persona = db_session.get(Persona, id)
    persona.ingested_at = datetime.now(UTC)
    db_session.flush()
    return persona


def _add_record(db_session: Session, persona: Persona, *, when: datetime) -> None:
    db_session.add(
        FhirResource(
            id=str(uuid4()),
            persona_id=persona.id,
            resource_type="Encounter",
            source=services.RECORD_SOURCE,
            synthetic=True,
            data={
                "resourceType": "Encounter",
                "period": {"start": when.isoformat()},
            },
        )
    )
    db_session.flush()


def _answer_all_intake_questions_positive(db_session: Session, persona: Persona) -> None:
    services.save_intake_answer(
        db_session, persona, "morning_stiffness_duration", "More than 60 minutes"
    )
    services.save_intake_answer(db_session, persona, "night_pain", "Yes")
    services.save_intake_answer(db_session, persona, "exercise_response", "Yes")
    services.save_intake_answer(db_session, persona, "nsaid_response", "Marked relief")
    services.save_intake_answer(db_session, persona, "alternating_buttock_pain", "Yes")
    services.save_intake_answer(db_session, persona, "family_history", "Father has axSpA")
    services.save_intake_answer(db_session, persona, "body_map", "Lower back and both buttocks")


def _answer_all_intake_questions_negative(db_session: Session, persona: Persona) -> None:
    services.save_intake_answer(
        db_session, persona, "morning_stiffness_duration", "Less than 30 minutes"
    )
    services.save_intake_answer(db_session, persona, "night_pain", "No")
    services.save_intake_answer(db_session, persona, "exercise_response", "No")
    services.save_intake_answer(db_session, persona, "nsaid_response", "No relief")
    services.save_intake_answer(db_session, persona, "alternating_buttock_pain", "No")
    services.save_intake_answer(db_session, persona, "family_history", "No")
    services.save_intake_answer(db_session, persona, "body_map", "Lower back")


def _add_model_score(db_session: Session, persona: Persona, score: float) -> None:
    artifact = ModelArtifact(
        id=str(uuid4()),
        version="v0.1",
        dataset_version="v0.1",
        feature_count=9,
        artifact_blob=b"",
        trained_at=datetime.now(UTC),
    )
    db_session.add(artifact)
    db_session.flush()
    db_session.add(
        RiskResult(
            id=str(uuid4()),
            persona_id=persona.id,
            model_artifact_id=artifact.id,
            model_score=score,
            created_at=datetime.now(UTC),
        )
    )
    db_session.flush()


def test_ac036_rows_are_sorted_from_highest_to_lowest_risk_tier(db_session: Session) -> None:
    high = _persona(db_session, "synth-hero-01")
    _answer_all_intake_questions_positive(db_session, high)
    _add_model_score(db_session, high, 0.9)
    _add_record(db_session, high, when=datetime.now(UTC) - timedelta(days=30))

    low = _persona(db_session, "synth-hero-05")
    _answer_all_intake_questions_negative(db_session, low)
    _add_model_score(db_session, low, 0.1)
    _add_record(db_session, low, when=datetime.now(UTC) - timedelta(days=30))

    result = services.get_worklist(db_session)

    ids = [row.persona_id.value for row in result.rows]
    assert ids.index("synth-hero-01") < ids.index("synth-hero-05")
    rows_by_id = {row.persona_id.value: row for row in result.rows}
    assert rows_by_id["synth-hero-01"].tier == RiskTier.HIGH
    assert rows_by_id["synth-hero-05"].tier == RiskTier.LOW


def test_ac036_row_shows_tier_reason_and_reachable_history_months(db_session: Session) -> None:
    persona = _persona(db_session, "synth-hero-03")
    _answer_all_intake_questions_positive(db_session, persona)
    _add_model_score(db_session, persona, 0.9)
    now = datetime.now(UTC)
    _add_record(db_session, persona, when=now - timedelta(days=365))
    _add_record(db_session, persona, when=now)

    result = services.get_worklist(db_session)

    row = next(r for r in result.rows if r.persona_id.value == "synth-hero-03")
    assert row.tier == RiskTier.HIGH
    assert row.one_line_reason == "Meets ASAS criteria with strong inflammatory pattern"
    assert row.reachable_history_months == 12


def test_ac037_insufficient_history_is_never_shown_as_low(db_session: Session) -> None:
    persona = _persona(db_session, "synth-hero-04")
    # A fully positive intake and a high model score would otherwise score High, but
    # a reachable history shorter than 12 months must still win out as Insufficient
    # history (AC-037), never Low.
    _answer_all_intake_questions_positive(db_session, persona)
    _add_model_score(db_session, persona, 0.9)
    now = datetime.now(UTC)
    persona.records_reachable_from = now - timedelta(days=60)
    db_session.flush()
    _add_record(db_session, persona, when=now)

    result = services.get_worklist(db_session)

    row = next(r for r in result.rows if r.persona_id.value == "synth-hero-04")
    assert row.tier == RiskTier.INSUFFICIENT_HISTORY
    assert row.tier != RiskTier.LOW
    assert row.one_line_reason == "Reachable history too short to score confidently"


def test_ac036_a_persona_that_has_never_been_ingested_is_excluded(db_session: Session) -> None:
    result = services.get_worklist(db_session)

    ids = [row.persona_id.value for row in result.rows]
    assert "synth-hero-02" not in ids
