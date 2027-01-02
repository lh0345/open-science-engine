import json
from datetime import datetime
from typing import Any, Literal
from urllib.parse import urlparse

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

ClaimType = Literal["descriptive", "causal", "predictive", "mechanistic", "normative", "other"]
AssessmentState = Literal[
    "not_assessed",
    "evidence_supports",
    "mixed_evidence",
    "insufficient_evidence",
    "evidence_contradicts",
]
PassageLocatorType = Literal[
    "page",
    "section",
    "paragraph",
    "table",
    "figure",
    "supplement",
    "dataset",
    "element",
    "other",
]


def _require_https_url(value: str | None) -> str | None:
    if value is None:
        return None
    candidate = value.strip()
    try:
        parsed = urlparse(candidate)
    except ValueError as exc:
        raise ValueError("URL must be a valid HTTPS URL.") from exc
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
    ):
        raise ValueError("URL must be a valid HTTPS URL without embedded credentials.")
    return candidate


def _require_sha256(value: str | None) -> str | None:
    if value is None:
        return None
    normalized = value.strip().lower()
    if len(normalized) != 64 or any(char not in "0123456789abcdef" for char in normalized):
        raise ValueError("Value must be a 64-character SHA-256 hex digest.")
    return normalized


class ApiSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ClaimScope(ApiSchema):
    population: str | None = Field(default=None, max_length=500)
    context: str | None = Field(default=None, max_length=500)
    exposure: str | None = Field(default=None, max_length=500)
    comparator: str | None = Field(default=None, max_length=500)
    outcome: str | None = Field(default=None, max_length=500)
    timeframe: str | None = Field(default=None, max_length=200)


class InvestigationCreate(ApiSchema):
    claim_statement: str = Field(min_length=12, max_length=2000)
    claim_type: ClaimType = "descriptive"
    scope: ClaimScope = Field(default_factory=ClaimScope)

    @field_validator("claim_statement", mode="before")
    @classmethod
    def trim_claim_statement(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class SourceResolveRequest(ApiSchema):
    doi: str = Field(min_length=5, max_length=255)


class SourcePassageLocator(ApiSchema):
    page_number: int | None = Field(default=None, ge=1)
    section: str | None = Field(default=None, max_length=300)
    subsection: str | None = Field(default=None, max_length=300)
    paragraph_number: int | None = Field(default=None, ge=1)
    table_id: str | None = Field(default=None, max_length=100)
    figure_id: str | None = Field(default=None, max_length=100)
    supplement_id: str | None = Field(default=None, max_length=100)
    element_id: str | None = Field(default=None, max_length=300)
    fragment: str | None = Field(default=None, max_length=500)
    offset_start: int | None = Field(default=None, ge=0)
    offset_end: int | None = Field(default=None, ge=0)
    offset_unit: Literal["unicode_codepoint", "utf8_byte"] | None = None
    offset_basis_sha256: str | None = Field(default=None, pattern=r"^[0-9a-fA-F]{64}$")
    row_label: str | None = Field(default=None, max_length=200)
    column_label: str | None = Field(default=None, max_length=200)
    dataset_record_id: str | None = Field(default=None, max_length=200)
    timestamp: str | None = Field(default=None, max_length=100)

    @field_validator("offset_basis_sha256")
    @classmethod
    def normalize_offset_basis_hash(cls, value: str | None) -> str | None:
        return _require_sha256(value)

    @model_validator(mode="after")
    def validate_locator(self):
        location_fields = (
            "page_number",
            "section",
            "subsection",
            "paragraph_number",
            "table_id",
            "figure_id",
            "supplement_id",
            "element_id",
            "fragment",
            "row_label",
            "column_label",
            "dataset_record_id",
            "timestamp",
        )
        has_location = any(getattr(self, field) is not None for field in location_fields)
        has_any_offset = any(
            value is not None
            for value in (
                self.offset_start,
                self.offset_end,
                self.offset_unit,
                self.offset_basis_sha256,
            )
        )
        if has_any_offset:
            if (
                self.offset_start is None
                or self.offset_end is None
                or self.offset_end <= self.offset_start
                or self.offset_unit is None
                or self.offset_basis_sha256 is None
            ):
                raise ValueError(
                    "Offsets require start, end, unit, and the hash of the exact content basis."
                )
            has_location = True
        if not has_location:
            raise ValueError("At least one structured source-location field is required.")
        return self


class SourceRightsAssessmentCreate(ApiSchema):
    source_record_version_id: str = Field(min_length=1, max_length=36)
    content_type: Literal[
        "metadata", "abstract", "full_text", "figure", "table", "supplement", "dataset", "excerpt"
    ]
    access_classification: Literal[
        "unknown", "public_metadata", "open_access", "restricted"
    ] = "unknown"
    license_identifier: str | None = Field(default=None, max_length=200)
    license_url: str | None = Field(default=None, max_length=2000)
    verification_url: str | None = Field(default=None, max_length=2000)
    storage_allowed: bool | None = None
    display_allowed: bool | None = None
    text_mining_allowed: bool | None = None
    redistribution_allowed: bool | None = None
    review_status: Literal["unverified", "verified", "disputed"] = "unverified"
    review_basis: str | None = Field(default=None, max_length=4000)
    verified_at: datetime | None = None

    @field_validator("license_url", "verification_url")
    @classmethod
    def validate_rights_urls(cls, value: str | None) -> str | None:
        return _require_https_url(value)

    @model_validator(mode="after")
    def validate_rights_decision(self):
        positive_permissions = (
            self.storage_allowed,
            self.display_allowed,
            self.text_mining_allowed,
            self.redistribution_allowed,
        )
        if (
            any(value is True for value in positive_permissions)
            and self.review_status != "verified"
        ):
            raise ValueError("Positive permissions require a verified, sourced rights assessment.")
        if self.review_status == "verified":
            if self.verified_at is not None and self.verified_at.tzinfo is None:
                raise ValueError("Rights verification timestamps must include a timezone.")
            if self.verified_at is None or not self.verification_url or not self.review_basis:
                raise ValueError(
                    "Verified rights assessments require verification URL, basis, and timestamp."
                )
        if (
            self.access_classification == "public_metadata"
            and self.content_type != "metadata"
        ):
            raise ValueError("public_metadata classification is valid only for metadata.")
        if self.access_classification == "open_access" and self.review_status != "verified":
            raise ValueError("open_access classification requires a verified rights assessment.")
        return self


class SourceRightsAssessmentRead(ApiSchema):
    id: str
    source_record_version_id: str
    content_type: str
    access_classification: str
    license_identifier: str | None
    license_url: str | None
    verification_url: str | None
    storage_allowed: bool | None
    display_allowed: bool | None
    text_mining_allowed: bool | None
    redistribution_allowed: bool | None
    review_status: str
    review_basis: str | None
    verified_at: datetime | None
    recorded_at: datetime


class SourcePassageCreate(ApiSchema):
    source_record_version_id: str = Field(min_length=1, max_length=36)
    locator_status: Literal["located", "unavailable", "unverified"]
    locator_type: PassageLocatorType | None = None
    locator: SourcePassageLocator | None = None
    stable_url: str | None = Field(default=None, max_length=2000)
    status_note: str | None = Field(default=None, max_length=1000)
    content_sha256: str | None = Field(default=None, pattern=r"^[0-9a-fA-F]{64}$")
    excerpt_text: str | None = Field(default=None, max_length=500)
    rights_assessment_id: str | None = Field(default=None, max_length=36)
    extractor_name: str = Field(default="manual", min_length=1, max_length=100)
    extractor_version: str | None = Field(default=None, max_length=100)
    extractor_configuration: dict[str, Any] = Field(default_factory=dict)
    extracted_at: datetime | None = None

    @field_validator("stable_url")
    @classmethod
    def validate_stable_url(cls, value: str | None) -> str | None:
        return _require_https_url(value)

    @field_validator("content_sha256")
    @classmethod
    def normalize_content_hash(cls, value: str | None) -> str | None:
        return _require_sha256(value)

    @field_validator("excerpt_text")
    @classmethod
    def trim_excerpt(cls, value: str | None) -> str | None:
        if value is None:
            return None
        excerpt = value.strip()
        if not excerpt:
            raise ValueError("Excerpt text must not be blank.")
        return excerpt

    @model_validator(mode="after")
    def validate_passage(self):
        if self.locator_status == "located":
            if self.locator_type is None or self.locator is None:
                raise ValueError(
                    "A located passage requires a locator type and structured locator."
                )
            required_fields = {
                "page": ("page_number",),
                "section": ("section",),
                "paragraph": ("paragraph_number", "element_id"),
                "table": ("table_id",),
                "figure": ("figure_id",),
                "supplement": ("supplement_id",),
                "dataset": ("dataset_record_id",),
                "element": ("element_id", "fragment"),
            }.get(self.locator_type, ())
            if required_fields and not any(
                getattr(self.locator, field) is not None for field in required_fields
            ):
                raise ValueError(
                    f"The {self.locator_type} locator is missing its required location field."
                )
        elif self.locator_status == "unavailable":
            if not self.status_note:
                raise ValueError("Unavailable passage locations require an explicit reason.")
            if self.locator is not None:
                raise ValueError("Unavailable passage locations cannot contain an exact locator.")
        elif self.locator_status == "unverified":
            if not self.status_note:
                raise ValueError("Unverified passage locations require an explanation.")
            if self.locator is None and self.stable_url is None:
                raise ValueError(
                    "An unverified locator requires a candidate location or source URL."
                )
        if self.locator_status == "unavailable" and self.locator_type is not None:
            raise ValueError("Unavailable passage locations cannot declare a locator type.")
        if self.excerpt_text is not None:
            if self.locator_status != "located" or self.locator is None:
                raise ValueError(
                    "Excerpt text requires a located passage with an exact structured locator."
                )
            if self.rights_assessment_id is None:
                raise ValueError("Excerpt text requires an explicit rights assessment.")
        configuration_json = json.dumps(
            self.extractor_configuration,
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
        )
        if len(configuration_json) > 5000:
            raise ValueError("Extractor configuration must not exceed 5,000 characters.")
        if self.extracted_at is not None and self.extracted_at.tzinfo is None:
            raise ValueError("Extraction timestamps must include a timezone.")
        return self


class SourcePassageRead(ApiSchema):
    id: str
    source_record_version_id: str
    locator_status: str
    locator_type: str | None
    locator: dict[str, Any] | None
    passage_fingerprint_sha256: str
    stable_url: str | None
    status_note: str | None
    content_sha256: str | None
    excerpt_text: str | None
    excerpt_sha256: str | None
    rights_assessment_id: str | None
    rights_assessment: SourceRightsAssessmentRead | None
    extractor_name: str
    extractor_version: str | None
    extractor_configuration: dict[str, Any]
    extracted_at: datetime | None
    recorded_at: datetime


class SourceRecordVersionRead(ApiSchema):
    id: str
    version_sha256: str
    metadata_snapshot: dict[str, Any]
    provider_indexed_at: datetime | None
    retrieved_at: datetime
    rights_assessments: list[SourceRightsAssessmentRead] = Field(default_factory=list)


class SourceRecordRead(ApiSchema):
    id: str
    provider: str
    doi: str
    title: str
    authors: list[dict[str, str]]
    published_year: int | None
    publisher: str | None
    container_title: str | None
    source_url: str | None
    license_url: str | None
    metadata_sha256: str
    retrieved_at: datetime
    versions: list[SourceRecordVersionRead] = Field(default_factory=list)


class EvidenceLinkRead(ApiSchema):
    id: str
    relationship_type: Literal["supports", "contradicts", "qualifies", "unclear"]
    rationale: str | None
    exact_source_location: str | None
    created_at: datetime
    source: SourceRecordRead
    passages: list[SourcePassageRead] = Field(default_factory=list)


class InvestigationRead(ApiSchema):
    id: str
    claim_statement: str
    claim_type: ClaimType
    scope: ClaimScope
    assessment_state: AssessmentState
    created_at: datetime
    updated_at: datetime
    evidence_links: list[EvidenceLinkRead]


class HealthRead(ApiSchema):
    status: Literal["ok"]
