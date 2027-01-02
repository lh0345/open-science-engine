from collections.abc import Generator
from copy import deepcopy
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

from open_science_api.main import create_app
from open_science_api.models import Base


class FakeCrossrefClient:
    def __init__(self) -> None:
        self.message: dict[str, Any] = {
            "DOI": "10.5555/example.2024.1",
            "title": ["A carefully scoped example research record"],
            "author": [{"given": "Ada", "family": "Lovelace"}],
            "published-print": {"date-parts": [[2024, 3, 5]]},
            "publisher": "Example Publisher",
            "container-title": ["Journal of Reproducible Examples"],
            "URL": "https://doi.org/10.5555/example.2024.1",
            "license": [{"URL": "https://creativecommons.org/licenses/by/4.0/"}],
            "abstract": "<jats:p>This abstract must not be persisted.</jats:p>",
            "indexed": {"date-time": "2024-03-05T10:30:00Z"},
            "update-to": [
                {
                    "DOI": "10.5555/update-notice.2024",
                    "type": "retraction",
                    "label": "Retracted by",
                }
            ],
        }

    async def fetch_work(self, doi: str) -> dict[str, Any]:
        response = deepcopy(self.message)
        response["DOI"] = doi if response.get("DOI") == "10.5555/example.2024.1" else response["DOI"]
        return response


@pytest.fixture
def client() -> Generator[TestClient]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    app = create_app(
        engine=engine,
        allow_unauthenticated_writes=True,
        crossref_client=FakeCrossrefClient(),
    )
    with TestClient(app) as test_client:
        yield test_client
    Base.metadata.drop_all(engine)
    engine.dispose()
