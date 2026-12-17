"""Unit tests for the ASAS/SPARTAN rules engine (US-007) in app/services.py."""

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy.orm import Session

from app import services
from app.models import CriteriaResult, ModelArtifact, Persona, RiskResult
from app.schemas import CriterionStatus, RiskTier


def _persona(db_session: Session, id: str = "synth-hero-03") -> Persona:
    return db_session.get(Persona, id)


def _add_model_score(db_session: Session, persona: Persona, score: float = 0.5) -> None:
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


def _answer_all_asas_supportive(db_session: Session, persona: Persona) -> None:
    services.save_intake_answer(
        db_session, persona, "morning_stiffness_duration", "More than 60 minutes"
    )
    services.save_intake_answer(db_session, persona, "night_pain", "Yes")
    services.save_intake_answer(db_session, persona, "exercise_response", "Yes")
    services.save_intake_answer(db_session, persona, "nsaid_response", "Marked relief")
    services.save_intake_answer(db_session, persona, "alternating_buttock_pain", "Yes")
    services.save_intake_answer(db_session, persona, "family_history", "Father has axSpA")
    services.save_intake_answer(db_session, persona, "body_map", "Lower back and both buttocks")


def test_ac016_met_criteria_are_recorded_linked_to_their_timeline_entries(
    db_session: Session,
) -> None:
    persona = _persona(db_session)
    _answer_all_asas_supportive(db_session, persona)

    criteria = services.evaluate_criteria(db_session, persona)

    by_name = {c.name: c for c in criteria}
    for name in (
        services.INFLAMMATORY_BACK_PAIN_PATTERN,
        services.NSAID_RESPONSE,
        services.FAMILY_HISTORY,
        services.ALTERNATING_BUTTOCK_PAIN,
    ):
        assert by_name[name].status == CriterionStatus.MET
        assert by_name[name].linked_entries
        for entry in by_name[name].linked_entries:
            assert entry.description
            assert entry.date is not None


def test_ac016_criteria_results_are_persisted(db_session: Session) -> None:
    persona = _persona(db_session)
    _answer_all_asas_supportive(db_session, persona)

    services.evaluate_criteria(db_session, persona)

    rows = db_session.query(CriteriaResult).filter_by(persona_id=persona.id).all()
    assert {row.criterion_name for row in rows} == set(services.CRITERIA_NAMES)
    met_row = next(r for r in rows if r.criterion_name == services.NSAID_RESPONSE)
    assert met_row.status == "met"
    assert met_row.linked_entries


def test_ac017_the_full_recognised_set_always_appears_with_an_explicit_status(
    db_session: Session,
) -> None:
    persona = _persona(db_session)
    # No intake answers at all: every criterion must still appear, all missing.

    criteria = services.evaluate_criteria(db_session, persona)

    assert {c.name for c in criteria} == set(services.CRITERIA_NAMES)
    assert all(c.status == CriterionStatus.MISSING for c in criteria)
    assert all(c.linked_entries == [] for c in criteria)


def test_ac017_imaging_and_laboratory_criteria_are_explicitly_missing(
    db_session: Session,
) -> None:
    persona = _persona(db_session)
    _answer_all_asas_supportive(db_session, persona)

    criteria = services.evaluate_criteria(db_session, persona)

    by_name = {c.name: c for c in criteria}
    assert by_name[services.IMAGING_EVIDENCE].status == CriterionStatus.MISSING
    assert by_name[services.LABORATORY_EVIDENCE].status == CriterionStatus.MISSING


def test_ac017_partially_answered_intake_leaves_some_criteria_explicitly_missing(
    db_session: Session,
) -> None:
    persona = _persona(db_session, "synth-hero-04")
    services.save_intake_answer(
        db_session, persona, "morning_stiffness_duration", "More than 60 minutes"
    )
    services.save_intake_answer(db_session, persona, "night_pain", "Yes")
    services.save_intake_answer(db_session, persona, "exercise_response", "Yes")
    services.save_intake_answer(db_session, persona, "nsaid_response", "Marked relief")
    # alternating_buttock_pain, family_history and body_map are left unanswered.

    criteria = services.evaluate_criteria(db_session, persona)

    by_name = {c.name: c for c in criteria}
    assert by_name[services.INFLAMMATORY_BACK_PAIN_PATTERN].status == CriterionStatus.MET
    assert by_name[services.NSAID_RESPONSE].status == CriterionStatus.MET
    assert by_name[services.ALTERNATING_BUTTOCK_PAIN].status == CriterionStatus.MISSING
    assert by_name[services.FAMILY_HISTORY].status == CriterionStatus.MISSING


def test_ac016_a_no_answer_to_family_history_does_not_count_as_met(
    db_session: Session,
) -> None:
    persona = _persona(db_session)
    services.save_intake_answer(db_session, persona, "family_history", "No")

    criteria = services.evaluate_criteria(db_session, persona)

    by_name = {c.name: c for c in criteria}
    assert by_name[services.FAMILY_HISTORY].status == CriterionStatus.MISSING


def test_ac016_repeated_evaluation_returns_the_same_met_and_missing_split(
    db_session: Session,
) -> None:
    persona = _persona(db_session)
    _answer_all_asas_supportive(db_session, persona)

    first = services.evaluate_criteria(db_session, persona)
    second = services.evaluate_criteria(db_session, persona)

    first_by_name = {c.name: c.status for c in first}
    second_by_name = {c.name: c.status for c in second}
    assert first_by_name == second_by_name
    rows = db_session.query(CriteriaResult).filter_by(persona_id=persona.id).all()
    assert len(rows) == len(services.CRITERIA_NAMES)


def test_ac017_get_case_summary_returns_every_recognised_criterion(
    db_session: Session,
) -> None:
    persona = _persona(db_session)
    _add_model_score(db_session, persona)

    result = services.get_case_summary(db_session, persona)

    assert {c.name for c in result.criteria} == set(services.CRITERIA_NAMES)


def test_ac024_sparse_reachable_history_is_insufficient_never_low(db_session: Session) -> None:
    # synth-hero-06 (0016_synth_hero_06_sparse_history) has a reachable history that
    # spans only ten months, 1 January 2024 to 31 October 2024.
    persona = _persona(db_session, "synth-hero-06")
    services.ingest_persona_bundle(db_session, persona)
    _answer_all_asas_supportive(db_session, persona)
    _add_model_score(db_session, persona)

    result = services.get_case_summary(db_session, persona)

    assert result.risk_tier == RiskTier.INSUFFICIENT_HISTORY
    assert result.risk_tier != RiskTier.LOW


def test_ac024_a_persona_with_no_reachable_history_cutoff_is_not_insufficient(
    db_session: Session,
) -> None:
    # synth-hero-01 carries no records_reachable_from: its whole history is reachable,
    # so it is never flagged as sparse by this measure.
    persona = _persona(db_session, "synth-hero-01")
    services.ingest_persona_bundle(db_session, persona)
    _answer_all_asas_supportive(db_session, persona)
    _add_model_score(db_session, persona)

    result = services.get_case_summary(db_session, persona)

    assert result.risk_tier != RiskTier.INSUFFICIENT_HISTORY


def test_ac025_what_we_need_names_the_intake_and_the_missing_older_records(
    db_session: Session,
) -> None:
    persona = _persona(db_session, "synth-hero-06")
    services.ingest_persona_bundle(db_session, persona)
    # Intake is left incomplete, as well as the history being sparse.

    result = services.get_case_summary(db_session, persona)

    assert result.risk_tier == RiskTier.INSUFFICIENT_HISTORY
    needs = " ".join(result.what_we_need).lower()
    assert "intake" in needs
    assert "january 2024" in needs


def test_ac025_what_we_need_is_empty_for_any_other_tier(db_session: Session) -> None:
    persona = _persona(db_session)
    _answer_all_asas_supportive(db_session, persona)
    _add_model_score(db_session, persona)

    result = services.get_case_summary(db_session, persona)

    assert result.risk_tier != RiskTier.INSUFFICIENT_HISTORY
    assert result.what_we_need == []


def test_ac041_fibromyalgia_label_surfaced_with_an_explanatory_note(db_session: Session) -> None:
    # synth-hero-03's bundle carries a Fibromyalgia Condition entry alongside an
    # Enthesitis one and a marked NSAID response.
    persona = _persona(db_session, "synth-hero-03")
    services.ingest_persona_bundle(db_session, persona)
    _answer_all_asas_supportive(db_session, persona)
    _add_model_score(db_session, persona)

    result = services.get_case_summary(db_session, persona)

    labels = {label.label: label.note for label in result.conflicting_labels}
    assert "Fibromyalgia" in labels
    assert labels["Fibromyalgia"]


def test_ac041_no_conflicting_label_is_invented_when_none_is_recorded(
    db_session: Session,
) -> None:
    # synth-hero-01's bundle carries no fibromyalgia or other conflicting label.
    persona = _persona(db_session, "synth-hero-01")
    services.ingest_persona_bundle(db_session, persona)
    _answer_all_asas_supportive(db_session, persona)
    _add_model_score(db_session, persona)

    result = services.get_case_summary(db_session, persona)

    assert result.conflicting_labels == []


def test_ac041_repeated_evaluation_returns_the_same_conflicting_labels(
    db_session: Session,
) -> None:
    persona = _persona(db_session, "synth-hero-03")
    services.ingest_persona_bundle(db_session, persona)
    _answer_all_asas_supportive(db_session, persona)
    _add_model_score(db_session, persona)

    first = services.get_case_summary(db_session, persona)
    second = services.get_case_summary(db_session, persona)

    assert first.conflicting_labels == second.conflicting_labels


def test_ac050_strong_signal_persona_is_flagged_high_with_a_full_suggested_workup(
    db_session: Session,
) -> None:
    """synth-hero-01's own supplied bundle (rich records, no counter-evidence) plus a
    fully positive intake and a strong model score flags it High, with the full
    suggested workup shown (AC-050).
    """
    persona = _persona(db_session, "synth-hero-01")
    services.ingest_persona_bundle(db_session, persona)
    _answer_all_asas_supportive(db_session, persona)
    _add_model_score(db_session, persona, 0.9)

    result = services.get_case_summary(db_session, persona)

    assert result.risk_tier == RiskTier.HIGH
    assert {item.item for item in result.suggested_workup} == {
        "CRP",
        "ESR",
        "HLA-B27",
        "SI-joint MRI",
        "Rheumatology referral",
    }


def test_ac052_osteitis_condensans_ilii_is_named_as_the_alternative(
    db_session: Session, monkeypatch
) -> None:
    """synth-hero-03's own radiology reports read as iliac-side-only sclerosis with
    no erosions, favoring osteitis condensans ilii over sacroiliitis; the case
    summary never flags it High and names the alternative explicitly (AC-052).
    """
    persona = _persona(db_session, "synth-hero-03")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-llm-key")
    monkeypatch.setattr(
        services.anthropic,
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
    _answer_all_asas_supportive(db_session, persona)
    _add_model_score(db_session, persona, 0.9)

    result = services.get_case_summary(db_session, persona)

    assert result.risk_tier != RiskTier.HIGH
    assert result.evidence_for
    assert result.evidence_against
    assert any("osteitis condensans ilii" in item.description for item in result.evidence_against)


def test_ac051_atypical_persona_scores_moderate_or_high_with_conflicting_labels_named(
    db_session: Session,
) -> None:
    """synth-hero-02 carries a Fibromyalgia Condition and a claims line coded F41.9
    (Anxiety disorder); scoring names both as conflicting labels alongside a
    Moderate-or-High tier (AC-051).
    """
    persona = _persona(db_session, "synth-hero-02")
    services.train_model(db_session, "v0.1")
    services.ingest_persona(db_session, persona)
    _answer_all_asas_supportive(db_session, persona)
    _add_model_score(db_session, persona, 0.9)

    result = services.get_case_summary(db_session, persona)

    assert result.risk_tier in (RiskTier.MODERATE, RiskTier.HIGH)
    labels = {label.label: label.note for label in result.conflicting_labels}
    assert labels.get("Fibromyalgia")
    assert (
        "enthesitis" in labels["Fibromyalgia"].lower() or "nsaid" in labels["Fibromyalgia"].lower()
    )
    assert any("anxiety" in label.lower() for label in labels)


def test_ac055_fibromyalgia_lookalike_scores_at_most_moderate_with_lab_and_nsaid_counter_evidence(
    db_session: Session,
) -> None:
    """synth-hero-05 carries a normal CRP and a negative HLA-B27 result, and reports
    no noticeable NSAID improvement; scoring never flags it High and lists all three
    as counter-evidence (AC-055).
    """
    persona = _persona(db_session, "synth-hero-05")
    _answer_all_asas_supportive(db_session, persona)
    services.save_intake_answer(db_session, persona, "nsaid_response", "No noticeable improvement")
    _add_model_score(db_session, persona, 0.9)

    result = services.get_case_summary(db_session, persona)

    assert result.risk_tier != RiskTier.HIGH
    descriptions = " ".join(item.description for item in result.evidence_against).lower()
    assert "crp" in descriptions
    assert "hla-b27" in descriptions
    assert "nsaid" in descriptions
