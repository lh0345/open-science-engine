"""Add normalized, append-only source metadata versions.

Revision ID: 0002_source_versions
Revises: 0001_initial
Create Date: 2027-01-02
"""

import hashlib
import json
from uuid import uuid4

import sqlalchemy as sa
from alembic import op

revision = "0002_source_versions"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def _snapshot_hash(snapshot: dict[str, object]) -> str:
    canonical = json.dumps(
        snapshot,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def upgrade() -> None:
    op.create_table(
        "source_record_versions",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "source_record_id",
            sa.String(length=36),
            sa.ForeignKey("source_records.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("version_sha256", sa.String(length=64), nullable=False),
        sa.Column("metadata_snapshot", sa.JSON(), nullable=False),
        sa.Column("provider_indexed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("retrieved_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_source_record_versions_source_hash",
        "source_record_versions",
        ["source_record_id", "version_sha256"],
        unique=False,
    )
    op.create_index(
        "ix_source_record_versions_source_retrieved",
        "source_record_versions",
        ["source_record_id", "retrieved_at"],
        unique=False,
    )

    connection = op.get_bind()
    sources = sa.table(
        "source_records",
        sa.column("id", sa.String(length=36)),
        sa.column("provider", sa.String(length=32)),
        sa.column("doi", sa.String(length=255)),
        sa.column("title", sa.String(length=2000)),
        sa.column("authors", sa.JSON()),
        sa.column("published_year", sa.Integer()),
        sa.column("publisher", sa.String(length=500)),
        sa.column("container_title", sa.String(length=500)),
        sa.column("source_url", sa.String(length=2000)),
        sa.column("license_url", sa.String(length=2000)),
        sa.column("metadata_sha256", sa.String(length=64)),
        sa.column("retrieved_at", sa.DateTime(timezone=True)),
    )
    versions = sa.table(
        "source_record_versions",
        sa.column("id", sa.String(length=36)),
        sa.column("source_record_id", sa.String(length=36)),
        sa.column("version_sha256", sa.String(length=64)),
        sa.column("metadata_snapshot", sa.JSON()),
        sa.column("provider_indexed_at", sa.DateTime(timezone=True)),
        sa.column("retrieved_at", sa.DateTime(timezone=True)),
    )

    for row in connection.execute(sa.select(sources)).mappings():
        snapshot: dict[str, object] = {
            "provider": row["provider"],
            "doi": row["doi"],
            "title": row["title"],
            "authors": row["authors"] if isinstance(row["authors"], list) else [],
            "published_year": row["published_year"],
            "publisher": row["publisher"],
            "container_title": row["container_title"],
            "source_url": row["source_url"],
            "license_url": row["license_url"],
            "provider_indexed_at": None,
            "update_relations": [],
            "content_policy": {
                "abstract": "not_stored",
                "full_text": "not_stored",
                "figures": "not_stored",
                "tables": "not_stored",
            },
        }
        version_hash = _snapshot_hash(snapshot)
        connection.execute(
            versions.insert().values(
                id=str(uuid4()),
                source_record_id=row["id"],
                version_sha256=version_hash,
                metadata_snapshot=snapshot,
                provider_indexed_at=None,
                retrieved_at=row["retrieved_at"],
            )
        )
        connection.execute(
            sources.update()
            .where(sources.c.id == row["id"])
            .values(metadata_sha256=version_hash)
        )


def downgrade() -> None:
    op.drop_index(
        "ix_source_record_versions_source_retrieved",
        table_name="source_record_versions",
    )
    op.drop_index(
        "ix_source_record_versions_source_hash",
        table_name="source_record_versions",
    )
    op.drop_table("source_record_versions")
