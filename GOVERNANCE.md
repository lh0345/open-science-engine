# Governance

## Current status

Open Science Engine is an early-stage project with a working local application foundation. The repository owner is the initial maintainer. There is not yet a formal maintainer team, independent scientific-review board, or public contribution-review system.

Governance should become more distributed only as the project develops a contributor community, domain coverage and review capacity. Until then, decisions, limitations and changes must remain documented and attributable.

## Principles

- Prefer transparent, documented decisions over undocumented policy.
- Record material technical choices and their reasons.
- Scientific policy changes require an explicit rationale and appropriate domain review.
- Separate software approval, operational moderation and scientific assessment.
- Preserve uncertainty, disagreements, appeals and historical decisions.
- Handle security and privacy reports through restricted channels until they are safe to disclose.
- Popularity, credentials, seniority or voting alone do not determine scientific truth.

## Proposed roles

These are proposed responsibilities, not roles that the application currently supports:

- **Contributor:** proposes code, documentation, source records or research assessments.
- **Technical reviewer:** reviews code, architecture, testing and operational risks within their competence.
- **Scientific reviewer:** provides an attributable, scoped, domain-specific assessment with disclosed limitations and conflicts of interest.
- **Maintainer:** coordinates repository health, releases, permissions and contribution workflow.
- **Research-integrity reviewer:** examines a documented integrity signal and records the evidence, reproduction method, alternative explanations and disposition.

A person may hold more than one role only where the workflow can keep their responsibilities and conflicts visible. Reviewers must not approve their own contributions or bypass a declared conflict.

## Technical and scientific review

A passing CI run establishes only that configured software checks completed. It does not establish that a scientific claim is true, an extraction is correct, or an integrity signal is valid.

Technical approval and scientific review are separate decisions. A scientific assessment should identify:

- the claim and scope assessed;
- the reviewer's relevant expertise and any limitations;
- the sources and observations considered;
- the method and rationale;
- conflicts of interest or recusal;
- uncertainty, dissent and any appeal or correction.

Preserve minority assessments rather than silently replacing them with a consensus statement.

## Decision process

Propose material product, governance or scientific-policy changes through a public issue or pull request unless disclosure would create a security or privacy risk. Document the decision, rationale, relevant alternatives and follow-up work. Keep implementation status separate from proposed policy.

## Current limitations

The application does not yet implement user accounts, platform roles, contribution moderation, scientific review, appeals or a public audit workflow. Those remain tracked in [issue #12](https://github.com/lh0345/open-science-engine/issues/12). Until they are implemented and reviewed, public write access must remain disabled.
