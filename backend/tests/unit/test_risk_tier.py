"""Unit tests for the combined risk tier (US-009) in app/services.py.

Proves the rules engine result and the model score are merged into a single risk
tier (AC-020), and that a look-alike patient whose rules fire positive but whose
imaging counter-evidence weighs against axSpA is never shown as High, with that
counter-evidence listed as evidence against (AC-021).
"""

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy.orm import Session

from app import services
from app.models import FhirResource, ImagingFinding, ModelArtifact, Persona, RiskResult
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


def _add_imaging_finding(
    db_session: Session, persona: Persona, *, report_id: str, findings: dict[str, bool]
) -> None:
    report = FhirResource(
        id=str(uuid4()),
        persona_id=persona.id,
        resource_type="DiagnosticReport",
        source=services.RECORD_SOURCE,
        synthetic=True,
        data={
            "resourceType": "DiagnosticReport",
            "id": report_id,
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
            findings=findings,
            llm_available=True,
            cited_text="Sacroiliac joint X-ray findings.",
        )
    )
    db_session.flush()


def test_ac020_a_single_combined_tier_is_shown_for_rules_and_model(db_session: Session) -> None:
    persona = _persona(db_session)
    _answer_all_intake_questions(db_session, persona)
    _add_model_score(db_session, persona, 0.9)

    result = services.get_case_summary(db_session, persona)

    assert result.risk_tier in (
        RiskTier.HIGH,
        RiskTier.MODERATE,
        RiskTier.LOW,
        RiskTier.INSUFFICIENT_HISTORY,
    )
    assert result.risk_tier == RiskTier.HIGH


def test_ac020_insufficient_history_when_intake_is_incomplete(db_session: Session) -> None:
    persona = _persona(db_session, "synth-hero-04")
    services.save_intake_answer(
        db_session, persona, "morning_stiffness_duration", "More than 60 minutes"
    )
    services.save_intake_answer(db_session, persona, "night_pain", "Yes")
    # The remaining intake questions are left unanswered.
    _add_model_score(db_session, persona, 0.9)

    result = services.get_case_summary(db_session, persona)

    assert result.risk_tier == RiskTier.INSUFFICIENT_HISTORY


def test_ac020_low_tier_when_rules_and_model_are_both_negative(db_session: Session) -> None:
    persona = _persona(db_session)
    _answer_all_intake_questions(db_session, persona)
    # Undo every supportive answer except one, so rules do not fire positive.
    services.save_intake_answer(db_session, persona, "night_pain", "No")
    services.save_intake_answer(db_session, persona, "exercise_response", "No")
    services.save_intake_answer(db_session, persona, "nsaid_response", "No relief")
    services.save_intake_answer(db_session, persona, "alternating_buttock_pain", "No")
    services.save_intake_answer(db_session, persona, "family_history", "No")
    _add_model_score(db_session, persona, 0.1)

    result = services.get_case_summary(db_session, persona)

    assert result.risk_tier == RiskTier.LOW


def test_ac021_lookalike_counter_evidence_is_never_shown_as_high(db_session: Session) -> None:
    persona = _persona(db_session)
    _answer_all_intake_questions(db_session, persona)
    _add_model_score(db_session, persona, 0.9)
    _add_imaging_finding(
        db_session,
        persona,
        report_id="DR-SI-01",
        findings={
            "sacroiliitis": False,
            "iliac_side_only_sclerosis": True,
            "erosions_present": False,
            "bone_marrow_edema": False,
        },
    )

    result = services.get_case_summary(db_session, persona)

    assert result.risk_tier != RiskTier.HIGH
    assert result.risk_tier == RiskTier.MODERATE


def test_ac021_counter_evidence_is_listed_with_its_report_source(db_session: Session) -> None:
    persona = _persona(db_session)
    _answer_all_intake_questions(db_session, persona)
    _add_model_score(db_session, persona, 0.9)
    _add_imaging_finding(
        db_session,
        persona,
        report_id="DR-SI-01",
        findings={
            "sacroiliitis": False,
            "iliac_side_only_sclerosis": True,
            "erosions_present": False,
            "bone_marrow_edema": False,
        },
    )

    result = services.get_case_summary(db_session, persona)

    assert result.evidence_against
    item = result.evidence_against[0]
    assert item.source == "DR-SI-01"
    assert "iliac-side-only sclerosis" in item.description
    assert "no erosions" in item.description


def test_ac021_positive_imaging_finding_is_listed_as_evidence_for(db_session: Session) -> None:
    persona = _persona(db_session)
    _answer_all_intake_questions(db_session, persona)
    _add_model_score(db_session, persona, 0.9)
    _add_imaging_finding(
        db_session,
        persona,
        report_id="synth-hero-03-diagnosticreport-1",
        findings={
            "sacroiliitis": True,
            "iliac_side_only_sclerosis": False,
            "erosions_present": True,
            "bone_marrow_edema": True,
        },
    )

    result = services.get_case_summary(db_session, persona)

    assert result.evidence_against == []
    assert any(item.source == "synth-hero-03-diagnosticreport-1" for item in result.evidence_for)
