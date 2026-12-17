"""Unit tests for evidence linking and source drill-down (US-010) in app/services.py.

Proves that the top evidence items for and against axSpA are each listed, named to
their source timeline entry with a date (AC-022), and that every flag contributing to
the tier is traceable to a source record, claim or intake answer, with none missing one
(AC-023).
"""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app import services
from app.models import EvidenceItem as EvidenceItemRow
from app.models import FhirResource, ModelArtifact, Persona, RiskResult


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
    from app.models import ImagingFinding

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


def test_ac022_evidence_for_and_against_each_name_a_date_and_source(
    db_session: Session,
) -> None:
    persona = _persona(db_session)
    _answer_all_intake_questions(db_session, persona)
    _add_model_score(db_session, persona)
    _add_imaging_finding(
        db_session,
        persona,
        report_id="DR-SI-02",
        findings={
            "sacroiliitis": False,
            "iliac_side_only_sclerosis": True,
            "erosions_present": False,
            "bone_marrow_edema": False,
        },
    )

    result = services.get_case_summary(db_session, persona)

    assert result.evidence_for
    assert result.evidence_against
    for item in result.evidence_for + result.evidence_against:
        assert item.id
        assert item.date is not None
        assert item.source


def test_ac023_every_evidence_item_resolves_to_a_source_via_drill_down(
    db_session: Session,
) -> None:
    persona = _persona(db_session)
    _answer_all_intake_questions(db_session, persona)
    _add_model_score(db_session, persona)
    _add_imaging_finding(
        db_session,
        persona,
        report_id="DR-SI-03",
        findings={
            "sacroiliitis": False,
            "iliac_side_only_sclerosis": True,
            "erosions_present": False,
            "bone_marrow_edema": False,
        },
    )

    result = services.get_case_summary(db_session, persona)

    for item in result.evidence_for + result.evidence_against:
        source = services.get_evidence_source(db_session, persona, item.id)
        assert source.date == item.date
        assert source.description == item.source


def test_ac023_no_evidence_items_recorded_means_no_rows_in_the_table(
    db_session: Session,
) -> None:
    persona = _persona(db_session, "synth-hero-04")
    # No intake answered, no imaging findings: no evidence should be fabricated.
    _add_model_score(db_session, persona)

    result = services.get_case_summary(db_session, persona)

    assert result.evidence_for == []
    rows = db_session.query(EvidenceItemRow).filter_by(persona_id=persona.id).all()
    assert rows == []


def test_ac023_drill_down_for_an_unknown_evidence_id_is_rejected(
    db_session: Session,
) -> None:
    persona = _persona(db_session)
    _answer_all_intake_questions(db_session, persona)
    _add_model_score(db_session, persona)
    services.get_case_summary(db_session, persona)

    with pytest.raises(HTTPException) as exc_info:
        services.get_evidence_source(db_session, persona, "evidence-does-not-exist-123")

    assert exc_info.value.status_code == 404


def test_ac023_regenerating_the_case_summary_replaces_the_previous_evidence_rows(
    db_session: Session,
) -> None:
    persona = _persona(db_session)
    _answer_all_intake_questions(db_session, persona)
    _add_model_score(db_session, persona)

    first = services.get_case_summary(db_session, persona)
    first_ids = {item.id for item in first.evidence_for + first.evidence_against}

    second = services.get_case_summary(db_session, persona)
    second_ids = {item.id for item in second.evidence_for + second.evidence_against}

    rows = db_session.query(EvidenceItemRow).filter_by(persona_id=persona.id).all()
    assert {row.id for row in rows} == second_ids
    assert first_ids != second_ids


def test_ac053_uveitis_is_the_top_evidence_joined_to_the_intake_answer(
    db_session: Session,
) -> None:
    """synth-hero-04's back care is invisible in its claims; once intake is
    completed, scoring flags it with the uveitis Condition entry as the top
    evidence for axSpA, joined to the family-history intake answer naming it
    (AC-053).
    """
    persona = _persona(db_session, "synth-hero-04")
    services.train_model(db_session, "v0.1")
    services.ingest_persona(db_session, persona)
    services.save_intake_answer(
        db_session, persona, "morning_stiffness_duration", "More than 60 minutes"
    )
    services.save_intake_answer(db_session, persona, "night_pain", "Yes")
    services.save_intake_answer(db_session, persona, "exercise_response", "Yes")
    services.save_intake_answer(db_session, persona, "nsaid_response", "Marked relief")
    services.save_intake_answer(db_session, persona, "alternating_buttock_pain", "Yes")
    services.save_intake_answer(
        db_session, persona, "family_history", "Sibling diagnosed with uveitis"
    )
    services.save_intake_answer(db_session, persona, "body_map", "Lower back and both buttocks")
    _add_model_score(db_session, persona, 0.9)

    result = services.get_case_summary(db_session, persona)

    assert result.risk_tier != services.RiskTier.LOW
    assert result.evidence_for
    top = result.evidence_for[0]
    assert "uveitis" in top.description.lower()
    assert "family history" in top.description.lower()


def test_ac022_case_summary_rejected_before_scoring_when_intake_is_complete(
    db_session: Session,
) -> None:
    persona = _persona(db_session, "synth-hero-06")
    _answer_all_intake_questions(db_session, persona)
    # No model score added: scoring has not run yet.

    with pytest.raises(HTTPException) as exc_info:
        services.get_case_summary(db_session, persona)

    assert exc_info.value.status_code == 400
