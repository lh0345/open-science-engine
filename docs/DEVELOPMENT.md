# Development workflow

## Branching

Use short-lived branches from an up-to-date `main`:

- `feat/short-description`
- `fix/short-description`
- `docs/short-description`
- `test/short-description`
- `chore/short-description`
- `security/short-description`

Once repository protections are enabled, do not commit directly to `main`. Do not force-push shared branches.

## Commit messages

Use Conventional Commits, for example:

- `feat(evidence): preserve source passage locations`
- `fix(ingestion): handle missing publication dates`
- `test(integrity): add image duplication fixtures`
- `docs(architecture): record provenance model`
- `security(upload): enforce document size limits`

Keep commits focused and avoid unrelated changes. Prefer one focused PR per logical change; squash merge keeps the mainline history readable.

## Pull requests

Explain why the change is needed, what changed, how it was tested, migration/security/privacy/compatibility impacts, screenshots for meaningful UI changes, known limitations, and follow-up work. Keep PRs reviewable. Resolve review conversations and update against the base branch.

Do not treat an AI-generated review as the only review for consequential security or scientific changes. Code review and scientific review are separate responsibilities.

## Baseline quality checks

The repository quality workflow checks Markdown formatting, GitHub Actions syntax/security, and secrets in reachable Git history. It also checks the application by running:

- Markdown formatting with markdownlint-cli2.
- Workflow syntax with actionlint.
- GitHub Actions security patterns with zizmor. The audit is limited to workflow files because Dependabot version-update cooldown is not supported for the GitHub Actions ecosystem in the current GitHub options reference.
- Secrets across reachable Git history with Gitleaks.
- API Ruff lint, pytest, and Alembic migration against PostgreSQL 18.7.
- Web TypeScript type-check and production build using the Node version from `.nvmrc`.
- Docker Compose syntax validation, API/web runtime image builds, and a full Compose smoke test that creates an investigation and reads it back through the server-rendered web page.
- CodeQL analysis of Python and JavaScript/TypeScript, through the advanced workflow.

Actions are pinned by full commit SHA. Keep release comments and pins synchronized. GitHub Actions workflow dependency lockfiles are now generally available; adopt one using GitHub's `gh actions-lock` tool rather than editing a lockfile manually.

### Run locally

Requirements for the first app slice: Docker Compose v2; Node.js 26.13.0; Python 3.14.11; and uv 0.14.0. Go 1.26 is needed only for the repository's actionlint and Gitleaks checks.

```bash
npx --yes markdownlint-cli2@0.25.0 "**/*.md"

go install github.com/rhysd/actionlint/cmd/actionlint@v1.7.12
actionlint -color

go install github.com/zricethezav/gitleaks/v8@v8.30.1
gitleaks git --redact --no-banner --log-opts="--all"

uvx "zizmor@1.34.0" --collect=workflows --format=github .
```

### Run the application locally

```bash
cp .env.example .env
docker compose up --build -d
docker compose ps
```

Use [http://localhost:3000](http://localhost:3000) for the web application, [http://localhost:8000/docs](http://localhost:8000/docs) for the API, and [http://localhost:8000/api/v1/health/ready](http://localhost:8000/api/v1/health/ready) for database readiness.

The checked-in `.env.example` explicitly opts into unauthenticated writes for trusted local development. Copy it to `.env` only on a trusted local machine. Compose itself defaults `ALLOW_UNAUTHENTICATED_WRITES` to `false` when the variable is absent, and the API also denies writes by default. This fail-closed fallback helps prevent a bare Compose launch from enabling writes unintentionally. Do not deploy this development Compose configuration publicly. The write endpoints remain unavailable for public use until authentication, authorization, contribution abuse controls, and security review are implemented.

To stop without removing data, run `docker compose down`. Avoid `docker compose down -v` unless you intentionally want to delete the named database volume.

The CI workflow is the authoritative execution environment. Local results may differ with operating system and toolchain versions.

### Run the application checks locally

```bash
cd apps/api
uv sync --all-groups
uv run ruff check .
uv run pytest
uv run alembic upgrade head

cd ../..
npm ci
npm --workspace @open-science/web run typecheck
npm --workspace @open-science/web run build
```

The API tests use an isolated SQLite database and a fake Crossref client. CI additionally runs Alembic against a real PostgreSQL 18.7 service and smoke-tests the complete Compose stack with a deterministic test claim. No CI test depends on live scholarly-provider availability.

## Required checks

Do not make a check required until it has reported successfully on the default branch. Never merge a failing required check. Add end-to-end browser tests and dependency-review checks as the feature set grows.

## Merge and release

Prefer squash merging for ordinary feature branches. Use merge queues only when concurrent PR volume justifies them.

1. Local development and focused tests.
2. Push feature branch.
3. Open PR and run automated checks.
4. Review code, scientific implications, and UX.
5. Merge after required checks and appropriate review.
6. Deploy to staging.
7. Run smoke tests and inspect logs/metrics.
8. Promote to production with rollback instructions.
9. Record release notes and known issues.

## Definition of done

Acceptance criteria met; tests and checks pass; documentation updated; relevant accessibility and security concerns addressed; PR reviewed and merged; intended deployment verified. If deployment is unavailable, state that explicitly.

## Current application slice

The initial Stage 1 application is merged into `main` by PR #8. It provides scoped investigations that start as `not_assessed`, fixed-endpoint Crossref DOI resolution, and source links that begin as `unclear` without inferred support or contradiction.

The source-provenance follow-up in PR #19 adds normalized, append-only application-level metadata versions, a backfill migration, provider-reported update relationships, and controlled source refresh/read endpoints. A new version is recorded when the current normalized snapshot changes, including a return to a previously observed snapshot; repeated refreshes of unchanged current metadata do not create another version. Abstracts, full text, figures, and tables are excluded from stored snapshots. A provider-supplied license URL is metadata, not a rights determination.

The application still does not grade evidence, make integrity findings, or expose public write access. Local Compose enables unauthenticated writes only on loopback for development; the API denies writes by default. Public authentication and the sourced challenge/review workflow remain Stage 2 in [issue #12](https://github.com/lh0345/open-science-engine/issues/12), linked from milestone [issue #7](https://github.com/lh0345/open-science-engine/issues/7).

## Source passage and rights provenance slice

The source-provenance follow-up adds version-specific `SourceRightsAssessment` records, structured `SourcePassage` locators, and many-to-many links from evidence links to passages. Locators may identify pages, sections, paragraphs, tables, figures, supplements, dataset records, or document elements. Character offsets require an explicit unit and hash of the exact content basis. Passage records retain source-version and extraction provenance.

Provider-supplied license URLs are not treated as permissions. Excerpt storage is guarded by a same-version rights record whose verified permissions explicitly allow storage, display, and redistribution. The 500-character excerpt cap is an application limit, not a legal safe harbor. The current change does not fetch full text, figures, or tables; it does not add a parser, an observation extractor, a reviewer workflow, or public write access. New write endpoints inherit the fail-closed local write guard. The current rights verification status is a stored assertion, not a legal or scientific verdict.
