# Authentication architecture decision

**Status:** Proposed architecture; implementation provider and library selection remain open.  
**Date:** 2027-01-02  
**Scope:** Stage 2 authentication foundation for the Next.js web application and FastAPI API.

## Decision summary

Use a standards-based OpenID Connect (OIDC) identity provider and the OAuth 2.0 Authorization Code flow with PKCE. Keep browser authentication behind a Next.js backend-for-frontend (BFF). Use revocable server-side sessions; the browser receives only an opaque session cookie. The BFF obtains API-scoped access tokens and forwards them to FastAPI. FastAPI independently validates those tokens and makes authorization decisions against application-owned role grants.

Do not implement password storage, OAuth protocol handling, token validation, or session cryptography from scratch. Select a maintained authentication library and identity provider only after checking their current stable releases, security support, privacy terms, deployment model, and token capabilities.

This decision does not enable public writes. Unauthenticated writes remain disabled by default.

## Context and trust boundaries

The application has a Next.js 16 web front end, a FastAPI API, and PostgreSQL. Public investigation reads should remain available without an account. Creating or changing contributions must require authentication and server-side authorization.

The system must not trust:

- role, identity, reviewer status, author identity, or review decisions supplied by the browser;
- a user identifier or role copied into an unsigned HTTP header;
- a UI-only route guard or Next.js Proxy check as the only authorization boundary;
- an OIDC ID token as an API access token;
- an email address as the permanent identity key;
- an identity-provider group claim as an application role without a controlled mapping;
- an AI result, number of votes, citation count, or contributor reputation as a scientific assessment.

The security boundaries are distinct:

1. **Identity provider:** verifies the person's authentication and issues protocol tokens.
2. **Next.js BFF:** manages the browser session and keeps provider credentials server-side.
3. **FastAPI resource server:** validates API access tokens and enforces application permissions on every protected operation.
4. **PostgreSQL application records:** hold the platform's account mapping, account status, role grants, sessions, contribution history, and review audit trail.

The API remains the source of truth for permissions. Hiding a button or redirecting a browser is a user-experience measure, not an authorization check.

## Authentication protocol

### OIDC flow

Use the Authorization Code flow with PKCE (S256) for browser login. Bind each login transaction to the browser and client with single-use state and OIDC nonce values. Use exact, pre-registered redirect URIs and HTTPS outside local development.

The provider configuration must be fixed by deployment configuration. Do not accept an issuer URL, discovery URL, JWKS URL, or redirect target from a user-supplied request. Discover metadata only from the configured issuer and verify that the discovered endpoints and signing keys belong to that trusted issuer.

Validate the ID token at the OIDC client according to OIDC Core, including signature, exact issuer, audience/client ID, expiry, and nonce. Use the ID token to establish the login identity at the BFF; do not present it to FastAPI as an API credential.

The BFF must obtain a short-lived access token explicitly intended for the Open Science Engine API. The selected provider must support a resource-specific audience or an equivalent secure token-introspection design. Do not use a general-purpose access token whose audience is an unrelated provider API.

The OAuth security baseline is RFC 9700: authorization code flow, transaction-bound PKCE, exact redirect handling, restricted token privileges, and protected refresh-token use. Refresh tokens, when issued, stay on the server, are protected at rest, and use provider-supported rotation or sender-constraining. Detect refresh-token reuse when the provider exposes that signal; revoke the affected session/grant and require re-authentication.

### Access-token validation in FastAPI

For JWT access tokens, validate:

- the signature using keys fetched from the trusted issuer's JWKS endpoint;
- an explicit algorithm allow-list configured by the application, never an algorithm selected solely from the token header;
- exact expected issuer;
- the Open Science Engine API audience;
- expiration and not-before timestamps, with only a small documented clock-skew allowance;
- the expected subject and token-use/type semantics supported by the provider.

Cache JWKS keys safely and refresh them when an unknown key ID is encountered, with bounded network timeouts and failure behavior. A missing key, invalid signature, wrong issuer, wrong audience, expired token, or unsupported token format must fail closed. Do not fall back to trusting decoded, unsigned token claims.

If the selected provider issues opaque access tokens, use authenticated TLS introspection against the configured provider endpoint and validate the returned active state, issuer/client context, audience/resource, subject, and expiry. Do not silently treat an opaque token as a JWT.

The API must not accept ID tokens as bearer access tokens. It must not trust user or role headers from the BFF unless a future, separately reviewed service-authentication design cryptographically authenticates those assertions.

## Browser session and BFF

Use an established library for OIDC protocol handling and browser session mechanics. Prefer a database-backed, revocable server session over keeping long-lived credentials in a browser cookie.

The browser cookie should contain only a high-entropy opaque session identifier. Store a one-way hash of that identifier in the server-side session record, not the raw cookie value. The server-side record should support expiry, revocation, rotation, account association, and audit timestamps. Rotate the session identifier after successful login and privilege changes. Enforce both idle and absolute expiry.

In production, set the session cookie with:

- HttpOnly;
- Secure;
- SameSite=Lax (or stricter only after verifying the OIDC callback flow);
- Path=/;
- no Domain attribute;
- a __Host- cookie name when HTTPS and the cookie-prefix requirements are met.

Do not put access tokens, refresh tokens, or long-lived identity credentials in localStorage, sessionStorage, JavaScript-readable cookies, URLs, or browser-visible API responses. Keep any provider refresh token server-side and encrypted with a key managed outside the database. A database dump alone must not disclose usable refresh tokens.

The BFF should expose same-origin route handlers for browser mutations and call FastAPI server-to-server. Keep the API private to the application network in production where possible. The BFF must not become a trusted authorization proxy: FastAPI still verifies the API token and checks the user's current account state and permissions.

For cookie-authenticated state changes, use a CSRF defense appropriate to the framework, including strict origin validation and a server-validated anti-CSRF token where needed. SameSite cookies are defense in depth, not the only CSRF control. Do not enable framework options that skip CSRF checks without a documented, reviewed alternative.

Next.js Proxy may perform optimistic redirects for user experience, but every Route Handler, Server Action, and API operation that accesses or changes protected data must perform its own secure authentication and authorization checks. Apply request size limits, timeouts, and shared-store rate limits to public and authenticated routes.

## Account identity and application authorization

Use the pair (issuer, subject) as the external identity key. Enforce uniqueness for that pair. Email, display name, and avatar are profile attributes that may change; they are not identity keys. Minimize profile data collected and displayed.

Keep application roles in platform-controlled records:

- **Contributor:** may submit sourced proposals and respond to review requests.
- **Reviewer:** may review eligible proposals within explicitly granted scope, subject to conflict-of-interest and recusal checks.
- **Maintainer:** may manage platform operations and role grants under an attributable audit process.

A newly authenticated user must not become a reviewer or maintainer automatically. Users cannot assign roles to themselves. Do not map arbitrary client-supplied role claims into permissions. If identity-provider groups are ever mapped, maintain an explicit allow-listed mapping and record the grant provenance.

Authorization must be checked in FastAPI on every protected request. A reviewer cannot approve their own contribution or bypass a declared conflict. Review scope, expertise context, conflict declaration, decision rationale, and recusal must be recorded as review data, not inferred from identity-provider attributes.

Public GET endpoints remain public unless a resource is explicitly designated private. Private reviewer notes, sensitive allegations, account recovery data, and session records must never be included in public DTOs.

## Provider and library selection criteria

The identity provider is deliberately not selected in this ADR. Before implementation, compare providers against:

- standards-compliant OIDC discovery and Authorization Code + PKCE;
- API audience/resource support, or suitable authenticated introspection for opaque tokens;
- signing-key rotation, token expiry controls, and refresh-token rotation/revocation;
- secure account recovery, MFA/passkeys, session logout, and account compromise response;
- data-processing terms, privacy policy, data residency/jurisdiction, breach response, and export/deletion support;
- self-hosting versus managed operations, availability commitments, cost at expected scale, and migration portability;
- accessibility and usable sign-in flows for researchers and public contributors.

The authentication library must support the chosen provider's OIDC capabilities, database sessions or a reviewed equivalent, CSRF defenses, secure cookie settings, account linking protections, and session revocation. Pin a stable release and commit the lockfile. Do not adopt a beta dependency for production authentication without an explicit risk decision and test evidence.

Auth.js is one candidate because its documentation describes custom OIDC providers and database-backed sessions. It is not selected here: confirm its current stable release channel and adapter compatibility with the chosen deployment before adding it. The current installation instructions should be checked again when implementation begins.

Keep the PostgreSQL schema authoritative under the existing Alembic migration workflow. If a Node-side adapter is used, it must not create a second, competing schema-migration authority.

## Implementation sequence

Keep each step in a small pull request. Do not enable public write access as an intermediate shortcut.

1. **Provider and threat-model decision:** select the issuer, deployment model, allowed callback origins, audience/resource, recovery approach, and library. Review the threat model and data-processing terms.
2. **Authentication foundation:** add account/session persistence, OIDC login/callback/logout, server-side session rotation/revocation, BFF request handling, and FastAPI token verification. Keep all write endpoints disabled. Add integration tests against a local test issuer; do not depend on a live identity provider in CI.
3. **Authorization foundation:** add application-owned account status and role grants, server-side permission dependencies, account suspension, session revocation, and audit events. Test every public/private boundary.
4. **Contribution proposals:** add immutable proposal revisions, supported proposal types, rationale and source requirements, author-visible status, and pending states. A proposal must not mutate accepted knowledge.
5. **Review lifecycle:** add request-changes/accept/reject/withdraw/appeal transitions, stale-update protection, reviewer conflict declarations, attributable decisions, and minority-view preservation.
6. **Abuse and privacy controls:** shared-store per-account and per-IP rate limits, spam controls, privacy-safe logging, account export/deletion, and private reviewer-note handling.
7. **Security review and rollout:** run focused threat-model review, dependency/security scanning, auth-flow integration tests, CSRF tests, token-validation tests, session-revocation tests, and production configuration review before enabling any public write endpoint.

## Required security tests

At minimum, test:

- missing, malformed, expired, not-yet-valid, wrong-issuer, wrong-audience, wrong-subject, wrong-token-type, bad-signature, disallowed-algorithm, and unknown-key-ID tokens;
- signing-key rotation and JWKS outage/timeout behavior;
- OIDC state, nonce, PKCE verifier, redirect URI, and callback replay failures;
- session ID rotation, logout, expiry, revocation, and account suspension;
- CSRF token failure, invalid Origin/Referer, cross-origin requests, and cookie flags;
- unauthenticated, contributor, reviewer, and maintainer permission matrices;
- self-review prevention, conflict recusal, stale review decisions, and private-note visibility;
- login, recovery, source lookup, and contribution rate limits;
- provider timeout, invalid discovery metadata, and invalid introspection results.

Tests must use synthetic identities and local mock/test-provider keys. Never commit real tokens, private keys, client secrets, or copied production identity data.

## Rollout boundary

Public reads may remain available. Public writes stay disabled until authentication, authorization, CSRF, abuse controls, audit history, privacy controls, and security review satisfy the Stage 2 acceptance criteria in [issue #12](https://github.com/lh0345/open-science-engine/issues/12).

The local ALLOW_UNAUTHENTICATED_WRITES switch is a transitional development-only facility. It must never be enabled on a public deployment and should be removed when authenticated contribution endpoints replace the first-slice write flow.

## References

- [OAuth 2.0 Security Best Current Practice (RFC 9700)](https://www.rfc-editor.org/rfc/rfc9700.html)
- [OpenID Connect Core 1.0](https://openid.net/specs/openid-connect-core-1_0.html)
- [Next.js authentication guide](https://nextjs.org/docs/app/guides/authentication)
- [Next.js backend-for-frontend guide](https://nextjs.org/docs/app/guides/backend-for-frontend)
- [Auth.js OIDC provider configuration](https://authjs.dev/guides/configuring-oauth-providers)
- [Auth.js session strategies](https://authjs.dev/concepts/session-strategies)
- [Auth.js installation guidance](https://authjs.dev/getting-started/installation)
- [PyJWT JWKS usage guidance](https://pyjwt.readthedocs.io/en/latest/usage.html)
