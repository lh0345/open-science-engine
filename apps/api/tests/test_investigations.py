def create_claim(client):
    return client.post(
        "/api/v1/investigations",
        json={
            "claim_statement": (
                "Regular exercise is associated with improved cardiovascular health."
            ),
            "claim_type": "descriptive",
            "scope": {"population": "Adults", "outcome": "Cardiovascular health"},
        },
    )


def attach_source(client, claim_id):
    return client.post(
        f"/api/v1/investigations/{claim_id}/sources",
        json={"doi": "https://doi.org/10.5555/example.2024.1"},
    )


def test_new_investigation_is_not_assessed(client):
    response = create_claim(client)

    assert response.status_code == 201
    body = response.json()
    assert body["assessment_state"] == "not_assessed"
    assert body["evidence_links"] == []
    assert body["scope"]["population"] == "Adults"


def test_invalid_claim_is_returned_as_problem_details(client):
    response = client.post(
        "/api/v1/investigations",
        json={"claim_statement": "Too short"},
    )

    assert response.status_code == 422
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["title"] == "Request validation failed"


def test_source_is_attached_with_initial_sanitized_version_and_unclear_link(client):
    claim = create_claim(client).json()
    response = attach_source(client, claim["id"])

    assert response.status_code == 201
    link = response.json()
    source = link["source"]
    assert link["relationship_type"] == "unclear"
    assert link["rationale"] is None
    assert link["exact_source_location"] is None
    assert source["doi"] == "10.5555/example.2024.1"
    assert source["published_year"] == 2024
    assert len(source["versions"]) == 1
    snapshot = source["versions"][0]["metadata_snapshot"]
    assert snapshot["update_relations"] == [
        {
            "relationship_type": "update-to",
            "doi": "10.5555/update-notice.2024",
            "update_type": "retraction",
            "label": "Retracted by",
        }
    ]
    assert snapshot["content_policy"]["abstract"] == "not_stored"
    assert "abstract" not in snapshot
    assert "abstract" not in source


def test_repeated_source_attachment_is_idempotent(client):
    claim = create_claim(client).json()
    first = attach_source(client, claim["id"])
    second = attach_source(client, claim["id"])
    detail = client.get(f"/api/v1/investigations/{claim['id']}")

    assert first.status_code == 201
    assert second.status_code == 201
    assert first.json()["id"] == second.json()["id"]
    assert len(detail.json()["evidence_links"]) == 1
    assert len(detail.json()["evidence_links"][0]["source"]["versions"]) == 1


def test_source_endpoint_returns_version_history(client):
    claim = create_claim(client).json()
    attached = attach_source(client, claim["id"]).json()
    source_id = attached["source"]["id"]

    response = client.get(f"/api/v1/sources/{source_id}")

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == source_id
    assert body["metadata_sha256"] == body["versions"][0]["version_sha256"]
    assert len(body["versions"]) == 1


def test_refresh_appends_metadata_change_without_changing_claim_assessment(client):
    claim = create_claim(client).json()
    attached = attach_source(client, claim["id"]).json()
    source_id = attached["source"]["id"]
    fake_crossref = client.app.state.crossref_client
    fake_crossref.message["title"] = ["A corrected bibliographic title"]
    fake_crossref.message["publisher"] = "Updated Example Publisher"

    refreshed = client.post(f"/api/v1/sources/{source_id}/refresh")

    assert refreshed.status_code == 200
    source = refreshed.json()
    assert source["title"] == "A corrected bibliographic title"
    assert len(source["versions"]) == 2
    assert source["versions"][0]["metadata_snapshot"]["title"] == (
        "A corrected bibliographic title"
    )
    assert source["versions"][1]["metadata_snapshot"]["title"] == (
        "A carefully scoped example research record"
    )
    detail = client.get(f"/api/v1/investigations/{claim['id']}").json()
    assert detail["assessment_state"] == "not_assessed"
    assert detail["evidence_links"][0]["relationship_type"] == "unclear"


def test_abstract_only_change_does_not_create_a_new_version(client):
    claim = create_claim(client).json()
    attached = attach_source(client, claim["id"]).json()
    source_id = attached["source"]["id"]
    original_hash = attached["source"]["metadata_sha256"]
    client.app.state.crossref_client.message["abstract"] = (
        "<jats:p>A changed abstract that remains outside the stored snapshot.</jats:p>"
    )

    refreshed = client.post(f"/api/v1/sources/{source_id}/refresh")

    assert refreshed.status_code == 200
    source = refreshed.json()
    assert source["metadata_sha256"] == original_hash
    assert len(source["versions"]) == 1
    assert "abstract" not in source["versions"][0]["metadata_snapshot"]


def test_refresh_rejects_a_mismatched_doi_without_mutating_source(client):
    claim = create_claim(client).json()
    attached = attach_source(client, claim["id"]).json()
    source_id = attached["source"]["id"]
    client.app.state.crossref_client.message["DOI"] = "10.5555/a-different-work"
    client.app.state.crossref_client.message["title"] = ["Must not be stored"]

    refreshed = client.post(f"/api/v1/sources/{source_id}/refresh")
    source = client.get(f"/api/v1/sources/{source_id}").json()

    assert refreshed.status_code == 502
    assert source["title"] == "A carefully scoped example research record"
    assert len(source["versions"]) == 1


def test_doi_input_cannot_select_an_arbitrary_host(client):
    claim = create_claim(client).json()
    response = client.post(
        f"/api/v1/investigations/{claim['id']}/sources",
        json={"doi": "https://example.com/10.5555/not-a-doi"},
    )

    assert response.status_code == 422
    assert response.headers["content-type"].startswith("application/problem+json")


def test_unknown_investigation_is_not_found(client):
    response = client.get("/api/v1/investigations/00000000-0000-0000-0000-000000000000")

    assert response.status_code == 404
    assert response.headers["content-type"].startswith("application/problem+json")


def test_unknown_source_is_not_found(client):
    response = client.get("/api/v1/sources/00000000-0000-0000-0000-000000000000")

    assert response.status_code == 404
    assert response.headers["content-type"].startswith("application/problem+json")


def test_refresh_to_previous_metadata_records_a_new_version_event(client):
    claim = create_claim(client).json()
    attached = attach_source(client, claim["id"]).json()
    source_id = attached["source"]["id"]
    initial_hash = attached["source"]["metadata_sha256"]
    client.app.state.crossref_client.message["title"] = ["A temporary title"]
    changed = client.post(f"/api/v1/sources/{source_id}/refresh")
    assert changed.status_code == 200
    assert len(changed.json()["versions"]) == 2

    client.app.state.crossref_client.message["title"] = [
        "A carefully scoped example research record"
    ]
    restored = client.post(f"/api/v1/sources/{source_id}/refresh")

    assert restored.status_code == 200
    source = restored.json()
    assert source["title"] == "A carefully scoped example research record"
    assert source["metadata_sha256"] == initial_hash
    assert len(source["versions"]) == 3
    assert source["versions"][0]["version_sha256"] == initial_hash
    assert source["versions"][2]["version_sha256"] == initial_hash


def create_source_rights_assessment(
    client,
    source_id,
    version_id,
    **overrides,
):
    payload = {
        "source_record_version_id": version_id,
        "content_type": "excerpt",
        "access_classification": "unknown",
        "license_url": "https://creativecommons.org/licenses/by/4.0/",
        "review_status": "unverified",
    }
    payload.update(overrides)
    return client.post(
        f"/api/v1/sources/{source_id}/versions/{version_id}/rights-assessments",
        json=payload,
    )


def test_source_passage_is_version_bound_and_attached_to_evidence_link(client):
    claim = create_claim(client).json()
    attached = attach_source(client, claim["id"]).json()
    source_id = attached["source"]["id"]
    version_id = attached["source"]["versions"][0]["id"]
    link_id = attached["id"]
    payload = {
        "source_record_version_id": version_id,
        "locator_status": "located",
        "locator_type": "paragraph",
        "locator": {
            "page_number": 4,
            "section": "Results",
            "paragraph_number": 2,
            "offset_start": 120,
            "offset_end": 180,
            "offset_unit": "unicode_codepoint",
            "offset_basis_sha256": "a" * 64,
        },
        "stable_url": "https://doi.org/10.5555/example.2024.1",
        "content_sha256": "b" * 64,
        "extractor_name": "synthetic-jats-parser",
        "extractor_version": "1.0.0",
        "extractor_configuration": {"fixture": "synthetic"},
    }

    first = client.post(f"/api/v1/evidence-links/{link_id}/passages", json=payload)
    second = client.post(f"/api/v1/evidence-links/{link_id}/passages", json=payload)

    assert first.status_code == 201
    assert second.status_code == 201
    passage = first.json()
    assert second.json()["id"] == passage["id"]
    assert passage["source_record_version_id"] == version_id
    assert passage["locator_status"] == "located"
    assert passage["locator"]["section"] == "Results"
    assert passage["locator"]["page_number"] == 4
    assert passage["content_sha256"] == "b" * 64
    assert passage["excerpt_text"] is None

    detail = client.get(f"/api/v1/investigations/{claim['id']}").json()
    evidence_link = detail["evidence_links"][0]
    assert evidence_link["relationship_type"] == "unclear"
    assert evidence_link["passages"][0]["id"] == passage["id"]
    assert detail["assessment_state"] == "not_assessed"


def test_unavailable_source_passage_requires_explicit_reason(client):
    claim = create_claim(client).json()
    attached = attach_source(client, claim["id"]).json()
    version_id = attached["source"]["versions"][0]["id"]

    response = client.post(
        f"/api/v1/evidence-links/{attached['id']}/passages",
        json={
            "source_record_version_id": version_id,
            "locator_status": "unavailable",
            "stable_url": "https://doi.org/10.5555/example.2024.1",
            "status_note": "The provider exposes no stable page or paragraph locator.",
        },
    )

    assert response.status_code == 201
    passage = response.json()
    assert passage["locator_status"] == "unavailable"
    assert passage["locator"] is None
    assert passage["status_note"] == (
        "The provider exposes no stable page or paragraph locator."
    )


def test_crossref_license_url_does_not_authorize_excerpt_storage(client):
    claim = create_claim(client).json()
    attached = attach_source(client, claim["id"]).json()
    source_id = attached["source"]["id"]
    version_id = attached["source"]["versions"][0]["id"]
    rights = create_source_rights_assessment(
        client,
        source_id,
        version_id,
        license_identifier="CC-BY-4.0",
    )

    assert rights.status_code == 201
    assert rights.json()["review_status"] == "unverified"
    assert rights.json()["display_allowed"] is None

    response = client.post(
        f"/api/v1/evidence-links/{attached['id']}/passages",
        json={
            "source_record_version_id": version_id,
            "locator_status": "located",
            "locator_type": "paragraph",
            "locator": {"section": "Results", "paragraph_number": 1},
            "stable_url": "https://doi.org/10.5555/example.2024.1",
            "excerpt_text": "A short synthetic excerpt used only in a test.",
            "rights_assessment_id": rights.json()["id"],
        },
    )

    assert response.status_code == 422
    assert "verified" in response.json()["detail"]


def test_excerpt_storage_requires_verified_version_matched_rights(client):
    claim = create_claim(client).json()
    attached = attach_source(client, claim["id"]).json()
    source_id = attached["source"]["id"]
    version_id = attached["source"]["versions"][0]["id"]
    rights = create_source_rights_assessment(
        client,
        source_id,
        version_id,
        access_classification="open_access",
        license_identifier="CC-BY-4.0",
        verification_url="https://publisher.example.test/article/license",
        storage_allowed=True,
        display_allowed=True,
        text_mining_allowed=True,
        redistribution_allowed=True,
        review_status="verified",
        review_basis=(
            "Synthetic test fixture: the source-specific license page explicitly "
            "permits storing and redistributing the excerpt."
        ),
        verified_at="2027-01-02T00:00:00Z",
    )
    assert rights.status_code == 201

    response = client.post(
        f"/api/v1/evidence-links/{attached['id']}/passages",
        json={
            "source_record_version_id": version_id,
            "locator_status": "located",
            "locator_type": "paragraph",
            "locator": {"section": "Results", "paragraph_number": 2},
            "stable_url": "https://publisher.example.test/article#results",
            "excerpt_text": "A short synthetic excerpt permitted by the test rights record.",
            "rights_assessment_id": rights.json()["id"],
        },
    )

    assert response.status_code == 201
    passage = response.json()
    assert passage["excerpt_text"] == (
        "A short synthetic excerpt permitted by the test rights record."
    )
    assert len(passage["excerpt_sha256"]) == 64
    assert passage["rights_assessment"]["id"] == rights.json()["id"]
    assert passage["rights_assessment"]["redistribution_allowed"] is True


def test_positive_rights_permissions_cannot_be_unverified(client):
    claim = create_claim(client).json()
    attached = attach_source(client, claim["id"]).json()
    source_id = attached["source"]["id"]
    version_id = attached["source"]["versions"][0]["id"]

    response = create_source_rights_assessment(
        client,
        source_id,
        version_id,
        storage_allowed=True,
        review_status="unverified",
    )

    assert response.status_code == 422
    assert response.headers["content-type"].startswith("application/problem+json")


def test_passage_offsets_require_a_hashed_content_basis(client):
    claim = create_claim(client).json()
    attached = attach_source(client, claim["id"]).json()
    version_id = attached["source"]["versions"][0]["id"]

    response = client.post(
        f"/api/v1/evidence-links/{attached['id']}/passages",
        json={
            "source_record_version_id": version_id,
            "locator_status": "located",
            "locator_type": "paragraph",
            "locator": {
                "section": "Results",
                "offset_start": 10,
                "offset_end": 20,
            },
        },
    )

    assert response.status_code == 422
    assert response.headers["content-type"].startswith("application/problem+json")


def test_passage_cannot_reference_another_source_record_version(client):
    claim = create_claim(client).json()
    first = attach_source(client, claim["id"]).json()
    fake_crossref = client.app.state.crossref_client
    fake_crossref.message["DOI"] = "10.5555/another.2024.1"
    second = client.post(
        f"/api/v1/investigations/{claim['id']}/sources",
        json={"doi": "10.5555/another.2024.1"},
    ).json()

    response = client.post(
        f"/api/v1/evidence-links/{first['id']}/passages",
        json={
            "source_record_version_id": second["source"]["versions"][0]["id"],
            "locator_status": "located",
            "locator_type": "section",
            "locator": {"section": "Methods"},
        },
    )

    assert response.status_code == 422


def test_rights_assessment_must_match_the_passage_source_version(client):
    claim = create_claim(client).json()
    first = attach_source(client, claim["id"]).json()
    fake_crossref = client.app.state.crossref_client
    fake_crossref.message["DOI"] = "10.5555/rights-other.2024.1"
    second_response = client.post(
        f"/api/v1/investigations/{claim['id']}/sources",
        json={"doi": "10.5555/rights-other.2024.1"},
    )
    assert second_response.status_code == 201
    second = second_response.json()
    other_rights = create_source_rights_assessment(
        client,
        second["source"]["id"],
        second["source"]["versions"][0]["id"],
    )
    assert other_rights.status_code == 201

    response = client.post(
        f"/api/v1/evidence-links/{first['id']}/passages",
        json={
            "source_record_version_id": first["source"]["versions"][0]["id"],
            "locator_status": "located",
            "locator_type": "section",
            "locator": {"section": "Methods"},
            "rights_assessment_id": other_rights.json()["id"],
        },
    )

    assert response.status_code == 422
    assert "selected source version" in response.json()["detail"]


def test_excerpt_cannot_be_saved_for_an_unverified_locator(client):
    claim = create_claim(client).json()
    attached = attach_source(client, claim["id"]).json()
    version_id = attached["source"]["versions"][0]["id"]

    response = client.post(
        f"/api/v1/evidence-links/{attached['id']}/passages",
        json={
            "source_record_version_id": version_id,
            "locator_status": "unverified",
            "locator_type": "paragraph",
            "locator": {"paragraph_number": 2},
            "stable_url": "https://doi.org/10.5555/example.2024.1",
            "status_note": "The exact source version has not yet been inspected.",
            "excerpt_text": "Synthetic excerpt text.",
            "rights_assessment_id": "00000000-0000-0000-0000-000000000001",
        },
    )

    assert response.status_code == 422
    assert response.headers["content-type"].startswith("application/problem+json")


def test_locator_type_requires_its_matching_structured_field(client):
    claim = create_claim(client).json()
    attached = attach_source(client, claim["id"]).json()
    version_id = attached["source"]["versions"][0]["id"]

    response = client.post(
        f"/api/v1/evidence-links/{attached['id']}/passages",
        json={
            "source_record_version_id": version_id,
            "locator_status": "located",
            "locator_type": "table",
            "locator": {"section": "Results", "paragraph_number": 2},
        },
    )

    assert response.status_code == 422
    assert response.headers["content-type"].startswith("application/problem+json")
