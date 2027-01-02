from collections.abc import Generator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

from open_science_api.main import create_app
from open_science_api.models import Base


class FakeCrossrefClient:
    async def fetch_work(self, doi: str) -> dict[str, Any]:
        return {
            "DOI": doi,
            "title": ["A carefully scoped example research record"],
            "author": [{"given": "Ada", "family": "Lovelace"}],
            "published-print": {"date-parts": [[2024, 3, 5]]},
            "publisher": "Example Publisher",
            "container-title": ["Journal of Reproducible Examples"],
            "URL": "https://doi.org/" + doi,
            "license": [{"URL": "https://creativecommons.org/licenses/by/4.0/"}],
            "abstract": "<jats:p>This abstract must not be persisted.</jats:p>",
        }


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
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
