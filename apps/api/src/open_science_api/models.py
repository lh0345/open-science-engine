from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def utc_now() -> datetime:
    return datetime.now(UTC)


def new_id() -> str:
    return str(uuid4())


class Base(DeclarativeBase):
    pass


class Investigation(Base):
    __tablename__ = "investigations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    claim_statement: Mapped[str] = mapped_column(String(2000), nullable=False)
    claim_type: Mapped[str] = mapped_column(String(32), nullable=False)
    scope: Mapped[dict[str, str]] = mapped_column(JSON, nullable=False, default=dict)
    assessment_state: Mapped[str] = mapped_column(
        String(32), nullable=False, default="not_assessed"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    evidence_links: Mapped[list[EvidenceLink]] = relationship(
        back_populates="investigation",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        CheckConstraint(
            (
                "claim_type IN ('descriptive', 'causal', 'predictive', "
                "'mechanistic', 'normative', 'other')"
            ),
            name="ck_investigations_claim_type",
        ),
        CheckConstraint(
            "assessment_state IN ('not_assessed', 'evidence_supports', 'mixed_evidence', "
            "'insufficient_evidence', 'evidence_contradicts')",
            name="ck_investigations_assessment_state",
        ),
    )


class SourceRecord(Base):
    __tablename__ = "source_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    provider: Mapped[str] = mapped_column(String(32), nullable=False, default="crossref")
    doi: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    title: Mapped[str] = mapped_column(String(2000), nullable=False)
    authors: Mapped[list[dict[str, str]]] = mapped_column(JSON, nullable=False, default=list)
    published_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    publisher: Mapped[str | None] = mapped_column(String(500), nullable=True)
    container_title: Mapped[str | None] = mapped_column(String(500), nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    license_url: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    metadata_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    retrieved_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    evidence_links: Mapped[list[EvidenceLink]] = relationship(
        back_populates="source",
        cascade="all, delete-orphan",
    )
    versions: Mapped[list[SourceRecordVersion]] = relationship(
        back_populates="source",
        cascade="all, delete-orphan",
        lazy="selectin",
        order_by=lambda: (
            SourceRecordVersion.retrieved_at.desc(),
            SourceRecordVersion.id.desc(),
        ),
    )

    __table_args__ = (Index("ix_source_records_published_year", "published_year"),)


class SourceRecordVersion(Base):
    __tablename__ = "source_record_versions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    source_record_id: Mapped[str] = mapped_column(
        ForeignKey("source_records.id", ondelete="CASCADE"), nullable=False
    )
    version_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    metadata_snapshot: Mapped[dict[str, object]] = mapped_column(JSON, nullable=False)
    provider_indexed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    retrieved_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    source: Mapped[SourceRecord] = relationship(back_populates="versions")

    __table_args__ = (
        UniqueConstraint(
            "source_record_id",
            "version_sha256",
            name="uq_source_record_versions_source_hash",
        ),
        Index(
            "ix_source_record_versions_source_retrieved",
            "source_record_id",
            "retrieved_at",
        ),
    )


class EvidenceLink(Base):
    __tablename__ = "evidence_links"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    investigation_id: Mapped[str] = mapped_column(
        ForeignKey("investigations.id", ondelete="CASCADE"), nullable=False
    )
    source_record_id: Mapped[str] = mapped_column(
        ForeignKey("source_records.id", ondelete="CASCADE"), nullable=False
    )
    relationship_type: Mapped[str] = mapped_column(
        String(24), nullable=False, default="unclear"
    )
    rationale: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    exact_source_location: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    investigation: Mapped[Investigation] = relationship(back_populates="evidence_links")
    source: Mapped[SourceRecord] = relationship(back_populates="evidence_links")

    __table_args__ = (
        UniqueConstraint(
            "investigation_id",
            "source_record_id",
            name="uq_evidence_link_investigation_source",
        ),
        CheckConstraint(
            "relationship_type IN ('supports', 'contradicts', 'qualifies', 'unclear')",
            name="ck_evidence_links_relationship_type",
        ),
    )
