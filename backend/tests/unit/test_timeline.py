"""Unit tests for the timeline merge service (app/services.py).

Uses the personas the migrations seed: synth-hero-01 and synth-hero-03 (a FHIR bundle,
fully reachable), and synth-hero-02 (a FHIR bundle reachable only from 1 June 2022), so
these tests exercise the same data the integration tests poll against.
"""

from datetime import UTC, datetime

import pytest
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app import services
from app.models import Persona
from app.schemas import ProvenanceTag
from app.services import get_odyssey_replay, get_timeline


def _persona(db_session: Session, persona_id: str) -> Persona:
    persona = db_session.get(Persona, persona_id)
    assert persona is not None, f"migrations should have seeded {persona_id}"
    return persona


def _ingest(db_session: Session, persona: Persona) -> None:
    """Scoring (AC-019) requires a trained model artifact before an ingest can run."""
    services.train_model(db_session, "v0.1")
    services.ingest_persona(db_session, persona)


def test_ac006_every_entry_carries_exactly_one_provenance_tag(db_session: Session) -> None:
    persona = _persona(db_session, "synth-hero-01")
    _ingest(db_session, persona)

    entries = get_timeline(db_session, persona)

    assert entries
    for entry in entries:
        assert entry.provenance in (
            ProvenanceTag.RECORD,
            ProvenanceTag.INSURANCE_CLAIM,
            ProvenanceTag.YOU_TOLD_US,
        )


def test_ac006_entries_appear_in_date_order(db_session: Session) -> None:
    persona = _persona(db_session, "synth-hero-01")
    _ingest(db_session, persona)

    entries = get_timeline(db_session, persona)

    dates = [entry.date for entry in entries]
    assert dates == sorted(dates)


def test_ac006_record_and_claim_entries_get_their_own_tag(db_session: Session) -> None:
    persona = _persona(db_session, "synth-hero-03")
    _ingest(db_session, persona)

    entries = get_timeline(db_session, persona)

    assert any(entry.provenance == ProvenanceTag.RECORD for entry in entries)
    assert any(entry.provenance == ProvenanceTag.INSURANCE_CLAIM for entry in entries)


def test_ac007_every_entry_has_a_date_description_and_provenance(db_session: Session) -> None:
    persona = _persona(db_session, "synth-hero-01")
    _ingest(db_session, persona)

    entries = get_timeline(db_session, persona)

    assert entries
    for entry in entries:
        assert entry.date is not None
        assert entry.description
        assert entry.provenance is not None


def test_ac008_marks_the_gap_before_the_earliest_reachable_record(db_session: Session) -> None:
    persona = _persona(db_session, "synth-hero-02")
    _ingest(db_session, persona)

    entries = get_timeline(db_session, persona)

    gap_entries = [entry for entry in entries if entry.is_gap]
    assert len(gap_entries) == 1
    gap = gap_entries[0]
    assert gap.date == datetime(2022, 6, 1, tzinfo=UTC)

    other_dates = [entry.date for entry in entries if not entry.is_gap]
    assert all(gap.date <= date for date in other_dates)
    assert entries.index(gap) < entries.index(next(entry for entry in entries if not entry.is_gap))


def test_ac008_no_gap_entry_when_the_whole_history_is_reachable(db_session: Session) -> None:
    persona = _persona(db_session, "synth-hero-03")
    _ingest(db_session, persona)

    entries = get_timeline(db_session, persona)

    assert not any(entry.is_gap for entry in entries)


def test_ac015_completed_intake_answers_appear_on_the_timeline_tagged_you_told_us(
    db_session: Session,
) -> None:
    persona = _persona(db_session, "synth-hero-01")
    _ingest(db_session, persona)
    for question in services.INTAKE_QUESTIONS:
        services.save_intake_answer(db_session, persona, question.key, "Yes")

    result = services.submit_intake(db_session, persona)

    assert result.completed is True
    assert result.added_entries == len(services.INTAKE_QUESTIONS)
    entries = get_timeline(db_session, persona)
    you_told_us_entries = [
        entry for entry in entries if entry.provenance == ProvenanceTag.YOU_TOLD_US
    ]
    assert len(you_told_us_entries) == len(services.INTAKE_QUESTIONS)
    for entry in you_told_us_entries:
        assert entry.date is not None
        assert entry.description


def test_ac048_replay_shows_real_and_copilot_journeys_with_unconnected_facts(
    db_session: Session,
) -> None:
    persona = _persona(db_session, "synth-hero-03")
    _ingest(db_session, persona)

    replay = get_odyssey_replay(db_session, persona)

    assert replay.real_journey
    assert replay.copilot_journey
    # The copilot journey ends with its own flag entry, dated at the copilot's flag
    # date, earlier than the real journey's last entry.
    assert replay.copilot_journey[-1].date == datetime(2024, 3, 1, tzinfo=UTC)
    assert replay.unconnected_facts


def test_ac049_lead_time_is_the_gap_to_the_simulated_diagnosis_date(
    db_session: Session,
) -> None:
    persona = _persona(db_session, "synth-hero-03")
    _ingest(db_session, persona)

    replay = get_odyssey_replay(db_session, persona)

    assert replay.lead_time_days == 106


def test_ac049_lead_time_is_computed_per_persona_not_a_fixed_value(
    db_session: Session,
) -> None:
    persona = _persona(db_session, "synth-hero-05")
    _ingest(db_session, persona)

    replay = get_odyssey_replay(db_session, persona)

    assert replay.lead_time_days == 45


def test_replay_raises_persona_not_scored_before_the_persona_has_been_scored(
    db_session: Session,
) -> None:
    persona = _persona(db_session, "synth-hero-03")

    with pytest.raises(HTTPException) as exc_info:
        get_odyssey_replay(db_session, persona)

    assert exc_info.value.status_code == 400
