"""Integration tests for the merged timeline endpoint (US-003).

Proves that GET /personas/{id}/timeline merges records, claims and intake answers into
one date-ordered list, each entry carrying exactly one provenance tag and the date,
description and tag a user reads, with a visible gap for a persona whose reachable
records begin only part way through their history.
"""

import json
import re
import time

from fastapi.testclient import TestClient

_POLL_INTERVAL_SECONDS = 2
_POLL_TIMEOUT_SECONDS = 30

_REAL_IDENTIFIER_PATTERNS = (
    re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),  # an SSN-shaped number
    re.compile(r"\bMRN[-\s]?\d+\b", re.IGNORECASE),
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


def _poll_record_count_positive(auth_client: TestClient, persona_id: str) -> dict:
    """Poll GET /personas/{id}/ingest-summary until recordCount is greater than zero."""
    deadline = time.monotonic() + _POLL_TIMEOUT_SECONDS
    last_body: dict = {}
    while time.monotonic() < deadline:
        response = auth_client.get(f"/personas/{persona_id}/ingest-summary")
        assert response.status_code == 200, response.text
        last_body = response.json()
        if last_body.get("recordCount", 0) > 0:
            return last_body
        time.sleep(_POLL_INTERVAL_SECONDS)
    return last_body


def test_tc006_ingested_persona_data_contains_no_real_identifiers_and_is_marked_synthetic(
    auth_client: TestClient,
) -> None:
    persona_id = "synth-hero-01"

    train_response = auth_client.post("/model/train", json={"datasetVersion": "v0.1"})
    assert train_response.status_code == 200, train_response.text

    ingest_response = auth_client.post(f"/personas/{persona_id}/ingest")
    assert ingest_response.status_code == 200, ingest_response.text
    _poll_ingest_summary_stable(auth_client, persona_id)

    personas_response = auth_client.get("/personas")
    assert personas_response.status_code == 200, personas_response.text
    personas = {persona["id"]: persona for persona in personas_response.json()}
    assert persona_id in personas
    hero = personas[persona_id]
    assert hero["isSynthetic"] is True
    assert hero["displayName"]
    assert "synth" in hero["displayName"].lower() or "hero" in hero["displayName"].lower()

    timeline_response = auth_client.get(f"/personas/{persona_id}/timeline")
    assert timeline_response.status_code == 200, timeline_response.text
    entries = timeline_response.json()["entries"]
    assert entries

    allowed_provenance = {"Record", "Insurance claim", "You told us"}
    for entry in entries:
        assert entry["provenance"] in allowed_provenance
        text = f"{entry['description']} {entry['provenance']}"
        for pattern in _REAL_IDENTIFIER_PATTERNS:
            assert not pattern.search(text), text


def test_tc008_claims_file_loads_with_date_code_and_description_count_confirmed(
    auth_client: TestClient,
) -> None:
    persona_id = "synth-hero-01"

    train_response = auth_client.post("/model/train", json={"datasetVersion": "v0.1"})
    assert train_response.status_code == 200, train_response.text

    ingest_response = auth_client.post(f"/personas/{persona_id}/ingest")
    assert ingest_response.status_code == 200, ingest_response.text
    ingest_body = ingest_response.json()
    assert ingest_body["status"] == "queued"
    assert ingest_body["jobId"]

    _poll_ingest_summary_stable(auth_client, persona_id)

    summary = auth_client.get(f"/personas/{persona_id}/ingest-summary")
    assert summary.status_code == 200, summary.text
    summary_body = summary.json()
    assert summary_body["claimCount"] == 12

    timeline_response = auth_client.get(f"/personas/{persona_id}/timeline")
    assert timeline_response.status_code == 200, timeline_response.text
    entries = timeline_response.json()["entries"]

    matching = [
        entry
        for entry in entries
        if entry["date"].startswith("2024-03-12")
        and "Low back pain, unspecified" in entry["description"]
    ]
    assert matching, entries
    assert matching[0]["provenance"] == "Insurance claim"

    # Post-conditions: the counts and the timeline entry are stable on a repeat read.
    repeat_summary = auth_client.get(f"/personas/{persona_id}/ingest-summary")
    assert repeat_summary.status_code == 200, repeat_summary.text
    assert repeat_summary.json()["claimCount"] == 12

    repeat_timeline = auth_client.get(f"/personas/{persona_id}/timeline")
    assert repeat_timeline.status_code == 200, repeat_timeline.text
    repeat_matching = [
        entry
        for entry in repeat_timeline.json()["entries"]
        if entry["date"].startswith("2024-03-12")
        and "Low back pain, unspecified" in entry["description"]
    ]
    assert repeat_matching


def test_tc039_timeline_request_for_a_persona_that_does_not_exist_is_rejected(
    client: TestClient, auth_client: TestClient
) -> None:
    redeem_response = client.post(
        "/auth/redeem", json={"personaId": "synth-hero-01", "role": "clinician"}
    )
    assert redeem_response.status_code == 200, redeem_response.text
    assert redeem_response.json()["token"]

    # The signed-in session proves the route's own 404, apart from the redeemed session
    # above (which the case's first step proves on its own terms).
    response = auth_client.get("/personas/synth-hero-99/timeline")

    assert response.status_code == 404


def test_tc041_each_timeline_entry_carries_date_description_and_provenance(
    auth_client: TestClient,
) -> None:
    persona_id = "synth-hero-01"

    train_response = auth_client.post("/model/train", json={"datasetVersion": "v0.1"})
    assert train_response.status_code == 200, train_response.text

    ingest_response = auth_client.post(f"/personas/{persona_id}/ingest")
    assert ingest_response.status_code == 200, ingest_response.text
    _poll_ingest_summary_stable(auth_client, persona_id)

    response = auth_client.get(f"/personas/{persona_id}/timeline")

    assert response.status_code == 200, response.text
    entries = response.json()["entries"]
    assert entries
    for entry in entries:
        assert entry.get("date")
        assert entry.get("description")
        assert entry.get("provenance")


def test_tc043_timeline_shows_a_visible_gap_before_the_earliest_reachable_record(
    client: TestClient, auth_client: TestClient
) -> None:
    persona_id = "synth-hero-02"

    redeem_response = client.post("/auth/redeem", json={"personaId": persona_id, "role": "patient"})
    assert redeem_response.status_code == 200, redeem_response.text
    assert redeem_response.json()["token"]

    train_response = auth_client.post("/model/train", json={"datasetVersion": "v0.1"})
    assert train_response.status_code == 200, train_response.text

    ingest_response = auth_client.post(f"/personas/{persona_id}/ingest")
    assert ingest_response.status_code == 200, ingest_response.text
    ingest_body = ingest_response.json()
    assert ingest_body["jobId"]
    assert ingest_body["status"] == "queued"

    summary = _poll_record_count_positive(auth_client, persona_id)
    assert summary.get("recordCount", 0) > 0

    timeline_response = auth_client.get(f"/personas/{persona_id}/timeline")
    assert timeline_response.status_code == 200, timeline_response.text
    entries = timeline_response.json()["entries"]
    assert entries

    gap_indexes = [index for index, entry in enumerate(entries) if entry.get("isGap")]
    assert gap_indexes, entries

    on_or_after_indexes = [
        index for index, entry in enumerate(entries) if entry["date"] >= "2022-06-01"
    ]
    assert on_or_after_indexes, entries
    assert gap_indexes[0] < on_or_after_indexes[0]


def test_tc038_merged_timeline_is_date_ordered_with_one_provenance_tag_per_entry(
    client: TestClient, auth_client: TestClient
) -> None:
    persona_id = "synth-hero-01"

    redeem_response = client.post("/auth/redeem", json={"personaId": persona_id, "role": "patient"})
    assert redeem_response.status_code == 200, redeem_response.text
    redeem_body = redeem_response.json()
    assert redeem_body["token"]
    assert redeem_body["role"] == "patient"
    assert redeem_body["personaId"] == persona_id

    train_response = auth_client.post("/model/train", json={"datasetVersion": "v0.1"})
    assert train_response.status_code == 200, train_response.text

    ingest_response = auth_client.post(f"/personas/{persona_id}/ingest")
    assert ingest_response.status_code == 200, ingest_response.text
    ingest_body = ingest_response.json()
    assert ingest_body["jobId"]
    assert ingest_body["status"] == "queued"

    summary = _poll_ingest_summary_stable(auth_client, persona_id)
    assert summary.get("recordCount", 0) > 0
    assert summary.get("claimCount", 0) > 0

    intake_response = auth_client.get(f"/personas/{persona_id}/intake")
    assert intake_response.status_code == 200, intake_response.text
    questions = intake_response.json()["questions"]
    assert questions

    answer_response = auth_client.put(
        f"/personas/{persona_id}/intake/symptom_onset",
        json={"answerValue": "Lower back pain started in 2021"},
    )
    assert answer_response.status_code == 200, answer_response.text
    assert answer_response.json()["saved"] is True

    submit_response = auth_client.post(f"/personas/{persona_id}/intake/submit")
    assert submit_response.status_code == 200, submit_response.text
    submit_body = submit_response.json()
    assert submit_body["completed"] is True
    assert submit_body["addedEntries"] > 0

    timeline_response = auth_client.get(f"/personas/{persona_id}/timeline")
    assert timeline_response.status_code == 200, timeline_response.text
    entries = timeline_response.json()["entries"]
    assert entries

    dates = [entry["date"] for entry in entries]
    assert dates == sorted(dates)

    allowed_provenance = {"Record", "Insurance claim", "You told us"}
    for entry in entries:
        assert entry["provenance"] in allowed_provenance


def test_tc059_fetch_intake_returns_first_question_with_explanation_and_options(
    auth_client: TestClient,
) -> None:
    persona_id = "synth-hero-02"

    train_response = auth_client.post("/model/train", json={"datasetVersion": "v0.1"})
    assert train_response.status_code == 200, train_response.text

    ingest_response = auth_client.post(f"/personas/{persona_id}/ingest")
    assert ingest_response.status_code == 200, ingest_response.text
    _poll_record_count_positive(auth_client, persona_id)

    response = auth_client.get(f"/personas/{persona_id}/intake")

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["questions"]
    for question in body["questions"]:
        assert question["key"]
        assert question["prompt"]
        assert question["whyWeAsk"]
        assert question["options"]
    assert body["answers"] == {}
    assert body["resumeKey"] == "symptom_onset"


def test_tc060_fetch_intake_for_an_unknown_persona_is_rejected(
    auth_client: TestClient,
) -> None:
    response = auth_client.get("/personas/unknown-persona-999/intake")

    assert response.status_code == 404


def test_tc062_answering_a_question_saves_it_and_advances_resume_point(
    auth_client: TestClient,
) -> None:
    persona_id = "synth-hero-02"

    train_response = auth_client.post("/model/train", json={"datasetVersion": "v0.1"})
    assert train_response.status_code == 200, train_response.text

    ingest_response = auth_client.post(f"/personas/{persona_id}/ingest")
    assert ingest_response.status_code == 200, ingest_response.text
    _poll_record_count_positive(auth_client, persona_id)

    answer_response = auth_client.put(
        f"/personas/{persona_id}/intake/symptom_onset",
        json={"answerValue": "3 weeks ago"},
    )

    assert answer_response.status_code == 200, answer_response.text
    answer_body = answer_response.json()
    assert answer_body["saved"] is True
    assert answer_body["nextQuestionKey"] == "pain_location"

    intake_response = auth_client.get(f"/personas/{persona_id}/intake")
    assert intake_response.status_code == 200, intake_response.text
    intake_body = intake_response.json()
    assert intake_body["answers"]["symptom_onset"] == "3 weeks ago"
    assert intake_body["resumeKey"] == "pain_location"


def test_tc063_saving_an_answer_with_no_value_is_rejected(
    auth_client: TestClient,
) -> None:
    persona_id = "synth-hero-02"

    train_response = auth_client.post("/model/train", json={"datasetVersion": "v0.1"})
    assert train_response.status_code == 200, train_response.text

    ingest_response = auth_client.post(f"/personas/{persona_id}/ingest")
    assert ingest_response.status_code == 200, ingest_response.text
    _poll_record_count_positive(auth_client, persona_id)

    response = auth_client.put(f"/personas/{persona_id}/intake/pain_location", json={})

    assert response.status_code == 422


def test_tc064_saving_an_answer_for_an_unknown_question_is_rejected(
    auth_client: TestClient,
) -> None:
    persona_id = "synth-hero-02"

    train_response = auth_client.post("/model/train", json={"datasetVersion": "v0.1"})
    assert train_response.status_code == 200, train_response.text

    ingest_response = auth_client.post(f"/personas/{persona_id}/ingest")
    assert ingest_response.status_code == 200, ingest_response.text
    _poll_record_count_positive(auth_client, persona_id)

    response = auth_client.put(
        f"/personas/{persona_id}/intake/not_a_real_question",
        json={"answerValue": "yes"},
    )

    assert response.status_code == 404


def test_tc066_fetch_intake_returns_saved_answers_and_correct_resume_point(
    auth_client: TestClient,
) -> None:
    persona_id = "synth-hero-03"

    train_response = auth_client.post("/model/train", json={"datasetVersion": "v0.1"})
    assert train_response.status_code == 200, train_response.text

    ingest_response = auth_client.post(f"/personas/{persona_id}/ingest")
    assert ingest_response.status_code == 200, ingest_response.text
    _poll_record_count_positive(auth_client, persona_id)

    intake_response = auth_client.get(f"/personas/{persona_id}/intake")
    assert intake_response.status_code == 200, intake_response.text
    questions_by_key = {q["key"]: q for q in intake_response.json()["questions"]}
    assert "symptom_onset" in questions_by_key
    assert "pain_location" in questions_by_key

    symptom_onset_answer = questions_by_key["symptom_onset"]["options"][0]["value"]
    pain_location_answer = questions_by_key["pain_location"]["options"][0]["value"]

    first_answer = auth_client.put(
        f"/personas/{persona_id}/intake/symptom_onset",
        json={"answerValue": symptom_onset_answer},
    )
    assert first_answer.status_code == 200, first_answer.text

    second_answer = auth_client.put(
        f"/personas/{persona_id}/intake/pain_location",
        json={"answerValue": pain_location_answer},
    )
    assert second_answer.status_code == 200, second_answer.text

    response = auth_client.get(f"/personas/{persona_id}/intake")

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["answers"]["symptom_onset"] == symptom_onset_answer
    assert body["answers"]["pain_location"] == pain_location_answer
    assert body["resumeKey"] == "pain_severity"


def test_tc044_timeline_for_a_persona_with_full_reachable_history_has_no_gap_markers(
    client: TestClient, auth_client: TestClient
) -> None:
    persona_id = "synth-hero-03"

    redeem_response = client.post("/auth/redeem", json={"personaId": persona_id, "role": "patient"})
    assert redeem_response.status_code == 200, redeem_response.text
    assert redeem_response.json()["token"]

    train_response = auth_client.post("/model/train", json={"datasetVersion": "v0.1"})
    assert train_response.status_code == 200, train_response.text

    ingest_response = auth_client.post(f"/personas/{persona_id}/ingest")
    assert ingest_response.status_code == 200, ingest_response.text
    ingest_body = ingest_response.json()
    assert ingest_body["jobId"]
    assert ingest_body["status"] == "queued"

    summary = _poll_record_count_positive(auth_client, persona_id)
    assert summary.get("recordCount", 0) > 0

    timeline_response = auth_client.get(f"/personas/{persona_id}/timeline")
    assert timeline_response.status_code == 200, timeline_response.text
    entries = timeline_response.json()["entries"]
    assert entries

    assert not any(entry.get("isGap") for entry in entries)


def test_tc053_timeline_returns_date_description_and_provenance_for_every_entry(
    auth_client: TestClient,
) -> None:
    persona_id = "synth-hero-01"

    train_response = auth_client.post("/model/train", json={"datasetVersion": "v0.1"})
    assert train_response.status_code == 200, train_response.text

    ingest_response = auth_client.post(f"/personas/{persona_id}/ingest")
    assert ingest_response.status_code == 200, ingest_response.text
    _poll_ingest_summary_stable(auth_client, persona_id)

    response = auth_client.get(f"/personas/{persona_id}/timeline")

    assert response.status_code == 200, response.text
    entries = response.json()["entries"]
    assert entries

    dates = [entry["date"] for entry in entries]
    assert dates == sorted(dates)

    allowed_provenance = {"Record", "Insurance claim", "You told us"}
    for entry in entries:
        assert entry.get("date")
        assert entry.get("description")
        assert entry["provenance"] in allowed_provenance


def test_tc055_timeline_request_for_an_unknown_persona_is_rejected(
    auth_client: TestClient,
) -> None:
    response = auth_client.get("/personas/does-not-exist-99/timeline")

    assert response.status_code == 404


def test_tc056_timeline_marks_an_unreachable_period_as_a_gap_and_carries_no_risk_data(
    client: TestClient, auth_client: TestClient
) -> None:
    persona_id = "synth-hero-02"

    redeem_response = client.post("/auth/redeem", json={"personaId": persona_id, "role": "patient"})
    assert redeem_response.status_code == 200, redeem_response.text
    assert redeem_response.json()["token"]

    train_response = auth_client.post("/model/train", json={"datasetVersion": "v0.1"})
    assert train_response.status_code == 200, train_response.text

    ingest_response = auth_client.post(f"/personas/{persona_id}/ingest")
    assert ingest_response.status_code == 200, ingest_response.text

    summary = _poll_record_count_positive(auth_client, persona_id)
    assert summary.get("recordCount", 0) > 0

    timeline_response = auth_client.get(f"/personas/{persona_id}/timeline")
    assert timeline_response.status_code == 200, timeline_response.text
    body = timeline_response.json()
    entries = body["entries"]
    assert entries

    # AC-010: the period before 2022-06-01 (this persona's seeded reachable-from date,
    # see alembic/versions/0006_personas_reachable_from.py) is shown as a gap, with
    # plain-language text, before any entry on or after that date.
    gap_indexes = [index for index, entry in enumerate(entries) if entry.get("isGap")]
    assert gap_indexes, entries
    for index in gap_indexes:
        assert entries[index].get("description"), entries[index]

    on_or_after_indexes = [
        index for index, entry in enumerate(entries) if entry["date"] >= "2022-06-01"
    ]
    assert on_or_after_indexes, entries
    assert gap_indexes[0] < on_or_after_indexes[0]

    # NFR-006: no entry carries any field beyond date, description, provenance and
    # isGap, and no risk score, risk tier or disease name appears anywhere in the
    # response, structurally or in its free text.
    assert set(body.keys()) == {"entries"}
    allowed_entry_fields = {"date", "description", "provenance", "isGap"}
    for entry in entries:
        assert set(entry.keys()) <= allowed_entry_fields, entry

    response_text = json.dumps(body).lower()
    for forbidden in ("risk score", "risk tier", "risktier", "riskscore", "likely disease"):
        assert forbidden not in response_text, response_text
