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


class ImagingFinding(Base):
    """The hosted-LLM interpretation of one radiology report entry's imaging findings
    (AC-026): sclerosis pattern, erosions, bone marrow edema. `llm_available` is False
    when no LLM API key was configured at the time it was recorded (AC-027), in which
    case `findings` is empty and the missing interpretation is reported rather than
    treated as a negative finding. `weighs_against_axspa` is null unless the LLM ran
    and is used to assemble the evidence-against list (AC-028).
    """

    __tablename__ = "imaging_findings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    persona_id: Mapped[str] = mapped_column(String(64), ForeignKey("personas.id"), nullable=False)
    report_resource_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("fhir_resources.id"), nullable=False
    )
    findings: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    llm_available: Mapped[bool] = mapped_column(Boolean, nullable=False)
    cited_text: Mapped[str | None] = mapped_column(String, nullable=True)
    weighs_against_axspa: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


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


class CriteriaResult(Base):
    """One ASAS/SPARTAN criterion's evaluation result for a persona (AC-016, AC-017):
    whether it is met or missing, and, when met, the ids of the timeline entries that
    satisfied it. Replaced each time the persona is ingested and the rules engine
    re-evaluates it, so it always reflects the persona's current data.
    """

    __tablename__ = "criteria_results"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    persona_id: Mapped[str] = mapped_column(String(64), ForeignKey("personas.id"), nullable=False)
    criterion_key: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    timeline_entry_ids: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    evaluated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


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
