"""Integration tests for the clinician case summary (US-018).

Proves that GET /personas/{id}/case-summary returns the risk tier, the top evidence for
and against axSpA and the ASAS/SPARTAN criteria met or missing for a scored persona
(AC-038), that every evidence item names its date and source (AC-039), and that the
endpoint is guarded: an unknown persona is rejected with 404, a request with no session
is rejected with 401, and a persona that has not yet been scored is rejected with 400.
"""

import time

from fastapi.testclient import TestClient

_POLL_INTERVAL_SECONDS = 2
_POLL_TIMEOUT_SECONDS = 30

_CRITERIA_NAMES = (
    "inflammatory",
    "nsaid",
    "family history",
    "alternating buttock",
    "imaging",
    "laborator",
)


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


def test_tc146_case_summary_returns_tier_evidence_and_criteria_for_a_scored_patient(
    client: TestClient, auth_client: TestClient
) -> None:
    persona_id = "synth-hero-01"

    _ingest_persona(auth_client, persona_id)
    _complete_full_intake(client, auth_client, persona_id)

    response = auth_client.get(f"/personas/{persona_id}/case-summary")

    assert response.status_code == 200, response.text
    body = response.json()

    assert body.get("riskTier"), body
    assert isinstance(body.get("evidenceFor"), list), body
    assert isinstance(body.get("evidenceAgainst"), list), body
    assert body["evidenceFor"] or body["evidenceAgainst"], body

    criteria = body.get("criteria", [])
    assert criteria, body
    for criterion in criteria:
        assert criterion["status"] in ("met", "missing"), criterion

    for keyword in _CRITERIA_NAMES:
        matches = [c for c in criteria if keyword in c["name"].lower()]
        assert matches, f"no criterion named for {keyword!r} in {criteria}"
        for criterion in matches:
            assert criterion["status"] in ("met", "missing"), criterion


def test_tc147_case_summary_rejects_an_unknown_persona(auth_client: TestClient) -> None:
    response = auth_client.get("/personas/persona-does-not-exist/case-summary")

    assert response.status_code == 404


def test_tc148_case_summary_rejects_a_request_with_no_session(
    client: TestClient, auth_client: TestClient
) -> None:
    persona_id = "synth-hero-01"

    _ingest_persona(auth_client, persona_id)
    _complete_full_intake(client, auth_client, persona_id)

    response = client.get(f"/personas/{persona_id}/case-summary")

    assert response.status_code == 401


def test_tc150_case_summary_rejects_a_persona_that_has_not_yet_been_scored(
    client: TestClient, auth_client: TestClient
) -> None:
    persona_id = "synth-hero-06"

    # synth-hero-06's FHIR records and claims exist as seed data and its intake is
    # completed here, but POST /personas/{id}/ingest (and so scoring) is deliberately
    # never called, so the persona is not yet scored.
    _complete_full_intake(client, auth_client, persona_id)

    response = auth_client.get(f"/personas/{persona_id}/case-summary")

    assert response.status_code == 400, response.text
    body = response.json()
    assert "riskTier" not in body
    assert "evidenceFor" not in body
    assert "evidenceAgainst" not in body
    assert "criteria" not in body


def test_tc151_every_evidence_item_carries_a_date_and_a_source(
    client: TestClient, auth_client: TestClient
) -> None:
    persona_id = "synth-hero-03"

    _ingest_persona(auth_client, persona_id)
    _complete_full_intake(client, auth_client, persona_id)

    response = auth_client.get(f"/personas/{persona_id}/case-summary")

    assert response.status_code == 200, response.text
    body = response.json()

    evidence_for = body.get("evidenceFor", [])
    evidence_against = body.get("evidenceAgainst", [])
    assert evidence_for, body
    assert evidence_against, body

    for item in evidence_for + evidence_against:
        assert item.get("date"), item
        assert item.get("source"), item


def test_tc152_evidence_item_drills_down_to_its_exact_source_entry(
    auth_client: TestClient,
) -> None:
    persona_id = "synth-hero-01"

    _ingest_persona(auth_client, persona_id)

    summary_response = auth_client.get(f"/personas/{persona_id}/case-summary")
    assert summary_response.status_code == 200, summary_response.text
    body = summary_response.json()

    evidence = body.get("evidenceFor", []) + body.get("evidenceAgainst", [])
    matching = [
        item
        for item in evidence
        if "DR-SI-01" in str(item.get("source", ""))
        and "sclerosis" in str(item.get("description", "")).lower()
        and "iliac" in str(item.get("description", "")).lower()
    ]
    assert matching, body
    evidence_item = matching[0]
    evidence_id = evidence_item["id"]

    source_response = auth_client.get(f"/personas/{persona_id}/evidence/{evidence_id}/source")

    assert source_response.status_code == 200, source_response.text
    source_body = source_response.json()
    assert source_body["date"] == evidence_item["date"]
    assert source_body["description"] == evidence_item["source"]
    assert source_body.get("provenance")
