"""Error codes the generated routes return.

One constant per error: its HTTP status and the message raised when it occurs. A route
raises it with `HTTPException(*ERROR)` and documents it with
`responses={ERROR.status_code: {"description": ERROR.detail}}`, so the code that raises
the error and the OpenAPI document that describes it never drift apart.
"""

from typing import NamedTuple

from fastapi import status


class ApiError(NamedTuple):
    status_code: int
    detail: str


NOT_SIGNED_IN = ApiError(status.HTTP_401_UNAUTHORIZED, "Sign in first.")
PERSONA_NOT_FOUND = ApiError(status.HTTP_404_NOT_FOUND, "Persona not found.")

# GET /worklist: a signed-in caller who is not a clinician may not view the worklist.
CLINICIAN_ONLY = ApiError(status.HTTP_403_FORBIDDEN, "Only a clinician may view the worklist.")

# POST /auth/redeem: the invite link cannot be used (expired or already redeemed).
INVITE_INVALID = ApiError(
    status.HTTP_400_BAD_REQUEST,
    "This invite link is invalid, expired or has already been used.",
)

# POST /personas/{id}/ingest: scoring requires a trained model artifact that does not
# exist yet.
MODEL_NOT_TRAINED = ApiError(
    status.HTTP_400_BAD_REQUEST,
    "No trained model is available. Run POST /model/train first.",
)

# PUT /personas/{id}/intake/{question_key}: the question key does not match any
# intake question.
INTAKE_QUESTION_NOT_FOUND = ApiError(status.HTTP_404_NOT_FOUND, "Intake question not found.")

# POST /personas/{id}/intake/submit: one or more intake questions have not been
# answered yet.
INTAKE_INCOMPLETE = ApiError(
    status.HTTP_400_BAD_REQUEST, "Answer every intake question before submitting."
)

# GET /personas/{id}/visit-prep: the visit-prep summary requires a completed intake.
VISIT_PREP_INTAKE_INCOMPLETE = ApiError(
    status.HTTP_400_BAD_REQUEST,
    "Complete intake before requesting the visit-prep summary.",
)

# GET /personas/{id}/case-summary: the persona has not been scored yet, so no tier or
# evidence lists exist.
PERSONA_NOT_SCORED = ApiError(
    status.HTTP_400_BAD_REQUEST,
    "This persona has not been scored yet. Run POST /personas/{id}/ingest first.",
)

# GET /personas/{id}/evidence/{evidence_id}/source: the evidence item id does not match
# any evidence item for this persona.
EVIDENCE_NOT_FOUND = ApiError(status.HTTP_404_NOT_FOUND, "Evidence item not found.")

# POST /personas/{id}/share: the case cannot be shared until the patient's visit-prep
# summary is complete.
SHARE_NOT_READY = ApiError(
    status.HTTP_400_BAD_REQUEST,
    "Complete the visit-prep summary before sharing this case.",
)

# POST /personas/{id}/decision: a signed-in caller who is not a clinician may not
# record a clinician decision.
DECISION_CLINICIAN_ONLY = ApiError(
    status.HTTP_403_FORBIDDEN, "Only a clinician may record a decision."
)
