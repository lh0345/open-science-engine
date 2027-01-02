from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

ClaimType = Literal["descriptive", "causal", "predictive", "mechanistic", "normative", "other"]
AssessmentState = Literal[
    "not_assessed",
    "evidence_supports",
    "mixed_evidence",
    "insufficient_evidence",
    "evidence_contradicts",
]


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


class SourceRecordVersionRead(ApiSchema):
    id: str
    version_sha256: str
    metadata_snapshot: dict[str, Any]
    provider_indexed_at: datetime | None
    retrieved_at: datetime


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
