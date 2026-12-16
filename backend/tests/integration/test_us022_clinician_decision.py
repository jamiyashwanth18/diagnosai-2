"""Integration tests for capturing a clinician decision with a reason (US-022).

Proves that POST /personas/{id}/decision saves a clinician's decision (agree, disagree
or need more info) with a reason, that it remains visible on the case summary (AC-044),
and that the stored feedback is retained for later manual engine tuning without
triggering any automated retraining pipeline (AC-045, NFR-013).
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


def _patient_client(client: TestClient, persona_id: str) -> TestClient:
    """`client`, signed in as a patient through a redeemed persona pick."""
    redeem_response = client.post("/auth/redeem", json={"personaId": persona_id, "role": "patient"})
    assert redeem_response.status_code == 200, redeem_response.text
    body = redeem_response.json()
    assert body["role"] == "patient"
    client.headers["Authorization"] = f"Bearer {body['token']}"
    return client


def test_tc179_record_a_clinician_decision_with_a_reason_successfully(
    auth_client: TestClient,
) -> None:
    persona_id = "synth-hero-01"
    reason = "Clinical presentation strongly supports axSpA; agree with suggested workup."

    _ingest_persona(auth_client, persona_id)

    response = auth_client.post(
        f"/personas/{persona_id}/decision",
        json={"decision": "agree", "reason": reason},
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["saved"] is True
    assert body["decision"] == "agree"
    assert body["reason"] == reason

    summary_response = auth_client.get(f"/personas/{persona_id}/case-summary")

    assert summary_response.status_code == 200, summary_response.text
    summary_body = summary_response.json()
    assert summary_body["decision"] == "agree", summary_body
    assert summary_body["decisionReason"] == reason, summary_body


def test_tc180_reject_a_decision_with_an_invalid_decision_value(
    auth_client: TestClient,
) -> None:
    persona_id = "synth-hero-01"

    response = auth_client.post(
        f"/personas/{persona_id}/decision",
        json={"decision": "maybe", "reason": "Not sure about this case."},
    )

    assert response.status_code == 422, response.text


def test_tc181_reject_a_decision_missing_the_reason(auth_client: TestClient) -> None:
    persona_id = "synth-hero-01"

    response = auth_client.post(
        f"/personas/{persona_id}/decision",
        json={"decision": "disagree"},
    )

    assert response.status_code == 422, response.text


def test_tc182_reject_a_decision_for_a_persona_that_does_not_exist(
    auth_client: TestClient,
) -> None:
    response = auth_client.post(
        "/personas/persona-does-not-exist/decision",
        json={"decision": "agree", "reason": "Looks consistent with axSpA."},
    )

    assert response.status_code == 404, response.text


def test_tc183_reject_a_decision_request_with_no_bearer_token(client: TestClient) -> None:
    persona_id = "synth-hero-01"

    response = client.post(
        f"/personas/{persona_id}/decision",
        json={"decision": "agree", "reason": "Consistent with suggested workup."},
    )

    assert response.status_code == 401, response.text


def test_tc184_reject_a_decision_submitted_by_a_patient_role_session(
    client: TestClient,
) -> None:
    persona_id = "synth-hero-01"
    patient = _patient_client(client, persona_id)

    response = patient.post(
        f"/personas/{persona_id}/decision",
        json={"decision": "agree", "reason": "Patient attempting clinician action."},
    )

    assert response.status_code == 403, response.text


def test_tc187_recorded_decision_is_retained_without_triggering_automatic_retraining(
    auth_client: TestClient,
) -> None:
    persona_id = "synth-hero-03"

    _ingest_persona(auth_client, persona_id)

    before_response = auth_client.get(f"/personas/{persona_id}/case-summary")
    assert before_response.status_code == 200, before_response.text
    before_body = before_response.json()
    tier_before = before_body["riskTier"]
    criteria_before = before_body["criteria"]

    decision_response = auth_client.post(
        f"/personas/{persona_id}/decision",
        json={
            "decision": "disagree",
            "reason": "Evidence seems weaker than tier suggests; flagging for review.",
        },
    )
    assert decision_response.status_code == 200, decision_response.text
    assert decision_response.json()["saved"] is True

    after_response = auth_client.get(f"/personas/{persona_id}/case-summary")
    assert after_response.status_code == 200, after_response.text
    after_body = after_response.json()
    assert after_body["riskTier"] == tier_before, after_body
    assert after_body["criteria"] == criteria_before, after_body
    assert after_body["decision"] == "disagree", after_body
    assert (
        after_body["decisionReason"]
        == "Evidence seems weaker than tier suggests; flagging for review."
    ), after_body

    train_response = auth_client.post("/model/train", json={"datasetVersion": "v0.1"})

    assert train_response.status_code == 200, train_response.text
    train_body = train_response.json()
    assert train_body["artifactId"]
    assert train_body["version"] == "v0.1"
