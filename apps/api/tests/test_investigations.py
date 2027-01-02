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


def test_source_is_attached_without_asserting_support(client):
    claim = create_claim(client).json()
    response = client.post(
        f"/api/v1/investigations/{claim['id']}/sources",
        json={"doi": "https://doi.org/10.5555/example.2024.1"},
    )

    assert response.status_code == 201
    link = response.json()
    assert link["relationship_type"] == "unclear"
    assert link["rationale"] is None
    assert link["exact_source_location"] is None
    assert link["source"]["doi"] == "10.5555/example.2024.1"
    assert link["source"]["published_year"] == 2024
    assert "abstract" not in link["source"]


def test_repeated_source_attachment_is_idempotent(client):
    claim = create_claim(client).json()
    path = f"/api/v1/investigations/{claim['id']}/sources"
    first = client.post(path, json={"doi": "10.5555/example.2024.1"})
    second = client.post(path, json={"doi": "10.5555/example.2024.1"})
    detail = client.get(f"/api/v1/investigations/{claim['id']}")

    assert first.status_code == 201
    assert second.status_code == 201
    assert first.json()["id"] == second.json()["id"]
    assert len(detail.json()["evidence_links"]) == 1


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
