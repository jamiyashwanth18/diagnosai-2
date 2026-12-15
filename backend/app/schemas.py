"""Pydantic request and response models.

One pair per entity in the approved data model, plus the placeholder every
generated route returns until it has been implemented. Every model is an ApiModel,
so its JSON uses camelCase names (app/api_model.py).
"""

from datetime import datetime
from enum import StrEnum

from pydantic import model_validator

from app.api_model import ApiModel


class PersonaId(StrEnum):
    """The synthetic demo personas the persona-pick screen offers."""

    SYNTH_HERO_01 = "synth-hero-01"
    SYNTH_HERO_02 = "synth-hero-02"
    SYNTH_HERO_03 = "synth-hero-03"
    SYNTH_HERO_04 = "synth-hero-04"
    SYNTH_HERO_05 = "synth-hero-05"
    SYNTH_HERO_06 = "synth-hero-06"


class PersonaRole(StrEnum):
    PATIENT = "patient"
    CLINICIAN = "clinician"


class RedeemRequest(ApiModel):
    """Either an invite token (clinician-issued link) or a persona pick (role required)."""

    invite_token: str | None = None
    persona_id: PersonaId | None = None
    role: PersonaRole | None = None

    @model_validator(mode="after")
    def _check_identifying_field(self) -> "RedeemRequest":
        if not self.invite_token and not self.persona_id:
            raise ValueError("Provide either inviteToken or personaId and role.")
        if self.persona_id and not self.invite_token and self.role is None:
            raise ValueError("Provide a role with personaId.")
        return self


class RedeemResponse(ApiModel):
    token: str
    role: PersonaRole
    persona_id: PersonaId
    expires_at: datetime


class LogoutResponse(ApiModel):
    """What POST /auth/logout returns once the current session's token is revoked."""

    revoked: bool


class PersonaRead(ApiModel):
    id: PersonaId
    cohort_code: str
    display_name: str
    is_synthetic: bool


class StubResponse(ApiModel):
    """What a generated route returns until someone implements it.

    A stub that returns a typed body rather than raising keeps the service
    startable and its OpenAPI document complete, so the frontend can be built
    against the agreed shape while the handlers are still being written.
    """

    endpoint: str
    status: str = "not_implemented"
    detail: str = "Scaffolded from the approved API spec; no behaviour yet."


class UserCreate(ApiModel):
    email: str
    role: str


class UserRead(ApiModel):
    id: str
    email: str
    role: str


class IngestResponse(ApiModel):
    """What POST /personas/{id}/ingest returns once the pipeline is enqueued."""

    job_id: str
    status: str


class SkippedResourceCount(ApiModel):
    """One unsupported FHIR resource type found in the bundle, and how many entries of it."""

    resource_type: str
    count: int


class TrainModelRequest(ApiModel):
    """POST /model/train: the labeled synthetic cohort version to train on."""

    dataset_version: str


class TrainModelResponse(ApiModel):
    """What POST /model/train returns once the boosted-tree artifact is trained."""

    artifact_id: str
    version: str
    feature_count: int


class IngestSummaryResponse(ApiModel):
    """What GET /personas/{id}/ingest-summary returns: counts by resource type, the
    unsupported resources skipped, and record- vs claim-sourced entries counted
    separately.
    """

    by_resource_type: dict[str, int]
    skipped: list[SkippedResourceCount]
    record_count: int
    claim_count: int


class ProvenanceTag(StrEnum):
    """The one provenance tag every timeline entry carries (AC-006)."""

    RECORD = "Record"
    INSURANCE_CLAIM = "Insurance claim"
    YOU_TOLD_US = "You told us"


class TimelineEntry(ApiModel):
    """One date-ordered entry of GET /personas/{id}/timeline (AC-006, AC-007), or the
    visible gap marking the point before which no records are reachable (AC-008). Its
    id is the same id the case summary's ASAS/SPARTAN criteria links reference
    (AC-016).
    """

    id: str
    date: datetime
    description: str
    provenance: ProvenanceTag
    is_gap: bool = False


class TimelineResponse(ApiModel):
    entries: list[TimelineEntry]


class IntakeOption(ApiModel):
    """One selectable answer option of an intake question."""

    value: str
    label: str


class IntakeQuestion(ApiModel):
    """One symptom intake question (AC-011): its prompt, its answer options and a
    short 'why we ask' explanation shown alongside it.
    """

    key: str
    prompt: str
    why_we_ask: str
    options: list[IntakeOption]


class IntakeResponse(ApiModel):
    """What GET /personas/{id}/intake returns: every question in order, the patient's
    saved answers so far, and the key of the first unanswered question to resume at
    (AC-011, AC-013).
    """

    questions: list[IntakeQuestion]
    answers: dict[str, str]
    resume_key: str | None


class IntakeAnswerRequest(ApiModel):
    """PUT /personas/{id}/intake/{question_key}: the patient's answer to that question."""

    answer_value: str


class IntakeAnswerResponse(ApiModel):
    """What PUT /personas/{id}/intake/{question_key} returns once the answer is saved
    (AC-012): whether it saved, and the next unanswered question's key, if any.
    """

    saved: bool
    next_question_key: str | None


class IntakeSubmitResponse(ApiModel):
    """What POST /personas/{id}/intake/submit returns: whether the intake completed, and
    how many answers were added to the timeline, each tagged 'You told us'.
    """

    completed: bool
    added_entries: int


class ImagingEvidenceDirection(StrEnum):
    """Which way one interpreted imaging finding weighs (AC-028)."""

    FOR = "for"
    AGAINST = "against"


class ImagingEvidenceItem(ApiModel):
    """One radiology report entry's assembled imaging evidence (AC-026, AC-028): the
    hosted-LLM interpretation of its sacroiliitis and erosion detail, linked to the
    report entry it came from. `direction` is null and `summary` reports the missing
    interpretation when no LLM API key was configured when it ran (AC-027).
    """

    report_entry_id: str
    llm_available: bool
    direction: ImagingEvidenceDirection | None
    summary: str


class CriteriaResult(ApiModel):
    """One ASAS/SPARTAN criterion's evaluation result (AC-016, AC-017): its stable key,
    its clinician-readable label, whether it is met, and, when met, the ids of the
    timeline entries that satisfied it. Every defined criterion is always reported,
    met or not, so none is ever silently omitted.
    """

    key: str
    label: str
    met: bool
    linked_entry_ids: list[str] = []


class RiskTier(StrEnum):
    """The case summary's combined risk tier, once enough signal exists to compute it."""

    INSUFFICIENT_HISTORY = "insufficient_history"
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"


class EvidenceItem(ApiModel):
    """One piece of evidence for or against axSpA on the case summary: its
    description, the date it came from, and its provenance source.
    """

    description: str
    date: datetime
    source: ProvenanceTag


class CaseSummaryResponse(ApiModel):
    """What GET /personas/{id}/case-summary returns: the clinician's one-page summary
    of risk tier, top evidence for and against, the ASAS/SPARTAN criteria met and
    missing (each linked to its supporting timeline entries), conflicting labels and a
    suggested workup.
    """

    risk_tier: RiskTier | None
    evidence_for: list[EvidenceItem]
    evidence_against: list[EvidenceItem]
    missing_signals: list[str]
    criteria: list[CriteriaResult]
    conflicting_labels: list[str]
    suggested_workup: list[str]
