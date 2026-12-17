"""Integration tests for the seven scripted demo journeys (US-025).

Proves that each of a set of scripted personas behaves as specified on the
case-summary and intake endpoints: the weak/atypical persona scores Moderate or
High with its conflicting labels named (AC-051), the osteitis-condensans-ilii
look-alike never scores High and the alternative is named (AC-052), the
side-door persona is flagged with uveitis as top evidence once intake is
completed (AC-053), the insufficient-data persona scores Insufficient history,
never Low (AC-054), and the fibromyalgia look-alike scores at most Moderate with
lab and NSAID counter-evidence listed (AC-055).
"""

import time

import pytest
from fastapi.testclient import TestClient

from app import services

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


def test_tc201_weak_atypical_persona_scores_moderate_or_high_with_conflicting_labels_named(
    client: TestClient, auth_client: TestClient
) -> None:
    persona_id = "synth-hero-02"

    _ingest_persona(auth_client, persona_id)
    _complete_full_intake(client, auth_client, persona_id)

    response = auth_client.get(f"/personas/{persona_id}/case-summary")

    assert response.status_code == 200, response.text
    body = response.json()

    assert body["riskTier"] in ("Moderate", "High"), body

    conflicting_labels = body.get("conflictingLabels", [])
    assert conflicting_labels, body

    labels_lower = [str(item.get("label", "")).lower() for item in conflicting_labels]
    assert any("fibromyalgia" in label for label in labels_lower), conflicting_labels
    assert any("anxiety" in label for label in labels_lower), conflicting_labels

    fibromyalgia_items = [
        item for item in conflicting_labels if "fibromyalgia" in str(item.get("label", "")).lower()
    ]
    assert fibromyalgia_items, conflicting_labels
    for item in fibromyalgia_items:
        note = str(item.get("note", "")).lower()
        assert note, item
        assert "fibromyalgia" in note or "explain" in note, item

    # Post-condition: a repeat call still shows the same tier and labels.
    repeat = auth_client.get(f"/personas/{persona_id}/case-summary")
    assert repeat.status_code == 200, repeat.text
    repeat_body = repeat.json()
    assert repeat_body["riskTier"] == body["riskTier"]
    assert repeat_body.get("conflictingLabels", []) == conflicting_labels


def test_tc203_oci_look_alike_persona_scores_below_high_with_the_alternative_named(
    client: TestClient, auth_client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    persona_id = "synth-hero-01"

    # The hosted imaging LLM is an outside service: stand in for it so the DR-SI-01
    # report ("sclerosis present on the iliac side only; no erosions seen; no bone
    # marrow edema") is read as counter-evidence consistent with osteitis condensans
    # ilii, the same as the configured hosted LLM would in production (AC-052).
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

    _ingest_persona(auth_client, persona_id)
    _complete_full_intake(client, auth_client, persona_id)

    response = auth_client.get(f"/personas/{persona_id}/case-summary")

    assert response.status_code == 200, response.text
    body = response.json()

    assert body["riskTier"] == "Moderate", body
    assert body["riskTier"] != "High", body

    evidence_for = body.get("evidenceFor", [])
    evidence_against = body.get("evidenceAgainst", [])
    assert evidence_for, body
    assert evidence_against, body

    matching = [
        item
        for item in evidence_against
        if "DR-SI-01" in str(item.get("source", ""))
        and "sclerosis" in str(item.get("description", "")).lower()
    ]
    assert matching, evidence_against

    # The alternative to the imaging findings is named somewhere on the summary.
    import json as _json

    text = _json.dumps(body).lower()
    assert "osteitis condensans ilii" in text, body


def test_tc205_completing_intake_surfaces_uveitis_as_top_evidence_for_the_side_door_persona(
    client: TestClient, auth_client: TestClient
) -> None:
    persona_id = "synth-hero-04"

    _ingest_persona(auth_client, persona_id)

    ingest_summary = auth_client.get(f"/personas/{persona_id}/ingest-summary")
    assert ingest_summary.status_code == 200, ingest_summary.text
    assert ingest_summary.json()["claimCount"] == 6, ingest_summary.text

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
        assert answer_response.json()["saved"] is True

    answer_response = auth_client.put(
        f"/personas/{persona_id}/intake/alternating_buttock_pain",
        json={"answerValue": "Yes"},
    )
    assert answer_response.status_code == 200, answer_response.text
    assert answer_response.json()["saved"] is True
    assert answer_response.json()["nextQuestionKey"]

    answer_response = auth_client.put(
        f"/personas/{persona_id}/intake/family_history",
        json={"answerValue": "Sibling diagnosed with uveitis"},
    )
    assert answer_response.status_code == 200, answer_response.text
    assert answer_response.json()["saved"] is True
    assert answer_response.json()["nextQuestionKey"]

    answer_response = auth_client.put(
        f"/personas/{persona_id}/intake/body_map",
        json={"answerValue": "Lower back and both buttocks"},
    )
    assert answer_response.status_code == 200, answer_response.text
    assert answer_response.json()["saved"] is True
    assert answer_response.json()["nextQuestionKey"] is None

    submit_response = auth_client.post(f"/personas/{persona_id}/intake/submit")
    assert submit_response.status_code == 200, submit_response.text
    submit_body = submit_response.json()
    assert submit_body["completed"] is True
    assert submit_body["addedEntries"] > 0

    response = auth_client.get(f"/personas/{persona_id}/case-summary")

    assert response.status_code == 200, response.text
    body = response.json()

    assert body["riskTier"] != "Low", body

    evidence_for = body.get("evidenceFor", [])
    assert evidence_for, body
    top_evidence = evidence_for[0]
    assert "uveitis" in str(top_evidence.get("description", "")).lower(), evidence_for

    # The intake answer naming uveitis is itself joined to the case summary evidence.
    text = " ".join(str(item.get("description", "")) for item in evidence_for).lower()
    assert "uveitis" in text, evidence_for


def test_tc207_insufficient_data_persona_scores_insufficient_history_never_low(
    auth_client: TestClient,
) -> None:
    persona_id = "synth-hero-06"

    _ingest_persona(auth_client, persona_id)

    response = auth_client.get(f"/personas/{persona_id}/case-summary")

    assert response.status_code == 200, response.text
    body = response.json()

    assert body["riskTier"] == "Insufficient history", body
    assert body["riskTier"] != "Low", body

    what_we_need = body.get("whatWeNeed", [])
    assert what_we_need, body

    # Post-condition: a repeat call still shows Insufficient history with the same list.
    repeat = auth_client.get(f"/personas/{persona_id}/case-summary")
    assert repeat.status_code == 200, repeat.text
    repeat_body = repeat.json()
    assert repeat_body["riskTier"] == "Insufficient history", repeat_body
    assert repeat_body.get("whatWeNeed", []) == what_we_need


def _complete_intake_with_poor_nsaid_response(
    client: TestClient, auth_client: TestClient, persona_id: str
) -> None:
    """Like `_complete_full_intake`, but nsaid_response reports no improvement, as
    TC-209's precondition specifies for synth-hero-05 (nsaid_response = 'No
    noticeable improvement'), so the lack of NSAID response surfaces as
    counter-evidence (AC-055)."""
    redeem_response = client.post("/auth/redeem", json={"personaId": persona_id, "role": "patient"})
    assert redeem_response.status_code == 200, redeem_response.text
    assert redeem_response.json()["token"]

    answers = [
        ("morning_stiffness_duration", "More than 60 minutes"),
        ("night_pain", "Yes"),
        ("exercise_response", "Yes"),
        ("nsaid_response", "No noticeable improvement"),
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


def test_tc209_fibromyalgia_look_alike_persona_scores_at_most_moderate_with_counter_evidence(
    client: TestClient, auth_client: TestClient
) -> None:
    persona_id = "synth-hero-05"

    _ingest_persona(auth_client, persona_id)
    _complete_intake_with_poor_nsaid_response(client, auth_client, persona_id)

    response = auth_client.get(f"/personas/{persona_id}/case-summary")

    assert response.status_code == 200, response.text
    body = response.json()

    assert body["riskTier"] in ("Low", "Moderate"), body
    assert body["riskTier"] != "High", body

    evidence_against = body.get("evidenceAgainst", [])
    assert evidence_against, body

    descriptions = " ".join(str(item.get("description", "")) for item in evidence_against).lower()
    assert "crp" in descriptions, evidence_against
    assert "hla-b27" in descriptions or "hla b27" in descriptions, evidence_against
    assert "nsaid" in descriptions, evidence_against
