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
    visible gap marking the point before which no records are reachable (AC-008).
    """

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


class ImagingFindingRead(ApiModel):
    """One sacroiliitis/erosion finding read from a persona's radiology report by the
    hosted LLM (AC-026), or the placeholder recorded when no LLM key is configured
    (AC-027), linked to that report entry's date.
    """

    description: str
    weighs_against_axspa: bool
    report_date: datetime
    llm_available: bool


class IntakeSubmitResponse(ApiModel):
    """What POST /personas/{id}/intake/submit returns: whether the intake completed, and
    how many answers were added to the timeline, each tagged 'You told us'.
    """

    completed: bool
    added_entries: int


class DecisionValue(StrEnum):
    """A clinician's decision on a persona's case (AC-044): agree, disagree or need
    more info before deciding.
    """

    AGREE = "agree"
    DISAGREE = "disagree"
    NEED_MORE_INFO = "need_more_info"


class ClinicianDecisionRequest(ApiModel):
    """POST /personas/{id}/decision: the clinician's decision and the reason behind
    it (AC-044).
    """

    decision: DecisionValue
    reason: str


class ClinicianDecisionResponse(ApiModel):
    """What POST /personas/{id}/decision returns once the decision and its reason are
    saved against the persona's case (AC-044), retained for later engine tuning with
    no automated retraining pipeline running on it (AC-045, NFR-013).
    """

    saved: bool
    decision: DecisionValue
    reason: str
    recorded_at: datetime


class CriterionStatus(StrEnum):
    """Whether a recognised ASAS/SPARTAN criterion is met or missing for a persona
    (AC-017): every recognised criterion carries one of these, never neither.
    """

    MET = "met"
    MISSING = "missing"


class CriterionResult(ApiModel):
    """One recognised ASAS/SPARTAN criterion's result (AC-016, AC-017): its name, whether
    it is met or missing, and, when met, the timeline entries that satisfied it.
    """

    name: str
    status: CriterionStatus
    linked_entries: list[TimelineEntry] = []


class RiskTier(StrEnum):
    """The single combined risk tier shown for a patient (AC-020), merging the rules
    engine result and the model score so the clinician sees one status instead of two
    conflicting numbers. A look-alike presentation whose counter-evidence weighs
    against axSpA is never shown as High (AC-021).
    """

    HIGH = "High"
    MODERATE = "Moderate"
    LOW = "Low"
    INSUFFICIENT_HISTORY = "Insufficient history"


class EvidenceItem(ApiModel):
    """One piece of evidence for or against the diagnosis on the case summary
    (AC-021, AC-022): its id (for the drill-down to its source timeline entry via
    GET /personas/{id}/evidence/{evidence_id}/source), its description, the date it
    came from and the name of the source timeline entry it is tagged with (a record,
    a claim or an intake answer). Every flag contributing to the tier is traceable to
    one of these (AC-023).
    """

    id: str
    description: str
    date: datetime
    source: str


class ConflictingLabel(ApiModel):
    """One label already in the patient's record that conflicts with the axSpA
    signal (AC-041), for example a fibromyalgia label alongside enthesitis and
    NSAID response, paired with a plain-language note on why it may not fully
    explain the findings pointing toward axSpA.
    """

    label: str
    note: str


class EvidenceSourceResponse(ApiModel):
    """What GET /personas/{id}/evidence/{evidence_id}/source returns: the source
    timeline entry an evidence item is linked to (AC-022), so a clinician can drill
    down from the evidence item to the record, claim or intake answer it came from.
    """

    date: datetime
    description: str
    provenance: ProvenanceTag


class SuggestedWorkupItem(ApiModel):
    """One suggested workup item on the case summary (AC-042): a short name (for
    example CRP, ESR, HLA-B27, SI-joint MRI or rheumatology referral) and the
    reasoning behind suggesting it. Advisory only: it carries no order status,
    appointment or scheduling data and no billing or payment data, and performs no
    ordering, scheduling or billing action (AC-043).
    """

    item: str
    reasoning: str


class CaseSummaryResponse(ApiModel):
    """What GET /personas/{id}/case-summary returns: the single combined risk tier
    (AC-020), the top evidence for and against it (AC-021), the full recognised
    ASAS/SPARTAN criterion set each marked explicitly met or missing (AC-016, AC-017),
    any conflicting labels across sources, and the suggested workup with the
    reasoning behind each item (AC-042), shown for any scored patient who is not in
    the Insufficient history state and empty otherwise.

    When the tier is Insufficient history (AC-024), what_we_need names the concrete
    items missing before the patient can be scored confidently, such as completing
    the intake and supplying older records (AC-025). Empty for any other tier.

    decision and decision_reason carry the clinician's most recently recorded
    decision on this case (AC-044), so it remains visible whenever the case summary
    is retrieved again; both are null until a decision has been recorded.
    """

    risk_tier: RiskTier
    evidence_for: list[EvidenceItem] = []
    evidence_against: list[EvidenceItem] = []
    criteria: list[CriterionResult]
    conflicting_labels: list[ConflictingLabel] = []
    suggested_workup: list[SuggestedWorkupItem] = []
    what_we_need: list[str] = []
    decision: DecisionValue | None = None
    decision_reason: str | None = None


class WorklistRow(ApiModel):
    """One patient's row on the clinician worklist (AC-036): its combined risk tier, a
    one-line reason for that tier, and how many months of history are reachable for
    them. A row whose patient is in the Insufficient history state always carries that
    tier and never Low (AC-037).
    """

    persona_id: PersonaId
    display_name: str
    tier: RiskTier
    one_line_reason: str
    reachable_history_months: int


class WorklistResponse(ApiModel):
    """What GET /worklist returns: every scored patient, sorted by risk tier from
    highest to lowest (AC-036).
    """

    rows: list[WorklistRow]


class ShareResponse(ApiModel):
    """What POST /personas/{id}/share returns: a shareable link and a QR code image
    link for the patient's prepared case (AC-033), so a clinician who opens the link
    or scans the code reaches the clinician case view for that patient (AC-034). No
    real EHR inbox or referral-network integration is involved.
    """

    share_url: str
    qr_png_url: str


class WorkupOutcomeValue(StrEnum):
    """The post-workup outcome a clinician records for a flagged patient (AC-046):
    the confirmatory workup (HLA-B27, CRP, MRI) came back negative or positive for
    axSpA.
    """

    NEGATIVE = "negative"
    POSITIVE = "positive"


class WorkupOutcomeRequest(ApiModel):
    """POST /personas/{id}/workup-outcome: the post-workup outcome and the clinical
    detail behind it (AC-046), for example which of HLA-B27, CRP and MRI came back
    negative.
    """

    outcome: WorkupOutcomeValue
    details: str | None = None


class WorkupOutcomeResponse(ApiModel):
    """What POST /personas/{id}/workup-outcome returns once the outcome is saved
    (AC-046): the outcome recorded, the persona's risk tier after it is applied (a
    negative outcome lowers the tier), and the plain, non-alarming update now
    available on the patient side reflecting that outcome (AC-047).
    """

    saved: bool
    outcome: WorkupOutcomeValue
    risk_tier: RiskTier
    patient_update: str


class PatientUpdateResponse(ApiModel):
    """What GET /personas/{id}/patient-update returns: a plain-language, non-alarming
    update describing what was checked and what was ruled out once a clinician has
    recorded a post-workup outcome for the patient (AC-035). Never includes a risk
    score, risk tier or named likely disease anywhere (NFR-006).
    """

    update_text: str


class OdysseyReplayResponse(ApiModel):
    """What GET /personas/{id}/odyssey-replay returns: the real journey as it actually
    happened and the copilot journey showing when the copilot would have flagged the
    patient, side by side (AC-048); the facts from the real journey that were never
    connected, highlighted for the replay (AC-048); and the lead time in days between
    the copilot's earliest flag date and the persona's simulated diagnosis date
    (AC-049).
    """

    real_journey: list[TimelineEntry]
    copilot_journey: list[TimelineEntry]
    unconnected_facts: list[TimelineEntry]
    lead_time_days: int


class VisitPrepResponse(ApiModel):
    """What GET /personas/{id}/visit-prep returns: a plain-language account of the
    patient's timeline, the patterns worth raising with the clinician, and suggested
    questions to ask (AC-031). Never includes a risk tier, risk score or named likely
    disease anywhere (AC-032, NFR-006).
    """

    timeline_story: str
    patterns_to_raise: list[str]
    questions_to_ask: list[str]
