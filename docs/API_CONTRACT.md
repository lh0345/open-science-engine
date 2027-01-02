# Initial API contract

**Status:** Proposed contract for the first claim-investigation slice  
**Version:** v1  
**Transport:** HTTPS, JSON, UTF-8

## 1. Contract principles

- The API is the authority for scientific domain validation and persistence. The web client must not implement independent evidence rules.
- Responses distinguish source facts, study observations, author interpretations, platform assessments, and AI suggestions.
- Public read endpoints do not require authentication. Contribution endpoints require an authenticated account and abuse controls.
- No endpoint returns a universal truth score, fraud score, or unqualified AI verdict.
- Every evidence relationship exposes its source provenance and assessment method.
- Use stable opaque identifiers rather than exposing database primary keys.
- Use cursor pagination for potentially large result sets and stable sort keys.
- Return structured errors using RFC 9457 Problem Details.
- Version the API under /api/v1. Breaking changes require a new version or a documented migration path.

## 2. First-release resources

### Investigation

An investigation contains a scoped claim and links to the current evidence and assessment records.

The public representation should include:

- Investigation identifier and URL slug.
- Claim statement and claim type.
- Scope dimensions that matter for interpreting the claim.
- Current assessment state and its last reviewed timestamp.
- Short assessment rationale with evidence references.
- Key limitations and unresolved questions.
- Links to evidence, source records, contribution history, and revisions.

A claim with no assessment must return an explicit not-assessed state. It must not be presented as insufficient evidence.

### Source record

A source record describes a publication or registered research record. It contains stable provider identifiers, bibliographic metadata, provider update state, rights metadata, and source URLs.

Do not return full-text content by default. Display only content that is permitted by the source license and access terms.

### Evidence link

An evidence link connects a scoped claim to a study observation or source passage. It must include its relationship, rationale, provenance, method, and review state.

Relationship values: supports, contradicts, qualifies, unclear.

### Contribution

A contribution is a proposed change, not an immediate mutation of public scientific knowledge. It contains a contribution type, target, rationale, supporting references, submitter, status, and review history.

## 3. Initial endpoints

### Implemented in the first vertical slice

| Method | Path | Purpose | Access |
| --- | --- | --- | --- |
| GET | /api/v1/health/live | Process liveness | Public |
| GET | /api/v1/health/ready | Database readiness | Public, minimal response |
| POST | /api/v1/investigations | Create a scoped investigation in the not-assessed state | Disabled by default; enabled only in trusted local Compose |
| GET | /api/v1/investigations/{id} | Read an investigation and its attached source links | Public |
| POST | /api/v1/investigations/{id}/sources | Resolve a DOI through Crossref and attach source metadata | Disabled by default; enabled only in trusted local Compose |
| GET | /api/v1/sources/{id} | Read normalized source metadata and version history | Public |
| POST | /api/v1/sources/{id}/refresh | Refresh provider metadata and append a version when its normalized snapshot changes | Disabled by default; enabled only in trusted local Compose |
| POST | /api/v1/sources/{source_id}/versions/{version_id}/rights-assessments | Record a version- and content-type-specific rights assessment | Disabled by default; enabled only in trusted local Compose |
| POST | /api/v1/evidence-links/{id}/passages | Record a source-version-bound passage locator and link it to evidence | Disabled by default; enabled only in trusted local Compose |

Source attachment stores normalized bibliographic metadata, provider update relationships, a SHA-256 hash, retrieval time, available license URL metadata, and the first source version. A manual refresh fetches the same DOI from Crossref and adds a new snapshot only when the normalized metadata changes. Abstracts, full text, figures, and tables are excluded. A provider-supplied license URL is metadata only, not a rights assessment. The evidence relationship starts as `unclear`; no support, contradiction, or evidence assessment is inferred from a citation.

Rights assessments belong to a specific `SourceRecordVersion` and content type (for example, abstract, full text, figure, or excerpt). The API records the license/access classification, separate storage/display/text-mining/redistribution permissions, verification URL, review basis, status, and timestamp. Provider metadata is never automatically promoted to a permission decision. Positive permissions require a verified record with a timestamp and source-specific verification URL/basis. The database also enforces that an attached rights assessment references the same source version as the passage.

A passage locator records `located`, `unavailable`, or `unverified` status, a typed structured location (page, section, paragraph, table, figure, supplement, dataset, or element), optional stable HTTPS URL, optional content hash, and extraction provenance. Text offsets require an offset unit and SHA-256 hash of the exact content basis. An unavailable locator must include a reason. An excerpt is accepted only when it belongs to a located passage and a matching verified rights assessment explicitly permits storage, display, and redistribution. The current excerpt field is capped at 500 characters as an application storage limit; that limit is not a legal safe harbor and does not itself authorize copying.

The endpoints are guarded by the existing write gate. They do not enable public writes or establish an authenticated reviewer workflow. Until authentication and human review are implemented, do not expose these endpoints outside trusted local development. The current `verified` status is a recorded rights assertion with provenance, not a legal opinion or platform-wide determination.

The application currently has no authentication or contribution-review system. Write operations are disabled unless `ALLOW_UNAUTHENTICATED_WRITES=true` is set in a trusted local development environment. Never set this variable on a public deployment.

### Planned endpoints

| Method | Path | Purpose | Future access |
| --- | --- | --- | --- |
| GET | /api/v1/search?q=... | Search published investigations and source records | Public |
| GET | /api/v1/investigations/{id}/evidence | Read evidence links with filters and pagination | Public |
| POST | /api/v1/investigations/{id}/contributions | Submit a sourced challenge or correction proposal | Authenticated |
| GET | /api/v1/investigations/{id}/history | Read accepted changes and assessments | Public |

The first implementation may narrow the planned endpoint list. Do not create endpoints without a tested user journey behind them.

## 4. Search behavior

Search accepts a free-text query and may recognize stable identifiers such as DOI, PMID, PMCID, and ClinicalTrials.gov study IDs.

- Normalize identifiers before provider lookup.
- Show candidate records when matching is ambiguous.
- Do not silently convert a broad question into a precise causal claim.
- Do not fetch arbitrary user-supplied URLs.
- Route external resolution through known provider connectors and allowlisted hosts.
- Search results must distinguish a source record from an investigation about that source.
- A missing result from one provider is not evidence that no source exists.

Search response fields should include result type, stable ID, display title, concise context, source/provider, and an explanation of why it matched. Do not rank results by citation count as a proxy for evidence quality.

## 5. Pagination and filtering

Use opaque cursor pagination with a stable ordering (for example, created timestamp plus identifier). Responses should include items, next cursor, and whether more results are available.

Evidence filtering may include relationship, study design, population/model system, date range, and review state. Filters must be applied to structured fields rather than arbitrary client-side text matching.

## 6. Error behavior

Use RFC 9457 Problem Details with a stable problem type, title, status, detail safe for users, and optional field errors.

Do not return stack traces, SQL errors, provider credentials, raw upstream payloads, or sensitive review notes to public clients. Log a correlation identifier and safe diagnostics server-side.

Expected categories include:

- invalid claim or identifier;
- unsupported or ambiguous source identifier;
- source provider unavailable or rate-limited;
- resource not found or not public;
- authentication required;
- permission denied;
- validation failure;
- request rate limited;
- internal unexpected failure.

Do not convert provider timeout or error into a successful empty search result.

## 7. Security and abuse controls

- Validate all inputs with typed request models and explicit size limits.
- Prevent SSRF: do not download arbitrary URLs. Resolve known identifiers through fixed connector bases; if URL ingestion is later added, use a strict domain allowlist, block private/link-local/reserved IP ranges, re-check redirects, and apply network egress controls.
- Apply per-account and per-IP rate limits to search and contribution submission.
- Require CSRF protection for cookie-authenticated state-changing requests.
- Use explicit authorization checks for private drafts and reviewer-only records.
- Never trust client-supplied author identity, reviewer role, evidence status, or detector version.
- Treat provider content and AI output as untrusted input.
- Keep secrets out of responses and logs.
- Avoid exposing private reviewer comments, personal data, or sensitive allegations.

## 8. Idempotency and provenance

Operations that create or ingest records should accept an idempotency key where retrying could otherwise create duplicates.

Every imported or AI-derived record should retain:

- provider/source ID and version;
- retrieval timestamp and content hash;
- connector or tool version;
- transformation/extraction version;
- exact source location when available;
- license/access decision;
- actor or process responsible for creation.

Store the original provider record separately from normalized fields so connector improvements do not erase source provenance.

## 9. Contract testing

- Validate the OpenAPI document in CI.
- Add request/response schema tests for every endpoint.
- Test authorization and public/private visibility boundaries.
- Test cursor pagination stability, duplicate submissions, and idempotent retries.
- Test provider timeouts, rate limits, malformed metadata, and partial results.
- Test that an unassessed claim, insufficient evidence, and conflicting evidence render distinct states.
- Add a contract test proving that every public EvidenceLink resolves to a SourceRecord and SourcePassage or has an explicit unresolved-reference state.
