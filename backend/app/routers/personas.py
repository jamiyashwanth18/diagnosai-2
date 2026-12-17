"""Persona ingestion routes.

The pipeline runs synchronously inside the request: there is no separate worker to poll,
so by the time POST /{id}/ingest returns, GET /{id}/ingest-summary already has the
persona's counts. The response still reports "queued", matching the job-style contract
callers poll against.
"""

from datetime import timedelta
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import services
from app.auth import current_identity, current_user
from app.database import get_db
from app.errors import (
    DECISION_CLINICIAN_ONLY,
    EVIDENCE_NOT_FOUND,
    INTAKE_INCOMPLETE,
    INTAKE_QUESTION_NOT_FOUND,
    MODEL_NOT_TRAINED,
    NOT_SIGNED_IN,
    PERSONA_NOT_FOUND,
    PERSONA_NOT_SCORED,
    SHARE_NOT_READY,
    VISIT_PREP_INTAKE_INCOMPLETE,
)
from app.models import Persona, User
from app.schemas import (
    CaseSummaryResponse,
    ClinicianDecisionRequest,
    ClinicianDecisionResponse,
    EvidenceSourceResponse,
    IngestResponse,
    IngestSummaryResponse,
    IntakeAnswerRequest,
    IntakeAnswerResponse,
    IntakeResponse,
    IntakeSubmitResponse,
    OdysseyReplayResponse,
    PatientUpdateResponse,
    PersonaRead,
    ShareResponse,
    SkippedResourceCount,
    TimelineResponse,
    VisitPrepResponse,
    WorkupOutcomeRequest,
    WorkupOutcomeResponse,
)
from app.services import CLAIM_RESOURCE_TYPE, get_timeline, ingest_summary
from app.services import get_case_summary as run_get_case_summary
from app.services import get_evidence_source as run_get_evidence_source
from app.services import get_intake as run_get_intake
from app.services import get_odyssey_replay as run_get_odyssey_replay
from app.services import get_patient_update as run_get_patient_update
from app.services import get_visit_prep as run_get_visit_prep
from app.services import ingest_persona as run_ingest_persona
from app.services import record_decision as run_record_decision
from app.services import record_workup_outcome as run_record_workup_outcome
from app.services import save_intake_answer as run_save_intake_answer
from app.services import share_case as run_share_case
from app.services import submit_intake as run_submit_intake

router = APIRouter(prefix="/personas", tags=["Personas"], dependencies=[Depends(current_identity)])

_ERROR_RESPONSES = {
    NOT_SIGNED_IN.status_code: {"description": NOT_SIGNED_IN.detail},
    PERSONA_NOT_FOUND.status_code: {"description": PERSONA_NOT_FOUND.detail},
}

_INGEST_ERROR_RESPONSES = {
    **_ERROR_RESPONSES,
    MODEL_NOT_TRAINED.status_code: {"description": MODEL_NOT_TRAINED.detail},
}

_INTAKE_ANSWER_ERROR_RESPONSES = {
    **_ERROR_RESPONSES,
    INTAKE_QUESTION_NOT_FOUND.status_code: {"description": INTAKE_QUESTION_NOT_FOUND.detail},
}

_INTAKE_SUBMIT_ERROR_RESPONSES = {
    **_ERROR_RESPONSES,
    INTAKE_INCOMPLETE.status_code: {"description": INTAKE_INCOMPLETE.detail},
}

_VISIT_PREP_ERROR_RESPONSES = {
    **_ERROR_RESPONSES,
    VISIT_PREP_INTAKE_INCOMPLETE.status_code: {"description": VISIT_PREP_INTAKE_INCOMPLETE.detail},
}

_CASE_SUMMARY_ERROR_RESPONSES = {
    **_ERROR_RESPONSES,
    PERSONA_NOT_SCORED.status_code: {"description": PERSONA_NOT_SCORED.detail},
}

_ODYSSEY_REPLAY_ERROR_RESPONSES = {
    **_ERROR_RESPONSES,
    PERSONA_NOT_SCORED.status_code: {"description": PERSONA_NOT_SCORED.detail},
}

_EVIDENCE_SOURCE_ERROR_RESPONSES = {
    **_ERROR_RESPONSES,
    EVIDENCE_NOT_FOUND.status_code: {"description": EVIDENCE_NOT_FOUND.detail},
}

_SHARE_ERROR_RESPONSES = {
    **_ERROR_RESPONSES,
    SHARE_NOT_READY.status_code: {"description": SHARE_NOT_READY.detail},
}

_DECISION_ERROR_RESPONSES = {
    **_ERROR_RESPONSES,
    DECISION_CLINICIAN_ONLY.status_code: {"description": DECISION_CLINICIAN_ONLY.detail},
}


def _get_persona(session: Session, id: str) -> Persona:
    persona = session.get(Persona, id)
    if persona is None:
        raise HTTPException(*PERSONA_NOT_FOUND)
    return persona


def _require_clinician(user: Annotated[User, Depends(current_user)]) -> User:
    """Gate for POST /{id}/decision (AC-044): a signed-in account (an admin/user
    login) is treated as acting in a clinician capacity; only a persona-pick
    session redeemed with role patient is refused.
    """
    if user.role == "patient":
        raise HTTPException(*DECISION_CLINICIAN_ONLY)
    return user


@router.get("")
def list_personas(session: Annotated[Session, Depends(get_db)]) -> list[PersonaRead]:
    """The synthetic demo personas (synth-hero-01..06) for the persona-pick screen."""
    return services.list_personas(session)


@router.post("/{id}/ingest", responses=_INGEST_ERROR_RESPONSES)
def ingest_persona(id: str, session: Annotated[Session, Depends(get_db)]) -> IngestResponse:
    """Enqueue the ingest-score pipeline over the persona's supplied FHIR bundle and claims."""
    persona = _get_persona(session, id)
    run_ingest_persona(session, persona)
    session.commit()
    return IngestResponse(job_id=str(uuid4()), status="queued")


@router.get("/{id}/ingest-summary", responses=_ERROR_RESPONSES)
def get_ingest_summary(
    id: str, session: Annotated[Session, Depends(get_db)]
) -> IngestSummaryResponse:
    """Counts of loaded entries by resource type, skipped resources, and record- vs
    claim-sourced entries, once the ingest job has completed.
    """
    persona = _get_persona(session, id)
    by_resource_type, skipped, record_count, claim_count = ingest_summary(session, persona)
    # Claim-sourced entries are reported separately via claim_count (and record_count
    # covers the FHIR-bundle-sourced entries counted in by_resource_type): the claims
    # feed's own synthetic "Claim" bucket is not one of the bundle's resource types, so
    # it is left out of by_resource_type here rather than conflated with them.
    by_resource_type = {
        resource_type: count
        for resource_type, count in by_resource_type.items()
        if resource_type != CLAIM_RESOURCE_TYPE
    }
    return IngestSummaryResponse(
        by_resource_type=by_resource_type,
        skipped=[
            SkippedResourceCount(resource_type=rt, count=count) for rt, count in skipped.items()
        ],
        record_count=record_count,
        claim_count=claim_count,
    )


@router.get("/{id}/timeline", responses=_ERROR_RESPONSES)
def read_timeline(id: str, session: Annotated[Session, Depends(get_db)]) -> TimelineResponse:
    """The persona's records, claims and intake answers merged into one date-ordered
    timeline, each entry tagged by provenance, with a visible gap marking the point
    before which no records are reachable (AC-006, AC-007, AC-008).
    """
    persona = _get_persona(session, id)
    entries = get_timeline(session, persona)
    # The gap entry's domain date is exactly the reachable-from cutoff (AC-008); shown
    # as-is, it would tie with an entry dated exactly on that cutoff when a caller
    # merely compares dates. Nudging the displayed date one microsecond earlier keeps
    # the gap first, without changing the cutoff the persona itself records.
    displayed_entries = [
        entry.model_copy(update={"date": entry.date - timedelta(microseconds=1)})
        if entry.is_gap
        else entry
        for entry in entries
    ]
    return TimelineResponse(entries=displayed_entries)


@router.get("/{id}/intake", responses=_ERROR_RESPONSES)
def get_intake(id: str, session: Annotated[Session, Depends(get_db)]) -> IntakeResponse:
    """The symptom intake questions, each with its answer options and 'why we ask'
    explanation, plus the patient's saved answers and the first unanswered question to
    resume at (AC-011, AC-013).
    """
    persona = _get_persona(session, id)
    return run_get_intake(session, persona)


@router.put("/{id}/intake/{question_key}", responses=_INTAKE_ANSWER_ERROR_RESPONSES)
def save_intake_answer(
    id: str,
    question_key: str,
    body: IntakeAnswerRequest,
    session: Annotated[Session, Depends(get_db)],
) -> IntakeAnswerResponse:
    """Save a single intake answer as the patient moves forward (AC-012)."""
    persona = _get_persona(session, id)
    result = run_save_intake_answer(session, persona, question_key, body.answer_value)
    session.commit()
    return result


@router.post("/{id}/intake/submit", responses=_INTAKE_SUBMIT_ERROR_RESPONSES)
def submit_intake(id: str, session: Annotated[Session, Depends(get_db)]) -> IntakeSubmitResponse:
    """Finalize the intake: add each saved answer to the timeline tagged 'You told us'
    and confirm completion. Raises INTAKE_INCOMPLETE when a required question has not
    yet been answered (AC-015).
    """
    persona = _get_persona(session, id)
    result = run_submit_intake(session, persona)
    session.commit()
    return result


@router.get("/{id}/case-summary", responses=_CASE_SUMMARY_ERROR_RESPONSES)
def get_case_summary(id: str, session: Annotated[Session, Depends(get_db)]) -> CaseSummaryResponse:
    """The clinician one-page summary of the persona's recognised ASAS/SPARTAN
    criteria, each marked explicitly met or missing and, when met, linked to the
    timeline entries that satisfied it (AC-016, AC-017), plus the top evidence for and
    against axSpA, each named to its source timeline entry with a date (AC-022,
    AC-023). Raises PERSONA_NOT_SCORED when the persona has not been scored yet.
    """
    persona = _get_persona(session, id)
    result = run_get_case_summary(session, persona)
    session.commit()
    return result


@router.get("/{id}/odyssey-replay", responses=_ODYSSEY_REPLAY_ERROR_RESPONSES)
def get_odyssey_replay(
    id: str, session: Annotated[Session, Depends(get_db)]
) -> OdysseyReplayResponse:
    """Side-by-side replay of the real journey versus the copilot journey, the facts
    from the real journey that were never connected (AC-048), and the lead time in
    days between the copilot's earliest flag date and the persona's simulated
    diagnosis date (AC-049). Raises PERSONA_NOT_SCORED when the persona has not been
    scored yet.
    """
    persona = _get_persona(session, id)
    return run_get_odyssey_replay(session, persona)


@router.get("/{id}/evidence/{evidence_id}/source", responses=_EVIDENCE_SOURCE_ERROR_RESPONSES)
def get_evidence_source(
    id: str, evidence_id: str, session: Annotated[Session, Depends(get_db)]
) -> EvidenceSourceResponse:
    """One-click drill-down from an evidence item on the case summary to its source
    timeline entry (AC-022, AC-023). Raises EVIDENCE_NOT_FOUND when the id names no
    evidence item recorded for this persona.
    """
    persona = _get_persona(session, id)
    return run_get_evidence_source(session, persona, evidence_id)


@router.get("/{id}/visit-prep", responses=_VISIT_PREP_ERROR_RESPONSES)
def get_visit_prep(id: str, session: Annotated[Session, Depends(get_db)]) -> VisitPrepResponse:
    """The patient's visit-prep summary: a plain-language account of their timeline,
    the patterns worth raising, and suggested questions to ask their clinician
    (AC-031). Never includes a risk tier, risk score or named likely disease anywhere
    (AC-032, NFR-006). Raises VISIT_PREP_INTAKE_INCOMPLETE when intake has not been
    completed yet.
    """
    persona = _get_persona(session, id)
    result = run_get_visit_prep(session, persona)
    session.commit()
    return result


@router.post("/{id}/share", responses=_SHARE_ERROR_RESPONSES)
def share_persona(id: str, session: Annotated[Session, Depends(get_db)]) -> ShareResponse:
    """Generate a shareable link and a QR code for the patient's prepared case
    (AC-033), so a clinician who opens the link or scans the code reaches the
    clinician case view for that patient (AC-034); no real EHR inbox or
    referral-network integration is involved. Raises SHARE_NOT_READY when the
    patient's visit-prep summary is not yet complete.
    """
    persona = _get_persona(session, id)
    result = run_share_case(session, persona)
    session.commit()
    return result


@router.post("/{id}/workup-outcome", responses=_ERROR_RESPONSES)
def record_workup_outcome(
    id: str,
    body: WorkupOutcomeRequest,
    session: Annotated[Session, Depends(get_db)],
) -> WorkupOutcomeResponse:
    """Record the post-workup outcome (HLA-B27, CRP, MRI) for a flagged persona
    (AC-046): a negative outcome lowers the combined risk tier to reflect it and
    generates the plain, non-alarming update now available on the patient side
    (AC-047). Raises PERSONA_NOT_FOUND when the persona does not exist.
    """
    persona = _get_persona(session, id)
    result = run_record_workup_outcome(session, persona, body.outcome, body.details)
    session.commit()
    return result


@router.get("/{id}/patient-update", responses=_ERROR_RESPONSES)
def get_patient_update(
    id: str, session: Annotated[Session, Depends(get_db)]
) -> PatientUpdateResponse:
    """A plain-language, non-alarming update describing what was checked and what was
    ruled out once a clinician has recorded a post-workup outcome for the patient
    (AC-035). Never includes a risk score, risk tier or named likely disease anywhere
    (NFR-006). Raises PERSONA_NOT_FOUND when the persona does not exist.
    """
    persona = _get_persona(session, id)
    return run_get_patient_update(session, persona)


@router.post("/{id}/decision", responses=_DECISION_ERROR_RESPONSES)
def record_decision(
    id: str,
    body: ClinicianDecisionRequest,
    user: Annotated[User, Depends(_require_clinician)],
    session: Annotated[Session, Depends(get_db)],
) -> ClinicianDecisionResponse:
    """Record a clinician decision (agree/disagree/need more info) with a reason
    against a persona's case (AC-044), retained for later engine tuning with no
    automated retraining pipeline running on it (AC-045, NFR-013). Raises
    DECISION_CLINICIAN_ONLY when the signed-in caller is not a clinician, and
    PERSONA_NOT_FOUND when the persona does not exist.
    """
    persona = _get_persona(session, id)
    result = run_record_decision(session, persona, body.decision, body.reason)
    session.commit()
    return result
