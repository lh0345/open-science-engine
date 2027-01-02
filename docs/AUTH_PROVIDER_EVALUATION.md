# Identity provider and OIDC client evaluation

**Evaluation date:** 2027-01-02  
**Status:** Shortlist and trade-offs documented; no production provider selected.  
**Related decision:** [Authentication architecture](./AUTHENTICATION_ARCHITECTURE.md)  
**Implementation tracking:** [Issue #12](https://github.com/lh0345/open-science-engine/issues/12)

## Executive summary

Open Science Engine needs standards-based user authentication, but the repository does not yet define its production hosting model, operating budget, data-processing jurisdiction, or who will operate a critical identity service. Those are material provider-selection inputs. Selecting a vendor before resolving them would be guesswork.

The candidates worth keeping on the shortlist are:

- **Auth0** as the managed-service candidate with a documented custom-API audience flow.
- **Keycloak** as the self-hosted candidate with explicit access-token audience mapping.
- **ZITADEL** as a managed/self-hosted alternative whose documented front-end-to-backend integration uses a project audience and token introspection.

The recommendation is to keep the application issuer-configurable and defer the production provider choice until hosting and privacy requirements are decided. Do not build application permissions around a provider's group or role model. Application roles belong in Open Science Engine records.

## Requirements that every provider must satisfy

A provider is eligible only if the selected plan and configuration can meet all of the following:

1. OIDC Authorization Code flow with PKCE using S256, exact redirect URIs, single-use state and nonce, and issuer metadata discovery from a fixed trusted configuration.
2. A short-lived access token intended for the Open Science Engine API. The token must carry an API-specific audience, or the provider must support authenticated, reliable introspection that verifies the intended resource.
3. Secure signing-key rotation or introspection-key handling, token expiry, and refresh-token rotation/revocation.
4. An established user recovery, logout, MFA/passkey and compromised-account response process.
5. A current data-processing agreement, clear data location and subprocessor terms, account export/deletion support, incident response, and a sustainable cost model.
6. A deployment and operations model the project can maintain safely, including monitoring, backups, upgrades, key rotation and recovery.
7. No need to trust email addresses, provider group memberships, or provider role claims as the platform's permanent identity or authorization source.

A provider failing the API-audience requirement is not acceptable merely because it can perform a successful login.

## Provider comparison

### Auth0 — managed-service candidate

#### Strengths — Auth0

- The documented Authorization Code flow for a custom API requests an explicit API audience and scopes. The resulting access token is intended for that API; Auth0's API guidance requires validation of its signature, audience and permissions.
- Auth0 documentation distinguishes ID tokens from access tokens and explicitly warns that ID tokens must not be used to access an API.
- Auth0's current FAQ lists selectable tenant data regions including the EU.

#### Trade-offs and checks before adoption — Auth0

- It introduces an external identity-service dependency and vendor-specific tenant configuration.
- The owner must review current plan limits and pricing, the applicable data-processing agreement, the exact data stored in the selected region, subprocessors, support level, recovery/export and migration options.
- The application must use a registered custom API audience, not the Auth0 Management API or a generic user-info token.
- A managed provider reduces identity-server operations, but does not remove the project's responsibility for authorization, session revocation, abuse controls, safe logging and security review.

**Assessment:** First candidate to evaluate if the owner chooses a managed identity service and accepts its contract, region and cost. It is not selected by this document.

### Keycloak — self-hosted candidate

#### Strengths — Keycloak

- Supports OIDC Authorization Code flow and PKCE.
- Its audience protocol mapper can add a dedicated resource-server/client identifier or a configured custom audience to the access token.
- It gives the operator control over deployment location, configuration, signing keys, backups and upgrades.

#### Trade-offs and checks before adoption — Keycloak

- The project would operate a security-critical service. That includes timely patching, hardened deployment, TLS, durable storage, signing-key protection and rotation, backups and restore drills, monitoring, capacity, email delivery, account recovery, incident response and high availability appropriate to the service.
- A dedicated API/resource-server audience and separate client configuration must be explicitly configured and tested. Do not reuse the frontend client as the API resource server.
- Role claims produced by Keycloak must not automatically become platform reviewer or maintainer privileges.

**Assessment:** First self-hosted candidate if the project has an accountable operator and a deployment environment that can meet the operational requirements. It should not be chosen just because the software is open source.

### ZITADEL — alternative managed/self-hosted candidate

#### Strengths — ZITADEL

- Provides OIDC Authorization Code login and supports audience-scoped access between separate frontend and backend projects.
- Its documented frontend-to-backend pattern adds the backend project audience to the authentication request and has the backend validate the token through the provider's introspection endpoint.
- The introspection response provides token activity and relevant audience, issuer and expiry information.

#### Trade-offs and checks before adoption — ZITADEL

- The integration path must be tested with the actual application/client configuration; the documented backend-project pattern uses introspection, so its latency, availability, caching policy and behavior during provider outages need explicit design.
- Confirm whether the selected deployment and token configuration gives the desired JWT or opaque-token behavior; do not assume that every access token can be locally verified as a JWT.
- Review the selected hosting region, data-processing terms, operating model, pricing, support, recovery and export/migration process.

**Assessment:** A credible alternative when its managed or self-hosted operating model fits the project and the API's introspection requirements are accepted. Not selected yet.

## OIDC client library assessment

The provider and the application-side protocol library are separate decisions.

### `openid-client`

The current v6 package documentation describes support for authorization-server metadata discovery, OIDC Authorization Code flow, refresh tokens, token introspection and revocation. This makes it a credible low-level Node.js protocol-client candidate for a Next.js BFF.

It is not a complete authentication system. It does not, by itself, provide this application's database-backed sessions, account lifecycle, application roles, reviewer authorization, contribution workflow, CSRF policy or abuse controls. Those must be implemented and reviewed separately or supplied by another maintained component.

**Assessment:** Strong protocol-layer candidate; validate its current security policy, stable release and Next.js runtime compatibility at implementation time. Do not confuse a protocol client with a session/authorization solution.

### Auth.js

Auth.js documents custom OIDC providers and database-backed session strategies. However, its current installation guidance uses the beta package channel. Do not add a beta authentication dependency to a public-facing production system without a deliberate exception, exact version review, adapter/migration review and strong end-to-end tests.

**Assessment:** Keep on the candidate list, but do not adopt on the basis of feature documentation alone. Recheck the current release channel before implementation.

### FastAPI token validation

For JWT access tokens, FastAPI can use a maintained JWT/JWKS library such as PyJWT's JWKS client, with a fixed trusted issuer, an explicit algorithm allow-list and the exact API audience configured by deployment. Validate signature, issuer, audience, expiry, not-before, subject and token type/use semantics; refresh cached signing keys safely. Reject all failures closed.

For opaque tokens, use the provider's authenticated introspection endpoint and validate the active state, issuer, audience/resource, subject and expiry. Do not try to decode an opaque token as a JWT or fall back to unsigned claim parsing.

Regardless of provider, FastAPI—not the browser—must enforce current account status and platform-owned permissions on every protected operation.

## Recommendation and decision gate

Do not select a production provider yet. The missing information is not a technicality: it determines who operates the identity system, which contract applies to personal data, where the identity records are processed, and what ongoing cost and incident-response obligations the project accepts.

Use this decision gate before implementation:

1. Record the intended production hosting model and who is responsible for operations.
2. Record the personal-data jurisdiction and acceptable identity-data regions, then review the provider's actual DPA and subprocessor terms.
3. Compare current plan pricing for expected monthly active users, MFA/passkeys, email, custom domains, support and enterprise/security features.
4. Demonstrate the exact API-audience or introspection flow with a synthetic test account.
5. Test logout, refresh-token rotation/revocation, signing-key rotation, provider outage behavior, account recovery and account export.
6. Approve one provider and one protocol/session library in a separate decision before adding production credentials or enabling public writes.

For a low-operations managed deployment, evaluate Auth0 first. For a deliberately self-hosted deployment with an accountable operator, evaluate Keycloak first. Keep ZITADEL as a genuine alternative. These are conditional evaluation priorities, not a final provider decision.

## Required implementation boundary

- Keep public reads separate from authenticated writes.
- Do not add public write access or relax `ALLOW_UNAUTHENTICATED_WRITES=false`.
- Do not persist provider access or refresh tokens in browser-readable storage.
- Do not treat identity, verified email, provider groups, expertise claims or user reputation as scientific review authority.
- Do not allow a provider outage or invalid token to fall back to anonymous write access.
- Use synthetic identities and test signing keys in CI; never commit real provider credentials or identity records.

## Primary references checked

- [OAuth 2.0 Security Best Current Practice (RFC 9700)](https://www.rfc-editor.org/rfc/rfc9700.html)
- [OpenID Connect Core 1.0](https://openid.net/specs/openid-connect-core-1_0.html)
- [Auth0 Authorization Code flow for a custom API](https://auth0.com/docs/get-started/authentication-and-authorization-flow/authorization-code-flow/call-your-api-using-the-authorization-code-flow)
- [Auth0 access-token validation](https://auth0.com/docs/secure/tokens/access-tokens/validate-access-tokens)
- [Auth0 data-region information](https://auth0.com/faq)
- [Keycloak server administration guide](https://www.keycloak.org/docs/26.7.5/server_admin/index.html)
- [Keycloak protocol mapper reference](https://www.keycloak.org/admin-api/protocol-mappers)
- [ZITADEL frontend-to-backend audience guidance](https://zitadel.com/docs/guides/integrate/retrieve-user-roles)
- [ZITADEL token introspection guidance](https://zitadel.com/blog/api-access-and-introspection)
- [openid-client package documentation](https://www.npmjs.com/package/openid-client)
- [Auth.js installation guidance](https://authjs.dev/getting-started/installation)
- [PyJWT JWKS usage documentation](https://pyjwt.readthedocs.io/en/latest/usage.html)
