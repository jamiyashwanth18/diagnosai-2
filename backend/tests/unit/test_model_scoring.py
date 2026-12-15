"""Unit tests for model scoring applied to an ingested patient (app/services.py,
AC-019). Uses synth-hero-01, seeded with a FHIR bundle by migration 0002.
"""

import pytest
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app import services
from app.models import Persona, RiskResult


def _persona(db_session: Session) -> Persona:
    persona = db_session.get(Persona, "synth-hero-01")
    assert persona is not None, "migration 0002 should have seeded synth-hero-01"
    return persona


def test_ac019_scoring_requires_a_trained_model(db_session: Session) -> None:
    persona = _persona(db_session)

    with pytest.raises(HTTPException) as excinfo:
        services.score_persona(db_session, persona)

    assert excinfo.value.status_code == 400


def test_ac019_ingest_fails_to_score_without_a_trained_model(
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    persona = _persona(db_session)

    with pytest.raises(HTTPException) as excinfo:
        services.ingest_persona(db_session, persona)

    assert excinfo.value.status_code == 400


def test_ac019_produces_a_score_for_the_ingested_patient(
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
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
