"""Add version-bound rights assessments and source passages.

Revision ID: 0003_source_passages
Revises: 0002_source_versions
Create Date: 2027-01-02
"""

import sqlalchemy as sa
from alembic import op

revision = "0003_source_passages"
down_revision = "0002_source_versions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "source_rights_assessments",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "source_record_version_id",
            sa.String(length=36),
            sa.ForeignKey("source_record_versions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("content_type", sa.String(length=24), nullable=False),
        sa.Column("access_classification", sa.String(length=24), nullable=False),
        sa.Column("license_identifier", sa.String(length=200), nullable=True),
        sa.Column("license_url", sa.String(length=2000), nullable=True),
        sa.Column("verification_url", sa.String(length=2000), nullable=True),
        sa.Column("storage_allowed", sa.Boolean(), nullable=True),
        sa.Column("display_allowed", sa.Boolean(), nullable=True),
        sa.Column("text_mining_allowed", sa.Boolean(), nullable=True),
        sa.Column("redistribution_allowed", sa.Boolean(), nullable=True),
        sa.Column("review_status", sa.String(length=24), nullable=False),
        sa.Column("review_basis", sa.String(length=4000), nullable=True),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "id",
            "source_record_version_id",
            name="uq_source_rights_assessments_id_version",
        ),
        sa.CheckConstraint(
            "content_type IN ('metadata', 'abstract', 'full_text', 'figure', "
            "'table', 'supplement', 'dataset', 'excerpt')",
            name="ck_source_rights_assessments_content_type",
        ),
        sa.CheckConstraint(
            "access_classification IN ('unknown', 'public_metadata', "
            "'open_access', 'restricted')",
            name="ck_source_rights_assessments_access_classification",
        ),
        sa.CheckConstraint(
            "review_status IN ('unverified', 'verified', 'disputed')",
            name="ck_source_rights_assessments_review_status",
        ),
        sa.CheckConstraint(
            "access_classification != 'public_metadata' OR content_type = 'metadata'",
            name="ck_source_rights_assessments_public_metadata_scope",
        ),
        sa.CheckConstraint(
            "review_status != 'verified' OR "
            "(verified_at IS NOT NULL AND verification_url IS NOT NULL "
            "AND review_basis IS NOT NULL)",
            name="ck_source_rights_assessments_verified_basis",
        ),
        sa.CheckConstraint(
            "(storage_allowed IS NOT TRUE OR review_status = 'verified') AND "
            "(display_allowed IS NOT TRUE OR review_status = 'verified') AND "
            "(text_mining_allowed IS NOT TRUE OR review_status = 'verified') AND "
            "(redistribution_allowed IS NOT TRUE OR review_status = 'verified')",
            name="ck_source_rights_assessments_positive_permissions_verified",
        ),
    )
    op.create_index(
        "ix_source_rights_assessments_version_content",
        "source_rights_assessments",
        ["source_record_version_id", "content_type", "recorded_at"],
    )

    op.create_table(
        "source_passages",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "source_record_version_id",
            sa.String(length=36),
            sa.ForeignKey("source_record_versions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("locator_status", sa.String(length=24), nullable=False),
        sa.Column("locator_type", sa.String(length=24), nullable=True),
        sa.Column("locator", sa.JSON(), nullable=True),
        sa.Column("passage_fingerprint_sha256", sa.String(length=64), nullable=False),
        sa.Column("stable_url", sa.String(length=2000), nullable=True),
        sa.Column("status_note", sa.String(length=1000), nullable=True),
        sa.Column("content_sha256", sa.String(length=64), nullable=True),
        sa.Column("excerpt_text", sa.String(length=500), nullable=True),
        sa.Column("excerpt_sha256", sa.String(length=64), nullable=True),
        sa.Column("rights_assessment_id", sa.String(length=36), nullable=True),
        sa.Column("extractor_name", sa.String(length=100), nullable=False),
        sa.Column("extractor_version", sa.String(length=100), nullable=True),
        sa.Column("extractor_configuration", sa.JSON(), nullable=False),
        sa.Column("extracted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "source_record_version_id",
            "passage_fingerprint_sha256",
            name="uq_source_passages_version_fingerprint",
        ),
        sa.ForeignKeyConstraint(
            ["rights_assessment_id", "source_record_version_id"],
            [
                "source_rights_assessments.id",
                "source_rights_assessments.source_record_version_id",
            ],
            ondelete="RESTRICT",
            name="fk_source_passages_rights_version",
        ),
        sa.CheckConstraint(
            "locator_status IN ('located', 'unavailable', 'unverified')",
            name="ck_source_passages_locator_status",
        ),
        sa.CheckConstraint(
            "locator_type IS NULL OR locator_type IN ('page', 'section', "
            "'paragraph', 'table', 'figure', 'supplement', 'dataset', 'element', 'other')",
            name="ck_source_passages_locator_type",
        ),
        sa.CheckConstraint(
            "locator_status != 'located' OR "
            "(locator_type IS NOT NULL AND locator IS NOT NULL)",
            name="ck_source_passages_located_has_locator",
        ),
        sa.CheckConstraint(
            "locator_status != 'unavailable' OR status_note IS NOT NULL",
            name="ck_source_passages_unavailable_has_reason",
        ),
        sa.CheckConstraint(
            "excerpt_text IS NULL OR "
            "(rights_assessment_id IS NOT NULL AND excerpt_sha256 IS NOT NULL)",
            name="ck_source_passages_excerpt_has_rights",
        ),
    )
    op.create_index(
        "ix_source_passages_version_recorded",
        "source_passages",
        ["source_record_version_id", "recorded_at"],
    )

    op.create_table(
        "evidence_link_passages",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "evidence_link_id",
            sa.String(length=36),
            sa.ForeignKey("evidence_links.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "source_passage_id",
            sa.String(length=36),
            sa.ForeignKey("source_passages.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "evidence_link_id",
            "source_passage_id",
            name="uq_evidence_link_passages_link_passage",
        ),
    )
    op.create_index(
        "ix_evidence_link_passages_passage",
        "evidence_link_passages",
        ["source_passage_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_evidence_link_passages_passage",
        table_name="evidence_link_passages",
    )
    op.drop_table("evidence_link_passages")
    op.drop_index(
        "ix_source_passages_version_recorded",
        table_name="source_passages",
    )
    op.drop_table("source_passages")
    op.drop_index(
        "ix_source_rights_assessments_version_content",
        table_name="source_rights_assessments",
    )
    op.drop_table("source_rights_assessments")
