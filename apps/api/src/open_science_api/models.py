from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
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
    rights_assessments: Mapped[list[SourceRightsAssessment]] = relationship(
        back_populates="source_version",
        cascade="all, delete-orphan",
        lazy="selectin",
        order_by=lambda: (
            SourceRightsAssessment.recorded_at.desc(),
            SourceRightsAssessment.id.desc(),
        ),
    )

    __table_args__ = (
        Index(
            "ix_source_record_versions_source_hash",
            "source_record_id",
            "version_sha256",
        ),
        Index(
            "ix_source_record_versions_source_retrieved",
            "source_record_id",
            "retrieved_at",
        ),
    )


class SourceRightsAssessment(Base):
    __tablename__ = "source_rights_assessments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    source_record_version_id: Mapped[str] = mapped_column(
        ForeignKey("source_record_versions.id", ondelete="CASCADE"),
        nullable=False,
    )
    content_type: Mapped[str] = mapped_column(String(24), nullable=False)
    access_classification: Mapped[str] = mapped_column(
        String(24), nullable=False, default="unknown"
    )
    license_identifier: Mapped[str | None] = mapped_column(String(200), nullable=True)
    license_url: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    verification_url: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    storage_allowed: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    display_allowed: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    text_mining_allowed: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    redistribution_allowed: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    review_status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="unverified"
    )
    review_basis: Mapped[str | None] = mapped_column(String(4000), nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    source_version: Mapped[SourceRecordVersion] = relationship(
        back_populates="rights_assessments"
    )
    passages: Mapped[list[SourcePassage]] = relationship(
        back_populates="rights_assessment"
    )

    __table_args__ = (
        UniqueConstraint(
            "id",
            "source_record_version_id",
            name="uq_source_rights_assessments_id_version",
        ),
        Index(
            "ix_source_rights_assessments_version_content",
            "source_record_version_id",
            "content_type",
            "recorded_at",
        ),
        CheckConstraint(
            "content_type IN ('metadata', 'abstract', 'full_text', 'figure', "
            "'table', 'supplement', 'dataset', 'excerpt')",
            name="ck_source_rights_assessments_content_type",
        ),
        CheckConstraint(
            "access_classification IN ('unknown', 'public_metadata', "
            "'open_access', 'restricted')",
            name="ck_source_rights_assessments_access_classification",
        ),
        CheckConstraint(
            "review_status IN ('unverified', 'verified', 'disputed')",
            name="ck_source_rights_assessments_review_status",
        ),
        CheckConstraint(
            "access_classification != 'public_metadata' OR content_type = 'metadata'",
            name="ck_source_rights_assessments_public_metadata_scope",
        ),
        CheckConstraint(
            "review_status != 'verified' OR "
            "(verified_at IS NOT NULL AND verification_url IS NOT NULL "
            "AND review_basis IS NOT NULL)",
            name="ck_source_rights_assessments_verified_basis",
        ),
        CheckConstraint(
            "(storage_allowed IS NOT TRUE OR review_status = 'verified') AND "
            "(display_allowed IS NOT TRUE OR review_status = 'verified') AND "
            "(text_mining_allowed IS NOT TRUE OR review_status = 'verified') AND "
            "(redistribution_allowed IS NOT TRUE OR review_status = 'verified')",
            name="ck_source_rights_assessments_positive_permissions_verified",
        ),
    )


class SourcePassage(Base):
    __tablename__ = "source_passages"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    source_record_version_id: Mapped[str] = mapped_column(
        ForeignKey("source_record_versions.id", ondelete="CASCADE"),
        nullable=False,
    )
    locator_status: Mapped[str] = mapped_column(String(24), nullable=False)
    locator_type: Mapped[str | None] = mapped_column(String(24), nullable=True)
    locator: Mapped[dict[str, object] | None] = mapped_column(JSON, nullable=True)
    passage_fingerprint_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    stable_url: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    status_note: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    content_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    excerpt_text: Mapped[str | None] = mapped_column(String(500), nullable=True)
    excerpt_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    rights_assessment_id: Mapped[str | None] = mapped_column(
        String(36),
        nullable=True,
    )
    extractor_name: Mapped[str] = mapped_column(
        String(100), nullable=False, default="manual"
    )
    extractor_version: Mapped[str | None] = mapped_column(String(100), nullable=True)
    extractor_configuration: Mapped[dict[str, object]] = mapped_column(
        JSON, nullable=False, default=dict
    )
    extracted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    source_version: Mapped[SourceRecordVersion] = relationship(
        overlaps="passages,rights_assessment"
    )
    rights_assessment: Mapped[SourceRightsAssessment | None] = relationship(
        back_populates="passages",
        overlaps="source_version",
    )
    evidence_link_links: Mapped[list[EvidenceLinkPassage]] = relationship(
        back_populates="passage",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        UniqueConstraint(
            "source_record_version_id",
            "passage_fingerprint_sha256",
            name="uq_source_passages_version_fingerprint",
        ),
        ForeignKeyConstraint(
            ["rights_assessment_id", "source_record_version_id"],
            [
                "source_rights_assessments.id",
                "source_rights_assessments.source_record_version_id",
            ],
            ondelete="RESTRICT",
            name="fk_source_passages_rights_version",
        ),
        Index(
            "ix_source_passages_version_recorded",
            "source_record_version_id",
            "recorded_at",
        ),
        CheckConstraint(
            "locator_status IN ('located', 'unavailable', 'unverified')",
            name="ck_source_passages_locator_status",
        ),
        CheckConstraint(
            "locator_type IS NULL OR locator_type IN ('page', 'section', "
            "'paragraph', 'table', 'figure', 'supplement', 'dataset', 'element', 'other')",
            name="ck_source_passages_locator_type",
        ),
        CheckConstraint(
            "locator_status != 'located' OR "
            "(locator_type IS NOT NULL AND locator IS NOT NULL)",
            name="ck_source_passages_located_has_locator",
        ),
        CheckConstraint(
            "locator_status != 'unavailable' OR status_note IS NOT NULL",
            name="ck_source_passages_unavailable_has_reason",
        ),
        CheckConstraint(
            "excerpt_text IS NULL OR "
            "(rights_assessment_id IS NOT NULL AND excerpt_sha256 IS NOT NULL)",
            name="ck_source_passages_excerpt_has_rights",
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
    passage_links: Mapped[list[EvidenceLinkPassage]] = relationship(
        back_populates="evidence_link",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    @property
    def passages(self) -> list[SourcePassage]:
        return [link.passage for link in self.passage_links]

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


class EvidenceLinkPassage(Base):
    __tablename__ = "evidence_link_passages"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    evidence_link_id: Mapped[str] = mapped_column(
        ForeignKey("evidence_links.id", ondelete="CASCADE"),
        nullable=False,
    )
    source_passage_id: Mapped[str] = mapped_column(
        ForeignKey("source_passages.id", ondelete="CASCADE"),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    evidence_link: Mapped[EvidenceLink] = relationship(back_populates="passage_links")
    passage: Mapped[SourcePassage] = relationship(back_populates="evidence_link_links")

    __table_args__ = (
        UniqueConstraint(
            "evidence_link_id",
            "source_passage_id",
            name="uq_evidence_link_passages_link_passage",
        ),
        Index("ix_evidence_link_passages_passage", "source_passage_id"),
    )
