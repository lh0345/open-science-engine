# Open Science Engine

Open Science Engine is being built to make the evidence behind scientific claims easier to inspect, question and revise.

It is intended for members of the public, students, educators, researchers and research-integrity specialists. The project is an evidence investigation workspace—not an AI answer engine, a paper-ranking site, or an automated judge of scientific truth.

## Mission

Help people follow a scientific claim back to the research, methods, observations and reasoning behind it.

The long-term product is designed to help users ask:

- What exactly is being claimed, and for which population, context and outcome?
- Which original studies and observations are relevant?
- What did those studies actually measure and report?
- Which findings support, contradict or qualify the claim—and why?
- Have the source records been corrected, questioned or retracted?
- What is uncertain, missing or not yet investigated?

Citation counts, popularity, consensus, AI-generated summaries and isolated anomalies are not proof.

## Scientific safeguards

- A source citation does not automatically support or contradict a claim.
- Observations, author interpretations, platform assessments, AI suggestions and hypotheses must remain distinct.
- A missing result from one provider is not proof that no research exists.
- Study comparisons must account for scope, methods, measurements, populations and uncertainty.
- A research-integrity signal is a reason for careful review, not evidence of fraud or intent.
- Material assessments must be attributable, qualified and open to correction.
- No universal truth, confidence or misconduct score is used.

Read the [scientific integrity principles](docs/SCIENTIFIC_INTEGRITY.md) and [project charter](docs/PROJECT_CHARTER.md).

## Current implementation

**Development status: early application foundation; not production-ready.**

The current application supports a narrow, local-development workflow:

1. Create a scoped investigation record.
2. Resolve a DOI through a fixed Crossref API endpoint.
3. Attach normalized bibliographic metadata to the investigation.
4. Preserve an application-level history of normalized source metadata snapshots.
5. Inspect provider-reported DOI update relationships without treating them as a scientific verdict.

New investigations start as `not_assessed`. Attached evidence links start as `unclear`. Source refreshes preserve metadata history, but they do not change a claim assessment.

The current application does **not** yet provide public accounts, authenticated contributions, scientific review, general literature search, exact source-passage extraction, license verification, observation extraction, evidence grading, validated integrity detection or production deployment. The product blueprint describes the intended experience; it must not be read as a list of shipped features.

## Run locally

Requirements: Docker Compose v2, Node.js 26.15.1 for local web development, Python 3.14.11 and uv 0.14.0 for local API development.

```bash
cp .env.example .env
docker compose up --build -d
docker compose ps
```

Open the web application at [http://localhost:3000](http://localhost:3000), the API documentation at [http://localhost:8000/docs](http://localhost:8000/docs), and the database readiness endpoint at [http://localhost:8000/api/v1/health/ready](http://localhost:8000/api/v1/health/ready).

**Local development only:** the checked-in `.env.example` explicitly opts into unauthenticated writes so the first workflow can be exercised on a trusted machine. Compose itself defaults `ALLOW_UNAUTHENTICATED_WRITES` to `false` when the variable is absent, and the API also denies writes by default. Keep the ports loopback-only and never reuse the development configuration or credentials in a shared or public environment. Public write access remains disabled until authentication, authorization, abuse controls, review and security work are implemented.

To stop the services without deleting the local database volume, run `docker compose down`. Do not use `docker compose down -v` unless you deliberately want to delete that volume.

## Project guide

- [Product blueprint](docs/PRODUCT_BLUEPRINT.md) — target user experience and scope boundaries.
- [Project charter](docs/PROJECT_CHARTER.md) — mission, audience and non-goals.
- [Scientific integrity principles](docs/SCIENTIFIC_INTEGRITY.md) — evidence, uncertainty and integrity safeguards.
- [Scientific domain model](docs/DOMAIN_MODEL.md) — claims, sources, observations and reviews.
- [Architecture](docs/ARCHITECTURE.md) and [technology decisions](docs/STACK_DECISION.md).
- [API contract](docs/API_CONTRACT.md) — implemented endpoints and planned extensions.
- [Source connector policy](docs/DATA_SOURCES.md) and [licensing policy](docs/LICENSING_AND_DATA.md).
- [Design system](docs/DESIGN_SYSTEM.md) — intended interaction and accessibility standards.
- [Authentication architecture](docs/AUTHENTICATION_ARCHITECTURE.md) — proposed Stage 2 design, not implemented authentication.
- [Development workflow](docs/DEVELOPMENT.md), [contribution guidance](CONTRIBUTING.md), [governance](GOVERNANCE.md) and [security policy](SECURITY.md).

## Licensing

No software license has been selected and there is no `LICENSE` file. Public repository visibility does not grant general permission to reuse, modify or redistribute the code or documentation. See [issue #4](https://github.com/lh0345/open-science-engine/issues/4). Third-party research content remains governed by its own terms regardless of any future software license.
