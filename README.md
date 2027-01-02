# Open Science Engine

An open scientific investigation platform for examining research integrity, tracing evidence, challenging scientific claims, and making the reasoning behind accepted beliefs inspectable by the public and researchers.

## Mission

Make the evidence behind scientific claims inspectable and challengeable by everyone.

The platform is designed to help people investigate:

- Where a scientific claim originated and how it became accepted.
- Whether the underlying studies support the conclusions drawn from them.
- Whether findings have been independently replicated, corrected, or retracted.
- Whether research contains methodological weaknesses or integrity warning signs.
- What credible conflicting evidence and alternative explanations exist.
- Which questions remain unanswered and how they might be investigated responsibly.

## Core principles

1. **Evidence before assertion.** Important claims must be traceable to sources and, where possible, exact passages or data.
2. **Investigation, not accusation.** An anomaly is a reason to investigate, not proof of misconduct.
3. **Uncertainty is visible.** Findings, interpretations, hypotheses, and computational predictions must remain distinct.
4. **Open scrutiny.** Methods, limitations, provenance, and revision history should be inspectable.
5. **Accessible by design.** People without scientific training should be able to follow the evidence without losing scientific precision.
6. **Reproducibility matters.** Analyses and computational results should record inputs, methods, versions, and limitations.

## Project status

**Stage 1 implemented; not production-ready.** The repository now includes a locally runnable claim-investigation application. A user can create a scoped claim, resolve a DOI through Crossref, and attach source metadata. New claims remain `not_assessed`, and attached sources remain `unclear`; the application does not infer that a citation supports or contradicts a claim. It does not yet provide evidence grading, exact passage extraction, integrity detection, public accounts, or a contribution-review workflow.

## Start here

- [Project charter](docs/PROJECT_CHARTER.md)
- [Architecture principles](docs/ARCHITECTURE.md)
- [Scientific integrity principles](docs/SCIENTIFIC_INTEGRITY.md)
- [Development workflow](docs/DEVELOPMENT.md)
- [GitHub repository settings](docs/GITHUB_SETTINGS.md)
- [Licensing and research data policy](docs/LICENSING_AND_DATA.md)
- [Product blueprint](docs/PRODUCT_BLUEPRINT.md)
- [Scientific investigation domain model](docs/DOMAIN_MODEL.md)
- [Scientific data sources and connector policy](docs/DATA_SOURCES.md)
- [Initial technology decision](docs/STACK_DECISION.md)
- [Initial API contract](docs/API_CONTRACT.md)
- [Design system and UX standards](docs/DESIGN_SYSTEM.md)
- [Contributing](CONTRIBUTING.md)
- [Security policy](SECURITY.md)
- [Governance](GOVERNANCE.md)

## Run locally

Requirements: Docker Compose v2, Node.js 26.13.0 for local web development, Python 3.14.11 and uv 0.14.0 for local API development.

```bash
cp .env.example .env
docker compose up --build -d
docker compose ps
```

Open the web application at [http://localhost:3000](http://localhost:3000), the API documentation at [http://localhost:8000/docs](http://localhost:8000/docs), and the readiness endpoint at [http://localhost:8000/api/v1/health/ready](http://localhost:8000/api/v1/health/ready).

The Compose configuration is for a trusted local machine only. Its ports are bound to loopback, and it enables unauthenticated writes to let the first workflow be exercised; the API itself disables writes by default. Do not deploy this configuration to a public or shared environment. Authentication, authorization, abuse prevention, TLS, backups, monitoring, and production secrets are not implemented yet.

To stop the services without deleting the local database volume, run `docker compose down`. Do not use `docker compose down -v` unless you deliberately want to delete the local database.

## Contributing

Issues and design discussions are welcome. Before submitting code or content, read [CONTRIBUTING.md](CONTRIBUTING.md) and [the licensing policy](docs/LICENSING_AND_DATA.md). The software license has not yet been selected, so the repository is not yet formally released for general reuse or redistribution.

## License

No license has been selected. Do not assume that repository visibility grants permission to reuse, modify, or redistribute its contents.
