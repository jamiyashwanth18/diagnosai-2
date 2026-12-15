"""The backing services this application is configured to reach, the FHIR ingestion
pipeline, and the business logic behind invite redemption, persona picks and the
persona-pick screen's listing.
"""

import csv
import io
import json
import os
import secrets
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import joblib
from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from xgboost import XGBClassifier

from app import llm
from app.conditions import axspa
from app.errors import (
    INTAKE_INCOMPLETE,
    INTAKE_QUESTION_NOT_FOUND,
    INVITE_INVALID,
    MODEL_NOT_TRAINED,
)
from app.models import CriteriaResult as CriteriaResultModel
from app.models import (
    FhirResource,
    ImagingFinding,
    IntakeAnswer,
    Invite,
    ModelArtifact,
    Persona,
    RiskResult,
)
from app.models import Session as SessionModel
from app.schemas import (
    CriteriaResult,
    EvidenceItem,
    ImagingEvidenceDirection,
    ImagingEvidenceItem,
    IntakeAnswerResponse,
    IntakeOption,
    IntakeQuestion,
    IntakeResponse,
    IntakeSubmitResponse,
    PersonaId,
    PersonaRead,
    PersonaRole,
    ProvenanceTag,
    RedeemRequest,
    RedeemResponse,
    RiskTier,
    TimelineEntry,
    TrainModelResponse,
)

SERVICES = {
    "redis-queue": "REDIS_URL",
}

# How long a redeemed session (invite link or persona pick) stays valid.
SESSION_LIFETIME = timedelta(hours=12)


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


# A radiology report entry's resource type (SUPPORTED_RESOURCE_TYPES label) and the
# FHIR field its report text lives in (AC-026).
RADIOLOGY_REPORT_TYPE = "DiagnosticReport"
_REPORT_TEXT_FIELD = "conclusion"


def _report_text(resource: dict) -> str | None:
    """This radiology report entry's free text, or None when it carries none (not
    every DiagnosticReport is a radiology report with interpretable text).
    """
    text = resource.get(_REPORT_TEXT_FIELD)
    return text.strip() if isinstance(text, str) and text.strip() else None


def interpret_imaging(session: Session, persona: Persona) -> None:
    """Interpret every radiology report entry this persona has that has not already
    been interpreted (AC-026): read its report text via the hosted LLM and store the
    extracted sacroiliitis/erosion findings as evidence linked to that report entry.

    When no hosted LLM API key is configured, scoring must still complete using the
    remaining signals (AC-027, NFR-009): a row recording the missing interpretation is
    stored instead of calling the LLM, and `llm_available` is False rather than the
    finding being silently treated as negative.
    """
    reports = session.scalars(
        select(FhirResource).where(
            FhirResource.persona_id == persona.id,
            FhirResource.resource_type == RADIOLOGY_REPORT_TYPE,
        )
    ).all()
    already_interpreted = set(
        session.scalars(
            select(ImagingFinding.report_resource_id).where(ImagingFinding.persona_id == persona.id)
        ).all()
    )
    now = datetime.now(UTC)
    for report in reports:
        if report.id in already_interpreted:
            continue
        report_text = _report_text(report.data)
        if report_text is None:
            continue
        if not llm.is_configured():
            session.add(
                ImagingFinding(
                    id=str(uuid4()),
                    persona_id=persona.id,
                    report_resource_id=report.id,
                    findings={},
                    llm_available=False,
                    cited_text=None,
                    weighs_against_axspa=None,
                    created_at=now,
                )
            )
            continue
        interpretation = llm.interpret_report_text(report_text)
        session.add(
            ImagingFinding(
                id=str(uuid4()),
                persona_id=persona.id,
                report_resource_id=report.id,
                findings={
                    "sclerosis_pattern": interpretation.sclerosis_pattern,
                    "erosions_present": interpretation.erosions_present,
                    "bone_marrow_edema": interpretation.bone_marrow_edema,
                    "summary": interpretation.summary,
                },
                llm_available=True,
                cited_text=report_text,
                weighs_against_axspa=interpretation.weighs_against_axspa,
                created_at=now,
            )
        )
    session.flush()


def get_imaging_evidence(session: Session, persona: Persona) -> list[ImagingEvidenceItem]:
    """This persona's interpreted imaging findings assembled as evidence (AC-026),
    including the evidence-against items a look-alike pattern produces (AC-028). A
    report whose interpretation is missing because no LLM API key was configured is
    still listed, with `llmAvailable` False and no direction, rather than being
    dropped or counted as negative (AC-027).
    """
    rows = session.scalars(
        select(ImagingFinding)
        .where(ImagingFinding.persona_id == persona.id)
        .order_by(ImagingFinding.created_at)
    ).all()
    items: list[ImagingEvidenceItem] = []
    for row in rows:
        if not row.llm_available:
            items.append(
                ImagingEvidenceItem(
                    report_entry_id=row.report_resource_id,
                    llm_available=False,
                    direction=None,
                    summary="No hosted LLM API key is configured, so this radiology "
                    "report was not read. Scoring finished on the remaining signals.",
                )
            )
            continue
        direction = (
            ImagingEvidenceDirection.AGAINST
            if row.weighs_against_axspa
            else ImagingEvidenceDirection.FOR
        )
        items.append(
            ImagingEvidenceItem(
                report_entry_id=row.report_resource_id,
                llm_available=True,
                direction=direction,
                summary=row.findings.get("summary", ""),
            )
        )
    return items


# The missing-signal note recorded when a radiology report entry could not be
# interpreted because no hosted LLM API key was configured (AC-027): it must plainly
# say so, never silently counted as evidence against axSpA.
_MISSING_IMAGING_SIGNAL = "Imaging interpretation is missing: no hosted LLM API key is configured."


def get_axspa_evidence(
    session: Session, persona: Persona
) -> tuple[list[EvidenceItem], list[EvidenceItem], list[str]]:
    """The persona's imaging evidence for and against axSpA, assembled for the case
    summary (AC-026, AC-028), each linked to the date and provenance of the timeline
    entry (the radiology report) it came from; plus the missing-signal note (AC-027)
    for a report whose interpretation could not run, reported rather than silently
    treated as negative.
    """
    entries_by_id = {entry.id: entry for entry in get_timeline(session, persona)}
    evidence_for: list[EvidenceItem] = []
    evidence_against: list[EvidenceItem] = []
    missing_signals: list[str] = []
    for item in get_imaging_evidence(session, persona):
        if not item.llm_available:
            missing_signals.append(_MISSING_IMAGING_SIGNAL)
            continue
        entry = entries_by_id.get(item.report_entry_id)
        if entry is None:
            continue
        evidence_item = EvidenceItem(
            description=item.summary, date=entry.date, source=entry.provenance
        )
        if item.direction == ImagingEvidenceDirection.AGAINST:
            evidence_against.append(evidence_item)
        else:
            evidence_for.append(evidence_item)
    return evidence_for, evidence_against, missing_signals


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
    interpret_imaging(session, persona)
    evaluate_criteria(session, persona)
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
    """The record-sourced resource's plain description (AC-007). A DiagnosticReport
    with a conclusion uses that (so a finding like sacroiliitis is visible, not just
    "Diagnostic report"); the rest fall back to their fixed or text-path description.
    """
    resource_type = resource.get("resourceType", "Record")
    if resource_type == "DiagnosticReport":
        conclusion = resource.get("conclusion")
        if conclusion:
            return conclusion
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
                    id=row.id,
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
                    id=row.id,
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
                    id=row.id,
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
                id=f"gap-{persona.id}",
                date=gap_date,
                description="No records are reachable before this point.",
                provenance=ProvenanceTag.RECORD,
                is_gap=True,
            ),
        )
    return entries


# The ASAS/SPARTAN rules engine (AC-016, AC-017): walks a persona's timeline looking
# for the signals each axSpA criterion needs, reporting each either met (with the
# timeline entries that satisfied it) or missing, so none is ever silently omitted.
# The criteria themselves, their signal keywords and the age threshold are axSpA's
# condition configuration (app/conditions/axspa.py), kept separate from this generic
# walk so a future condition pack only has to supply its own module (AC-029, AC-030,
# NFR-010).
CRITERIA_DEFINITIONS = axspa.CRITERIA_DEFINITIONS


def _patient_birth_date(session: Session, persona: Persona) -> date | None:
    """The persona's own supplied birth date, parsed from its Patient resource, if any."""
    patient = session.scalars(
        select(FhirResource).where(
            FhirResource.persona_id == persona.id, FhirResource.resource_type == "Patient"
        )
    ).first()
    if patient is None:
        return None
    birth_date = patient.data.get("birthDate")
    if not birth_date:
        return None
    return date.fromisoformat(birth_date)


def evaluate_criteria(session: Session, persona: Persona) -> list[CriteriaResult]:
    """Evaluate every defined ASAS/SPARTAN criterion against the persona's timeline
    (AC-016): each is reported met, linked to the timeline entries that satisfied it, or
    missing, so none is silently omitted (AC-017). Persists each result so the case
    summary's criteria_results stay available between reads, even before the next ingest.
    """
    entries = [entry for entry in get_timeline(session, persona) if not entry.is_gap]
    birth_date = _patient_birth_date(session, persona)

    back_pain_entry = next(
        (
            entry
            for entry in entries
            if axspa.mentions_any(entry.description, axspa.BACK_PAIN_KEYWORDS)
            and birth_date is not None
            and axspa.age_at(birth_date, entry.date) < axspa.AGE_LIMIT_YEARS
        ),
        None,
    )
    asas_flag_entry = next(
        (entry for entry in entries if axspa.is_asas_flag(entry.description)), None
    )
    sacroiliitis_entry = next(
        (
            entry
            for entry in entries
            if axspa.mentions_any(entry.description, axspa.SACROILIITIS_KEYWORDS)
        ),
        None,
    )
    spa_feature_entry = next(
        (
            entry
            for entry in entries
            if axspa.mentions_any(entry.description, axspa.SPA_FEATURE_KEYWORDS)
        ),
        None,
    )

    required_entries: dict[str, list[TimelineEntry | None]] = {
        "back_pain_before_45_with_asas_flag": [back_pain_entry, asas_flag_entry],
        "sacroiliitis_on_imaging_with_spa_feature": [sacroiliitis_entry, spa_feature_entry],
    }

    now = datetime.now(UTC)
    results: list[CriteriaResult] = []
    for criterion_key, label in CRITERIA_DEFINITIONS:
        candidates = required_entries[criterion_key]
        matched = [entry for entry in candidates if entry is not None]
        met = len(matched) == len(candidates)
        timeline_entry_ids = [entry.id for entry in matched] if met else []
        _store_criteria_result(session, persona, criterion_key, met, timeline_entry_ids, now)
        results.append(
            CriteriaResult(
                key=criterion_key,
                label=label,
                met=met,
                linked_entry_ids=timeline_entry_ids,
            )
        )
    return results


# The internal status string _store_criteria_result persists (not part of the API: the
# API reports `met` as a plain boolean instead).
_MET_STATUS = "met"
_MISSING_STATUS = "missing"


def _store_criteria_result(
    session: Session,
    persona: Persona,
    criterion_key: str,
    met: bool,
    timeline_entry_ids: list[str],
    evaluated_at: datetime,
) -> None:
    status = _MET_STATUS if met else _MISSING_STATUS
    row = session.scalars(
        select(CriteriaResultModel).where(
            CriteriaResultModel.persona_id == persona.id,
            CriteriaResultModel.criterion_key == criterion_key,
        )
    ).first()
    if row is None:
        session.add(
            CriteriaResultModel(
                id=str(uuid4()),
                persona_id=persona.id,
                criterion_key=criterion_key,
                status=status,
                timeline_entry_ids=timeline_entry_ids,
                evaluated_at=evaluated_at,
            )
        )
    else:
        row.status = status
        row.timeline_entry_ids = timeline_entry_ids
        row.evaluated_at = evaluated_at
    session.flush()


def get_criteria_results(session: Session, persona: Persona) -> list[CriteriaResult]:
    """The persona's ASAS/SPARTAN criteria, from their last evaluation (run during
    ingest), or the full defined set reported missing when the persona has never been
    ingested: no criterion is ever silently omitted (AC-017).
    """
    rows = {
        row.criterion_key: row
        for row in session.scalars(
            select(CriteriaResultModel).where(CriteriaResultModel.persona_id == persona.id)
        ).all()
    }
    results: list[CriteriaResult] = []
    for criterion_key, label in CRITERIA_DEFINITIONS:
        row = rows.get(criterion_key)
        if row is None:
            results.append(
                CriteriaResult(
                    key=criterion_key,
                    label=label,
                    met=False,
                    linked_entry_ids=[],
                )
            )
        else:
            results.append(
                CriteriaResult(
                    key=criterion_key,
                    label=label,
                    met=row.status == _MET_STATUS,
                    linked_entry_ids=list(row.timeline_entry_ids or []),
                )
            )
    return results


def get_risk_tier(criteria: list[CriteriaResult]) -> RiskTier:
    """The combined axSpA risk tier for these ASAS/SPARTAN criteria results, read off
    the met-count thresholds defined in this condition's configuration (AC-029,
    NFR-010): a future condition pack supplies its own thresholds the same way.
    """
    met_count = sum(1 for result in criteria if result.met)
    return axspa.tier_for_met_count(met_count)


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
