"""Integration tests for the side-by-side odyssey replay with lead time (US-024).

Proves that GET /personas/{id}/odyssey-replay returns the real journey and the copilot
journey side by side, together with the facts from the real journey that were never
connected (AC-048), and that the lead time between the copilot's earliest flag date and
the persona's simulated diagnosis date is computed per persona rather than fixed or
copied (AC-049). Also proves the endpoint is guarded: an unknown persona is rejected with
404 and a request with no session is rejected with 401.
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


def _assert_is_journey(entries: object) -> None:
    assert isinstance(entries, list), entries
    for entry in entries:
        assert entry.get("date"), entry
        assert entry.get("description"), entry


def test_tc193_replay_returns_real_and_copilot_journeys_with_unconnected_facts_and_lead_time(
    client: TestClient, auth_client: TestClient
) -> None:
    persona_id = "synth-hero-03"

    _ingest_persona(auth_client, persona_id)
    _complete_full_intake(client, auth_client, persona_id)

    response = auth_client.get(f"/personas/{persona_id}/odyssey-replay")

    assert response.status_code == 200, response.text
    body = response.json()

    _assert_is_journey(body.get("realJourney"))
    _assert_is_journey(body.get("copilotJourney"))
    assert body.get("realJourney"), body
    assert body.get("copilotJourney"), body

    unconnected_facts = body.get("unconnectedFacts")
    assert isinstance(unconnected_facts, list), body
    assert unconnected_facts, body
    _assert_is_journey(unconnected_facts)

    assert body.get("leadTimeDays") == 106, body

    # Post-condition: a repeat call returns the same journeys, facts and lead time.
    repeat_response = auth_client.get(f"/personas/{persona_id}/odyssey-replay")
    assert repeat_response.status_code == 200, repeat_response.text
    assert repeat_response.json() == body


def test_tc194_replay_for_an_unknown_persona_is_rejected(auth_client: TestClient) -> None:
    response = auth_client.get("/personas/persona-does-not-exist/odyssey-replay")

    assert response.status_code == 404


def test_tc195_replay_request_without_a_session_token_is_rejected(
    client: TestClient, auth_client: TestClient
) -> None:
    persona_id = "synth-hero-03"

    _ingest_persona(auth_client, persona_id)
    _complete_full_intake(client, auth_client, persona_id)

    response = client.get(f"/personas/{persona_id}/odyssey-replay")

    assert response.status_code == 401


def test_tc197_replay_computes_a_different_lead_time_for_a_persona_with_its_own_earlier_flag_date(
    auth_client: TestClient,
) -> None:
    persona_id = "synth-hero-05"

    _ingest_persona(auth_client, persona_id)

    response = auth_client.get(f"/personas/{persona_id}/odyssey-replay")

    assert response.status_code == 200, response.text
    body = response.json()

    _assert_is_journey(body.get("realJourney"))
    _assert_is_journey(body.get("copilotJourney"))
    assert body.get("realJourney"), body
    assert body.get("copilotJourney"), body
    assert isinstance(body.get("unconnectedFacts"), list), body

    assert body.get("leadTimeDays") == 45, body
    assert body["leadTimeDays"] != 106, body

    # Post-condition: a repeat call returns the same lead time.
    repeat_response = auth_client.get(f"/personas/{persona_id}/odyssey-replay")
    assert repeat_response.status_code == 200, repeat_response.text
    assert repeat_response.json()["leadTimeDays"] == 45


def test_tc199_strong_signal_persona_scores_high_with_full_workup_and_long_lead_time(
    client: TestClient, auth_client: TestClient
) -> None:
    persona_id = "synth-hero-03"

    _ingest_persona(auth_client, persona_id)
    _complete_full_intake(client, auth_client, persona_id)

    summary_response = auth_client.get(f"/personas/{persona_id}/case-summary")
    assert summary_response.status_code == 200, summary_response.text
    summary_body = summary_response.json()

    assert summary_body.get("riskTier") == "High", summary_body
    suggested_workup = summary_body.get("suggestedWorkup", [])
    assert len(suggested_workup) > 1, suggested_workup
    for item in suggested_workup:
        assert item.get("item"), item
        assert item.get("reasoning"), item

    replay_response = auth_client.get(f"/personas/{persona_id}/odyssey-replay")
    assert replay_response.status_code == 200, replay_response.text
    replay_body = replay_response.json()

    assert replay_body.get("leadTimeDays", 0) >= 730, replay_body
