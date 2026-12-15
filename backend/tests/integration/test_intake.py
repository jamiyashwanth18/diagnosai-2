"""Integration tests for the symptom-pattern intake and its submission (US-006).

Proves that PUT /personas/{id}/intake/{question_key} covers the symptom-pattern topics
(morning stiffness, night pain, exercise response, NSAID response, alternating buttock
pain, family history and a body map) and that POST /personas/{id}/intake/submit confirms
completion and tags each answer on the timeline "You told us" (AC-014, AC-015).
"""

from fastapi.testclient import TestClient

_REQUIRED_SYMPTOM_PATTERN_KEYS = {
    "morning_stiffness_duration",
    "night_pain",
    "exercise_response",
    "nsaid_response",
    "alternating_buttock_pain",
    "family_history",
    "body_map",
}


def test_tc068_intake_questions_cover_all_required_symptom_pattern_topics(
    client: TestClient, auth_client: TestClient
) -> None:
    persona_id = "synth-hero-01"

    redeem_response = client.post("/auth/redeem", json={"personaId": persona_id, "role": "patient"})
    assert redeem_response.status_code == 200, redeem_response.text
    assert redeem_response.json()["token"]

    response = auth_client.get(f"/personas/{persona_id}/intake")

    assert response.status_code == 200, response.text
    keys = {question["key"] for question in response.json()["questions"]}
    assert _REQUIRED_SYMPTOM_PATTERN_KEYS <= keys, keys


def test_tc069_malformed_answer_to_a_symptom_pattern_question_is_rejected(
    client: TestClient, auth_client: TestClient
) -> None:
    persona_id = "synth-hero-01"

    redeem_response = client.post("/auth/redeem", json={"personaId": persona_id, "role": "patient"})
    assert redeem_response.status_code == 200, redeem_response.text
    assert redeem_response.json()["token"]

    response = auth_client.put(
        f"/personas/{persona_id}/intake/morning_stiffness_duration",
        json={"answerValue": True},
    )

    assert response.status_code == 422, response.text

    intake_response = auth_client.get(f"/personas/{persona_id}/intake")
    assert intake_response.status_code == 200, intake_response.text
    assert "morning_stiffness_duration" not in intake_response.json()["answers"]


def test_tc071_submitting_a_fully_answered_intake_confirms_completion_and_tags_the_timeline(
    client: TestClient, auth_client: TestClient
) -> None:
    persona_id = "synth-hero-03"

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

    for index, (key, value) in enumerate(answers):
        answer_response = auth_client.put(
            f"/personas/{persona_id}/intake/{key}", json={"answerValue": value}
        )
        assert answer_response.status_code == 200, answer_response.text
        answer_body = answer_response.json()
        assert answer_body["saved"] is True
        if index < len(answers) - 1:
            assert answer_body["nextQuestionKey"]
        else:
            assert answer_body["nextQuestionKey"] is None

    submit_response = auth_client.post(f"/personas/{persona_id}/intake/submit")
    assert submit_response.status_code == 200, submit_response.text
    submit_body = submit_response.json()
    assert submit_body["completed"] is True
    assert submit_body["addedEntries"] == 7

    timeline_response = auth_client.get(f"/personas/{persona_id}/timeline")
    assert timeline_response.status_code == 200, timeline_response.text
    entries = timeline_response.json()["entries"]

    told_us_entries = [entry for entry in entries if entry["provenance"] == "You told us"]
    assert len(told_us_entries) >= 7, entries

    descriptions = " ".join(entry["description"] for entry in told_us_entries)
    for _, value in answers:
        assert value in descriptions, descriptions


def test_tc072_submitting_an_incomplete_intake_is_refused(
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
        assert answer_response.json()["saved"] is True

    submit_response = auth_client.post(f"/personas/{persona_id}/intake/submit")

    assert submit_response.status_code == 400, submit_response.text

    timeline_response = auth_client.get(f"/personas/{persona_id}/timeline")
    assert timeline_response.status_code == 200, timeline_response.text
    told_us_entries = [
        entry
        for entry in timeline_response.json()["entries"]
        if entry["provenance"] == "You told us"
    ]
    assert told_us_entries == []
