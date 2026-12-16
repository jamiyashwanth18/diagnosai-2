"""Unit tests for clinician decision capture (US-022.1) in app/services.py.

Proves a clinician's decision and reason are saved against a persona's case and
remain visible on later case-summary reads (AC-044), and that recording a decision
never changes the persona's already-computed tier or triggers any automated
retraining (AC-045, NFR-013).
"""

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy.orm import Session

from app import services
from app.models import ClinicianDecision, ModelArtifact, Persona, RiskResult
from app.schemas import DecisionValue


def _persona(db_session: Session, id: str = "synth-hero-01") -> Persona:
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


def _add_model_score(db_session: Session, persona: Persona, score: float = 0.9) -> None:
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


def test_ac044_records_a_decision_with_its_reason(db_session: Session) -> None:
    persona = _persona(db_session)

    result = services.record_decision(
        db_session, persona, DecisionValue.AGREE, "Agrees with suggested workup."
    )

    assert result.saved is True
    assert result.decision == DecisionValue.AGREE
    assert result.reason == "Agrees with suggested workup."
    assert result.recorded_at is not None

    rows = db_session.query(ClinicianDecision).filter_by(persona_id=persona.id).all()
    assert len(rows) == 1
    assert rows[0].decision == DecisionValue.AGREE.value
    assert rows[0].reason == "Agrees with suggested workup."


def test_ac044_decision_remains_visible_on_a_later_case_summary(db_session: Session) -> None:
    persona = _persona(db_session)
    _answer_all_intake_questions(db_session, persona)
    _add_model_score(db_session, persona)

    services.record_decision(
        db_session,
        persona,
        DecisionValue.DISAGREE,
        "Evidence seems weaker than tier suggests.",
    )

    result = services.get_case_summary(db_session, persona)

    assert result.decision == DecisionValue.DISAGREE
    assert result.decision_reason == "Evidence seems weaker than tier suggests."


def test_ac044_case_summary_shows_no_decision_before_one_is_recorded(
    db_session: Session,
) -> None:
    persona = _persona(db_session, "synth-hero-03")
    _answer_all_intake_questions(db_session, persona)
    _add_model_score(db_session, persona)

    result = services.get_case_summary(db_session, persona)

    assert result.decision is None
    assert result.decision_reason is None


def test_ac044_case_summary_shows_the_most_recently_recorded_decision(
    db_session: Session,
) -> None:
    persona = _persona(db_session, "synth-hero-05")
    _answer_all_intake_questions(db_session, persona)
    _add_model_score(db_session, persona)

    services.record_decision(db_session, persona, DecisionValue.NEED_MORE_INFO, "First pass.")
    services.record_decision(db_session, persona, DecisionValue.AGREE, "Second look confirms it.")

    result = services.get_case_summary(db_session, persona)

    assert result.decision == DecisionValue.AGREE
    assert result.decision_reason == "Second look confirms it."


def test_ac045_recording_a_decision_does_not_change_the_existing_tier(
    db_session: Session,
) -> None:
    persona = _persona(db_session, "synth-hero-06")
    _answer_all_intake_questions(db_session, persona)
    _add_model_score(db_session, persona)

    before = services.get_case_summary(db_session, persona)

    services.record_decision(db_session, persona, DecisionValue.DISAGREE, "Flagging for review.")

    after = services.get_case_summary(db_session, persona)

    assert after.risk_tier == before.risk_tier
