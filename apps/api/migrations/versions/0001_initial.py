"""Create investigations, source records and evidence links.

Revision ID: 0001_initial
Revises:
Create Date: 2027-01-02
"""

from alembic import op
import sqlalchemy as sa


revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "investigations",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("claim_statement", sa.String(length=2000), nullable=False),
        sa.Column("claim_type", sa.String(length=32), nullable=False),
        sa.Column("scope", sa.JSON(), nullable=False),
        sa.Column("assessment_state", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            (
                "claim_type IN ('descriptive', 'causal', 'predictive', "
                "'mechanistic', 'normative', 'other')"
            ),
            name="ck_investigations_claim_type",
        ),
        sa.CheckConstraint(
            "assessment_state IN ('not_assessed', 'evidence_supports', 'mixed_evidence', "
            "'insufficient_evidence', 'evidence_contradicts')",
            name="ck_investigations_assessment_state",
        ),
    )
    op.create_table(
        "source_records",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("provider", sa.String(length=32), nullable=False),
        sa.Column("doi", sa.String(length=255), nullable=False, unique=True),
        sa.Column("title", sa.String(length=2000), nullable=False),
        sa.Column("authors", sa.JSON(), nullable=False),
        sa.Column("published_year", sa.Integer(), nullable=True),
        sa.Column("publisher", sa.String(length=500), nullable=True),
        sa.Column("container_title", sa.String(length=500), nullable=True),
        sa.Column("source_url", sa.String(length=2000), nullable=True),
        sa.Column("license_url", sa.String(length=2000), nullable=True),
        sa.Column("metadata_sha256", sa.String(length=64), nullable=False),
        sa.Column("retrieved_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_source_records_published_year",
        "source_records",
        ["published_year"],
        unique=False,
    )
    op.create_table(
        "evidence_links",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "investigation_id",
            sa.String(length=36),
            sa.ForeignKey("investigations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "source_record_id",
            sa.String(length=36),
            sa.ForeignKey("source_records.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("relationship_type", sa.String(length=24), nullable=False),
        sa.Column("rationale", sa.String(length=2000), nullable=True),
        sa.Column("exact_source_location", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "investigation_id",
            "source_record_id",
            name="uq_evidence_link_investigation_source",
        ),
        sa.CheckConstraint(
            "relationship_type IN ('supports', 'contradicts', 'qualifies', 'unclear')",
            name="ck_evidence_links_relationship_type",
        ),
    )


def downgrade() -> None:
    op.drop_table("evidence_links")
    op.drop_index("ix_source_records_published_year", table_name="source_records")
    op.drop_table("source_records")
    op.drop_table("investigations")
