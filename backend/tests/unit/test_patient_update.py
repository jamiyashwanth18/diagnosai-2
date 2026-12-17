"""Unit tests for the plain, non-alarming patient update (US-016) in app/services.py.

Proves GET /personas/{id}/patient-update builds a calm update once a post-workup
outcome has been recorded, with no risk score, risk tier or disease name anywhere
(AC-035, NFR-006).
"""

from sqlalchemy.orm import Session

from app import services
from app.models import Persona
from app.schemas import WorkupOutcomeValue


def _persona(db_session: Session, id: str = "synth-hero-01") -> Persona:
    return db_session.get(Persona, id)


def test_ac035_no_outcome_recorded_yet_shows_a_calm_placeholder(db_session: Session) -> None:
    persona = _persona(db_session)

    result = services.get_patient_update(db_session, persona)

    assert result.update_text
    lowered = result.update_text.lower()
    for word in ("tier", "score", "risk", "axspa"):
        assert word not in lowered


def test_ac035_a_recorded_negative_outcome_produces_a_plain_non_alarming_update(
    db_session: Session,
) -> None:
    persona = _persona(db_session)
    services.record_workup_outcome(
        db_session,
        persona,
        WorkupOutcomeValue.NEGATIVE,
        "HLA-B27 negative; CRP normal; MRI sacroiliac joints negative",
    )

    result = services.get_patient_update(db_session, persona)

    assert result.update_text
    lowered = result.update_text.lower()
    for word in ("tier", "score", "risk", "axspa"):
        assert word not in lowered


def test_ac035_the_update_reflects_the_most_recently_recorded_outcome(
    db_session: Session,
) -> None:
    persona = _persona(db_session)
    services.record_workup_outcome(db_session, persona, WorkupOutcomeValue.POSITIVE, None)
    services.record_workup_outcome(db_session, persona, WorkupOutcomeValue.NEGATIVE, None)

    result = services.get_patient_update(db_session, persona)

    assert (
        result.update_text == services._WORKUP_OUTCOME_PATIENT_UPDATE[WorkupOutcomeValue.NEGATIVE]
    )
