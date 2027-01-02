# Security policy

## Reporting a vulnerability

Do not publish exploitable vulnerabilities, credentials, private data, or sensitive exploit details in public issues.

Use GitHub private vulnerability reporting if enabled. Otherwise contact the repository owner privately through a trusted channel. Include a concise impact description, affected versions/commits, safe reproduction steps, and suggested mitigation if known.

## Security expectations

- Never commit secrets or personal data.
- Use least-privilege tokens and CI permissions.
- Validate uploads and external content.
- Treat documents, archives, metadata, and AI outputs as untrusted.
- Sandbox parsers and future execution environments.
- Keep dependencies updated and review security alerts.
- Avoid logging credentials, access tokens, or sensitive user content.

This policy covers security issues in this repository and its maintained services. It is not a channel for scientific misconduct reports; those require a separate evidence-based review process.

## Current application boundaries

The current application is a local-development foundation, not a production service.

- API write operations are disabled by default. Compose also defaults `ALLOW_UNAUTHENTICATED_WRITES` to `false` when the variable is absent. The checked-in `.env.example` explicitly sets it to `true` for a trusted local machine only. Copy that file only for local development; never enable unauthenticated writes on a public or shared deployment.
- The API accepts a DOI identifier or an HTTP(S) link whose host is exactly `doi.org` or `dx.doi.org`. It does not retrieve arbitrary user-supplied URLs.
- Crossref requests use a fixed HTTPS API endpoint, a bounded timeout, and redirects disabled.
- Crossref abstracts and full-text content are not persisted by the first slice.
- The application does not execute uploaded documents, scripts, notebooks, or model-generated code.
- There is no public account, authentication, authorization, contribution, or review workflow yet. Public writes must not be enabled until those controls are implemented and reviewed.
- Local database credentials are development-only defaults. Use unique secrets, TLS, a managed database, backups, restore tests, and an incident-response process before any deployment.

This is not a production deployment security approval. Reassess the threat model whenever authentication, uploads, document parsing, public contributions, or background processing is introduced.
