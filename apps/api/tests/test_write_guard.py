from fastapi.testclient import TestClient

from open_science_api.main import create_app


def test_write_endpoints_are_disabled_by_default():
    application = create_app(database_url="sqlite://", allow_unauthenticated_writes=False)
    with TestClient(application) as client:
        response = client.post(
            "/api/v1/investigations",
            json={
                "claim_statement": (
                    "This claim must not be written without an explicit local setting."
                ),
                "claim_type": "descriptive",
                "scope": {},
            },
        )

    assert response.status_code == 503
    assert response.headers["content-type"].startswith("application/problem+json")
    assert "authentication" in response.json()["detail"].lower()
