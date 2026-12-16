"""Integration tests for surfacing conflicting record labels (US-020).

Proves that GET /personas/{id}/case-summary surfaces a conflicting informal label
already in the record (for example a fibromyalgia label alongside enthesitis and
NSAID response) with a plain note on why it may not fully explain the axSpA
findings (AC-041), and that a persona whose record carries no such label gets back
an empty conflicting labels list rather than an invented one.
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


def test_tc159_case_summary_surfaces_conflicting_fibromyalgia_label_with_explanatory_note(
    client: TestClient, auth_client: TestClient
) -> None:
    persona_id = "synth-hero-03"

    _ingest_persona(auth_client, persona_id)
    _complete_full_intake(client, auth_client, persona_id)

    response = auth_client.get(f"/personas/{persona_id}/case-summary")

    assert response.status_code == 200, response.text
    body = response.json()

    conflicting_labels = body.get("conflictingLabels", [])
    assert conflicting_labels, body

    matching = [
        item for item in conflicting_labels if "fibromyalgia" in str(item.get("label", "")).lower()
    ]
    assert matching, conflicting_labels

    for item in matching:
        note = str(item.get("note", "")).lower()
        assert note, item
        assert "enthesitis" in note or "nsaid" in note, item

    # Post-condition: viewing the summary changes no data; a later request for the
    # same persona returns the same conflicting label and note.
    repeat = auth_client.get(f"/personas/{persona_id}/case-summary")
    assert repeat.status_code == 200, repeat.text
    assert repeat.json().get("conflictingLabels") == conflicting_labels


def test_tc160_case_summary_shows_no_conflicting_label_when_none_is_recorded(
    auth_client: TestClient,
) -> None:
    persona_id = "synth-hero-01"

    _ingest_persona(auth_client, persona_id)

    response = auth_client.get(f"/personas/{persona_id}/case-summary")

    assert response.status_code == 200, response.text
    body = response.json()

    assert body.get("conflictingLabels", []) == []

    # Post-condition: viewing the summary changes no data for this persona.
    repeat = auth_client.get(f"/personas/{persona_id}/case-summary")
    assert repeat.status_code == 200, repeat.text
    assert repeat.json().get("conflictingLabels", []) == []
