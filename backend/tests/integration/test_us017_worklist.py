"""Integration tests for the risk-sorted clinician worklist (US-017).

Proves that GET /worklist lists several scored patients sorted by risk tier from
highest to lowest, with each row showing the tier, a one-line reason and a
reachable-history figure (AC-036), that only a signed-in clinician may read it, and
that a patient in the Insufficient history state is shown as Insufficient history and
never as Low (AC-037).
"""

import time

from fastapi.testclient import TestClient

_POLL_INTERVAL_SECONDS = 2
_POLL_TIMEOUT_SECONDS = 30

_FULL_INTAKE_ANSWERS = [
    ("morning_stiffness_duration", "More than 60 minutes"),
    ("night_pain", "Yes"),
    ("exercise_response", "Yes"),
    ("nsaid_response", "Marked relief"),
    ("alternating_buttock_pain", "Yes"),
    ("family_history", "Father has axSpA"),
    ("body_map", "Lower back and both buttocks"),
]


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

    for key, value in _FULL_INTAKE_ANSWERS:
        answer_response = auth_client.put(
            f"/personas/{persona_id}/intake/{key}", json={"answerValue": value}
        )
        assert answer_response.status_code == 200, answer_response.text

    submit_response = auth_client.post(f"/personas/{persona_id}/intake/submit")
    assert submit_response.status_code == 200, submit_response.text


def _clinician_client(client: TestClient, persona_id: str) -> TestClient:
    """`client`, signed in as a clinician through a redeemed persona pick."""
    redeem_response = client.post(
        "/auth/redeem", json={"personaId": persona_id, "role": "clinician"}
    )
    assert redeem_response.status_code == 200, redeem_response.text
    body = redeem_response.json()
    assert body["role"] == "clinician"
    client.headers["Authorization"] = f"Bearer {body['token']}"
    return client


def test_tc140_worklist_returns_patients_sorted_by_risk_tier_with_reason_and_history_indicator(
    client: TestClient, auth_client: TestClient
) -> None:
    high_id = "synth-hero-03"
    moderate_id = "synth-hero-01"
    low_id = "synth-hero-05"

    _ingest_persona(auth_client, high_id)
    _complete_full_intake(client, auth_client, high_id)

    _ingest_persona(auth_client, moderate_id)
    _complete_full_intake(client, auth_client, moderate_id)

    _ingest_persona(auth_client, low_id)

    clinician = _clinician_client(client, "synth-hero-02")
    response = clinician.get("/worklist")

    assert response.status_code == 200, response.text
    rows = response.json()["rows"]

    by_id = {row["personaId"]: row for row in rows}
    for persona_id in (high_id, moderate_id, low_id):
        assert persona_id in by_id, rows

    order = [row["personaId"] for row in rows if row["personaId"] in (high_id, moderate_id, low_id)]
    assert order == [high_id, moderate_id, low_id], rows

    high_row = by_id[high_id]
    assert high_row["tier"] == "High", high_row
    assert high_row["oneLineReason"] == "Meets ASAS criteria with strong inflammatory pattern", (
        high_row
    )
    assert high_row["reachableHistoryMonths"] == 36, high_row
    assert high_row["displayName"]

    moderate_row = by_id[moderate_id]
    assert moderate_row["tier"] == "Moderate", moderate_row
    assert (
        moderate_row["oneLineReason"]
        == "Positive symptom pattern but imaging findings weigh against axSpA"
    ), moderate_row
    assert moderate_row["reachableHistoryMonths"] == 48, moderate_row
    assert moderate_row["displayName"]

    low_row = by_id[low_id]
    assert low_row["tier"] == "Low", low_row
    assert low_row["oneLineReason"] == "No significant inflammatory signals found", low_row
    assert low_row["reachableHistoryMonths"] == 18, low_row
    assert low_row["displayName"]

    # Post-condition: a repeat call returns the same ordered list.
    repeat = clinician.get("/worklist")
    assert repeat.status_code == 200, repeat.text
    repeat_order = [
        row["personaId"]
        for row in repeat.json()["rows"]
        if row["personaId"] in (high_id, moderate_id, low_id)
    ]
    assert repeat_order == [high_id, moderate_id, low_id], repeat.json()


def test_tc142_worklist_rejects_a_request_with_no_bearer_token(client: TestClient) -> None:
    response = client.get("/worklist")

    assert response.status_code == 401, response.text


def test_tc143_worklist_rejects_a_signed_in_patient_non_clinician_request(
    client: TestClient,
) -> None:
    redeem_response = client.post(
        "/auth/redeem", json={"personaId": "synth-hero-01", "role": "patient"}
    )
    assert redeem_response.status_code == 200, redeem_response.text
    body = redeem_response.json()
    assert body["role"] == "patient"

    response = client.get("/worklist", headers={"Authorization": f"Bearer {body['token']}"})

    assert response.status_code == 403, response.text


def test_tc144_worklist_shows_insufficient_history_never_low_for_a_sparse_history_patient(
    client: TestClient, auth_client: TestClient
) -> None:
    persona_id = "synth-hero-06"

    _ingest_persona(auth_client, persona_id)

    clinician = _clinician_client(client, "synth-hero-02")
    response = clinician.get("/worklist")

    assert response.status_code == 200, response.text
    rows = response.json()["rows"]

    by_id = {row["personaId"]: row for row in rows}
    assert persona_id in by_id, rows
    row = by_id[persona_id]

    assert row["tier"] == "Insufficient history", row
    assert row["tier"] != "Low", row
    assert row["oneLineReason"] == "Reachable history too short to score confidently", row
    assert row["reachableHistoryMonths"] == 10, row

    # Post-condition: a repeat call still shows Insufficient history, never Low.
    repeat = clinician.get("/worklist")
    assert repeat.status_code == 200, repeat.text
    repeat_row = {r["personaId"]: r for r in repeat.json()["rows"]}[persona_id]
    assert repeat_row["tier"] == "Insufficient history", repeat_row
    assert repeat_row["tier"] != "Low", repeat_row
