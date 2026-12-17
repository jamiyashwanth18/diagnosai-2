"""Unit tests for model scoring applied to an ingested patient (app/services.py,
AC-019), and for the hosted-LLM imaging findings extraction, its no-key fallback and
evidence-against assembly (AC-026, AC-027, AC-028). Uses synth-hero-01, seeded with a
FHIR bundle by migration 0002, and synth-hero-03, seeded by migration 0002_add_claims.
"""

import pytest
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app import services
from app.integrations import anthropic
from app.models import FhirResource, ImagingFinding, Persona, RiskResult


def _persona(db_session: Session) -> Persona:
    persona = db_session.get(Persona, "synth-hero-01")
    assert persona is not None, "migration 0002 should have seeded synth-hero-01"
    return persona


def _persona_03(db_session: Session) -> Persona:
    persona = db_session.get(Persona, "synth-hero-03")
    assert persona is not None, "migration 0002_add_claims should have seeded synth-hero-03"
    return persona


def test_ac019_scoring_requires_a_trained_model(db_session: Session) -> None:
    persona = _persona(db_session)

    with pytest.raises(HTTPException) as excinfo:
        services.score_persona(db_session, persona)

    assert excinfo.value.status_code == 400


def test_ac019_ingest_fails_to_score_without_a_trained_model(db_session: Session) -> None:
    persona = _persona(db_session)

    with pytest.raises(HTTPException) as excinfo:
        services.ingest_persona(db_session, persona)

    assert excinfo.value.status_code == 400


def test_ac019_produces_a_score_for_the_ingested_patient(db_session: Session) -> None:
    persona = _persona(db_session)
    services.train_model(db_session, "v0.1")

    services.ingest_persona(db_session, persona)

    results = db_session.query(RiskResult).filter_by(persona_id=persona.id).all()
    assert len(results) == 1
    assert 0.0 <= results[0].model_score <= 1.0


def test_ac019_score_uses_the_most_recently_trained_artifact(db_session: Session) -> None:
    persona = _persona(db_session)
    services.train_model(db_session, "v0.1")
    latest = services.train_model(db_session, "v0.1")

    result = services.score_persona(db_session, persona)

    assert result.model_artifact_id == latest.artifact_id


def test_ac026_llm_interpretation_is_stored_linked_to_its_report_entry(
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    persona = _persona(db_session)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-llm-key")
    monkeypatch.setattr(
        anthropic,
        "interpret_imaging",
        lambda report_text: {
            "sacroiliitis": True,
            "iliac_side_only_sclerosis": False,
            "erosions_present": True,
            "bone_marrow_edema": True,
        },
    )
    services.train_model(db_session, "v0.1")

    services.ingest_persona(db_session, persona)

    report_ids = {
        row.id
        for row in db_session.query(FhirResource)
        .filter_by(persona_id=persona.id, resource_type="DiagnosticReport")
        .all()
    }
    rows = db_session.query(ImagingFinding).filter_by(persona_id=persona.id).all()
    assert len(rows) == len(report_ids) == 2
    assert all(row.llm_available for row in rows)
    assert {row.fhir_resource_id for row in rows} == report_ids
    assert all(row.findings["sacroiliitis"] is True for row in rows)
    assert all(row.cited_text for row in rows)


def test_ac027_scoring_completes_and_marks_the_missing_interpretation_with_no_llm_key(
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    persona = _persona_03(db_session)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    services.train_model(db_session, "v0.1")

    services.ingest_persona(db_session, persona)

    result = db_session.query(RiskResult).filter_by(persona_id=persona.id).first()
    assert result is not None, "scoring must still complete without a configured LLM key"

    rows = db_session.query(ImagingFinding).filter_by(persona_id=persona.id).all()
    assert rows, "the persona's radiology reports should still get a recorded row"
    assert all(not row.llm_available for row in rows)
    assert all(row.findings == {} for row in rows)
    assert services.missing_imaging_interpretation(db_session, persona) is True


def test_ac027_a_configured_key_reports_no_missing_interpretation(
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    persona = _persona_03(db_session)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-llm-key")
    monkeypatch.setattr(
        anthropic,
        "interpret_imaging",
        lambda report_text: {
            "sacroiliitis": False,
            "iliac_side_only_sclerosis": True,
            "erosions_present": False,
            "bone_marrow_edema": False,
        },
    )
    services.train_model(db_session, "v0.1")

    services.ingest_persona(db_session, persona)

    assert services.missing_imaging_interpretation(db_session, persona) is False


def test_ac028_iliac_side_only_sclerosis_with_no_erosions_weighs_against_axspa(
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    persona = _persona_03(db_session)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-llm-key")
    monkeypatch.setattr(
        anthropic,
        "interpret_imaging",
        lambda report_text: {
            "sacroiliitis": False,
            "iliac_side_only_sclerosis": True,
            "erosions_present": False,
            "bone_marrow_edema": False,
        },
    )
    services.train_model(db_session, "v0.1")

    services.ingest_persona(db_session, persona)

    evidence = services.imaging_evidence_against(db_session, persona)

    assert evidence
    assert all(e.provenance == services.ProvenanceTag.RECORD for e in evidence)
    assert any("iliac-side-only sclerosis" in e.description for e in evidence)


def test_ac028_erosions_present_does_not_weigh_against_axspa(
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    persona = _persona(db_session)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-llm-key")
    monkeypatch.setattr(
        anthropic,
        "interpret_imaging",
        lambda report_text: {
            "sacroiliitis": True,
            "iliac_side_only_sclerosis": False,
            "erosions_present": True,
            "bone_marrow_edema": True,
        },
    )
    services.train_model(db_session, "v0.1")

    services.ingest_persona(db_session, persona)

    evidence = services.imaging_evidence_against(db_session, persona)

    assert evidence == []
