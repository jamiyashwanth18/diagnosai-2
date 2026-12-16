"""Integration tests for the case-summary rules engine (US-007).

Proves that GET /personas/{id}/case-summary records the met ASAS/SPARTAN criteria linked
to the timeline entries that satisfied them, and lists every recognised criterion
explicitly as met or missing so none is silently omitted (AC-016, AC-017).

A few cases here (TC-035, TC-094, TC-096, TC-098) belong to other stories but were given
in the same reviewed sheet for this endpoint; they are written as their cases say.
"""

import json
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


def _ingest_persona(auth_client: TestClient, persona_id: str) -> None:
    """Train a model and ingest the persona's bundle, waiting for the job to settle."""
    train_response = auth_client.post("/model/train", json={"datasetVersion": "v0.1"})
    assert train_response.status_code == 200, train_response.text

    ingest_response = auth_client.post(f"/personas/{persona_id}/ingest")
    assert ingest_response.status_code == 200, ingest_response.text
    ingest_body = ingest_response.json()
    assert ingest_body["status"] == "queued"
    assert ingest_body["jobId"]

    _poll_ingest_summary_stable(auth_client, persona_id)


def _complete_full_intake(client: TestClient, auth_client: TestClient, persona_id: str) -> None:
    """Redeem a patient session and answer every symptom-pattern question, then submit."""
    redeem_response = client.post("/auth/redeem", json={"personaId": persona_id, "role": "patient"})
    assert redeem_response.status_code == 200, redeem_response.text
    assert redeem_response.json()["token"]

    answers = [
        ("morning_stiffness_duration", "More than 60 minutes"),
        ("night_pain", "Yes"),
        ("exercise_response", "Yes"),
        ("nsaid_response", "Marked relief"),
        ("alternating_buttock_pain", "Yes"),
        ("family_history", "Father has axSpA"),
        ("body_map", "Lower back and both buttocks"),
    ]
    for key, value in answers:
        answer_response = auth_client.put(
            f"/personas/{persona_id}/intake/{key}", json={"answerValue": value}
        )
        assert answer_response.status_code == 200, answer_response.text

    submit_response = auth_client.post(f"/personas/{persona_id}/intake/submit")
    assert submit_response.status_code == 200, submit_response.text


def test_tc100_met_asas_criteria_are_recorded_with_linked_timeline_entries(
    client: TestClient, auth_client: TestClient
) -> None:
    persona_id = "synth-hero-03"

    _ingest_persona(auth_client, persona_id)
    _complete_full_intake(client, auth_client, persona_id)

    response = auth_client.get(f"/personas/{persona_id}/case-summary")

    assert response.status_code == 200, response.text
    criteria = response.json()["criteria"]
    assert criteria

    for keyword in ("inflammatory", "nsaid", "family history"):
        matches = [c for c in criteria if keyword in c["name"].lower()]
        assert matches, f"no criterion named for {keyword!r} in {criteria}"
        for criterion in matches:
            assert criterion["status"] == "met", criterion
            assert criterion["linkedEntries"], criterion
            for entry in criterion["linkedEntries"]:
                assert entry["date"]
                assert entry["description"]

    missing = [c for c in criteria if c["status"] == "missing"]
    assert missing, criteria
    assert any(
        "imaging" in c["name"].lower() or "laborator" in c["name"].lower() for c in missing
    ), criteria

    # Post-condition: a repeat call returns the same met/missing split and links.
    repeat = auth_client.get(f"/personas/{persona_id}/case-summary")
    assert repeat.status_code == 200, repeat.text
    assert repeat.json()["criteria"] == criteria


def test_tc101_case_summary_rejected_for_a_persona_that_does_not_exist(
    auth_client: TestClient,
) -> None:
    response = auth_client.get("/personas/synth-hero-99/case-summary")

    assert response.status_code == 404


def test_tc103_case_summary_lists_the_full_recognised_criterion_set_each_with_a_status(
    client: TestClient, auth_client: TestClient
) -> None:
    persona_id = "synth-hero-03"

    _ingest_persona(auth_client, persona_id)
    _complete_full_intake(client, auth_client, persona_id)

    response = auth_client.get(f"/personas/{persona_id}/case-summary")

    assert response.status_code == 200, response.text
    criteria = response.json()["criteria"]
    assert criteria

    names = [criterion["name"] for criterion in criteria]
    assert len(names) == len(set(names)), names

    for criterion in criteria:
        assert criterion["name"]
        assert criterion["status"] in ("met", "missing"), criterion

    # Post-condition: the same full set of names and statuses comes back on a repeat call.
    repeat = auth_client.get(f"/personas/{persona_id}/case-summary")
    assert repeat.status_code == 200, repeat.text
    repeat_criteria = repeat.json()["criteria"]
    assert {c["name"]: c["status"] for c in repeat_criteria} == {
        c["name"]: c["status"] for c in criteria
    }


def test_tc104_case_summary_explicitly_shows_missing_criteria_for_a_partial_patient(
    client: TestClient, auth_client: TestClient
) -> None:
    persona_id = "synth-hero-04"

    redeem_response = client.post("/auth/redeem", json={"personaId": persona_id, "role": "patient"})
    assert redeem_response.status_code == 200, redeem_response.text
    assert redeem_response.json()["token"]

    answers = [
        ("morning_stiffness_duration", "More than 60 minutes"),
        ("night_pain", "Yes"),
        ("exercise_response", "Yes"),
        ("nsaid_response", "Marked relief"),
    ]
    for key, value in answers:
        answer_response = auth_client.put(
            f"/personas/{persona_id}/intake/{key}", json={"answerValue": value}
        )
        assert answer_response.status_code == 200, answer_response.text

    response = auth_client.get(f"/personas/{persona_id}/case-summary")

    assert response.status_code == 200, response.text
    criteria = response.json()["criteria"]
    assert criteria

    met_names = [c["name"].lower() for c in criteria if c["status"] == "met"]
    missing_names = [c["name"].lower() for c in criteria if c["status"] == "missing"]

    for keyword in ("morning stiffness", "night pain", "exercise", "nsaid"):
        assert any(keyword in name for name in met_names), (keyword, criteria)

    for keyword in ("alternating buttock", "family history"):
        assert any(keyword in name for name in missing_names), (keyword, criteria)
    assert any("imaging" in name or "body map" in name for name in missing_names), criteria

    # Post-condition: the same met/missing split comes back on a repeat request.
    repeat = auth_client.get(f"/personas/{persona_id}/case-summary")
    assert repeat.status_code == 200, repeat.text
    repeat_criteria = repeat.json()["criteria"]
    assert {c["name"]: c["status"] for c in repeat_criteria} == {
        c["name"]: c["status"] for c in criteria
    }


def test_tc035_ingested_patient_receives_a_model_score_that_feeds_the_combined_tier(
    auth_client: TestClient,
) -> None:
    persona_id = "synth-hero-01"

    _ingest_persona(auth_client, persona_id)

    response = auth_client.get(f"/personas/{persona_id}/case-summary")

    assert response.status_code == 200, response.text
    body = response.json()
    assert body.get("riskTier"), body


def test_tc129_every_flag_contributing_to_the_tier_has_a_traceable_source(
    client: TestClient, auth_client: TestClient
) -> None:
    persona_id = "synth-hero-03"

    _ingest_persona(auth_client, persona_id)
    _complete_full_intake(client, auth_client, persona_id)

    response = auth_client.get(f"/personas/{persona_id}/case-summary")

    assert response.status_code == 200, response.text
    body = response.json()
    assert body.get("riskTier")

    evidence_for = body.get("evidenceFor", [])
    evidence_against = body.get("evidenceAgainst", [])
    criteria = body.get("criteria", [])
    assert evidence_for, body
    assert evidence_against, body
    assert criteria, body

    for item in evidence_for + evidence_against:
        assert item.get("date"), item
        assert item.get("source"), item

    met_criteria = [c for c in criteria if c["status"] == "met"]
    assert met_criteria, criteria
    for criterion in met_criteria:
        assert criterion.get("linkedEntries"), criterion
        for entry in criterion["linkedEntries"]:
            assert entry.get("date"), entry
            assert entry.get("description"), entry


def test_tc094_llm_extracted_imaging_findings_stored_as_evidence(
    auth_client: TestClient,
) -> None:
    persona_id = "synth-hero-01"

    _ingest_persona(auth_client, persona_id)

    response = auth_client.get(f"/personas/{persona_id}/case-summary")

    assert response.status_code == 200, response.text
    body = response.json()
    evidence = body.get("evidenceFor", []) + body.get("evidenceAgainst", [])
    matching = [
        item
        for item in evidence
        if "DR-SI-01" in str(item.get("source", ""))
        and "sclerosis" in str(item.get("description", "")).lower()
    ]
    assert matching, body


def test_tc096_scoring_completes_with_missing_imaging_interpretation_reported(
    auth_client: TestClient,
) -> None:
    persona_id = "synth-hero-03"

    _ingest_persona(auth_client, persona_id)

    response = auth_client.get(f"/personas/{persona_id}/case-summary")

    assert response.status_code == 200, response.text
    body = response.json()
    assert body.get("riskTier"), body
    assert body.get("evidenceFor") or body.get("evidenceAgainst"), body

    text = json.dumps(body).lower()
    assert "imaging" in text and "missing" in text, body


def test_tc098_imaging_finding_against_axspa_appears_in_evidence_against_list(
    auth_client: TestClient,
) -> None:
    persona_id = "synth-hero-01"

    _ingest_persona(auth_client, persona_id)

    response = auth_client.get(f"/personas/{persona_id}/case-summary")

    assert response.status_code == 200, response.text
    body = response.json()
    evidence_against = body.get("evidenceAgainst", [])
    matching = [
        item
        for item in evidence_against
        if "DR-SI-01" in str(item.get("source", ""))
        and "sclerosis" in str(item.get("description", "")).lower()
    ]
    assert matching, body
