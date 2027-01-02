from open_science_api.database import get_session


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


def test_crossref_requests_run_without_an_open_database_transaction(client):
    claim = create_claim(client).json()
    session = client.app.state.session_factory()
    delegate = client.app.state.crossref_client
    provider_calls: list[str] = []

    class TransactionCheckingCrossrefClient:
        async def fetch_work(self, doi: str):
            assert not session.in_transaction()
            provider_calls.append(doi)
            return await delegate.fetch_work(doi)

    def override_session():
        yield session

    client.app.dependency_overrides[get_session] = override_session
    client.app.state.crossref_client = TransactionCheckingCrossrefClient()

    try:
        attached = attach_source(client, claim["id"])
        assert attached.status_code == 201
        source_id = attached.json()["source"]["id"]

        refreshed = client.post(f"/api/v1/sources/{source_id}/refresh")
        assert refreshed.status_code == 200
        assert provider_calls == [
            "10.5555/example.2024.1",
            "10.5555/example.2024.1",
        ]
    finally:
        client.app.dependency_overrides.pop(get_session, None)
        session.close()
