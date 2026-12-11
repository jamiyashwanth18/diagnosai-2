"""Unit tests for the persona-pick listing in app/services.py."""

from sqlalchemy.orm import Session

from app import services
from app.schemas import PersonaRead


def test_ac058_lists_the_six_synthetic_personas(db_session: Session) -> None:
    personas = services.list_personas(db_session)

    ids = {persona.id.value for persona in personas}
    assert ids == {f"synth-hero-{n:02d}" for n in range(1, 7)}
    assert all(persona.is_synthetic for persona in personas)


def test_ac059_persona_entries_have_no_payment_fields() -> None:
    assert set(PersonaRead.model_fields.keys()) == {
        "id",
        "cohort_code",
        "display_name",
        "is_synthetic",
    }
