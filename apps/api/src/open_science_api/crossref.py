import re
from typing import Any
from urllib.parse import quote, unquote, urlparse

import httpx


_DOI_PATTERN = re.compile(r"^10\.\d{4,9}/[^\s]+$", re.IGNORECASE)
_ALLOWED_DOI_HOSTS = {"doi.org", "dx.doi.org"}


class CrossrefNotFound(Exception):
    pass


class CrossrefUnavailable(Exception):
    pass


def normalize_doi(value: str) -> str:
    candidate = value.strip()
    if candidate.lower().startswith("doi:"):
        candidate = candidate[4:].strip()

    if "://" in candidate:
        parsed = urlparse(candidate)
        if (
            parsed.scheme not in {"http", "https"}
            or parsed.hostname not in _ALLOWED_DOI_HOSTS
            or parsed.username is not None
            or parsed.password is not None
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError("Only plain DOI identifiers and doi.org links are accepted.")
        candidate = parsed.path.lstrip("/")

    candidate = unquote(candidate).strip()
    if not _DOI_PATTERN.fullmatch(candidate):
        raise ValueError("Enter a valid DOI, such as 10.1038/example.")
    return candidate.lower()


class CrossrefClient:
    endpoint = "https://api.crossref.org/works/"

    async def fetch_work(self, doi: str) -> dict[str, Any]:
        url = self.endpoint + quote(doi, safe="/")
        headers = {
            "User-Agent": (
                "OpenScienceEngine/0.1 "
                "(https://github.com/lh0345/open-science-engine)"
            ),
            "Accept": "application/json",
        }
        try:
            async with httpx.AsyncClient(timeout=10.0, follow_redirects=False) as client:
                response = await client.get(url, headers=headers)
        except httpx.HTTPError as exc:
            raise CrossrefUnavailable("Crossref could not be reached.") from exc

        if response.status_code == 404:
            raise CrossrefNotFound("Crossref has no record for this DOI.")
        if response.status_code == 429 or response.status_code >= 500:
            raise CrossrefUnavailable("Crossref is temporarily unavailable.")
        if response.status_code != 200:
            raise CrossrefUnavailable("Crossref returned an unexpected response.")

        try:
            payload = response.json()
        except ValueError as exc:
            raise CrossrefUnavailable("Crossref returned invalid JSON.") from exc

        message = payload.get("message") if isinstance(payload, dict) else None
        if not isinstance(message, dict):
            raise CrossrefUnavailable("Crossref returned an invalid work record.")
        return message
