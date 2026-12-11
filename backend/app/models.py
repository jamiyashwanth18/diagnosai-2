"""SQLAlchemy models: one class per entity in the approved data model."""

from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(50), nullable=False)


class Persona(Base):
    """A cohort persona: a supplied synthetic FHIR bundle, and the ingest run over it."""

    __tablename__ = "personas"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, nullable=False)
    bundle_file: Mapped[str] = mapped_column(String(255), nullable=False)
    ingested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # Unsupported FHIR resource type -> how many entries of it the last ingest skipped.
    skipped_resource_counts: Mapped[dict[str, int]] = mapped_column(
        JSON, nullable=False, default=dict
    )

    resources: Mapped[list["FhirResource"]] = relationship(
        back_populates="persona", cascade="all, delete-orphan"
    )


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
