"""Unit tests for the suggested workup (US-021) in app/services.py.

Proves a scored patient who is not in the Insufficient history state gets a
suggested workup list with reasoning for each item (AC-042), that the list is
empty for a patient in the Insufficient history state, and that every item is
advisory only, with no order, scheduling or billing data attached (AC-043).
"""

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy.orm import Session

from app import services
from app.models import ModelArtifact, Persona, RiskResult
from app.schemas import RiskTier


def _persona(db_session: Session, id: str = "synth-hero-03") -> Persona:
    return db_session.get(Persona, id)


def _answer_all_intake_questions(db_session: Session, persona: Persona) -> None:
    services.save_intake_answer(
        db_session, persona, "morning_stiffness_duration", "More than 60 minutes"
    )
    services.save_intake_answer(db_session, persona, "night_pain", "Yes")
    services.save_intake_answer(db_session, persona, "exercise_response", "Yes")
    services.save_intake_answer(db_session, persona, "nsaid_response", "Marked relief")
    services.save_intake_answer(db_session, persona, "alternating_buttock_pain", "Yes")
    services.save_intake_answer(db_session, persona, "family_history", "Father has axSpA")
    services.save_intake_answer(db_session, persona, "body_map", "Lower back and both buttocks")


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


def test_ac042_scored_patient_gets_a_suggested_workup_with_reasoning(
    db_session: Session,
) -> None:
    persona = _persona(db_session)
    _answer_all_intake_questions(db_session, persona)
    _add_model_score(db_session, persona, 0.9)

    result = services.get_case_summary(db_session, persona)

    assert result.risk_tier != RiskTier.INSUFFICIENT_HISTORY
    assert len(result.suggested_workup) > 1
    for workup_item in result.suggested_workup:
        assert workup_item.item
        assert workup_item.reasoning


def test_ac042_insufficient_history_patient_gets_no_suggested_workup(
    db_session: Session,
) -> None:
    persona = _persona(db_session, "synth-hero-04")
    services.save_intake_answer(
        db_session, persona, "morning_stiffness_duration", "More than 60 minutes"
    )
    services.save_intake_answer(db_session, persona, "night_pain", "Yes")
    # The remaining intake questions are left unanswered, so this persona stays
    # Insufficient history.
    _add_model_score(db_session, persona, 0.9)

    result = services.get_case_summary(db_session, persona)

    assert result.risk_tier == RiskTier.INSUFFICIENT_HISTORY
    assert result.suggested_workup == []


def test_ac043_suggested_workup_items_carry_only_a_name_and_reasoning(
    db_session: Session,
) -> None:
    persona = _persona(db_session)
    _answer_all_intake_questions(db_session, persona)
    _add_model_score(db_session, persona, 0.9)

    result = services.get_case_summary(db_session, persona)

    for workup_item in result.suggested_workup:
        fields = type(workup_item).model_fields
        assert set(fields) == {"item", "reasoning"}


def test_ac042_rheumatology_referral_is_always_suggested_when_scored(
    db_session: Session,
) -> None:
    persona = _persona(db_session)
    _answer_all_intake_questions(db_session, persona)
    _add_model_score(db_session, persona, 0.1)

    result = services.get_case_summary(db_session, persona)

    assert any(item.item == "Rheumatology referral" for item in result.suggested_workup)
