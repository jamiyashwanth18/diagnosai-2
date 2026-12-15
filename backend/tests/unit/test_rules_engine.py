"""Unit tests for the ASAS/SPARTAN rules engine (app/services.py, AC-016, AC-017).

Uses the personas the migrations seed, each already pointed at the bundle file
app/data/fhir_bundles/ ships for it: synth-hero-01 (chronic low back pain with onset
before 45 and an HLA-B27 positive observation), synth-hero-02 (back pain with onset
after 45, no ASAS flag, but a sacroiliitis MRI finding and a good NSAID response), and
synth-hero-03 (no ASAS/SPARTAN-relevant data at all).
"""

from sqlalchemy.orm import Session

from app import services
from app.models import Persona
from app.services import evaluate_criteria, get_criteria_results, get_timeline


def _persona(db_session: Session, persona_id: str) -> Persona:
    persona = db_session.get(Persona, persona_id)
    assert persona is not None, f"migrations should have seeded {persona_id}"
    return persona


def _ingest(db_session: Session, persona: Persona) -> None:
    """Scoring (AC-019) requires a trained model artifact before an ingest can run."""
    services.train_model(db_session, "v0.1")
    services.ingest_persona(db_session, persona)


def _by_key(results: list, key: str):
    return next(result for result in results if result.key == key)


def test_ac016_records_the_met_criterion_linked_to_its_timeline_entries(
    db_session: Session,
) -> None:
    persona = _persona(db_session, "synth-hero-01")
    _ingest(db_session, persona)

    entries = {entry.id: entry for entry in get_timeline(db_session, persona)}
    back_pain_entry = next(e for e in entries.values() if "back pain" in e.description.lower())
    asas_flag_entry = next(e for e in entries.values() if "hla-b27" in e.description.lower())

    results = get_criteria_results(db_session, persona)
    result = _by_key(results, "back_pain_before_45_with_asas_flag")

    assert result.met is True
    assert set(result.linked_entry_ids) == {back_pain_entry.id, asas_flag_entry.id}


def test_ac016_criterion_missing_when_back_pain_starts_after_45(db_session: Session) -> None:
    persona = _persona(db_session, "synth-hero-02")
    _ingest(db_session, persona)

    results = get_criteria_results(db_session, persona)
    result = _by_key(results, "back_pain_before_45_with_asas_flag")

    assert result.met is False
    assert result.linked_entry_ids == []


def test_ac016_sacroiliitis_and_spa_feature_criterion_met_with_correct_links(
    db_session: Session,
) -> None:
    persona = _persona(db_session, "synth-hero-02")
    _ingest(db_session, persona)

    entries = {entry.id: entry for entry in get_timeline(db_session, persona)}
    imaging_entry = next(e for e in entries.values() if "sacroiliitis" in e.description.lower())
    spa_feature_entry = next(
        e for e in entries.values() if "marked relief" in e.description.lower()
    )

    results = get_criteria_results(db_session, persona)
    result = _by_key(results, "sacroiliitis_on_imaging_with_spa_feature")

    assert result.met is True
    assert set(result.linked_entry_ids) == {imaging_entry.id, spa_feature_entry.id}


def test_ac017_every_defined_criterion_is_reported_when_all_are_missing(
    db_session: Session,
) -> None:
    persona = _persona(db_session, "synth-hero-03")
    _ingest(db_session, persona)

    results = get_criteria_results(db_session, persona)

    assert {key for key, _ in services.CRITERIA_DEFINITIONS} == {result.key for result in results}
    assert all(result.met is False for result in results)
    assert all(result.linked_entry_ids == [] for result in results)


def test_ac017_full_criteria_set_is_reported_even_before_the_persona_is_ingested(
    db_session: Session,
) -> None:
    persona = _persona(db_session, "synth-hero-03")

    results = get_criteria_results(db_session, persona)

    assert len(results) == len(services.CRITERIA_DEFINITIONS)
    assert all(result.met is False for result in results)


def test_ac017_case_summary_lists_a_genuine_mix_of_met_and_missing(db_session: Session) -> None:
    persona = _persona(db_session, "synth-hero-02")
    _ingest(db_session, persona)

    results = evaluate_criteria(db_session, persona)
    statuses = {result.met for result in results}

    assert True in statuses
    assert False in statuses
