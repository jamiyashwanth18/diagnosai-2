"""Integration tests for the ASAS/SPARTAN rules engine (US-007).

Proves that GET /personas/{id}/case-summary records which ASAS/SPARTAN criteria are met,
links each met criterion to the timeline entries that satisfied it (AC-016), and always
lists the full set of criteria -- met and missing alike, none silently omitted (AC-017).

A few cases from the same test case sheet exercise the same endpoint for other stories'
acceptance criteria (model scoring, AC-019; imaging interpretation, AC-027/AC-028); they
are included here because they are the cases handed to this file and they call no
endpoint beyond this story's own GET /personas/{id}/case-summary.
"""

import time

from fastapi.testclient import TestClient

_POLL_INTERVAL_SECONDS = 2
_POLL_TIMEOUT_SECONDS = 30


def _poll_ingest_summary_stable(auth_client: TestClient, persona_id: str) -> dict:
    """Poll GET /personas/{id}/ingest-summary until two consecutive reads agree."""
    deadline = time.monotonic() + _POLL_TIMEOUT_SECONDS
    previous: dict | None = None
    while time.monotonic() < deadline:
        response = auth_client.get(f"/personas/{persona_id}/ingest-summary")
        assert response.status_code == 200, response.text
        current = response.json()
        if (
            previous is not None
            and current == previous
            and (current.get("recordCount") or current.get("claimCount"))
        ):
            return current
        previous = current
        time.sleep(_POLL_INTERVAL_SECONDS)
    assert previous is not None
    return previous


def _ingest(auth_client: TestClient, persona_id: str) -> dict:
    """Train a model (scoring requires one), ingest the persona, wait for it to finish."""
    train_response = auth_client.post("/model/train", json={"datasetVersion": "v0.1"})
    assert train_response.status_code == 200, train_response.text

    ingest_response = auth_client.post(f"/personas/{persona_id}/ingest")
    assert ingest_response.status_code == 200, ingest_response.text
    ingest_body = ingest_response.json()
    assert ingest_body["status"] == "queued"
    assert ingest_body["jobId"]

    return _poll_ingest_summary_stable(auth_client, persona_id)


def _find_entry(entries: list[dict], *keywords: str) -> dict:
    """The one timeline entry whose description contains every keyword, case-insensitive."""
    matches = [
        entry
        for entry in entries
        if all(keyword.lower() in entry.get("description", "").lower() for keyword in keywords)
    ]
    assert len(matches) == 1, (keywords, entries)
    return matches[0]


def _find_criterion(criteria: list[dict], keyword: str) -> dict:
    """The one criterion whose key or label contains the keyword, case-insensitive."""
    matches = [
        criterion
        for criterion in criteria
        if keyword.lower() in f"{criterion.get('key', '')} {criterion.get('label', '')}".lower()
    ]
    assert len(matches) == 1, (keyword, criteria)
    return matches[0]


def test_tc084_met_criterion_linked_to_its_source_timeline_entries(
    auth_client: TestClient,
) -> None:
    persona_id = "synth-hero-01"

    _ingest(auth_client, persona_id)

    timeline_response = auth_client.get(f"/personas/{persona_id}/timeline")
    assert timeline_response.status_code == 200, timeline_response.text
    entries = timeline_response.json()["entries"]
    assert entries

    back_pain_entry = _find_entry(entries, "chronic", "back pain")
    hla_entry = _find_entry(entries, "HLA-B27")
    assert back_pain_entry.get("id")
    assert back_pain_entry.get("date")
    assert hla_entry.get("id")
    assert hla_entry.get("date")

    summary_response = auth_client.get(f"/personas/{persona_id}/case-summary")
    assert summary_response.status_code == 200, summary_response.text
    criteria = summary_response.json()["criteria"]
    assert criteria

    age_flag_criterion = _find_criterion(criteria, "45")
    assert age_flag_criterion["met"] is True
    linked_ids = set(age_flag_criterion.get("linkedEntryIds", []))
    assert {back_pain_entry["id"], hla_entry["id"]} <= linked_ids

    # Post-condition: a later read is stable.
    repeat_response = auth_client.get(f"/personas/{persona_id}/case-summary")
    assert repeat_response.status_code == 200, repeat_response.text
    repeat_criterion = _find_criterion(repeat_response.json()["criteria"], "45")
    assert repeat_criterion["met"] is True
    assert set(repeat_criterion.get("linkedEntryIds", [])) == linked_ids


def test_tc086_case_summary_for_an_unknown_persona_is_rejected(
    auth_client: TestClient,
) -> None:
    response = auth_client.get("/personas/ghost-persona-99/case-summary")

    assert response.status_code == 404


def test_tc087_case_summary_lists_a_genuine_mix_of_met_and_missing_criteria(
    auth_client: TestClient,
) -> None:
    persona_id = "synth-hero-02"

    _ingest(auth_client, persona_id)

    timeline_response = auth_client.get(f"/personas/{persona_id}/timeline")
    assert timeline_response.status_code == 200, timeline_response.text
    entries = timeline_response.json()["entries"]
    assert entries

    back_pain_entry = _find_entry(entries, "back pain")
    mri_entry = _find_entry(entries, "sacroiliitis")
    nsaid_entry = _find_entry(entries, "NSAID")
    assert back_pain_entry.get("id")
    assert mri_entry.get("id")
    assert nsaid_entry.get("id")

    summary_response = auth_client.get(f"/personas/{persona_id}/case-summary")
    assert summary_response.status_code == 200, summary_response.text
    criteria = summary_response.json()["criteria"]
    assert len(criteria) >= 2

    imaging_criterion = _find_criterion(criteria, "sacroiliitis")
    assert imaging_criterion["met"] is True
    linked_ids = set(imaging_criterion.get("linkedEntryIds", []))
    assert {mri_entry["id"], nsaid_entry["id"]} <= linked_ids

    age_flag_criterion = _find_criterion(criteria, "45")
    assert age_flag_criterion["met"] is False

    for criterion in criteria:
        if criterion["key"] not in (imaging_criterion["key"],):
            assert criterion["met"] is False, criterion

    # Post-condition: a later read still shows the same full list and statuses.
    repeat_response = auth_client.get(f"/personas/{persona_id}/case-summary")
    assert repeat_response.status_code == 200, repeat_response.text
    repeat_criteria = repeat_response.json()["criteria"]
    assert len(repeat_criteria) == len(criteria)
    repeat_imaging = _find_criterion(repeat_criteria, "sacroiliitis")
    assert repeat_imaging["met"] is True
    assert set(repeat_imaging.get("linkedEntryIds", [])) == linked_ids


def test_tc089_case_summary_lists_all_criteria_as_missing_when_no_qualifying_data(
    auth_client: TestClient,
) -> None:
    persona_id = "synth-hero-03"

    _ingest(auth_client, persona_id)

    summary_response = auth_client.get(f"/personas/{persona_id}/case-summary")
    assert summary_response.status_code == 200, summary_response.text
    criteria = summary_response.json()["criteria"]
    assert criteria
    assert all(criterion["met"] is False for criterion in criteria), criteria

    # Post-condition: a later read keeps returning the same full list, all missing.
    repeat_response = auth_client.get(f"/personas/{persona_id}/case-summary")
    assert repeat_response.status_code == 200, repeat_response.text
    repeat_criteria = repeat_response.json()["criteria"]
    assert len(repeat_criteria) == len(criteria)
    assert all(criterion["met"] is False for criterion in repeat_criteria), repeat_criteria


def test_tc035_ingested_patient_receives_a_model_score_that_feeds_the_combined_tier(
    auth_client: TestClient,
) -> None:
    persona_id = "synth-hero-01"

    _ingest(auth_client, persona_id)

    summary_response = auth_client.get(f"/personas/{persona_id}/case-summary")
    assert summary_response.status_code == 200, summary_response.text
    body = summary_response.json()

    assert body.get("riskTier")


def test_tc076_scoring_completes_and_reports_missing_imaging_interpretation(
    auth_client: TestClient, monkeypatch
) -> None:
    persona_id = "synth-hero-03"
    monkeypatch.delenv("LLM_API_KEY", raising=False)

    _ingest(auth_client, persona_id)

    summary_response = auth_client.get(f"/personas/{persona_id}/case-summary")
    assert summary_response.status_code == 200, summary_response.text
    body = summary_response.json()

    assert body.get("riskTier")

    missing_signals = body.get("missingSignals", [])
    missing_text = " ".join(str(signal) for signal in missing_signals).lower()
    assert "imaging" in missing_text, body

    evidence_against = body.get("evidenceAgainst", [])
    against_text = " ".join(
        f"{item.get('description', '')} {item.get('source', '')}" for item in evidence_against
    ).lower()
    assert "imaging interpretation" not in against_text, body

    # Post-condition: a later read is stable.
    repeat_response = auth_client.get(f"/personas/{persona_id}/case-summary")
    assert repeat_response.status_code == 200, repeat_response.text
    repeat_body = repeat_response.json()
    assert repeat_body.get("riskTier")
    repeat_missing_text = " ".join(
        str(signal) for signal in repeat_body.get("missingSignals", [])
    ).lower()
    assert "imaging" in repeat_missing_text, repeat_body


def test_tc078_findings_weighing_against_axspa_appear_in_the_evidence_against_list(
    auth_client: TestClient, monkeypatch
) -> None:
    persona_id = "synth-hero-02"
    demo_llm_key = "sk-llm-demo-0012"
    monkeypatch.setenv("ANTHROPIC_API_KEY", demo_llm_key)

    _ingest(auth_client, persona_id)

    summary_response = auth_client.get(f"/personas/{persona_id}/case-summary")
    assert summary_response.status_code == 200, summary_response.text
    body = summary_response.json()

    evidence_against = body.get("evidenceAgainst", [])
    matching = [
        item
        for item in evidence_against
        if "iliac-side-only sclerosis" in item.get("description", "").lower()
        and "no erosions" in item.get("description", "").lower()
        and str(item.get("date", "")).startswith("2024-04-02")
    ]
    assert matching, evidence_against

    # Post-condition: the item remains on a later read.
    repeat_response = auth_client.get(f"/personas/{persona_id}/case-summary")
    assert repeat_response.status_code == 200, repeat_response.text
    repeat_against = repeat_response.json().get("evidenceAgainst", [])
    repeat_matching = [
        item
        for item in repeat_against
        if "iliac-side-only sclerosis" in item.get("description", "").lower()
        and str(item.get("date", "")).startswith("2024-04-02")
    ]
    assert repeat_matching, repeat_against
