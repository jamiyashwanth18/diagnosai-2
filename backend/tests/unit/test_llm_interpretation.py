"""Unit tests for hosted-LLM radiology report interpretation (app/services.py,
app/llm.py; AC-026, AC-027, AC-028). synth-hero-01's bundle carries a radiology
report that supports axSpA; synth-hero-03's carries one that weighs against it
(iliac-side-only sclerosis, no erosions) -- both seeded by earlier migrations.
"""

import pytest
from sqlalchemy.orm import Session

from app import llm, services
from app.models import ImagingFinding, Persona, RiskResult
from app.schemas import ImagingEvidenceDirection


def _persona(db_session: Session, persona_id: str) -> Persona:
    persona = db_session.get(Persona, persona_id)
    assert persona is not None, f"migration should have seeded {persona_id}"
    return persona


def _fake_interpretation(**overrides: object) -> llm.ImagingInterpretation:
    defaults: dict[str, object] = {
        "sclerosis_pattern": "bilateral",
        "erosions_present": True,
        "bone_marrow_edema": True,
        "weighs_against_axspa": False,
        "summary": "Bilateral sclerosis with erosions and bone marrow edema.",
    }
    defaults.update(overrides)
    return llm.ImagingInterpretation(**defaults)  # type: ignore[arg-type]


def test_ac026_stores_extracted_imaging_findings_linked_to_the_report_entry(
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "configured")
    monkeypatch.setattr(llm, "interpret_report_text", lambda report_text: _fake_interpretation())
    persona = _persona(db_session, "synth-hero-01")
    services.ingest_persona_bundle(db_session, persona)

    services.interpret_imaging(db_session, persona)

    findings = db_session.query(ImagingFinding).filter_by(persona_id=persona.id).all()
    assert len(findings) == 1
    finding = findings[0]
    assert finding.llm_available is True
    assert finding.report_resource_id
    assert finding.findings["erosions_present"] is True
    assert finding.findings["bone_marrow_edema"] is True
    assert finding.cited_text


def test_ac027_missing_api_key_still_completes_scoring_and_reports_it(
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    persona = _persona(db_session, "synth-hero-01")
    services.train_model(db_session, "v0.1")

    services.ingest_persona(db_session, persona)

    results = db_session.query(RiskResult).filter_by(persona_id=persona.id).all()
    assert len(results) == 1

    findings = db_session.query(ImagingFinding).filter_by(persona_id=persona.id).all()
    assert len(findings) == 1
    assert findings[0].llm_available is False
    assert findings[0].findings == {}

    evidence = services.get_imaging_evidence(db_session, persona)
    assert len(evidence) == 1
    assert evidence[0].llm_available is False
    assert evidence[0].direction is None
    assert (
        "not" in evidence[0].summary.lower()
        or "missing" in evidence[0].summary.lower()
        or ("no hosted llm" in evidence[0].summary.lower())
    )


def test_ac028_findings_weighing_against_axspa_appear_in_evidence_against(
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "configured")
    monkeypatch.setattr(
        llm,
        "interpret_report_text",
        lambda report_text: _fake_interpretation(
            sclerosis_pattern="iliac_side_only",
            erosions_present=False,
            bone_marrow_edema=False,
            weighs_against_axspa=True,
            summary="Iliac-side-only sclerosis with no erosions.",
        ),
    )
    persona = _persona(db_session, "synth-hero-03")
    services.ingest_persona_bundle(db_session, persona)

    services.interpret_imaging(db_session, persona)

    evidence = services.get_imaging_evidence(db_session, persona)
    assert len(evidence) == 1
    assert evidence[0].llm_available is True
    assert evidence[0].direction == ImagingEvidenceDirection.AGAINST


def test_ac026_already_interpreted_reports_are_not_reinterpreted(
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "configured")
    calls = {"count": 0}

    def _counting_interpret(report_text: str) -> llm.ImagingInterpretation:
        calls["count"] += 1
        return _fake_interpretation()

    monkeypatch.setattr(llm, "interpret_report_text", _counting_interpret)
    persona = _persona(db_session, "synth-hero-01")
    services.ingest_persona_bundle(db_session, persona)

    services.interpret_imaging(db_session, persona)
    services.interpret_imaging(db_session, persona)

    assert calls["count"] == 1
    assert db_session.query(ImagingFinding).filter_by(persona_id=persona.id).count() == 1
