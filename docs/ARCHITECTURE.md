# Architecture principles

## Approach

Start with a modular monolith and separate background workers. Avoid microservices until real operational requirements justify them. Keep the system API-first, testable, observable, and locally deployable.

## Conceptual modules

- Source registry: publications, datasets, identifiers, licenses, and metadata.
- Ingestion: connectors, retrieval, parsing, normalization, and deduplication.
- Knowledge model: claims, observations, studies, entities, methods, hypotheses, and typed relationships.
- Evidence and provenance: source passages, data locations, derivation history, and assessments.
- Analysis: claim extraction, evidence comparison, integrity signals, and contradiction candidates.
- Research workspace: investigation cases, reviewer notes, alternative interpretations, and reproducible analyses.
- Public application: search, claim pages, evidence views, relationship exploration, and contributions.
- Background processing: queued work with bounded resources and explicit job states.

## Provisional technology direction

These are defaults to validate when implementation begins:

- Web: Next.js and TypeScript.
- API: Python and FastAPI.
- Primary database: PostgreSQL.
- Initial search: PostgreSQL full-text search.
- File storage: local development adapter and S3-compatible production adapter.
- Jobs: choose the simplest reliable worker arrangement; do not add Redis/Celery prematurely.
- Local environment: Docker Compose.
- Tests: pytest for Python; select the frontend test stack with the app framework.

Do not add graph or vector databases just because the product contains a knowledge graph or AI. Begin with relational records and typed edges in PostgreSQL; benchmark before adding infrastructure.

## Core scientific records

- Source: bibliographic identity, version, license, retrieval metadata.
- Study: design, population or model system, setting, methods, sample size, outcomes.
- Claim: scoped proposition with subject, predicate, object, context, and claim type.
- Observation: reported measurement or result, distinct from interpretation.
- Evidence: relationship between a source observation and a claim, including direction and limitations.
- Passage: exact source location supporting an extraction or assessment.
- Assessment: human or automated evaluation with author, method, timestamp, and rationale.
- Hypothesis: proposed explanation with predictions, assumptions, alternatives, and discriminating tests.
- AnalysisRun: versioned inputs, code, parameters, environment, outputs, and provenance.

Use typed relationships such as SUPPORTS, CONTRADICTS, QUALIFIES, REPLICATES, DERIVED_FROM, and TESTED_BY.

## Provenance

Retain source identifier and version, exact passage/page/table/figure/data location where available, extraction tool and version, timestamp, processing configuration, human corrections, review history, and license metadata. Corrections create auditable revisions rather than erasing history.

## AI integration

Use provider adapters; validate structured outputs; treat retrieved documents and model output as untrusted; record model and prompt provenance for material analyses; require source locations for factual extraction; separate deterministic checks from probabilistic assessments; require human review for consequential integrity assessments. An LLM must never decide that a paper is fraudulent.

## Security and operations

Validate external input; use least privilege; keep secrets out of source control and logs; sandbox parsers and future code execution; enforce upload and resource limits; monitor dependencies; log security events without leaking private data; back up databases and test restoration.

## Architecture decisions

Record material decisions in docs/decisions/ with context, decision, alternatives, consequences, and revisit conditions.
