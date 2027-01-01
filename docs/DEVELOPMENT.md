# Development workflow

## Branching
Use short-lived branches from an up-to-date main:
- feat/short-description
- fix/short-description
- docs/short-description
- test/short-description
- chore/short-description
- security/short-description

Once repository protections are enabled, do not commit directly to main. Do not force-push shared branches.

## Commit messages
Use Conventional Commits, for example:
- feat(evidence): preserve source passage locations
- fix(ingestion): handle missing publication dates
- test(integrity): add image duplication fixtures
- docs(architecture): record provenance model
- security(upload): enforce document size limits

Keep commits focused and avoid unrelated changes.

## Pull requests
Explain why the change is needed, what changed, how it was tested, migration/security/privacy/compatibility impacts, screenshots for meaningful UI changes, known limitations, and follow-up work. Keep PRs reviewable. Resolve review conversations and update against the base branch.

## Required checks
As code is introduced, configure CI for formatting, linting, type checking, unit and integration tests, relevant end-to-end tests, build verification, dependency and secret scanning, language-appropriate static analysis, and migration validation. Do not mark a check required until it exists and reports reliably. Never merge a failing required check.

## Merge and release
Prefer squash merging for ordinary feature branches. Use merge queues only when concurrent PR volume justifies them.
1. Local development and focused tests.
2. Push feature branch.
3. Open PR and run automated checks.
4. Review code, scientific implications, and UX.
5. Merge after required checks and approvals.
6. Deploy to staging.
7. Run smoke tests and inspect logs/metrics.
8. Promote to production with rollback instructions.
9. Record release notes and known issues.

## Definition of done
Acceptance criteria met; tests and checks pass; documentation updated; relevant accessibility and security concerns addressed; PR reviewed and merged; intended deployment verified. If deployment is unavailable, state that explicitly.

## Local setup
Add exact commands when the application stack and package managers are selected. Do not invent commands for tooling not yet added.
