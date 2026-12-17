"""The backing services this application is configured to reach, the FHIR ingestion
pipeline, and the business logic behind invite redemption, persona picks and the
persona-pick screen's listing.
"""

import base64
import csv
import io
import json
import os
import secrets
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import joblib
import qrcode
from fastapi import HTTPException
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session
from xgboost import XGBClassifier

from app.conditions import axspa
from app.errors import (
    EVIDENCE_NOT_FOUND,
    INTAKE_INCOMPLETE,
    INTAKE_QUESTION_NOT_FOUND,
    INVITE_INVALID,
    MODEL_NOT_TRAINED,
    PERSONA_NOT_SCORED,
    SHARE_NOT_READY,
    VISIT_PREP_INTAKE_INCOMPLETE,
)
from app.integrations import anthropic
from app.models import (
    ClinicianDecision,
    CriteriaResult,
    FhirResource,
    ImagingFinding,
    IntakeAnswer,
    Invite,
    ModelArtifact,
    Persona,
    RiskResult,
    WorkupOutcome,
)
from app.models import EvidenceItem as EvidenceItemRow
from app.models import Session as SessionModel
from app.models import SuggestedWorkupItem as SuggestedWorkupItemRow
from app.schemas import (
    CaseSummaryResponse,
    ClinicianDecisionResponse,
    ConflictingLabel,
    CriterionResult,
    CriterionStatus,
    DecisionValue,
    EvidenceItem,
    EvidenceSourceResponse,
    IntakeAnswerResponse,
    IntakeOption,
    IntakeQuestion,
    IntakeResponse,
    IntakeSubmitResponse,
    OdysseyReplayResponse,
    PatientUpdateResponse,
    PersonaId,
    PersonaRead,
    PersonaRole,
    ProvenanceTag,
    RedeemRequest,
    RedeemResponse,
    RiskTier,
    ShareResponse,
    SuggestedWorkupItem,
    TimelineEntry,
    TrainModelResponse,
    VisitPrepResponse,
    WorklistResponse,
    WorklistRow,
    WorkupOutcomeResponse,
    WorkupOutcomeValue,
)

SERVICES = {
    "redis-queue": "REDIS_URL",
}

# How long a redeemed session (invite link or persona pick) stays valid.
SESSION_LIFETIME = timedelta(hours=12)

# How long a share link (AC-033) stays valid before a clinician must be shared a new one.
SHARE_LINK_LIFETIME = timedelta(days=30)

# The patient-facing web app's public origin, used to build the shareable link
# (AC-033). A clinician opening it is expected to land on a screen that reads its
# token and calls POST /auth/redeem with it.
PUBLIC_WEB_BASE_URL = os.getenv("PUBLIC_WEB_BASE_URL", "https://app.diagnosai.example").rstrip("/")


def configured_services() -> dict[str, bool]:
    """Each service mapped to whether its connection variable is set."""
    return {name: bool(os.getenv(var)) for name, var in SERVICES.items()}


def _issue_session(db: Session, *, persona_id: PersonaId, role: PersonaRole) -> RedeemResponse:
    now = datetime.now(UTC)
    expires_at = now + SESSION_LIFETIME
    token = secrets.token_urlsafe(32)
    db.add(
        SessionModel(
            id=str(uuid4()),
            token=token,
            persona_id=persona_id.value,
            role=role.value,
            expires_at=expires_at,
            created_at=now,
        )
    )
    db.flush()
    return RedeemResponse(token=token, role=role, persona_id=persona_id, expires_at=expires_at)


def get_active_session(db: Session, token: str) -> SessionModel | None:
    """The session for this token, or None once it has expired (AC-060) or been
    revoked by sign-out (AC-061). Either way it is treated exactly as if it had
    never been issued: the caller must re-enter through an invite link or persona
    pick to get a new one.
    """
    record = db.scalars(select(SessionModel).where(SessionModel.token == token)).first()
    if record is None or record.revoked_at is not None or record.expires_at < datetime.now(UTC):
        return None
    return record


def revoke_session(db: Session, token: str) -> bool:
    """End the active session for this token (AC-061). True when one was revoked;
    False when the token names no active session, so the caller never resets an
    already-expired or already-revoked session's clock.
    """
    record = get_active_session(db, token)
    if record is None:
        return False
    record.revoked_at = datetime.now(UTC)
    db.flush()
    return True


def redeem(db: Session, body: RedeemRequest) -> RedeemResponse:
    """Turn a clinician invite link or a demo persona pick into a server-side session."""
    if body.invite_token:
        invite = db.scalars(select(Invite).where(Invite.token == body.invite_token)).first()
        now = datetime.now(UTC)
        if invite is None or invite.redeemed_at is not None or invite.expires_at < now:
            raise HTTPException(*INVITE_INVALID)
        invite.redeemed_at = now
        db.flush()
        return _issue_session(
            db, persona_id=PersonaId(invite.persona_id), role=PersonaRole(invite.role)
        )
    # Persona pick: schema validation guarantees persona_id and role are both present.
    assert body.persona_id is not None
    assert body.role is not None
    return _issue_session(db, persona_id=body.persona_id, role=body.role)


def list_personas(db: Session) -> list[PersonaRead]:
    """The synthetic demo personas for the persona-pick screen, in a stable order."""
    rows = db.scalars(select(Persona).order_by(Persona.id)).all()
    return [PersonaRead.model_validate(row) for row in rows]


# Where the supplied dataset v0.1 FHIR bundles live, one JSON file per persona.
BUNDLES_DIR = Path(__file__).resolve().parent / "data" / "fhir_bundles"

# FHIR resourceType -> the resource-type label the ingest summary reports it under
# (AC-001). A resourceType not in this map is unsupported and is skipped (AC-002).
SUPPORTED_RESOURCE_TYPES: dict[str, str] = {
    "Patient": "Patient",
    "Encounter": "Encounter",
    "Condition": "Condition",
    "Observation": "Observation",
    "MedicationRequest": "MedicationRequest",
    "Procedure": "Procedure",
    "DiagnosticReport": "DiagnosticReport",
    "DocumentReference": "ClinicalNote",
}

# Entries parsed from the persona's own supplied bundle, as opposed to a claims feed.
RECORD_SOURCE = "record"

# Where the supplied synthetic claims files live, one CSV per persona (AC-004).
CLAIMS_DIR = Path(__file__).resolve().parent / "data" / "claims"

# Entries parsed from the persona's supplied claims file.
CLAIM_SOURCE = "claim"

# The resource-type label every stored claim line is grouped under, and the label a
# malformed claim line (missing its diagnosis code or date) is skipped under.
CLAIM_RESOURCE_TYPE = "Claim"

# Entries added to the timeline from a submitted symptom intake answer (AC-012's
# submit step), tagged "You told us" (ProvenanceTag.YOU_TOLD_US).
INTAKE_SOURCE = "intake"
INTAKE_RESOURCE_TYPE = "Intake"

# The symptom intake questions, in the fixed order the patient answers them, one
# question per screen (AC-011). Each carries its answer options and a short
# "why we ask" explanation; the patient may also type a free-text answer, so the
# options are suggestions, not a closed set PUT validates against.
INTAKE_QUESTIONS: list[IntakeQuestion] = [
    IntakeQuestion(
        key="morning_stiffness_duration",
        prompt="How long does your morning stiffness usually last?",
        why_we_ask="Morning stiffness lasting over 30 minutes is a hallmark inflammatory-back-pain signal not always captured in your records.",
        options=[
            IntakeOption(value="none", label="No morning stiffness"),
            IntakeOption(value="less_than_30_minutes", label="Less than 30 minutes"),
            IntakeOption(value="30_to_60_minutes", label="30 to 60 minutes"),
            IntakeOption(value="more_than_60_minutes", label="More than 60 minutes"),
        ],
    ),
    IntakeQuestion(
        key="night_pain",
        prompt="Does your pain wake you in the second half of the night?",
        why_we_ask="Pain that wakes you at night is a pattern that points toward an inflammatory, rather than mechanical, cause.",
        options=[
            IntakeOption(value="yes", label="Yes"),
            IntakeOption(value="no", label="No"),
            IntakeOption(value="not_sure", label="Not sure"),
        ],
    ),
    IntakeQuestion(
        key="exercise_response",
        prompt="Does your pain improve with exercise or movement?",
        why_we_ask="Pain that improves with movement (rather than rest) is a classic inflammatory-back-pain signal.",
        options=[
            IntakeOption(value="yes", label="Yes"),
            IntakeOption(value="no", label="No"),
            IntakeOption(value="not_sure", label="Not sure"),
        ],
    ),
    IntakeQuestion(
        key="nsaid_response",
        prompt="If you have taken an NSAID (such as ibuprofen or naproxen) for this pain, how much did it help?",
        why_we_ask="A marked response to NSAIDs is a well-known inflammatory-back-pain signal your records may not capture.",
        options=[
            IntakeOption(value="marked_relief", label="Marked relief"),
            IntakeOption(value="some_relief", label="Some relief"),
            IntakeOption(value="no_relief", label="No relief"),
            IntakeOption(value="have_not_tried", label="Haven't tried one"),
        ],
    ),
    IntakeQuestion(
        key="alternating_buttock_pain",
        prompt="Does your pain alternate between the left and right buttock?",
        why_we_ask="Alternating buttock pain is a specific pattern linked to inflammatory back pain.",
        options=[
            IntakeOption(value="yes", label="Yes"),
            IntakeOption(value="no", label="No"),
            IntakeOption(value="not_sure", label="Not sure"),
        ],
    ),
    IntakeQuestion(
        key="family_history",
        prompt="Does anyone in your family have axSpA, uveitis, psoriasis or inflammatory bowel disease (IBD)?",
        why_we_ask="Family history of axSpA, uveitis, psoriasis or IBD is not always in your records and can help your care team weigh possible causes.",
        options=[
            IntakeOption(value="yes", label="Yes"),
            IntakeOption(value="no", label="No"),
            IntakeOption(value="not_sure", label="Not sure"),
        ],
    ),
    IntakeQuestion(
        key="body_map",
        prompt="Mark on the body map everywhere you feel pain.",
        why_we_ask="A body map captures exactly where your pain is, including patterns like alternating sides that a single location can miss.",
        options=[
            IntakeOption(value="lower_back", label="Lower back"),
            IntakeOption(value="upper_back", label="Upper back"),
            IntakeOption(value="neck", label="Neck"),
            IntakeOption(value="left_buttock", label="Left buttock"),
            IntakeOption(value="right_buttock", label="Right buttock"),
            IntakeOption(value="hips", label="Hips"),
            IntakeOption(value="other", label="Somewhere else"),
        ],
    ),
]

_INTAKE_QUESTIONS_BY_KEY: dict[str, IntakeQuestion] = {q.key: q for q in INTAKE_QUESTIONS}


def load_bundle(bundle_file: str) -> dict:
    """The persona's FHIR bundle, parsed from its JSON file."""
    with (BUNDLES_DIR / bundle_file).open() as f:
        return json.load(f)


def load_claims(claims_file: str) -> list[dict[str, str]]:
    """The persona's supplied claims file, parsed from its CSV rows."""
    with (CLAIMS_DIR / claims_file).open(newline="") as f:
        return list(csv.DictReader(f))


def _parse_bundle(session: Session, persona: Persona) -> dict[str, int]:
    """Store every supported resource of the persona's FHIR bundle and return the
    unsupported ones as skipped (AC-002), without aborting the load. Every stored
    resource is marked synthetic (NFR-008), whatever its own data says.
    """
    bundle = load_bundle(persona.bundle_file)
    skipped: dict[str, int] = {}
    for entry in bundle.get("entry", []):
        resource = entry.get("resource") or {}
        resource_type = resource.get("resourceType", "")
        label = SUPPORTED_RESOURCE_TYPES.get(resource_type)
        if label is None:
            skipped[resource_type] = skipped.get(resource_type, 0) + 1
            continue
        session.add(
            FhirResource(
                id=str(uuid4()),
                persona_id=persona.id,
                resource_type=label,
                source=RECORD_SOURCE,
                synthetic=True,
                data=resource,
            )
        )
    return skipped


def _parse_claims(session: Session, persona: Persona) -> dict[str, int]:
    """Store every well-formed claim line of the persona's claims file, with its date,
    ICD-10 code and coded description (AC-004). A line missing its date or code is
    skipped rather than stored, and reported under CLAIM_RESOURCE_TYPE, without
    aborting the load.
    """
    skipped: dict[str, int] = {}
    for row in load_claims(persona.claims_file):
        date = (row.get("date") or "").strip()
        code = (row.get("code") or "").strip()
        description = (row.get("description") or "").strip()
        if not date or not code:
            skipped[CLAIM_RESOURCE_TYPE] = skipped.get(CLAIM_RESOURCE_TYPE, 0) + 1
            continue
        session.add(
            FhirResource(
                id=str(uuid4()),
                persona_id=persona.id,
                resource_type=CLAIM_RESOURCE_TYPE,
                source=CLAIM_SOURCE,
                synthetic=True,
                data={"date": date, "code": code, "description": description},
            )
        )
    return skipped


def ingest_persona_bundle(session: Session, persona: Persona) -> None:
    """Parse the persona's FHIR bundle alone and record the confirmed counts."""
    skipped = _parse_bundle(session, persona)
    persona.skipped_resource_counts = skipped
    persona.ingested_at = datetime.now(UTC)
    session.flush()


def ingest_persona(session: Session, persona: Persona) -> None:
    """Parse the persona's supplied FHIR bundle and its supplied claims file (AC-004),
    store every valid entry from each, and record the confirmed, merged skip counts.
    Scoring (AC-019) requires a trained model artifact, checked before anything is
    parsed so an ingest without one leaves no partial state behind.
    """
    if _latest_model_artifact(session) is None:
        raise HTTPException(*MODEL_NOT_TRAINED)
    skipped: dict[str, int] = {}
    if persona.bundle_file:
        skipped.update(_parse_bundle(session, persona))
    if persona.claims_file:
        for resource_type, count in _parse_claims(session, persona).items():
            skipped[resource_type] = skipped.get(resource_type, 0) + count
    persona.skipped_resource_counts = skipped
    persona.ingested_at = datetime.now(UTC)
    session.flush()
    interpret_persona_imaging(session, persona)
    score_persona(session, persona)


def ingest_summary(
    session: Session, persona: Persona
) -> tuple[dict[str, int], dict[str, int], int, int]:
    """Counts by resource type, skipped unsupported resources, and record- vs
    claim-sourced entries counted separately, for the persona's last ingest.
    """
    rows = session.execute(
        select(FhirResource.resource_type, FhirResource.source, func.count())
        .where(FhirResource.persona_id == persona.id)
        .group_by(FhirResource.resource_type, FhirResource.source)
    ).all()
    by_resource_type: dict[str, int] = {}
    record_count = 0
    claim_count = 0
    for resource_type, source, count in rows:
        by_resource_type[resource_type] = by_resource_type.get(resource_type, 0) + count
        if source == RECORD_SOURCE:
            record_count += count
        elif source == CLAIM_SOURCE:
            claim_count += count
    return by_resource_type, dict(persona.skipped_resource_counts or {}), record_count, claim_count


# The FHIR field each supported resource type's timeline date comes from. Encounter's
# date lives one level down, inside its period.
_RECORD_DATE_FIELDS: dict[str, str] = {
    "Condition": "recordedDate",
    "Observation": "effectiveDateTime",
    "MedicationRequest": "authoredOn",
    "Procedure": "performedDateTime",
    "DiagnosticReport": "effectiveDateTime",
    "DocumentReference": "date",
}

# The plain description every timeline entry shows (AC-007), by resource type. A
# resource with a human-authored text (Condition.code.text, Observation.code.text,
# DocumentReference.type.text) uses that; the rest get a fixed label.
_RECORD_DESCRIPTIONS: dict[str, str] = {
    "Encounter": "Encounter",
    "MedicationRequest": "Medication requested",
    "Procedure": "Procedure performed",
    "DiagnosticReport": "Diagnostic report",
}

_TEXT_DESCRIPTION_PATHS: dict[str, tuple[str, str]] = {
    "Condition": ("code", "text"),
    "Observation": ("code", "text"),
    "DocumentReference": ("type", "text"),
}


def _parse_date(value: str) -> datetime:
    """A FHIR or claims-file date or datetime string, always timezone-aware."""
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    parsed = datetime.fromisoformat(text)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed


def _record_date(resource: dict) -> datetime | None:
    """The record-sourced resource's timeline date, or None if it carries none."""
    resource_type = resource.get("resourceType", "")
    if resource_type == "Encounter":
        value = (resource.get("period") or {}).get("start")
    else:
        value = resource.get(_RECORD_DATE_FIELDS.get(resource_type, ""))
    return _parse_date(value) if value else None


def _record_description(resource: dict) -> str:
    """The record-sourced resource's plain description (AC-007)."""
    resource_type = resource.get("resourceType", "Record")
    text_path = _TEXT_DESCRIPTION_PATHS.get(resource_type)
    if text_path is not None:
        section, field = text_path
        text = (resource.get(section) or {}).get(field)
        if text:
            return text
    return _RECORD_DESCRIPTIONS.get(resource_type, f"{resource_type} recorded")


def get_timeline(session: Session, persona: Persona) -> list[TimelineEntry]:
    """The persona's records and claims merged into one date-ordered timeline, each
    entry tagged by provenance (AC-006, AC-007), with a visible gap entry marking the
    point before which no records are reachable, when the persona has one (AC-008).

    Intake answers merge the same way once a persona has any (ProvenanceTag.YOU_TOLD_US);
    none is wired up to any persona yet, so none ever contributes an entry.
    """
    rows = session.scalars(select(FhirResource).where(FhirResource.persona_id == persona.id)).all()
    entries: list[TimelineEntry] = []
    for row in rows:
        if row.source == CLAIM_SOURCE:
            date_value = row.data.get("date")
            if not date_value:
                continue
            code = row.data.get("code", "")
            description = row.data.get("description", "")
            entries.append(
                TimelineEntry(
                    date=_parse_date(date_value),
                    description=f"{code}: {description}" if description else code,
                    provenance=ProvenanceTag.INSURANCE_CLAIM,
                )
            )
        elif row.source == INTAKE_SOURCE:
            date_value = row.data.get("date")
            if not date_value:
                continue
            entries.append(
                TimelineEntry(
                    date=_parse_date(date_value),
                    description=row.data.get("description", ""),
                    provenance=ProvenanceTag.YOU_TOLD_US,
                )
            )
        else:
            date_value = _record_date(row.data)
            if date_value is None:
                continue
            entries.append(
                TimelineEntry(
                    date=date_value,
                    description=_record_description(row.data),
                    provenance=ProvenanceTag.RECORD,
                )
            )
    entries.sort(key=lambda entry: entry.date)

    if persona.records_reachable_from is not None:
        gap_date = persona.records_reachable_from
        insert_at = next(
            (i for i, entry in enumerate(entries) if entry.date >= gap_date), len(entries)
        )
        entries.insert(
            insert_at,
            TimelineEntry(
                date=gap_date,
                description="No records are reachable before this point.",
                provenance=ProvenanceTag.RECORD,
                is_gap=True,
            ),
        )
    return entries


# The env var naming the hosted LLM (Anthropic Claude) API key (AC-026). Unset, or
# left as the placeholder form <your-llm-api-key>, means the LLM is not configured
# (AC-027, NFR-009): scoring still completes, and the missing interpretation is
# recorded rather than silently treated as a negative finding.
LLM_API_KEY_ENV = "ANTHROPIC_API_KEY"

# The field a DiagnosticReport entry's radiology report text is read from (the
# axSpA imaging signal codes themselves live in app.conditions.axspa, AC-029).
RADIOLOGY_REPORT_TEXT_FIELD = axspa.RADIOLOGY_REPORT_TEXT_FIELD


def _configured_llm_api_key() -> str | None:
    """The hosted LLM API key, or None when it is unset (AC-027)."""
    return os.getenv(LLM_API_KEY_ENV) or None


def _call_imaging_llm(api_key: str, report_text: str) -> dict[str, bool]:
    """Ask the hosted LLM to read one radiology report's text for sacroiliitis and
    erosion detail (AC-026), through the app.integrations.anthropic seam: the only
    place the anthropic package itself is called.
    """
    return anthropic.interpret_imaging(report_text)


def interpret_persona_imaging(session: Session, persona: Persona) -> list[ImagingFinding]:
    """Interpret every one of the persona's ingested radiology reports with the
    hosted LLM and persist the result linked to that report entry (AC-026). When no
    LLM API key is configured, or the hosted LLM call itself fails (an invalid key,
    the service being unreachable, and so on), a placeholder row is stored instead,
    marked unavailable, so the missing interpretation can be reported rather than
    silently treated as a negative finding (AC-027, NFR-009) and, crucially, so
    ingest and scoring still complete rather than failing the whole request over a
    hosted dependency this pipeline does not control. Scoring itself never depends
    on this running first or succeeding.
    """
    api_key = _configured_llm_api_key()
    reports = session.scalars(
        select(FhirResource).where(
            FhirResource.persona_id == persona.id,
            FhirResource.resource_type == SUPPORTED_RESOURCE_TYPES["DiagnosticReport"],
        )
    ).all()
    rows: list[ImagingFinding] = []
    for report in reports:
        report_text = report.data.get(RADIOLOGY_REPORT_TEXT_FIELD)
        if not report_text:
            continue
        findings: dict[str, bool] = {}
        llm_available = False
        cited_text: str | None = None
        if api_key is not None:
            try:
                findings = _call_imaging_llm(api_key, report_text)
                llm_available = True
                cited_text = report_text
            except Exception:
                # The hosted LLM call failed for reasons this pipeline does not
                # control (an invalid or expired key, the service being
                # unreachable, rate limiting, and so on). Treat it exactly like no
                # key being configured at all (AC-027, NFR-009): ingest and
                # scoring still complete, and the missing interpretation is
                # reported rather than silently treated as a negative finding.
                findings = {}
                llm_available = False
                cited_text = None
        row = ImagingFinding(
            id=str(uuid4()),
            persona_id=persona.id,
            fhir_resource_id=report.id,
            findings=findings,
            llm_available=llm_available,
            cited_text=cited_text,
        )
        session.add(row)
        rows.append(row)
    session.flush()
    return rows


def imaging_evidence_against(session: Session, persona: Persona) -> list[TimelineEntry]:
    """The persona's interpreted imaging findings that weigh against axSpA (AC-028),
    for example iliac-side-only sclerosis with no erosions, as evidence-against
    entries carrying the source report's date.
    """
    rows = session.execute(
        select(ImagingFinding, FhirResource)
        .join(FhirResource, ImagingFinding.fhir_resource_id == FhirResource.id)
        .where(ImagingFinding.persona_id == persona.id, ImagingFinding.llm_available.is_(True))
    ).all()
    evidence: list[TimelineEntry] = []
    for finding, report in rows:
        if not axspa.imaging_weighs_against_axspa(finding.findings):
            continue
        date_value = _record_date(report.data) or datetime.now(UTC)
        evidence.append(
            TimelineEntry(
                date=date_value,
                description=axspa.imaging_finding_description(finding.findings),
                provenance=ProvenanceTag.RECORD,
            )
        )
    return evidence


def missing_imaging_interpretation(session: Session, persona: Persona) -> bool:
    """True when the persona has a radiology report whose imaging interpretation is
    unavailable because no hosted LLM key was configured when it was processed
    (AC-027), so scoring can report it rather than silently treat it as a negative
    finding (NFR-009).
    """
    return (
        session.scalars(
            select(ImagingFinding).where(
                ImagingFinding.persona_id == persona.id,
                ImagingFinding.llm_available.is_(False),
            )
        ).first()
        is not None
    )


def get_intake(session: Session, persona: Persona) -> IntakeResponse:
    """Every symptom intake question in order, the patient's saved answers so far, and
    the key of the first unanswered question to resume at (AC-011, AC-013).
    """
    rows = session.scalars(select(IntakeAnswer).where(IntakeAnswer.persona_id == persona.id)).all()
    answers = {row.question_key: row.answer_value for row in rows}
    resume_key = next((q.key for q in INTAKE_QUESTIONS if q.key not in answers), None)
    return IntakeResponse(questions=INTAKE_QUESTIONS, answers=answers, resume_key=resume_key)


def save_intake_answer(
    session: Session, persona: Persona, question_key: str, answer_value: str
) -> IntakeAnswerResponse:
    """Save a single intake answer as the patient moves forward (AC-012). Raises
    INTAKE_QUESTION_NOT_FOUND when the question key names no intake question.
    """
    if question_key not in _INTAKE_QUESTIONS_BY_KEY:
        raise HTTPException(*INTAKE_QUESTION_NOT_FOUND)
    existing = session.scalars(
        select(IntakeAnswer).where(
            IntakeAnswer.persona_id == persona.id, IntakeAnswer.question_key == question_key
        )
    ).first()
    now = datetime.now(UTC)
    if existing is not None:
        existing.answer_value = answer_value
        existing.answered_at = now
    else:
        session.add(
            IntakeAnswer(
                id=str(uuid4()),
                persona_id=persona.id,
                question_key=question_key,
                answer_value=answer_value,
                answered_at=now,
            )
        )
    session.flush()
    answered_keys = {
        row.question_key
        for row in session.scalars(
            select(IntakeAnswer).where(IntakeAnswer.persona_id == persona.id)
        ).all()
    }
    next_question_key = next((q.key for q in INTAKE_QUESTIONS if q.key not in answered_keys), None)
    return IntakeAnswerResponse(saved=True, next_question_key=next_question_key)


def submit_intake(session: Session, persona: Persona) -> IntakeSubmitResponse:
    """Finalize the intake: add each saved answer to the timeline tagged "You told us"
    and confirm completion (AC-012, AC-015). Raises INTAKE_INCOMPLETE when any intake
    question has not yet been answered.
    """
    rows = session.scalars(select(IntakeAnswer).where(IntakeAnswer.persona_id == persona.id)).all()
    answered_keys = {row.question_key for row in rows}
    if any(q.key not in answered_keys for q in INTAKE_QUESTIONS):
        raise HTTPException(*INTAKE_INCOMPLETE)
    now = datetime.now(UTC)
    added = 0
    for row in rows:
        question = _INTAKE_QUESTIONS_BY_KEY.get(row.question_key)
        prompt = question.prompt if question is not None else row.question_key
        session.add(
            FhirResource(
                id=str(uuid4()),
                persona_id=persona.id,
                resource_type=INTAKE_RESOURCE_TYPE,
                source=INTAKE_SOURCE,
                synthetic=True,
                data={"date": now.isoformat(), "description": f"{prompt}: {row.answer_value}"},
            )
        )
        added += 1
    session.flush()
    return IntakeSubmitResponse(completed=True, added_entries=added)


# Where the supplied labeled synthetic cohort (dataset v0.1) lives for training.
COHORT_FILE = Path(__file__).resolve().parent / "data" / "model_training" / "cohort-v0.1.csv"

# FHIR resource label (and the claims resource type) -> the cohort's tabular feature
# column for it. Fixed order: both training and scoring build their feature vectors in
# this order, so an artifact trained on one always scores on the same columns.
FEATURE_COLUMNS: dict[str, str] = {
    "Patient": "patient_count",
    "Encounter": "encounter_count",
    "Condition": "condition_count",
    "Observation": "observation_count",
    "MedicationRequest": "medication_count",
    "Procedure": "procedure_count",
    "DiagnosticReport": "diagnostic_report_count",
    "ClinicalNote": "clinical_note_count",
    CLAIM_RESOURCE_TYPE: "claim_count",
}


def _load_cohort() -> tuple[list[list[float]], list[int]]:
    """The supplied labeled synthetic cohort, as a tabular feature matrix and labels."""
    with COHORT_FILE.open(newline="") as f:
        rows = list(csv.DictReader(f))
    columns = list(FEATURE_COLUMNS.values())
    features = [[float(row[column]) for column in columns] for row in rows]
    labels = [int(row["label"]) for row in rows]
    return features, labels


def train_model(session: Session, dataset_version: str) -> TrainModelResponse:
    """Train a boosted-tree model server-side on the supplied labeled synthetic
    cohort, using tabular features only (no GPU or deep-learning step), and persist
    the trained artifact (AC-018).
    """
    features, labels = _load_cohort()
    model = XGBClassifier(
        n_estimators=20,
        max_depth=3,
        tree_method="hist",
        eval_metric="logloss",
        device="cpu",
    )
    model.fit(features, labels)
    buffer = io.BytesIO()
    joblib.dump(model, buffer)
    artifact = ModelArtifact(
        id=str(uuid4()),
        version=dataset_version,
        dataset_version=dataset_version,
        feature_count=len(FEATURE_COLUMNS),
        artifact_blob=buffer.getvalue(),
        trained_at=datetime.now(UTC),
    )
    session.add(artifact)
    session.flush()
    return TrainModelResponse(
        artifact_id=artifact.id, version=artifact.version, feature_count=artifact.feature_count
    )


def _latest_model_artifact(session: Session) -> ModelArtifact | None:
    """The most recently trained model artifact, or None when training has never run."""
    return session.scalars(select(ModelArtifact).order_by(ModelArtifact.trained_at.desc())).first()


def _persona_feature_vector(session: Session, persona: Persona) -> list[float]:
    """The persona's ingested entries, counted by resource type and ordered to match
    the cohort's feature columns (FEATURE_COLUMNS), 0 for a resource type it has none of.
    """
    rows = session.execute(
        select(FhirResource.resource_type, func.count())
        .where(FhirResource.persona_id == persona.id)
        .group_by(FhirResource.resource_type)
    ).all()
    counts = dict(rows)
    return [float(counts.get(label, 0)) for label in FEATURE_COLUMNS]


# The recognised ASAS/SPARTAN criteria this rules engine evaluates (AC-017), their
# names, and the intake answer patterns that satisfy each one, all kept in the
# axSpA condition configuration (app.conditions.axspa) rather than inline here
# (AC-029). Imported as module-level names so the rest of this engine (and its
# existing tests) reads them unchanged.
INFLAMMATORY_BACK_PAIN_PATTERN = axspa.INFLAMMATORY_BACK_PAIN_PATTERN
NSAID_RESPONSE = axspa.NSAID_RESPONSE
FAMILY_HISTORY = axspa.FAMILY_HISTORY
ALTERNATING_BUTTOCK_PAIN = axspa.ALTERNATING_BUTTOCK_PAIN
IMAGING_EVIDENCE = axspa.IMAGING_EVIDENCE
LABORATORY_EVIDENCE = axspa.LABORATORY_EVIDENCE
CRITERIA_NAMES: list[str] = axspa.CRITERIA_NAMES


def _intake_timeline_entry(question_key: str, answer: IntakeAnswer) -> TimelineEntry:
    """The timeline entry an answered intake question contributes (matching the
    description submit_intake tags onto the timeline), whether or not intake has
    been submitted yet, so a criterion can link to it as soon as it is answered.
    """
    question = _INTAKE_QUESTIONS_BY_KEY.get(question_key)
    prompt = question.prompt if question is not None else question_key
    return TimelineEntry(
        date=answer.answered_at,
        description=f"{prompt}: {answer.answer_value}",
        provenance=ProvenanceTag.YOU_TOLD_US,
    )


def evaluate_criteria(session: Session, persona: Persona) -> list[CriterionResult]:
    """Evaluate the recognised ASAS/SPARTAN criteria against the persona's intake
    answers, recording each met criterion linked to the timeline entries that
    satisfied it (AC-016), and explicitly marking every other recognised criterion
    missing so none is silently omitted (AC-017).
    """
    rows = session.scalars(select(IntakeAnswer).where(IntakeAnswer.persona_id == persona.id)).all()
    answers = {row.question_key: row for row in rows}

    linked_entries: dict[str, list[TimelineEntry]] = {name: [] for name in CRITERIA_NAMES}

    stiffness = answers.get("morning_stiffness_duration")
    night_pain = answers.get("night_pain")
    exercise = answers.get("exercise_response")
    if (
        stiffness is not None
        and axspa.qualifies_morning_stiffness(stiffness.answer_value)
        and night_pain is not None
        and axspa.qualifies_yes(night_pain.answer_value)
        and exercise is not None
        and axspa.qualifies_yes(exercise.answer_value)
    ):
        linked_entries[INFLAMMATORY_BACK_PAIN_PATTERN] = [
            _intake_timeline_entry("morning_stiffness_duration", stiffness),
            _intake_timeline_entry("night_pain", night_pain),
            _intake_timeline_entry("exercise_response", exercise),
        ]

    nsaid = answers.get("nsaid_response")
    if nsaid is not None and axspa.qualifies_nsaid_relief(nsaid.answer_value):
        linked_entries[NSAID_RESPONSE] = [_intake_timeline_entry("nsaid_response", nsaid)]

    family = answers.get("family_history")
    if family is not None and axspa.qualifies_family_history(family.answer_value):
        linked_entries[FAMILY_HISTORY] = [_intake_timeline_entry("family_history", family)]

    buttock = answers.get("alternating_buttock_pain")
    if buttock is not None and axspa.qualifies_yes(buttock.answer_value):
        linked_entries[ALTERNATING_BUTTOCK_PAIN] = [
            _intake_timeline_entry("alternating_buttock_pain", buttock)
        ]

    # Imaging (sacroiliitis on X-ray/MRI) and laboratory (HLA-B27, elevated CRP)
    # evidence have no extraction source in this rules engine yet; they are always
    # reported missing rather than silently dropped (AC-017).

    criteria = [
        CriterionResult(
            name=name,
            status=CriterionStatus.MET if linked_entries[name] else CriterionStatus.MISSING,
            linked_entries=linked_entries[name],
        )
        for name in CRITERIA_NAMES
    ]
    _record_criteria_results(session, persona, criteria)
    return criteria


def _record_criteria_results(
    session: Session, persona: Persona, criteria: list[CriterionResult]
) -> None:
    """Persist the freshly evaluated criteria (AC-016), replacing whatever this
    persona's rules engine run had previously recorded.
    """
    session.execute(delete(CriteriaResult).where(CriteriaResult.persona_id == persona.id))
    now = datetime.now(UTC)
    for criterion in criteria:
        session.add(
            CriteriaResult(
                id=str(uuid4()),
                persona_id=persona.id,
                criterion_name=criterion.name,
                status=criterion.status.value,
                linked_entries=[
                    entry.model_dump(mode="json") for entry in criterion.linked_entries
                ],
                evaluated_at=now,
            )
        )
    session.flush()


# A rules signal needs at least this many met criteria to count as "firing
# positive" (AC-021: a look-alike patient "whose rules fire positive").
RULES_POSITIVE_MET_COUNT = 2

# The model score (0..1 probability) at or above which the model's own signal
# counts as positive, feeding into the combined tier (AC-020).
MODEL_POSITIVE_SCORE = 0.5

# A persona's reachable history must span at least this many days (twelve months)
# to be scored confidently; shorter or sparser history is Insufficient history,
# never Low (AC-024).
MIN_SUFFICIENT_HISTORY_DAYS = 365


def _reachable_history_span_days(session: Session, persona: Persona) -> float | None:
    """How many days the persona's reachable history spans, from the point before
    which no records are reachable (AC-008) to its latest dated record or claim
    entry. None when the persona carries no such reachable-from cutoff at all (its
    whole history is reachable, so span is never sparse by this measure) or has no
    dated entries after it.
    """
    if persona.records_reachable_from is None:
        return None
    rows = session.scalars(select(FhirResource).where(FhirResource.persona_id == persona.id)).all()
    dates: list[datetime] = []
    for row in rows:
        if row.source == INTAKE_SOURCE:
            continue
        if row.source == CLAIM_SOURCE:
            date_value = row.data.get("date")
            if date_value:
                dates.append(_parse_date(date_value))
        else:
            date_value = _record_date(row.data)
            if date_value is not None:
                dates.append(date_value)
    if not dates:
        return None
    start = persona.records_reachable_from
    end = max(dates)
    if end < start:
        end = start
    return (end - start).total_seconds() / 86400


def _what_we_need(
    persona: Persona, *, intake_complete: bool, history_span_days: float | None
) -> list[str]:
    """The concrete items missing before this persona can be scored confidently
    (AC-025): completing the intake, and/or supplying the older records that
    would close its reachable-history gap.
    """
    items: list[str] = []
    if not intake_complete:
        items.append("Complete the symptom intake")
    if history_span_days is not None and history_span_days < MIN_SUFFICIENT_HISTORY_DAYS:
        if persona.records_reachable_from is not None:
            items.append(
                f"Supply the records missing from before {persona.records_reachable_from:%B %Y}"
            )
        else:
            items.append("Supply additional older records")
    return items


def _latest_risk_result(session: Session, persona: Persona) -> RiskResult | None:
    """The persona's most recently produced model score, or None when scoring has
    never run for it.
    """
    return session.scalars(
        select(RiskResult)
        .where(RiskResult.persona_id == persona.id)
        .order_by(RiskResult.created_at.desc())
    ).first()


def _report_source(report: FhirResource) -> str:
    """The evidence item's source: the radiology report's own FHIR id when it has
    one (for example DR-SI-01), falling back to its resource type.
    """
    return str(report.data.get("id") or report.resource_type)


def _new_evidence_row(
    persona: Persona,
    *,
    direction: str,
    description: str,
    date: datetime,
    source: str,
    provenance: str,
    evaluated_at: datetime,
) -> EvidenceItemRow:
    """One evidence_items row (AC-022, AC-023): `source` names the source timeline
    entry (a record's or claim's description, or an intake answer's prompt and
    value) and `provenance` is that entry's own provenance tag, so the drill-down
    endpoint (GET /personas/{id}/evidence/{evidence_id}/source) can resolve both.
    """
    return EvidenceItemRow(
        id=str(uuid4()),
        persona_id=persona.id,
        direction=direction,
        description=description,
        date=date,
        source=source,
        provenance=provenance,
        evaluated_at=evaluated_at,
    )


def _criteria_evidence_rows(
    persona: Persona, criteria: list[CriterionResult], evaluated_at: datetime
) -> list[EvidenceItemRow]:
    """One evidence-for row per timeline entry linked to a met criterion (AC-021's
    "top evidence for"), each traceable to the intake answer it came from (AC-023).
    """
    return [
        _new_evidence_row(
            persona,
            direction="for",
            description=f"{criterion.name}: {entry.description}",
            date=entry.date,
            source=entry.description,
            provenance=entry.provenance.value,
            evaluated_at=evaluated_at,
        )
        for criterion in criteria
        if criterion.status == CriterionStatus.MET
        for entry in criterion.linked_entries
    ]


def _imaging_evidence_rows(
    session: Session, persona: Persona, evaluated_at: datetime
) -> tuple[list[EvidenceItemRow], list[EvidenceItemRow]]:
    """The persona's interpreted imaging findings, split into evidence for axSpA
    (a positive signal such as sacroiliitis or erosions) and evidence against it
    (a look-alike signal such as iliac-side-only sclerosis with no erosions,
    AC-021), each traceable to the source radiology report entry (AC-023).
    """
    rows = session.execute(
        select(ImagingFinding, FhirResource)
        .join(FhirResource, ImagingFinding.fhir_resource_id == FhirResource.id)
        .where(ImagingFinding.persona_id == persona.id, ImagingFinding.llm_available.is_(True))
    ).all()
    evidence_for: list[EvidenceItemRow] = []
    evidence_against: list[EvidenceItemRow] = []
    for finding, report in rows:
        date_value = _record_date(report.data) or datetime.now(UTC)
        row = _new_evidence_row(
            persona,
            direction="against" if axspa.imaging_weighs_against_axspa(finding.findings) else "for",
            description=axspa.imaging_finding_description(finding.findings),
            date=date_value,
            source=_report_source(report),
            provenance=ProvenanceTag.RECORD.value,
            evaluated_at=evaluated_at,
        )
        if axspa.imaging_weighs_against_axspa(finding.findings):
            evidence_against.append(row)
        elif any(finding.findings.values()):
            evidence_for.append(row)
    return evidence_for, evidence_against


def _lab_evidence_against_rows(
    session: Session, persona: Persona, evaluated_at: datetime
) -> list[EvidenceItemRow]:
    """The persona's recorded lab results (CRP, HLA-B27) that read as normal or
    negative, listed as counter-evidence against axSpA (AC-055), each traceable to
    the source Observation entry (AC-023).
    """
    rows = session.scalars(
        select(FhirResource).where(
            FhirResource.persona_id == persona.id, FhirResource.resource_type == "Observation"
        )
    ).all()
    evidence: list[EvidenceItemRow] = []
    for row in rows:
        code_text = (row.data.get("code") or {}).get("text") or ""
        value_text = str(
            row.data.get("valueString") or (row.data.get("valueQuantity") or {}).get("value") or ""
        )
        if not axspa.lab_weighs_against_axspa(code_text, value_text):
            continue
        date_value = _record_date(row.data) or datetime.now(UTC)
        evidence.append(
            _new_evidence_row(
                persona,
                direction="against",
                description=axspa.lab_finding_description(code_text, value_text),
                date=date_value,
                source=_report_source(row),
                provenance=ProvenanceTag.RECORD.value,
                evaluated_at=evaluated_at,
            )
        )
    return evidence


def _nsaid_non_response_evidence_against(
    session: Session, persona: Persona, evaluated_at: datetime
) -> list[EvidenceItemRow]:
    """A clearly negative NSAID response the patient reported, listed as
    counter-evidence against axSpA (AC-055), traceable to the intake answer it came
    from (AC-023).
    """
    answer = session.scalars(
        select(IntakeAnswer).where(
            IntakeAnswer.persona_id == persona.id, IntakeAnswer.question_key == "nsaid_response"
        )
    ).first()
    if answer is None or not axspa.qualifies_nsaid_non_response(answer.answer_value):
        return []
    entry = _intake_timeline_entry("nsaid_response", answer)
    return [
        _new_evidence_row(
            persona,
            direction="against",
            description=axspa.NSAID_NON_RESPONSE_DESCRIPTION,
            date=entry.date,
            source=entry.description,
            provenance=entry.provenance.value,
            evaluated_at=evaluated_at,
        )
    ]


def _uveitis_evidence_for_rows(
    session: Session, persona: Persona, evaluated_at: datetime
) -> list[EvidenceItemRow]:
    """A uveitis Condition entry -- an extra-articular manifestation associated with
    axSpA that claims data alone would not surface (AC-053) -- listed as top
    evidence for axSpA, joined to the patient's family-history intake answer when it
    also names uveitis.
    """
    conditions = session.scalars(
        select(FhirResource).where(
            FhirResource.persona_id == persona.id, FhirResource.resource_type == "Condition"
        )
    ).all()
    uveitis_condition = next(
        (
            row
            for row in conditions
            if axspa.condition_is_uveitis((row.data.get("code") or {}).get("text") or "")
        ),
        None,
    )
    if uveitis_condition is None:
        return []
    family_history = session.scalars(
        select(IntakeAnswer).where(
            IntakeAnswer.persona_id == persona.id, IntakeAnswer.question_key == "family_history"
        )
    ).first()
    description = axspa.UVEITIS_EVIDENCE_DESCRIPTION
    if family_history is not None and axspa.condition_is_uveitis(family_history.answer_value):
        description = f"{description}, {axspa.UVEITIS_INTAKE_JOIN_NOTE}"
    date_value = _record_date(uveitis_condition.data) or datetime.now(UTC)
    return [
        _new_evidence_row(
            persona,
            direction="for",
            description=description,
            date=date_value,
            source=_record_description(uveitis_condition.data),
            provenance=ProvenanceTag.RECORD.value,
            evaluated_at=evaluated_at,
        )
    ]


def _record_evidence_items(
    session: Session,
    persona: Persona,
    evidence_for_rows: list[EvidenceItemRow],
    evidence_against_rows: list[EvidenceItemRow],
) -> None:
    """Persist the freshly evaluated evidence items (AC-022, AC-023), replacing
    whatever this persona's previous case-summary run had recorded, so each row's id
    still resolves through the drill-down endpoint until the case summary is
    regenerated.
    """
    session.execute(delete(EvidenceItemRow).where(EvidenceItemRow.persona_id == persona.id))
    for row in [*evidence_for_rows, *evidence_against_rows]:
        session.add(row)
    session.flush()


def _to_evidence_item(row: EvidenceItemRow) -> EvidenceItem:
    return EvidenceItem(id=row.id, description=row.description, date=row.date, source=row.source)


def _conflicting_labels(session: Session, persona: Persona) -> list[ConflictingLabel]:
    """Record labels already in the persona's chart that conflict with the axSpA
    signal (AC-041, for example a fibromyalgia label alongside enthesitis and NSAID
    response), each paired with a plain-language note on why it may not fully
    explain the findings pointing toward axSpA. Empty when the persona's Condition
    entries carry no such label.
    """
    rows = session.scalars(
        select(FhirResource).where(
            FhirResource.persona_id == persona.id,
            FhirResource.resource_type.in_(["Condition", CLAIM_RESOURCE_TYPE]),
        )
    ).all()
    labels: list[ConflictingLabel] = []
    seen: set[str] = set()
    for row in rows:
        if row.resource_type == "Condition":
            text = ((row.data.get("code") or {}).get("text") or "").strip()
        else:
            # A claims line carries no FHIR Condition.code.text; its coded
            # description is the closest equivalent to a record label (AC-051).
            text = (row.data.get("description") or "").strip()
        if not text or text in seen:
            continue
        note = axspa.conflicting_label_note(text)
        if note is not None:
            labels.append(ConflictingLabel(label=text, note=note))
            seen.add(text)
    return labels


# The suggested workup catalog (AC-042): each item's name, the recognised criterion
# whose missing status triggers suggesting it (None means it is always suggested for
# a scored patient outside Insufficient history), and the reasoning text shown with
# it. Purely descriptive: no order, scheduling or billing data is ever attached
# (AC-043).
_WORKUP_CATALOG: list[tuple[str, str | None, str]] = [
    (
        "CRP",
        LABORATORY_EVIDENCE,
        "Laboratory evidence is missing for this patient; a CRP (C-reactive protein) "
        "test can help confirm or rule out the inflammatory activity associated with axSpA.",
    ),
    (
        "ESR",
        LABORATORY_EVIDENCE,
        "Laboratory evidence is missing for this patient; an ESR (erythrocyte "
        "sedimentation rate) test can help confirm or rule out ongoing inflammation.",
    ),
    (
        "HLA-B27",
        LABORATORY_EVIDENCE,
        "Laboratory evidence is missing for this patient; HLA-B27 testing can help "
        "confirm or rule out a genetic marker strongly associated with axSpA.",
    ),
    (
        "SI-joint MRI",
        IMAGING_EVIDENCE,
        "Imaging evidence is missing or inconclusive for this patient; an SI-joint "
        "MRI can help confirm or rule out sacroiliitis consistent with axSpA.",
    ),
]

# Always suggested for a scored patient outside Insufficient history (AC-042), so a
# specialist can weigh the full picture, whatever the rules and model signals show.
_RHEUMATOLOGY_REFERRAL_REASONING = (
    "A rheumatology referral is suggested so a specialist can weigh the full clinical "
    "picture and help confirm or rule out axSpA."
)


def suggested_workup(criteria: list[CriterionResult]) -> list[SuggestedWorkupItem]:
    """The suggested workup list with reasoning for each item (AC-042): CRP, ESR and
    HLA-B27 when laboratory evidence is missing, an SI-joint MRI when imaging
    evidence is missing, and a rheumatology referral always, for a scored patient.
    Every item is advisory only -- a short name and reasoning text, with no order,
    appointment, scheduling or billing data attached (AC-043).
    """
    missing_names = {c.name for c in criteria if c.status == CriterionStatus.MISSING}
    items = [
        SuggestedWorkupItem(item=name, reasoning=reasoning)
        for name, trigger_criterion, reasoning in _WORKUP_CATALOG
        if trigger_criterion is None or trigger_criterion in missing_names
    ]
    items.append(
        SuggestedWorkupItem(
            item="Rheumatology referral", reasoning=_RHEUMATOLOGY_REFERRAL_REASONING
        )
    )
    return items


def _record_suggested_workup(
    session: Session, persona: Persona, items: list[SuggestedWorkupItem]
) -> None:
    """Persist the freshly computed suggested workup (AC-042), replacing whatever
    this persona's previous case-summary run had recorded. Cleared entirely when the
    persona is Insufficient history, so no workup lingers from an earlier scoring.
    """
    session.execute(
        delete(SuggestedWorkupItemRow).where(SuggestedWorkupItemRow.persona_id == persona.id)
    )
    now = datetime.now(UTC)
    for workup_item in items:
        session.add(
            SuggestedWorkupItemRow(
                id=str(uuid4()),
                persona_id=persona.id,
                item=workup_item.item,
                reasoning=workup_item.reasoning,
                evaluated_at=now,
            )
        )
    session.flush()


def _combine_risk_tier(
    *,
    met_criteria_count: int,
    model_score: float | None,
    counter_evidence_present: bool,
    intake_complete: bool,
    history_insufficient: bool = False,
) -> RiskTier:
    """Merge the rules engine result and the model score into the single combined
    risk tier (AC-020). Too little history to produce a confident result -- the
    patient's symptom intake is not yet complete, or their reachable history is too
    short or sparse to score confidently (AC-024) -- is Insufficient history, never
    Low. A look-alike patient whose rules fire positive but whose imaging
    counter-evidence weighs against axSpA is never shown as High (AC-021): at best
    Moderate.
    """
    if not intake_complete or history_insufficient:
        return RiskTier.INSUFFICIENT_HISTORY
    rules_positive = met_criteria_count >= RULES_POSITIVE_MET_COUNT
    model_positive = model_score is not None and model_score >= MODEL_POSITIVE_SCORE
    if counter_evidence_present:
        return RiskTier.MODERATE if (rules_positive or model_positive) else RiskTier.LOW
    if rules_positive and model_positive:
        return RiskTier.HIGH
    if rules_positive or model_positive:
        return RiskTier.MODERATE
    return RiskTier.LOW


# Lowering the tier one step on a confirmed-negative post-workup outcome (AC-046):
# the flag proved unfounded, so the tier is corrected down rather than reset to Low
# outright, which would overstate what the negative workup actually rules out.
# Insufficient history is not a risk level, so a negative outcome leaves it as is.
_TIER_DOWNGRADE: dict[RiskTier, RiskTier] = {
    RiskTier.HIGH: RiskTier.MODERATE,
    RiskTier.MODERATE: RiskTier.LOW,
    RiskTier.LOW: RiskTier.LOW,
    RiskTier.INSUFFICIENT_HISTORY: RiskTier.INSUFFICIENT_HISTORY,
}

# A plain, non-alarming update for the patient side reflecting a recorded outcome
# (AC-047): no clinical jargon, no risk language, and no claim of a diagnosis either
# way.
_WORKUP_OUTCOME_PATIENT_UPDATE: dict[WorkupOutcomeValue, str] = {
    WorkupOutcomeValue.NEGATIVE: (
        "Good news: your recent follow-up workup came back negative, and your care "
        "team has updated your case to reflect that."
    ),
    WorkupOutcomeValue.POSITIVE: (
        "Your recent follow-up workup has been reviewed, and your care team will "
        "discuss the results and next steps with you at your visit."
    ),
}


# Shown on the patient side (AC-035) before any post-workup outcome has been recorded
# for the persona. No tier, score or disease name, and no claim either way: just a
# calm note that there is nothing to show yet.
_NO_OUTCOME_PATIENT_UPDATE = (
    "There's no update yet. Your care team will share one here once your workup results are in."
)


def _latest_workup_outcome(session: Session, persona: Persona) -> WorkupOutcome | None:
    """The persona's most recently recorded post-workup outcome, if any (AC-046)."""
    return session.scalars(
        select(WorkupOutcome)
        .where(WorkupOutcome.persona_id == persona.id)
        .order_by(WorkupOutcome.recorded_at.desc())
    ).first()


def _apply_workup_outcome_downgrade(tier: RiskTier, outcome: WorkupOutcome | None) -> RiskTier:
    """A recorded negative post-workup outcome lowers the tier one step to correct a
    flag that proved unfounded (AC-046); a positive outcome, or no outcome recorded
    yet, leaves the tier exactly as computed.
    """
    if outcome is not None and outcome.outcome == WorkupOutcomeValue.NEGATIVE.value:
        return _TIER_DOWNGRADE[tier]
    return tier


def _counter_evidence_present(session: Session, persona: Persona, evaluated_at: datetime) -> bool:
    """True when the persona carries any counter-evidence against axSpA (AC-021,
    AC-055): imaging findings favoring a look-alike, a normal/negative lab result, or
    a clearly negative NSAID response.
    """
    _, imaging_against_rows = _imaging_evidence_rows(session, persona, evaluated_at)
    lab_against_rows = _lab_evidence_against_rows(session, persona, evaluated_at)
    nsaid_against_rows = _nsaid_non_response_evidence_against(session, persona, evaluated_at)
    return bool(imaging_against_rows or lab_against_rows or nsaid_against_rows)


def _current_risk_tier(session: Session, persona: Persona, *, intake_complete: bool) -> RiskTier:
    """The persona's combined risk tier (AC-020), the same computation the case
    summary and worklist use, shared with workup-outcome recording so a freshly
    recorded outcome is downgraded from the tier that was actually in effect.
    """
    risk_result = _latest_risk_result(session, persona)
    model_score = risk_result.model_score if risk_result is not None else None
    criteria = evaluate_criteria(session, persona)
    met_criteria_count = sum(1 for c in criteria if c.status == CriterionStatus.MET)
    evaluated_at = datetime.now(UTC)
    history_span_days = _reachable_history_span_days(session, persona)
    history_insufficient = (
        history_span_days is not None and history_span_days < MIN_SUFFICIENT_HISTORY_DAYS
    )
    return _combine_risk_tier(
        met_criteria_count=met_criteria_count,
        model_score=model_score,
        counter_evidence_present=_counter_evidence_present(session, persona, evaluated_at),
        intake_complete=intake_complete,
        history_insufficient=history_insufficient,
    )


def record_workup_outcome(
    session: Session,
    persona: Persona,
    outcome: WorkupOutcomeValue,
    details: str | None,
) -> WorkupOutcomeResponse:
    """Save the post-workup outcome (HLA-B27, CRP, MRI) for a flagged persona
    (AC-046): a negative outcome lowers the persona's combined risk tier one step to
    correct a flag that proved unfounded, and a plain, non-alarming update becomes
    available on the patient side reflecting it (AC-047).
    """
    now = datetime.now(UTC)
    row = WorkupOutcome(
        id=str(uuid4()),
        persona_id=persona.id,
        outcome=outcome.value,
        details=details,
        recorded_at=now,
    )
    session.add(row)
    session.flush()

    answered_keys = {
        r.question_key
        for r in session.scalars(
            select(IntakeAnswer).where(IntakeAnswer.persona_id == persona.id)
        ).all()
    }
    intake_complete = len(answered_keys) >= len(INTAKE_QUESTIONS)
    tier = _current_risk_tier(session, persona, intake_complete=intake_complete)
    tier = _apply_workup_outcome_downgrade(tier, row)

    return WorkupOutcomeResponse(
        saved=True,
        outcome=outcome,
        risk_tier=tier,
        patient_update=_WORKUP_OUTCOME_PATIENT_UPDATE[outcome],
    )


def get_patient_update(session: Session, persona: Persona) -> PatientUpdateResponse:
    """The plain-language, non-alarming update for the patient side (AC-035): what was
    checked and what was ruled out, built from the persona's most recently recorded
    post-workup outcome. Never includes a risk score, risk tier or named likely
    disease anywhere (NFR-006). Before any outcome has been recorded, a calm
    placeholder is shown instead.
    """
    outcome = _latest_workup_outcome(session, persona)
    if outcome is None:
        return PatientUpdateResponse(update_text=_NO_OUTCOME_PATIENT_UPDATE)
    return PatientUpdateResponse(
        update_text=_WORKUP_OUTCOME_PATIENT_UPDATE[WorkupOutcomeValue(outcome.outcome)]
    )


def record_decision(
    db: Session, persona: Persona, decision: DecisionValue, reason: str
) -> ClinicianDecisionResponse:
    """Save a clinician's decision and reason against this persona's case (AC-044),
    retained for later engine tuning with no automated retraining pipeline running
    on it (AC-045, NFR-013).
    """
    now = datetime.now(UTC)
    db.add(
        ClinicianDecision(
            id=str(uuid4()),
            persona_id=persona.id,
            decision=decision.value,
            reason=reason,
            recorded_at=now,
        )
    )
    db.flush()
    return ClinicianDecisionResponse(saved=True, decision=decision, reason=reason, recorded_at=now)


def _latest_decision(db: Session, persona: Persona) -> ClinicianDecision | None:
    """The persona's most recently recorded clinician decision, if any (AC-044)."""
    return db.scalars(
        select(ClinicianDecision)
        .where(ClinicianDecision.persona_id == persona.id)
        .order_by(ClinicianDecision.recorded_at.desc())
    ).first()


def get_case_summary(session: Session, persona: Persona) -> CaseSummaryResponse:
    """The clinician one-page summary of the persona's recognised ASAS/SPARTAN
    criteria, each marked explicitly met or missing and, when met, linked to the
    timeline entries that satisfied it (AC-016, AC-017), and the single combined
    risk tier merging the rules result and the model score (AC-020), downgraded
    and never High for a look-alike patient whose imaging counter-evidence weighs
    against axSpA, which is listed as evidence against (AC-021), each evidence item
    traceable to its source timeline entry (AC-022, AC-023). Raises
    PERSONA_NOT_SCORED when the persona has not been scored yet.
    """
    answered_keys = {
        row.question_key
        for row in session.scalars(
            select(IntakeAnswer).where(IntakeAnswer.persona_id == persona.id)
        ).all()
    }
    intake_complete = len(answered_keys) >= len(INTAKE_QUESTIONS)

    risk_result = _latest_risk_result(session, persona)
    # Too little history (an incomplete intake) is reported as Insufficient history
    # regardless of scoring; once the intake is complete, the ingest pipeline is
    # expected to have scored the persona already, so a missing score at that point
    # is rejected rather than silently treated as Insufficient history.
    if intake_complete and risk_result is None:
        raise HTTPException(*PERSONA_NOT_SCORED)
    model_score = risk_result.model_score if risk_result is not None else None

    criteria = evaluate_criteria(session, persona)
    met_criteria_count = sum(1 for c in criteria if c.status == CriterionStatus.MET)

    evaluated_at = datetime.now(UTC)
    uveitis_for_rows = _uveitis_evidence_for_rows(session, persona, evaluated_at)
    criteria_for_rows = _criteria_evidence_rows(persona, criteria, evaluated_at)
    imaging_for_rows, imaging_against_rows = _imaging_evidence_rows(session, persona, evaluated_at)
    lab_against_rows = _lab_evidence_against_rows(session, persona, evaluated_at)
    nsaid_against_rows = _nsaid_non_response_evidence_against(session, persona, evaluated_at)
    # The uveitis finding, when present, is shown first (AC-053's "top evidence").
    evidence_for_rows = uveitis_for_rows + criteria_for_rows + imaging_for_rows
    evidence_against_rows = imaging_against_rows + lab_against_rows + nsaid_against_rows
    _record_evidence_items(session, persona, evidence_for_rows, evidence_against_rows)
    evidence_for = [_to_evidence_item(row) for row in evidence_for_rows]
    evidence_against = [_to_evidence_item(row) for row in evidence_against_rows]

    history_span_days = _reachable_history_span_days(session, persona)
    history_insufficient = (
        history_span_days is not None and history_span_days < MIN_SUFFICIENT_HISTORY_DAYS
    )

    tier = _combine_risk_tier(
        met_criteria_count=met_criteria_count,
        model_score=model_score,
        counter_evidence_present=bool(evidence_against),
        intake_complete=intake_complete,
        history_insufficient=history_insufficient,
    )
    # A recorded negative post-workup outcome corrects an earlier flag that proved
    # unfounded, so the tier shown here stays lowered on every later view (AC-046).
    tier = _apply_workup_outcome_downgrade(tier, _latest_workup_outcome(session, persona))

    what_we_need = (
        _what_we_need(persona, intake_complete=intake_complete, history_span_days=history_span_days)
        if tier == RiskTier.INSUFFICIENT_HISTORY
        else []
    )

    # A suggested workup is shown for a scored patient who is not in the Insufficient
    # history state (AC-042); none is shown otherwise (AC-025's "what we need" covers
    # that case instead).
    workup = suggested_workup(criteria) if tier != RiskTier.INSUFFICIENT_HISTORY else []
    _record_suggested_workup(session, persona, workup)

    latest_decision = _latest_decision(session, persona)

    return CaseSummaryResponse(
        risk_tier=tier,
        evidence_for=evidence_for,
        evidence_against=evidence_against,
        criteria=criteria,
        conflicting_labels=_conflicting_labels(session, persona),
        suggested_workup=workup,
        what_we_need=what_we_need,
        decision=DecisionValue(latest_decision.decision) if latest_decision else None,
        decision_reason=latest_decision.reason if latest_decision else None,
    )


# A synthetic entry marking the point in the copilot journey where it would have
# flagged the persona (AC-048, AC-049): not a real timeline_entries row, just the
# replay's way of showing where the copilot's journey ends early.
_COPILOT_FLAG_DESCRIPTION = "Copilot flags possible axSpA from the facts available so far"


def get_odyssey_replay(session: Session, persona: Persona) -> OdysseyReplayResponse:
    """The side-by-side odyssey replay (AC-048): the real journey as it actually
    happened, the copilot journey showing the copilot would have flagged the persona
    earlier, and the facts from the real journey that accumulated in between but were
    never connected until the real, later diagnosis. lead_time_days is how much
    earlier the copilot would have flagged the persona than its simulated diagnosis
    date (AC-049). Raises PERSONA_NOT_SCORED when the persona has not been scored yet.
    """
    if _latest_risk_result(session, persona) is None:
        raise HTTPException(*PERSONA_NOT_SCORED)

    real_journey = [entry for entry in get_timeline(session, persona) if not entry.is_gap]

    now = datetime.now(UTC)
    diagnosis_date = persona.simulated_diagnosis_date or (
        max(entry.date for entry in real_journey) if real_journey else now
    )
    flag_date = persona.copilot_flag_date or diagnosis_date
    lead_time_days = max(0, (diagnosis_date - flag_date).days)

    copilot_journey = [entry for entry in real_journey if entry.date <= flag_date]
    copilot_journey.append(
        TimelineEntry(
            date=flag_date,
            description=_COPILOT_FLAG_DESCRIPTION,
            provenance=ProvenanceTag.RECORD,
        )
    )
    copilot_journey.sort(key=lambda entry: entry.date)

    unconnected_facts = [
        entry for entry in real_journey if flag_date < entry.date <= diagnosis_date
    ]

    return OdysseyReplayResponse(
        real_journey=real_journey,
        copilot_journey=copilot_journey,
        unconnected_facts=unconnected_facts,
        lead_time_days=lead_time_days,
    )


def _one_line_reason(
    *,
    tier: RiskTier,
    counter_evidence_present: bool,
) -> str:
    """The single-sentence reason shown for a worklist row's tier (AC-036), mirroring
    the branches _combine_risk_tier used to reach it so the two never disagree. The
    worklist only ever reaches Insufficient history through a too-short or too-sparse
    reachable history (AC-037), never through an incomplete intake.
    """
    if tier == RiskTier.INSUFFICIENT_HISTORY:
        return "Reachable history too short to score confidently"
    if tier == RiskTier.HIGH:
        return "Meets ASAS criteria with strong inflammatory pattern"
    if tier == RiskTier.MODERATE:
        if counter_evidence_present:
            return "Positive symptom pattern but imaging findings weigh against axSpA"
        return "Some inflammatory signals found but not enough to confirm axSpA"
    return "No significant inflammatory signals found"


def _reachable_history_months(session: Session, persona: Persona) -> int:
    """How many months of history are reachable for this persona (AC-036): the span
    from the point before which no records are reachable (AC-008), or the earliest
    reachable record when the persona carries no such cutoff, to its latest dated
    record, claim or intake entry. Zero when the persona has no dated entries yet.
    """
    real_entries = [entry for entry in get_timeline(session, persona) if not entry.is_gap]
    if not real_entries:
        return 0
    start = (
        persona.records_reachable_from
        if persona.records_reachable_from is not None
        else min(entry.date for entry in real_entries)
    )
    end = max(entry.date for entry in real_entries)
    if end < start:
        end = start
    days = (end - start).total_seconds() / 86400
    return round(days / 30.44)


# Sort position for each tier on the worklist (AC-036): most urgent first. Insufficient
# history sorts last -- it is not a risk level, so it is never ranked above Low (AC-037).
_WORKLIST_TIER_ORDER: dict[RiskTier, int] = {
    RiskTier.HIGH: 0,
    RiskTier.MODERATE: 1,
    RiskTier.LOW: 2,
    RiskTier.INSUFFICIENT_HISTORY: 3,
}


def get_worklist(session: Session) -> WorklistResponse:
    """Every ingested patient, sorted by combined risk tier from highest to lowest
    (AC-036), each row showing the tier, a one-line reason and how many months of
    history are reachable. A patient in the Insufficient history state is always
    shown as such and never as Low (AC-037).
    """
    personas = session.scalars(
        select(Persona).where(Persona.ingested_at.is_not(None)).order_by(Persona.id)
    ).all()

    rows: list[WorklistRow] = []
    for persona in personas:
        # Unlike the case summary's tier (AC-024), the worklist's Insufficient history
        # (AC-037) is driven only by a too-short or too-sparse reachable history, never
        # by an incomplete intake: an ingested patient who has not done intake yet still
        # gets a Low/Moderate/High tier from whatever rules and model signal exist.
        risk_result = _latest_risk_result(session, persona)
        model_score = risk_result.model_score if risk_result is not None else None

        criteria = evaluate_criteria(session, persona)
        met_criteria_count = sum(1 for c in criteria if c.status == CriterionStatus.MET)

        evaluated_at = datetime.now(UTC)
        counter_evidence_present = _counter_evidence_present(session, persona, evaluated_at)

        history_span_days = _reachable_history_span_days(session, persona)
        history_insufficient = (
            history_span_days is not None and history_span_days < MIN_SUFFICIENT_HISTORY_DAYS
        )

        tier = _combine_risk_tier(
            met_criteria_count=met_criteria_count,
            model_score=model_score,
            counter_evidence_present=counter_evidence_present,
            intake_complete=True,
            history_insufficient=history_insufficient,
        )
        reason = _one_line_reason(
            tier=tier,
            counter_evidence_present=counter_evidence_present,
        )
        rows.append(
            WorklistRow(
                persona_id=PersonaId(persona.id),
                display_name=persona.display_name,
                tier=tier,
                one_line_reason=reason,
                reachable_history_months=_reachable_history_months(session, persona),
            )
        )

    rows.sort(key=lambda row: _WORKLIST_TIER_ORDER[row.tier])
    return WorklistResponse(rows=rows)


# Plain-language text for the visit-prep summary (AC-031), one per recognised
# criterion an intake pattern can satisfy (CRITERIA_NAMES), with no disease name and
# no risk language anywhere (AC-032, NFR-006): only what the patient told us, in their
# own terms.
_PATTERN_DESCRIPTIONS: dict[str, str] = {
    axspa.INFLAMMATORY_BACK_PAIN_PATTERN: (
        "Morning stiffness, pain that wakes you at night, and pain that eases with "
        "movement rather than rest form a pattern worth raising with your clinician."
    ),
    axspa.NSAID_RESPONSE: (
        "Your pain responds well to anti-inflammatory medication, which is worth "
        "mentioning at your visit."
    ),
    axspa.FAMILY_HISTORY: (
        "The family history you reported is worth mentioning to your clinician."
    ),
    axspa.ALTERNATING_BUTTOCK_PAIN: (
        "Pain that alternates between the left and right side is a pattern worth "
        "raising with your clinician."
    ),
}

# One suggested question per pattern above, again with no disease name and no risk
# language (AC-032, NFR-006).
_QUESTION_PROMPTS: dict[str, str] = {
    axspa.INFLAMMATORY_BACK_PAIN_PATTERN: (
        "What could explain stiffness and pain that improve with movement rather than rest?"
    ),
    axspa.NSAID_RESPONSE: (
        "Does it change what we should look into that anti-inflammatory medication helps my pain?"
    ),
    axspa.FAMILY_HISTORY: "Does my family history change what we should look into?",
    axspa.ALTERNATING_BUTTOCK_PAIN: "What could cause pain that switches sides like this?",
}

# Always offered, whatever the patient's answers were, so the summary never leaves
# with an empty list of questions to ask (AC-031).
_DEFAULT_QUESTIONS: list[str] = [
    "What tests or next steps would help explain the patterns in my history?",
    "Is there anything in my timeline you'd like me to say more about?",
]

# Shown when no recognised pattern was met, so the list of patterns is never empty.
_NO_PATTERN_FALLBACK = (
    "Nothing specific stood out as a pattern from your answers; bring up anything "
    "that feels significant to you."
)


def _timeline_story(entries: list[TimelineEntry]) -> str:
    """A short plain-language account of the persona's merged timeline (AC-031): how
    many entries it holds and the span of dates it covers. Carries no clinical
    interpretation and no risk information (AC-032, NFR-006).
    """
    real_entries = [entry for entry in entries if not entry.is_gap]
    if not real_entries:
        return "There is no timeline history recorded yet."
    first = min(entry.date for entry in real_entries)
    last = max(entry.date for entry in real_entries)
    span = (
        f"from {first.date().isoformat()} to {last.date().isoformat()}"
        if first.date() != last.date()
        else f"on {first.date().isoformat()}"
    )
    entry_word = "entry" if len(real_entries) == 1 else "entries"
    return (
        f"Your timeline holds {len(real_entries)} {entry_word} {span}, drawn from "
        "your medical records, insurance claims and what you told us."
    )


def get_visit_prep(session: Session, persona: Persona) -> VisitPrepResponse:
    """The patient's visit-prep summary: a plain-language account of their timeline,
    the patterns worth raising with their clinician, and suggested questions to ask
    (AC-031), built from timeline_entries and intake_answers. Never includes a risk
    tier, risk score or named likely disease anywhere (AC-032, NFR-006), even though
    this persona may have an internally stored score and tier. Raises
    VISIT_PREP_INTAKE_INCOMPLETE when intake has not been completed yet.
    """
    rows = session.scalars(select(IntakeAnswer).where(IntakeAnswer.persona_id == persona.id)).all()
    answered_keys = {row.question_key for row in rows}
    if any(q.key not in answered_keys for q in INTAKE_QUESTIONS):
        raise HTTPException(*VISIT_PREP_INTAKE_INCOMPLETE)

    entries = get_timeline(session, persona)
    criteria = evaluate_criteria(session, persona)
    met_names = {
        criterion.name for criterion in criteria if criterion.status == CriterionStatus.MET
    }

    patterns = [
        _PATTERN_DESCRIPTIONS[name]
        for name in CRITERIA_NAMES
        if name in met_names and name in _PATTERN_DESCRIPTIONS
    ]
    if not patterns:
        patterns = [_NO_PATTERN_FALLBACK]

    questions = [
        _QUESTION_PROMPTS[name]
        for name in CRITERIA_NAMES
        if name in met_names and name in _QUESTION_PROMPTS
    ]
    questions.extend(_DEFAULT_QUESTIONS)

    story = _timeline_story(entries)
    latest_outcome = _latest_workup_outcome(session, persona)
    if latest_outcome is not None:
        # A recorded outcome's plain, non-alarming update is available on the patient
        # side the next time they view their case (AC-047), with no tier, score or
        # disease name attached (AC-032, NFR-006).
        story = (
            f"{story} {_WORKUP_OUTCOME_PATIENT_UPDATE[WorkupOutcomeValue(latest_outcome.outcome)]}"
        )

    return VisitPrepResponse(
        timeline_story=story,
        patterns_to_raise=patterns,
        questions_to_ask=questions,
    )


def get_evidence_source(
    session: Session, persona: Persona, evidence_id: str
) -> EvidenceSourceResponse:
    """The source timeline entry one evidence item on the case summary is traceable
    to (AC-022, AC-023): its date, description and provenance. Raises
    EVIDENCE_NOT_FOUND when the id names no evidence item recorded for this persona
    (whether it never existed or the case summary has since been regenerated).
    """
    row = session.scalars(
        select(EvidenceItemRow).where(
            EvidenceItemRow.id == evidence_id, EvidenceItemRow.persona_id == persona.id
        )
    ).first()
    if row is None:
        raise HTTPException(*EVIDENCE_NOT_FOUND)
    return EvidenceSourceResponse(
        date=row.date, description=row.source, provenance=ProvenanceTag(row.provenance)
    )


def _qr_png_data_url(data: str) -> str:
    """A QR code PNG, inlined as a data URL, so the response carries the image itself
    rather than naming a file the caller must separately fetch (AC-033).
    """
    image = qrcode.make(data)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def share_case(session: Session, persona: Persona) -> ShareResponse:
    """Generate a shareable link and a QR code for the patient's prepared case
    (AC-033): an invite bound to this persona with role clinician, so a clinician who
    opens the link or scans the code and calls POST /auth/redeem with its token reaches
    the clinician case view for this persona (AC-034), with no real EHR inbox or
    referral-network integration involved. Raises SHARE_NOT_READY when the patient's
    intake, and so the visit-prep summary, is not yet complete.
    """
    answered_keys = {
        row.question_key
        for row in session.scalars(
            select(IntakeAnswer).where(IntakeAnswer.persona_id == persona.id)
        ).all()
    }
    if any(q.key not in answered_keys for q in INTAKE_QUESTIONS):
        raise HTTPException(*SHARE_NOT_READY)

    now = datetime.now(UTC)
    token = f"share-tok-{secrets.token_urlsafe(16)}"
    session.add(
        Invite(
            id=str(uuid4()),
            token=token,
            persona_id=persona.id,
            role=PersonaRole.CLINICIAN.value,
            expires_at=now + SHARE_LINK_LIFETIME,
            redeemed_at=None,
            created_at=now,
        )
    )
    session.flush()
    share_url = f"{PUBLIC_WEB_BASE_URL}/share/{token}"
    return ShareResponse(share_url=share_url, qr_png_url=_qr_png_data_url(share_url))


def score_persona(session: Session, persona: Persona) -> RiskResult:
    """Apply the most recently trained model artifact to the persona's ingested data
    and record the resulting score (AC-019). Raises MODEL_NOT_TRAINED when no model
    has been trained yet.
    """
    artifact = _latest_model_artifact(session)
    if artifact is None:
        raise HTTPException(*MODEL_NOT_TRAINED)
    model = joblib.load(io.BytesIO(artifact.artifact_blob))
    feature_vector = _persona_feature_vector(session, persona)
    score = float(model.predict_proba([feature_vector])[0][1])
    result = RiskResult(
        id=str(uuid4()),
        persona_id=persona.id,
        model_artifact_id=artifact.id,
        model_score=score,
        created_at=datetime.now(UTC),
    )
    session.add(result)
    session.flush()
    return result
