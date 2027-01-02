import hashlib
import json
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from open_science_api.crossref import (
    CrossrefNotFound,
    CrossrefUnavailable,
    normalize_doi,
)
from open_science_api.database import get_session
from open_science_api.models import EvidenceLink, Investigation, SourceRecord
from open_science_api.schemas import (
    EvidenceLinkRead,
    InvestigationCreate,
    InvestigationRead,
    SourceResolveRequest,
)


router = APIRouter(tags=["investigations"])


def require_write_access(request: Request) -> None:
    if not request.app.state.allow_unauthenticated_writes:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Write operations are disabled. Enable them only in a trusted "
                "local development environment until authentication and abuse "
                "controls are implemented."
            ),
        )


def _year_from_message(message: dict[str, Any]) -> int | None:
    for key in ("published-print", "published-online", "issued"):
        date_value = message.get(key)
        if not isinstance(date_value, dict):
            continue
        date_parts = date_value.get("date-parts")
        if not isinstance(date_parts, list) or not date_parts:
            continue
        first_date = date_parts[0]
        if not isinstance(first_date, list) or not first_date:
            continue
        try:
            year = int(first_date[0])
        except (TypeError, ValueError):
            continue
        if 1000 <= year <= 9999:
            return year
    return None


def _first_string(value: Any) -> str | None:
    if isinstance(value, list):
        value = value[0] if value else None
    return value.strip() if isinstance(value, str) and value.strip() else None


def _safe_http_url(value: Any) -> str | None:
    candidate = _first_string(value)
    if candidate is None:
        return None
    try:
        parsed = urlparse(candidate)
    except ValueError:
        return None
    if (
        parsed.scheme not in {"http", "https"}
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
    ):
        return None
    return candidate


def _authors_from_message(message: dict[str, Any]) -> list[dict[str, str]]:
    raw_authors = message.get("author")
    if not isinstance(raw_authors, list):
        return []

    authors: list[dict[str, str]] = []
    for author in raw_authors[:100]:
        if not isinstance(author, dict):
            continue
        item = {
            key: author[key].strip()
            for key in ("given", "family")
            if isinstance(author.get(key), str) and author[key].strip()
        }
        if item:
            authors.append(item)
    return authors


def _license_from_message(message: dict[str, Any]) -> str | None:
    raw_licenses = message.get("license")
    if not isinstance(raw_licenses, list):
        return None
    for item in raw_licenses:
        if isinstance(item, dict):
            safe_url = _safe_http_url(item.get("URL"))
            if safe_url:
                return safe_url
    return None


def _get_or_create_source(
    session: Session,
    doi: str,
    message: dict[str, Any],
) -> SourceRecord:
    existing = session.scalar(select(SourceRecord).where(SourceRecord.doi == doi))
    if existing is not None:
        return existing

    canonical_metadata = json.dumps(message, sort_keys=True, separators=(",", ":"), default=str)
    metadata_hash = hashlib.sha256(canonical_metadata.encode("utf-8")).hexdigest()
    source = SourceRecord(
        provider="crossref",
        doi=doi,
        title=_first_string(message.get("title")) or doi,
        authors=_authors_from_message(message),
        published_year=_year_from_message(message),
        publisher=_first_string(message.get("publisher")),
        container_title=_first_string(message.get("container-title")),
        source_url=_safe_http_url(message.get("URL")),
        license_url=_license_from_message(message),
        metadata_sha256=metadata_hash,
        retrieved_at=datetime.now(timezone.utc),
    )
    session.add(source)
    session.flush()
    return source


@router.post(
    "/investigations",
    response_model=InvestigationRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_write_access)],
)
def create_investigation(
    payload: InvestigationCreate,
    session: Session = Depends(get_session),
) -> Investigation:
    investigation = Investigation(
        claim_statement=payload.claim_statement,
        claim_type=payload.claim_type,
        scope=payload.scope.model_dump(exclude_none=True),
        assessment_state="not_assessed",
    )
    session.add(investigation)
    session.commit()
    session.refresh(investigation)
    return investigation


@router.get("/investigations/{investigation_id}", response_model=InvestigationRead)
def read_investigation(
    investigation_id: str,
    session: Session = Depends(get_session),
) -> Investigation:
    statement = (
        select(Investigation)
        .where(Investigation.id == investigation_id)
        .options(selectinload(Investigation.evidence_links).selectinload(EvidenceLink.source))
    )
    investigation = session.scalar(statement)
    if investigation is None:
        raise HTTPException(status_code=404, detail="Investigation not found.")
    return investigation


@router.post(
    "/investigations/{investigation_id}/sources",
    response_model=EvidenceLinkRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_write_access)],
)
async def attach_source(
    investigation_id: str,
    payload: SourceResolveRequest,
    request: Request,
    session: Session = Depends(get_session),
) -> EvidenceLink:
    investigation = session.get(Investigation, investigation_id)
    if investigation is None:
        raise HTTPException(status_code=404, detail="Investigation not found.")

    try:
        doi = normalize_doi(payload.doi)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    source = session.scalar(select(SourceRecord).where(SourceRecord.doi == doi))
    if source is None:
        try:
            message = await request.app.state.crossref_client.fetch_work(doi)
        except CrossrefNotFound as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except CrossrefUnavailable as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc

        returned_doi = message.get("DOI")
        if isinstance(returned_doi, str):
            try:
                doi = normalize_doi(returned_doi)
            except ValueError:
                raise HTTPException(
                    status_code=502,
                    detail="Crossref returned a malformed DOI.",
                ) from None

        try:
            source = _get_or_create_source(session, doi, message)
        except IntegrityError:
            session.rollback()
            source = session.scalar(select(SourceRecord).where(SourceRecord.doi == doi))
            if source is None:
                raise

    existing_link = session.scalar(
        select(EvidenceLink).where(
            EvidenceLink.investigation_id == investigation_id,
            EvidenceLink.source_record_id == source.id,
        )
    )
    if existing_link is not None:
        return existing_link

    link = EvidenceLink(
        investigation_id=investigation_id,
        source_record_id=source.id,
        relationship_type="unclear",
        rationale=None,
        exact_source_location=None,
    )
    investigation.updated_at = datetime.now(timezone.utc)
    session.add(link)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        existing_link = session.scalar(
            select(EvidenceLink).where(
                EvidenceLink.investigation_id == investigation_id,
                EvidenceLink.source_record_id == source.id,
            )
        )
        if existing_link is None:
            raise
        return existing_link

    session.refresh(link)
    return link
