import hashlib
import json
from datetime import UTC, datetime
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
from open_science_api.models import (
    EvidenceLink,
    EvidenceLinkPassage,
    Investigation,
    SourcePassage,
    SourceRecord,
    SourceRecordVersion,
    SourceRightsAssessment,
)
from open_science_api.schemas import (
    EvidenceLinkRead,
    InvestigationCreate,
    InvestigationRead,
    SourcePassageCreate,
    SourcePassageRead,
    SourceRecordRead,
    SourceResolveRequest,
    SourceRightsAssessmentCreate,
    SourceRightsAssessmentRead,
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


def _indexed_at_from_message(message: dict[str, Any]) -> datetime | None:
    indexed = message.get("indexed")
    if not isinstance(indexed, dict):
        return None
    raw_value = indexed.get("date-time")
    if not isinstance(raw_value, str):
        return None
    try:
        parsed = datetime.fromisoformat(raw_value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def _update_relations_from_message(message: dict[str, Any]) -> list[dict[str, str]]:
    relations: list[dict[str, str]] = []

    def add_relation(relationship_type: str, item: Any) -> None:
        if not isinstance(item, dict):
            return
        raw_doi = item.get("DOI")
        if not isinstance(raw_doi, str):
            if item.get("id-type") == "doi":
                raw_doi = item.get("id")
        if not isinstance(raw_doi, str):
            return
        try:
            related_doi = normalize_doi(raw_doi)
        except ValueError:
            return
        normalized: dict[str, str] = {
            "relationship_type": relationship_type[:100],
            "doi": related_doi,
        }
        update_type = item.get("type")
        label = item.get("label")
        if isinstance(update_type, str) and update_type.strip():
            normalized["update_type"] = update_type.strip()[:100]
        if isinstance(label, str) and label.strip():
            normalized["label"] = label.strip()[:500]
        relations.append(normalized)

    for key in ("update-to", "updated-by"):
        items = message.get(key)
        if isinstance(items, list):
            for item in items[:100]:
                add_relation(key, item)

    generic_relations = message.get("relation")
    if isinstance(generic_relations, dict):
        for relationship_type, items in sorted(generic_relations.items()):
            if not isinstance(relationship_type, str) or not isinstance(items, list):
                continue
            for item in items[:100]:
                add_relation(relationship_type, item)

    unique = {
        (
            item["relationship_type"],
            item["doi"],
            item.get("update_type", ""),
            item.get("label", ""),
        ): item
        for item in relations
    }
    return [unique[key] for key in sorted(unique)]


def _normalized_metadata_snapshot(doi: str, message: dict[str, Any]) -> dict[str, Any]:
    return {
        "provider": "crossref",
        "doi": doi,
        "title": _first_string(message.get("title")) or doi,
        "authors": _authors_from_message(message),
        "published_year": _year_from_message(message),
        "publisher": _first_string(message.get("publisher")),
        "container_title": _first_string(message.get("container-title")),
        "source_url": _safe_http_url(message.get("URL")),
        "license_url": _license_from_message(message),
        "provider_indexed_at": (
            _indexed_at_from_message(message).isoformat()
            if _indexed_at_from_message(message) is not None
            else None
        ),
        "update_relations": _update_relations_from_message(message),
        "content_policy": {
            "abstract": "not_stored",
            "full_text": "not_stored",
            "figures": "not_stored",
            "tables": "not_stored",
        },
    }


def _snapshot_hash(snapshot: dict[str, Any]) -> str:
    canonical = json.dumps(
        snapshot,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _apply_snapshot_to_source(source: SourceRecord, snapshot: dict[str, Any]) -> None:
    source.provider = str(snapshot["provider"])
    source.doi = str(snapshot["doi"])
    source.title = str(snapshot["title"])
    source.authors = snapshot["authors"]
    source.published_year = snapshot["published_year"]
    source.publisher = snapshot["publisher"]
    source.container_title = snapshot["container_title"]
    source.source_url = snapshot["source_url"]
    source.license_url = snapshot["license_url"]


def _append_source_version(
    session: Session,
    source: SourceRecord,
    snapshot: dict[str, Any],
    retrieved_at: datetime,
) -> tuple[SourceRecordVersion, bool]:
    version_hash = _snapshot_hash(snapshot)
    source.metadata_sha256 = version_hash
    source.retrieved_at = retrieved_at
    latest = session.scalar(
        select(SourceRecordVersion)
        .where(SourceRecordVersion.source_record_id == source.id)
        .order_by(
            SourceRecordVersion.retrieved_at.desc(),
            SourceRecordVersion.id.desc(),
        )
        .limit(1)
    )
    if latest is not None and latest.version_sha256 == version_hash:
        return latest, False

    indexed_at_value = snapshot.get("provider_indexed_at")
    indexed_at = (
        datetime.fromisoformat(indexed_at_value)
        if isinstance(indexed_at_value, str)
        else None
    )
    version = SourceRecordVersion(
        source_record_id=source.id,
        version_sha256=version_hash,
        metadata_snapshot=snapshot,
        provider_indexed_at=indexed_at,
        retrieved_at=retrieved_at,
    )
    session.add(version)
    session.flush()
    return version, True


def _get_or_create_source(
    session: Session,
    doi: str,
    message: dict[str, Any],
) -> SourceRecord:
    existing = session.scalar(select(SourceRecord).where(SourceRecord.doi == doi))
    if existing is not None:
        return existing

    snapshot = _normalized_metadata_snapshot(doi, message)
    retrieved_at = datetime.now(UTC)
    source = SourceRecord(
        provider="crossref",
        doi=doi,
        title=snapshot["title"],
        authors=snapshot["authors"],
        published_year=snapshot["published_year"],
        publisher=snapshot["publisher"],
        container_title=snapshot["container_title"],
        source_url=snapshot["source_url"],
        license_url=snapshot["license_url"],
        metadata_sha256=_snapshot_hash(snapshot),
        retrieved_at=retrieved_at,
    )
    session.add(source)
    session.flush()
    _append_source_version(session, source, snapshot, retrieved_at)
    return source


def _validate_provider_doi(message: dict[str, Any], requested_doi: str) -> None:
    returned_doi = message.get("DOI")
    if not isinstance(returned_doi, str):
        raise HTTPException(
            status_code=502,
            detail="Crossref did not return a DOI for the requested source.",
        )
    try:
        normalized_returned_doi = normalize_doi(returned_doi)
    except ValueError:
        raise HTTPException(
            status_code=502,
            detail="Crossref returned a malformed DOI.",
        ) from None
    if normalized_returned_doi != requested_doi:
        raise HTTPException(
            status_code=502,
            detail="Crossref returned metadata for a different DOI.",
        )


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
        .options(
            selectinload(Investigation.evidence_links)
            .selectinload(EvidenceLink.source)
            .selectinload(SourceRecord.versions),
            selectinload(Investigation.evidence_links)
            .selectinload(EvidenceLink.passage_links)
            .selectinload(EvidenceLinkPassage.passage)
            .selectinload(SourcePassage.rights_assessment),
        )
    )
    investigation = session.scalar(statement)
    if investigation is None:
        raise HTTPException(status_code=404, detail="Investigation not found.")
    return investigation


@router.get("/sources/{source_record_id}", response_model=SourceRecordRead)
def read_source_record(
    source_record_id: str,
    session: Session = Depends(get_session),
) -> SourceRecord:
    source = session.scalar(
        select(SourceRecord)
        .where(SourceRecord.id == source_record_id)
        .options(selectinload(SourceRecord.versions))
    )
    if source is None:
        raise HTTPException(status_code=404, detail="Source record not found.")
    return source


@router.post(
    "/sources/{source_record_id}/refresh",
    response_model=SourceRecordRead,
    dependencies=[Depends(require_write_access)],
)
async def refresh_source_record(
    source_record_id: str,
    request: Request,
    session: Session = Depends(get_session),
) -> SourceRecord:
    source = session.scalar(
        select(SourceRecord)
        .where(SourceRecord.id == source_record_id)
        .options(selectinload(SourceRecord.versions))
    )
    if source is None:
        raise HTTPException(status_code=404, detail="Source record not found.")

    try:
        message = await request.app.state.crossref_client.fetch_work(source.doi)
    except CrossrefNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except CrossrefUnavailable as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    _validate_provider_doi(message, source.doi)
    snapshot = _normalized_metadata_snapshot(source.doi, message)
    retrieved_at = datetime.now(UTC)
    snapshot_hash = _snapshot_hash(snapshot)
    if snapshot_hash != source.metadata_sha256:
        _apply_snapshot_to_source(source, snapshot)
        _append_source_version(session, source, snapshot, retrieved_at)
    else:
        source.retrieved_at = retrieved_at

    session.commit()
    session.expire_all()
    refreshed_source = session.scalar(
        select(SourceRecord)
        .where(SourceRecord.id == source_record_id)
        .options(selectinload(SourceRecord.versions))
    )
    if refreshed_source is None:
        raise HTTPException(status_code=404, detail="Source record not found.")
    return refreshed_source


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

        _validate_provider_doi(message, doi)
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
    investigation.updated_at = datetime.now(UTC)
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


@router.post(
    "/sources/{source_record_id}/versions/{source_record_version_id}/rights-assessments",
    response_model=SourceRightsAssessmentRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_write_access)],
)
def record_source_rights_assessment(
    source_record_id: str,
    source_record_version_id: str,
    payload: SourceRightsAssessmentCreate,
    session: Session = Depends(get_session),
) -> SourceRightsAssessment:
    if payload.source_record_version_id != source_record_version_id:
        raise HTTPException(
            status_code=422,
            detail="The rights assessment must reference the version in the request path.",
        )
    version = session.scalar(
        select(SourceRecordVersion).where(
            SourceRecordVersion.id == source_record_version_id,
            SourceRecordVersion.source_record_id == source_record_id,
        )
    )
    if version is None:
        raise HTTPException(status_code=404, detail="Source record version not found.")

    assessment = SourceRightsAssessment(
        source_record_version_id=source_record_version_id,
        content_type=payload.content_type,
        access_classification=payload.access_classification,
        license_identifier=payload.license_identifier,
        license_url=payload.license_url,
        verification_url=payload.verification_url,
        storage_allowed=payload.storage_allowed,
        display_allowed=payload.display_allowed,
        text_mining_allowed=payload.text_mining_allowed,
        redistribution_allowed=payload.redistribution_allowed,
        review_status=payload.review_status,
        review_basis=payload.review_basis,
        verified_at=payload.verified_at,
    )
    session.add(assessment)
    session.commit()
    session.refresh(assessment)
    return assessment


def _passage_fingerprint(payload: SourcePassageCreate) -> str:
    excerpt_hash = (
        hashlib.sha256(payload.excerpt_text.encode("utf-8")).hexdigest()
        if payload.excerpt_text is not None
        else None
    )
    canonical_data = {
        "locator_status": payload.locator_status,
        "locator_type": payload.locator_type,
        "locator": (
            payload.locator.model_dump(exclude_none=True)
            if payload.locator is not None
            else None
        ),
        "stable_url": payload.stable_url,
        "status_note": payload.status_note,
        "content_sha256": payload.content_sha256,
        "excerpt_sha256": excerpt_hash,
        "rights_assessment_id": payload.rights_assessment_id,
        "extractor_name": payload.extractor_name,
        "extractor_version": payload.extractor_version,
        "extractor_configuration": payload.extractor_configuration,
        "extracted_at": (
            payload.extracted_at.isoformat()
            if payload.extracted_at is not None
            else None
        ),
    }
    canonical = json.dumps(
        canonical_data,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


@router.post(
    "/evidence-links/{evidence_link_id}/passages",
    response_model=SourcePassageRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_write_access)],
)
def create_source_passage(
    evidence_link_id: str,
    payload: SourcePassageCreate,
    session: Session = Depends(get_session),
) -> SourcePassage:
    evidence_link = session.scalar(
        select(EvidenceLink).where(EvidenceLink.id == evidence_link_id)
    )
    if evidence_link is None:
        raise HTTPException(status_code=404, detail="Evidence link not found.")

    source_version = session.scalar(
        select(SourceRecordVersion).where(
            SourceRecordVersion.id == payload.source_record_version_id,
            SourceRecordVersion.source_record_id == evidence_link.source_record_id,
        )
    )
    if source_version is None:
        raise HTTPException(
            status_code=422,
            detail="The passage source version must belong to the evidence link's source.",
        )

    rights_assessment: SourceRightsAssessment | None = None
    if payload.rights_assessment_id is not None:
        rights_assessment = session.get(
            SourceRightsAssessment, payload.rights_assessment_id
        )
        if (
            rights_assessment is None
            or rights_assessment.source_record_version_id
            != payload.source_record_version_id
        ):
            raise HTTPException(
                status_code=422,
                detail="The rights assessment must belong to the selected source version.",
            )

    if payload.excerpt_text is not None:
        if (
            payload.locator_status != "located"
            or payload.locator is None
            or rights_assessment is None
            or rights_assessment.content_type != "excerpt"
            or rights_assessment.review_status != "verified"
            or rights_assessment.storage_allowed is not True
            or rights_assessment.display_allowed is not True
            or rights_assessment.redistribution_allowed is not True
            or rights_assessment.verified_at is None
            or not rights_assessment.verification_url
            or not rights_assessment.review_basis
        ):
            raise HTTPException(
                status_code=422,
                detail=(
                    "Excerpt text requires a located passage and a verified, "
                    "version-matched rights assessment that explicitly permits "
                    "storage, display, and redistribution."
                ),
            )

    passage_fingerprint = _passage_fingerprint(payload)
    passage = session.scalar(
        select(SourcePassage).where(
            SourcePassage.source_record_version_id == payload.source_record_version_id,
            SourcePassage.passage_fingerprint_sha256 == passage_fingerprint,
        )
    )
    if passage is None:
        excerpt_hash = (
            hashlib.sha256(payload.excerpt_text.encode("utf-8")).hexdigest()
            if payload.excerpt_text is not None
            else None
        )
        passage = SourcePassage(
            source_record_version_id=payload.source_record_version_id,
            locator_status=payload.locator_status,
            locator_type=payload.locator_type,
            locator=(
                payload.locator.model_dump(exclude_none=True)
                if payload.locator is not None
                else None
            ),
            passage_fingerprint_sha256=passage_fingerprint,
            stable_url=payload.stable_url,
            status_note=payload.status_note,
            content_sha256=payload.content_sha256,
            excerpt_text=payload.excerpt_text,
            excerpt_sha256=excerpt_hash,
            rights_assessment_id=payload.rights_assessment_id,
            extractor_name=payload.extractor_name,
            extractor_version=payload.extractor_version,
            extractor_configuration=payload.extractor_configuration,
            extracted_at=payload.extracted_at,
        )
        session.add(passage)

    try:
        # Keep the unique passage insert and evidence-link association in one
        # transaction so a concurrent duplicate is resolved as idempotent.
        session.flush()
        existing_association = session.scalar(
            select(EvidenceLinkPassage).where(
                EvidenceLinkPassage.evidence_link_id == evidence_link_id,
                EvidenceLinkPassage.source_passage_id == passage.id,
            )
        )
        if existing_association is None:
            session.add(
                EvidenceLinkPassage(
                    evidence_link_id=evidence_link_id,
                    source_passage_id=passage.id,
                )
            )
        session.commit()
    except IntegrityError:
        session.rollback()
        passage = session.scalar(
            select(SourcePassage).where(
                SourcePassage.source_record_version_id
                == payload.source_record_version_id,
                SourcePassage.passage_fingerprint_sha256 == passage_fingerprint,
            )
        )
        if passage is None:
            raise

        existing_association = session.scalar(
            select(EvidenceLinkPassage).where(
                EvidenceLinkPassage.evidence_link_id == evidence_link_id,
                EvidenceLinkPassage.source_passage_id == passage.id,
            )
        )
        if existing_association is None:
            session.add(
                EvidenceLinkPassage(
                    evidence_link_id=evidence_link_id,
                    source_passage_id=passage.id,
                )
            )
            try:
                session.commit()
            except IntegrityError:
                session.rollback()
                passage = session.scalar(
                    select(SourcePassage).where(
                        SourcePassage.source_record_version_id
                        == payload.source_record_version_id,
                        SourcePassage.passage_fingerprint_sha256 == passage_fingerprint,
                    )
                )
                if passage is None:
                    raise
                existing_association = session.scalar(
                    select(EvidenceLinkPassage).where(
                        EvidenceLinkPassage.evidence_link_id == evidence_link_id,
                        EvidenceLinkPassage.source_passage_id == passage.id,
                    )
                )
                if existing_association is None:
                    raise

    saved_passage = session.scalar(
        select(SourcePassage)
        .where(SourcePassage.id == passage.id)
        .options(selectinload(SourcePassage.rights_assessment))
    )
    if saved_passage is None:
        raise HTTPException(status_code=500, detail="Saved source passage could not be reloaded.")
    return saved_passage
