"""SQLAlchemy models: one class per entity in the approved data model."""

from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, LargeBinary, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(50), nullable=False)


class Persona(Base):
    """A cohort persona: a supplied synthetic FHIR bundle and the ingest run over it
    (synth-hero-01, synth-hero-02), plus the fields every synthetic demo persona
    (synth-hero-01..06) carries for the persona-pick screen.
    """

    __tablename__ = "personas"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, nullable=False)
    # Set only for a persona with a FHIR bundle to ingest; the others are null.
    bundle_file: Mapped[str | None] = mapped_column(String(255), nullable=True)
    # The supplied synthetic claims file for this persona (AC-004), if it has one.
    claims_file: Mapped[str | None] = mapped_column(String(255), nullable=True)
    ingested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # Unsupported FHIR resource type -> how many entries of it the last ingest skipped.
    skipped_resource_counts: Mapped[dict[str, int]] = mapped_column(
        JSON, nullable=False, default=dict
    )
    cohort_code: Mapped[str] = mapped_column(String(100), nullable=False)
    display_name: Mapped[str] = mapped_column(String(255), nullable=False)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    # The point before which no records are reachable for this persona (AC-008). Null
    # means the persona's whole history is reachable, so the timeline carries no gap.
    records_reachable_from: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    # The demo's simulated date this persona was actually diagnosed (AC-048, AC-049).
    # Null for a persona the odyssey replay has no simulated diagnosis for.
    simulated_diagnosis_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    # The simulated date the copilot would have flagged this persona, earlier than
    # simulated_diagnosis_date (AC-049). Null alongside simulated_diagnosis_date.
    copilot_flag_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    resources: Mapped[list["FhirResource"]] = relationship(
        back_populates="persona", cascade="all, delete-orphan"
    )


class Invite(Base):
    """A clinician-issued invite link: single use, tied to one persona and role."""

    __tablename__ = "invites"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    token: Mapped[str] = mapped_column(String(100), nullable=False, unique=True, index=True)
    persona_id: Mapped[str] = mapped_column(String(50), nullable=False)
    role: Mapped[str] = mapped_column(String(50), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    redeemed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class Session(Base):
    """A server-side session issued by redeeming an invite link or a persona pick."""

    __tablename__ = "sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    token: Mapped[str] = mapped_column(String(100), nullable=False, unique=True, index=True)
    persona_id: Mapped[str] = mapped_column(String(50), nullable=False)
    role: Mapped[str] = mapped_column(String(50), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    # Set once the session is ended by sign-out (AC-061); a revoked session is refused
    # exactly like an expired one.
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class FhirResource(Base):
    """One supported FHIR resource ingested from a persona's bundle, always synthetic (NFR-008)."""

    __tablename__ = "fhir_resources"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    persona_id: Mapped[str] = mapped_column(String(64), ForeignKey("personas.id"), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(64), nullable=False)
    # Where the entry came from: the supplied FHIR bundle ("record") or, in a later
    # story, a claims feed ("claim"). This story only ever produces "record" entries.
    source: Mapped[str] = mapped_column(String(16), nullable=False, default="record")
    synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    data: Mapped[dict] = mapped_column(JSON, nullable=False)

    persona: Mapped["Persona"] = relationship(back_populates="resources")


class IntakeAnswer(Base):
    """One patient answer to one symptom intake question (AC-012), kept so the patient
    can resume at the first unanswered question after leaving and returning (AC-013).
    """

    __tablename__ = "intake_answers"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    persona_id: Mapped[str] = mapped_column(String(64), ForeignKey("personas.id"), nullable=False)
    question_key: Mapped[str] = mapped_column(String(100), nullable=False)
    answer_value: Mapped[str] = mapped_column(String(1000), nullable=False)
    answered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class ModelArtifact(Base):
    """A boosted-tree model trained server-side on the labeled synthetic cohort
    (AC-018). `artifact_blob` is the serialized (joblib) trained estimator; the most
    recently trained artifact is the one scoring uses (AC-019).
    """

    __tablename__ = "model_artifacts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    # The dataset version trained on, echoed back as the artifact's version (dataset v0.1).
    version: Mapped[str] = mapped_column(String(50), nullable=False)
    dataset_version: Mapped[str] = mapped_column(String(50), nullable=False)
    feature_count: Mapped[int] = mapped_column(Integer, nullable=False)
    artifact_blob: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    trained_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class ImagingFinding(Base):
    """One sacroiliitis/erosion interpretation of a persona's synthetic radiology
    report text, linked to the DiagnosticReport entry it was read from (AC-026).
    `llm_available` is False, and `findings`/`cited_text` are empty, when no hosted
    LLM API key was configured at the time the report was processed (AC-027): the
    row still exists so the missing interpretation can be reported rather than
    silently treated as a negative finding.
    """

    __tablename__ = "imaging_findings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    persona_id: Mapped[str] = mapped_column(String(64), ForeignKey("personas.id"), nullable=False)
    fhir_resource_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("fhir_resources.id"), nullable=False
    )
    # sacroiliitis / iliac_side_only_sclerosis / erosions_present / bone_marrow_edema
    # -> bool, empty when llm_available is False.
    findings: Mapped[dict[str, bool]] = mapped_column(JSON, nullable=False, default=dict)
    llm_available: Mapped[bool] = mapped_column(Boolean, nullable=False)
    cited_text: Mapped[str | None] = mapped_column(String(2000), nullable=True)


class CriteriaResult(Base):
    """One recognised ASAS/SPARTAN criterion's evaluated result for a persona
    (AC-016, AC-017): whether it is met or missing and, when met, the timeline
    entries that satisfied it. Re-evaluated and replaced each time the rules engine
    runs for the persona, so it always reflects the persona's current data.
    """

    __tablename__ = "criteria_results"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    persona_id: Mapped[str] = mapped_column(String(64), ForeignKey("personas.id"), nullable=False)
    criterion_name: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    # Each linked timeline entry, serialized as {date, description, provenance}; empty
    # when the criterion is missing.
    linked_entries: Mapped[list[dict]] = mapped_column(JSON, nullable=False, default=list)
    evaluated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class EvidenceItem(Base):
    """One piece of evidence for or against axSpA shown on a persona's case summary
    (AC-022), traceable to the source timeline entry (a record, a claim or an intake
    answer) it came from (AC-023). Re-evaluated and replaced each time the case
    summary is generated for the persona, so an id handed out by one case-summary
    response still resolves through GET /personas/{id}/evidence/{evidence_id}/source
    until the next time the case summary is regenerated.
    """

    __tablename__ = "evidence_items"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    persona_id: Mapped[str] = mapped_column(String(64), ForeignKey("personas.id"), nullable=False)
    # "for" or "against" axSpA (AC-021, AC-022).
    direction: Mapped[str] = mapped_column(String(16), nullable=False)
    description: Mapped[str] = mapped_column(String(500), nullable=False)
    date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    # The name of the source timeline entry this item is traceable to (AC-023).
    source: Mapped[str] = mapped_column(String(500), nullable=False)
    # The source timeline entry's provenance tag ("Record", "Insurance claim", "You
    # told us"), so the drill-down endpoint can report it (AC-022).
    provenance: Mapped[str] = mapped_column(String(32), nullable=False)
    evaluated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class SuggestedWorkupItem(Base):
    """One suggested workup item shown on a persona's case summary (AC-042): a short
    name (CRP, ESR, HLA-B27, SI-joint MRI, rheumatology referral) and the reasoning
    behind suggesting it. Advisory only (AC-043): carries no order, scheduling or
    billing data. Re-evaluated and replaced each time the case summary is generated
    for a scored persona outside the Insufficient history state; cleared when the
    persona is Insufficient history, so none linger from an earlier scoring.
    """

    __tablename__ = "suggested_workup_items"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    persona_id: Mapped[str] = mapped_column(String(64), ForeignKey("personas.id"), nullable=False)
    item: Mapped[str] = mapped_column(String(100), nullable=False)
    reasoning: Mapped[str] = mapped_column(String(500), nullable=False)
    evaluated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class ClinicianDecision(Base):
    """One clinician's decision (agree/disagree/need more info) with the reason behind
    it, recorded against a persona's case (AC-044). Retained for later engine tuning;
    no automated retraining pipeline reads or acts on it in the PoC (AC-045, NFR-013).
    The case summary shows the persona's most recently recorded row.
    """

    __tablename__ = "clinician_decisions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    persona_id: Mapped[str] = mapped_column(String(64), ForeignKey("personas.id"), nullable=False)
    decision: Mapped[str] = mapped_column(String(32), nullable=False)
    reason: Mapped[str] = mapped_column(String(2000), nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class WorkupOutcome(Base):
    """One recorded post-workup outcome (HLA-B27, CRP, MRI) for a flagged persona
    (AC-046): whether the confirmatory workup came back negative or positive, and
    the clinical detail behind it. A negative outcome lowers the persona's combined
    risk tier and a plain, non-alarming update becomes available on the patient
    side reflecting it (AC-047). The persona's most recently recorded row is the one
    applied.
    """

    __tablename__ = "workup_outcomes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    persona_id: Mapped[str] = mapped_column(String(64), ForeignKey("personas.id"), nullable=False)
    outcome: Mapped[str] = mapped_column(String(16), nullable=False)
    details: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class RiskResult(Base):
    """The model's score for one persona's ingested data (AC-019), produced by the
    most recently trained model artifact and feeding into the combined risk tier.
    """

    __tablename__ = "risk_results"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    persona_id: Mapped[str] = mapped_column(String(64), ForeignKey("personas.id"), nullable=False)
    model_artifact_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("model_artifacts.id"), nullable=False
    )
    model_score: Mapped[float] = mapped_column(Float, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
