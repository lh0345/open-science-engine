# Initial technology decision

**Status:** Proposed decision for the first implementation  
**Review date:** 2027-01-02  
**Decision style:** Choose supported components; revisit only with measured evidence.

## 1. Decision summary

Use a modular monorepo with a separate web application and Python API:

- Web: Next.js 16 App Router, React 19, TypeScript, and Tailwind CSS 4.
- Runtime: Node.js 26.15.1 LTS for the web application.
- API: FastAPI on Python 3.14.
- Data store: PostgreSQL 18.
- Migrations: Alembic.
- ORM: SQLAlchemy 2.x.
- Local environment: Docker Compose.
- Initial search: PostgreSQL full-text search and indexed metadata.
- File storage: local development adapter; object-storage adapter later.
- Background processing: defer a dedicated queue until there is actual ingestion work to queue.

Pin exact package and image versions in manifests and lockfiles when the application scaffold is created. This document records the currently researched direction, not a substitute for dependency resolution, security review, or tested lockfiles.

## 2. Why this stack

### Web application

Use Next.js App Router for the public website and investigation workspace. Server rendering is useful for public claim and source pages that need discoverability, fast first content, and consistent metadata. Client components should be reserved for interactive elements such as evidence filters, contribution forms, and graph exploration.

Next.js 16 is in the Active LTS line. Its installation guide supports Node.js 20.9 and newer; Node.js 26.15.1 is the selected patch release in the Node.js 26 Active LTS line. Keep `.nvmrc`, CI and all Docker build stages on the same exact patch version; review security and maintenance releases on a regular schedule. React 19 is the recommended line for Next.js 16. Tailwind CSS 4 is suitable for the custom design system, but the platform should rely on semantic components and design tokens rather than turning pages into long utility-class strings.

Do not put scientific domain logic in Next.js route handlers. The Python API owns domain validation, evidence rules, source provenance, and persistence.

### API and domain services

Use FastAPI for typed HTTP endpoints and OpenAPI generation. Keep the application organized by domain modules: sources, studies, claims, evidence, assessments, integrity cases, contributions, and provenance.

Use Pydantic models at API boundaries. Use SQLAlchemy for database mapping and Alembic for schema migrations. Keep external data-source clients behind connector interfaces so a provider can be replaced without changing the domain model.

Avoid an early microservice split. The first release is one API application and one web application, with a separate worker process only when asynchronous ingestion is implemented.

### Database

Keep PostgreSQL 18.7 as the current conservative baseline. PostgreSQL 19 is now a released major version, but changing the Compose image tag alone is not a safe upgrade for an existing PostgreSQL 18 data volume. Revisit PostgreSQL 19 only with a documented major-version migration procedure (for example, a tested `pg_upgrade` or backup/restore path), a verified backup and restore, and compatibility tests. Fresh-database CI passing on PostgreSQL 19 does not prove that an existing PostgreSQL 18 local volume can be reused. Start with normalized relational tables, foreign keys, constraints, indexes, and JSONB only for fields that genuinely vary by source or scientific domain.

Store typed evidence relationships as relational records. This is sufficient for the first knowledge graph experience and preserves transactional integrity. Add a dedicated graph database only if real graph query workloads demonstrate that PostgreSQL is inadequate.

Use PostgreSQL full-text search, trigram indexes, and carefully designed metadata indexes first. Add a vector store only after a retrieval benchmark demonstrates that it solves a real user problem that lexical and structured retrieval do not.

### Background work and files

Do not add Redis, Celery, Kafka, Elasticsearch, Neo4j, or Qdrant at project creation. They add operational burden before workload requirements are known.

For the first public claim investigation, synchronous source lookup with strict timeouts and provider-aware caching is enough. When document ingestion, parsing, image analysis, or bulk synchronization is introduced, add a dedicated worker and queue with bounded concurrency, retries, idempotency, and observable job states.

Keep uploaded documents outside Git. Store only source material the project is permitted to retain. Use a storage interface so local development can later use an S3-compatible object store.

## 3. Proposed repository layout

- **apps/web:** Next.js public application.
- **apps/api:** FastAPI domain API.
- **apps/worker:** separate worker, added when asynchronous ingestion is needed.
- **packages/api-client:** generated or typed API client, added when useful.
- **packages/design-system:** shared tokens and accessible UI primitives.
- **docs/decisions:** architecture decision records.
- **connectors:** Crossref, OpenAlex, Europe PMC, PubMed, ClinicalTrials.gov, and ORCID adapters.

Keep connector implementations within the Python API package initially if separate deployable modules do not yet justify top-level packages. This diagram is a target boundary, not a mandate to create empty packages.

## 4. Testing strategy

- Python: pytest for unit and integration tests; test API contracts and migrations against a real PostgreSQL service in CI.
- Web: component tests for interactive UI and Playwright for end-to-end user journeys.
- Accessibility: automated checks as a baseline, followed by keyboard, screen-reader, zoom/reflow, and manual usability tests.
- Scientific validation: expert-annotated datasets, explicit metrics, false-positive analysis, and reproducible evaluation scripts. Ordinary software unit tests are not scientific validation.
- Connectors: recorded, license-safe fixtures; mocked network failures; rate-limit/backoff tests; schema-change tests.

Do not make tests that depend on live scholarly providers part of every pull-request run. Keep deterministic contract tests in CI and provider smoke tests scheduled or manually triggered.

## 5. Version and support policy

At bootstrap, verify exact stable versions and compatibility again. Use lockfiles, update dependencies on a schedule, and run tests against updates before merging.

The implementation snapshot selected on 2027-01-02 is Node.js 26.15.1, Next.js 16.5.3, React 19.3.1, TypeScript 7.1.2, Tailwind CSS 4.3.5, Python 3.14.11, uv 0.14.0, FastAPI 0.170.9, Pydantic 2.14.4, SQLAlchemy 2.0.x, and PostgreSQL 18.7. The exact resolved transitive packages belong in the npm and uv lockfiles. This is a point-in-time baseline, not a perpetual promise to retain these versions.

Prefer Active LTS or supported stable releases over canary/nightly builds for production. Review release notes and security advisories before upgrades.

## 6. Alternatives considered

| Alternative | Decision |
| --- | --- |
| Frontend-only Next.js API routes | Rejected as the sole backend because scientific ingestion, analysis, and data-processing libraries fit the Python ecosystem and deserve a separate domain API |
| Microservices from day one | Rejected; increases deployment, observability, and transaction complexity before there is scale evidence |
| Neo4j as the primary database | Deferred; PostgreSQL typed relationships are enough for the initial domain and transactional workflows |
| Qdrant/vector search immediately | Deferred; first benchmark lexical/metadata retrieval on the pilot corpus |
| Redis/Celery immediately | Deferred until real asynchronous ingestion or analysis workloads require a queue |
| PostgreSQL 19 immediately | Deferred; retain the PostgreSQL 18 baseline until a major-version data-volume migration and restore procedure are tested |

### PostgreSQL 18 container persistence

The official PostgreSQL container image changed its data layout in major version 18: `PGDATA` is `/var/lib/postgresql/18/docker`, and the named volume must be mounted at `/var/lib/postgresql`, not at the pre-18 `/var/lib/postgresql/data` path. The Compose file uses the new parent mount. See the [official image documentation](https://github.com/docker-library/docs/blob/master/postgres/content.md).

## 7. Revisit conditions

Revisit this decision when:

- Public query volume requires a separate search service.
- Multi-hop graph queries become slow at the measured data scale.
- Ingestion jobs need durable distributed scheduling.
- Large document/image pipelines need isolated worker pools.
- A second deployable service is justified by scaling, security, or operational ownership.
- New supported framework versions offer material security or maintenance benefits.

## 8. Official references checked

The links below are the primary references used for the initial version and support choices. Re-check the current release and compatibility notes when creating lockfiles.

- [Next.js support policy](https://nextjs.org/support-policy).
- [Next.js installation requirements](https://nextjs.org/docs/app/getting-started/installation).
- [Next.js TypeScript configuration and TypeScript 7 support](https://nextjs.org/docs/app/api-reference/config/typescript).
- [Next.js React version support](https://nextjs.org/docs/messages/react-version).
- [Node.js release schedule and LTS policy](https://nodejs.org/en/about/previous-releases).
- [FastAPI release notes](https://fastapi.tiangolo.com/release-notes/).
- [Python 3.14 release schedule](https://peps.python.org/pep-0745/).
- [SQLAlchemy 2.1 supported platforms](https://docs.sqlalchemy.org/en/21/intro.html).
- [PostgreSQL supported versions and lifecycle](https://www.postgresql.org/support/versioning/).
- [W3C WCAG 2.2 Recommendation](https://www.w3.org/TR/WCAG22/).
