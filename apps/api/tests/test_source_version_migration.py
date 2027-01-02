import hashlib
import json
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text


def test_source_version_migration_backfills_sanitized_snapshot(
    tmp_path,
    monkeypatch,
):
    database_path = tmp_path / "source-version-migration.sqlite"
    database_url = f"sqlite:///{database_path}"
    monkeypatch.setenv("DATABASE_URL", database_url)

    api_root = Path(__file__).resolve().parents[1]
    config = Config(str(api_root / "alembic.ini"))
    config.set_main_option("script_location", str(api_root / "migrations"))
    command.upgrade(config, "0001_initial")

    engine = create_engine(database_url)
    with engine.begin() as connection:
        connection.execute(
            text(
                """
                INSERT INTO source_records (
                    id, provider, doi, title, authors, published_year,
                    publisher, container_title, source_url, license_url,
                    metadata_sha256, retrieved_at
                ) VALUES (
                    :id, :provider, :doi, :title, :authors, :published_year,
                    :publisher, :container_title, :source_url, :license_url,
                    :metadata_sha256, :retrieved_at
                )
                """
            ),
            {
                "id": "source-legacy-1",
                "provider": "crossref",
                "doi": "10.5555/legacy.1",
                "title": "Legacy metadata record",
                "authors": json.dumps([{"given": "Ada", "family": "Lovelace"}]),
                "published_year": 2020,
                "publisher": "Example Publisher",
                "container_title": "Example Journal",
                "source_url": "https://doi.org/10.5555/legacy.1",
                "license_url": "https://creativecommons.org/licenses/by/4.0/",
                "metadata_sha256": "legacy-raw-response-hash",
                "retrieved_at": "2027-01-01 12:00:00",
            },
        )
        connection.execute(
            text(
                """
                INSERT INTO investigations (
                    id, claim_statement, claim_type, scope, assessment_state,
                    created_at, updated_at
                ) VALUES (
                    :id, :claim_statement, :claim_type, :scope, :assessment_state,
                    :created_at, :updated_at
                )
                """
            ),
            {
                "id": "legacy-investigation-1",
                "claim_statement": "A sufficiently detailed legacy claim for migration.",
                "claim_type": "descriptive",
                "scope": json.dumps({"population": "Adults"}),
                "assessment_state": "not_assessed",
                "created_at": "2027-01-01 12:00:00",
                "updated_at": "2027-01-01 12:00:00",
            },
        )
        connection.execute(
            text(
                """
                INSERT INTO evidence_links (
                    id, investigation_id, source_record_id, relationship_type,
                    rationale, exact_source_location, created_at
                ) VALUES (
                    :id, :investigation_id, :source_record_id, :relationship_type,
                    :rationale, :exact_source_location, :created_at
                )
                """
            ),
            {
                "id": "legacy-evidence-link-1",
                "investigation_id": "legacy-investigation-1",
                "source_record_id": "source-legacy-1",
                "relationship_type": "unclear",
                "rationale": None,
                "exact_source_location": "Results, paragraph 4",
                "created_at": "2027-01-01 12:00:00",
            },
        )

    command.upgrade(config, "head")

    with engine.connect() as connection:
        source = connection.execute(
            text(
                "SELECT metadata_sha256 FROM source_records WHERE id = :source_id"
            ),
            {"source_id": "source-legacy-1"},
        ).one()
        version = connection.execute(
            text(
                """
                SELECT version_sha256, metadata_snapshot
                FROM source_record_versions
                WHERE source_record_id = :source_id
                """
            ),
            {"source_id": "source-legacy-1"},
        ).one()

    snapshot = (
        version.metadata_snapshot
        if isinstance(version.metadata_snapshot, dict)
        else json.loads(version.metadata_snapshot)
    )
    canonical = json.dumps(
        snapshot,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    )
    expected_hash = hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    assert source.metadata_sha256 == expected_hash
    assert version.version_sha256 == expected_hash
    assert snapshot["doi"] == "10.5555/legacy.1"
    assert snapshot["content_policy"]["abstract"] == "not_stored"
    assert "abstract" not in snapshot
    assert snapshot["update_relations"] == []
    with engine.connect() as connection:
        database_inspection = inspect(connection)
        assert database_inspection.has_table("source_rights_assessments")
        assert database_inspection.has_table("source_passages")
        assert database_inspection.has_table("evidence_link_passages")
        passage_foreign_keys = database_inspection.get_foreign_keys("source_passages")
        matching_rights_foreign_key = next(
            foreign_key
            for foreign_key in passage_foreign_keys
            if foreign_key["referred_table"] == "source_rights_assessments"
        )
        assert matching_rights_foreign_key["constrained_columns"] == [
            "rights_assessment_id",
            "source_record_version_id",
        ]
        assert matching_rights_foreign_key["referred_columns"] == [
            "id",
            "source_record_version_id",
        ]
        legacy_location = connection.execute(
            text(
                "SELECT exact_source_location FROM evidence_links "
                "WHERE id = :link_id"
            ),
            {"link_id": "legacy-evidence-link-1"},
        ).scalar_one()
    assert legacy_location == "Results, paragraph 4"
    engine.dispose()
