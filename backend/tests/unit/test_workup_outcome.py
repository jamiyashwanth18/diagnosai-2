"""Unit tests for recording a post-workup outcome (US-023) in app/services.py.

Proves a negative outcome lowers the persona's combined risk tier (AC-046) and
that a plain, non-alarming update reflecting the outcome becomes available on the
patient side (AC-047).
"""

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy.orm import Session

from app import services
from app.models import FhirResource, ImagingFinding, ModelArtifact, Persona, RiskResult
from app.models import WorkupOutcome as WorkupOutcomeRow
from app.schemas import RiskTier, WorkupOutcomeValue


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


def _add_counter_evidence_imaging(db_session: Session, persona: Persona) -> None:
    """Imaging counter-evidence (AC-021) so the persona's tier starts at Moderate
    rather than High, leaving room to prove it is lowered further still.
    """
    report = FhirResource(
        id=str(uuid4()),
        persona_id=persona.id,
        resource_type="DiagnosticReport",
        source=services.RECORD_SOURCE,
        synthetic=True,
        data={
            "resourceType": "DiagnosticReport",
            "id": "DR-SI-01",
            "effectiveDateTime": "2023-08-01T12:00:00Z",
            "conclusion": "Sacroiliac joint X-ray findings.",
        },
    )
    db_session.add(report)
    db_session.flush()
    db_session.add(
        ImagingFinding(
            id=str(uuid4()),
            persona_id=persona.id,
            fhir_resource_id=report.id,
            findings={
                "sacroiliitis": False,
                "iliac_side_only_sclerosis": True,
                "erosions_present": False,
                "bone_marrow_edema": False,
            },
            llm_available=True,
            cited_text="Sacroiliac joint X-ray findings.",
        )
    )
    db_session.flush()


def _moderate_tier_persona(db_session: Session) -> Persona:
    persona = _persona(db_session)
    _answer_all_intake_questions(db_session, persona)
    _add_model_score(db_session, persona, 0.9)
    _add_counter_evidence_imaging(db_session, persona)
    # Sanity check the fixture actually starts at Moderate before each test acts on it.
    assert services.get_case_summary(db_session, persona).risk_tier == RiskTier.MODERATE
    return persona


def test_ac046_recording_a_negative_outcome_lowers_the_tier(db_session: Session) -> None:
    persona = _moderate_tier_persona(db_session)

    result = services.record_workup_outcome(
        db_session, persona, WorkupOutcomeValue.NEGATIVE, "HLA-B27 negative; CRP normal"
    )

    assert result.saved is True
    assert result.outcome == WorkupOutcomeValue.NEGATIVE
    assert result.risk_tier == RiskTier.LOW


def test_ac046_a_negative_outcome_is_persisted(db_session: Session) -> None:
    persona = _moderate_tier_persona(db_session)

    services.record_workup_outcome(
        db_session, persona, WorkupOutcomeValue.NEGATIVE, "MRI sacroiliac joints negative"
    )

    rows = db_session.query(WorkupOutcomeRow).filter_by(persona_id=persona.id).all()
    assert len(rows) == 1
    assert rows[0].outcome == WorkupOutcomeValue.NEGATIVE.value
    assert rows[0].details == "MRI sacroiliac joints negative"


def test_ac046_the_lowered_tier_still_shows_on_a_later_case_summary(db_session: Session) -> None:
    persona = _moderate_tier_persona(db_session)

    services.record_workup_outcome(db_session, persona, WorkupOutcomeValue.NEGATIVE, None)

    result = services.get_case_summary(db_session, persona)

    assert result.risk_tier == RiskTier.LOW


def test_ac046_tier_never_lowers_below_low(db_session: Session) -> None:
    persona = _persona(db_session, "synth-hero-06")
    _answer_all_intake_questions(db_session, persona)
    services.save_intake_answer(db_session, persona, "night_pain", "No")
    services.save_intake_answer(db_session, persona, "exercise_response", "No")
    services.save_intake_answer(db_session, persona, "nsaid_response", "No relief")
    services.save_intake_answer(db_session, persona, "alternating_buttock_pain", "No")
    services.save_intake_answer(db_session, persona, "family_history", "No")
    _add_model_score(db_session, persona, 0.1)
    assert services.get_case_summary(db_session, persona).risk_tier == RiskTier.LOW

    result = services.record_workup_outcome(db_session, persona, WorkupOutcomeValue.NEGATIVE, None)

    assert result.risk_tier == RiskTier.LOW


def test_ac046_a_positive_outcome_does_not_change_the_tier(db_session: Session) -> None:
    persona = _moderate_tier_persona(db_session)

    result = services.record_workup_outcome(db_session, persona, WorkupOutcomeValue.POSITIVE, None)

    assert result.risk_tier == RiskTier.MODERATE


def test_ac047_a_negative_outcome_produces_a_plain_non_alarming_update(
    db_session: Session,
) -> None:
    persona = _moderate_tier_persona(db_session)

    result = services.record_workup_outcome(db_session, persona, WorkupOutcomeValue.NEGATIVE, None)

    assert result.patient_update
    lowered = result.patient_update.lower()
    for word in ("tier", "score", "risk", "axspa"):
        assert word not in lowered


def test_ac047_the_update_is_available_on_the_patient_side_visit_prep(
    db_session: Session,
) -> None:
    persona = _moderate_tier_persona(db_session)

    outcome_result = services.record_workup_outcome(
        db_session, persona, WorkupOutcomeValue.NEGATIVE, None
    )

    visit_prep = services.get_visit_prep(db_session, persona)

    assert outcome_result.patient_update in visit_prep.timeline_story
