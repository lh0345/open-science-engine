# GitHub repository settings

This file is the operational checklist for `lh0345/open-science-engine`. It distinguishes settings represented in the repository from settings that must be enabled in GitHub's repository administration UI.

## Current repository state checked on 2027-01-02

- Public, user-owned repository.
- Default branch: `main`.
- Application/runtime baseline reviewed for this settings checklist: `bebc35576195f622042fe6c0f0fd064abc35bbe5` (PR #24). PR #25 subsequently refreshed this settings document; verify the latest `main` commit and its check runs before changing repository settings.
- The repository rulesets endpoint returned no active rulesets. The classic branch-protection endpoint was not accessible to the audit integration (HTTP 403), so this audit cannot independently confirm whether a classic branch-protection rule exists. The owner must verify the effective protection in **Settings → Rules**.
- Squash, merge-commit, and rebase merging are currently allowed; only squash merging is intended. Automatically deleting merged head branches is currently disabled.
- Merged work includes the engineering foundation, product/domain/API specification, Stage 1 application, full-stack Compose smoke test, source metadata version history, fail-closed Compose write default, provider-neutral OIDC architecture (PR #21), identity-provider/client evaluation (PR #22), refreshed settings checklist (PR #23 and PR #25), and repository-wide copy/runtime/API quality work (PR #24).
- All eight CI/CodeQL check contexts listed below completed successfully on the latest merged `main` commit.
- Repository rulesets, branch protection, merge-method restrictions, automatic branch deletion and remaining security settings must be verified/applied by the repository owner in GitHub Settings.
- Repository-level GitHub settings are not stored in Git and must be rechecked after changes.

## 1. Protect `main`

In **Settings → Rules → Rulesets**, create a branch ruleset:

- Name: `Protect main`.
- Enforcement: Active.
- Target: branch `main`.
- Bypass list: empty.
- Restrict deletions: enabled.
- Block force pushes: enabled.
- Require a pull request before merging: enabled.
- Require conversation resolution: enabled.
- Require linear history: enabled.
- Require status checks. The following exact contexts have completed successfully on the latest merged `main` commit:

  - `markdownlint`
  - `workflow-security`
  - `secret-scan`
  - `api`
  - `web`
  - `container-build`
  - `Analyze python`
  - `Analyze javascript-typescript`

Add only checks that have completed successfully on the default branch. Require branches to be up to date before merging after verifying that the ruleset reports these exact contexts.

### Review policy for a solo maintainer

Do not require one approving review while the repository has only one maintainer: GitHub does not allow an author to approve their own pull request, which would make ordinary merges impossible. Require at least one approval once a second trusted maintainer/reviewer is available. Technical CI checks and PR-based changes should be required immediately.

Do not enable a bypass for administrators as a routine shortcut. If an emergency bypass is ever needed, document why and follow it with a corrective PR.

### Merge method

In **Settings → General → Pull Requests**:

- Keep **Squash and merge** enabled and make it the default.
- Disable merge commits and rebase merging to keep the mainline history linear and readable.
- Keep auto-merge disabled initially; merges should remain deliberate until all required checks are proven reliable.

Do not require signed commits yet. First establish a signing process for the maintainer's local commits and any automation that writes commits.

## 2. Security and analysis settings

In **Settings → Security → Code security and analysis**:

- Confirm Dependabot alerts are enabled.
- Confirm Dependabot security updates are enabled.
- Confirm secret scanning is active. GitHub documents automatic free secret scanning for public repositories.
- Enable push protection if GitHub offers it for this account/repository.
- Enable private vulnerability reporting so security issues can be sent privately.

### CodeQL

The first application code introduces Python and JavaScript/TypeScript. The implementation branch adds an advanced CodeQL workflow for both interpreted languages using the pinned `github/codeql-action` v4 release and `build-mode: none`.

Do not also enable CodeQL default setup: advanced and default setup should not be configured concurrently for the same languages. Verify the advanced workflow's first run and resulting alerts before making its check required.

## 3. Actions policy

- Keep workflow permissions minimal; the baseline workflow grants only `contents: read`.
- Do not use `pull_request_target` to check out or execute untrusted PR code.
- Pin actions to full commit SHAs and include the corresponding release tag in a comment.
- Keep action pins current with Dependabot.
- Adopt GitHub Actions workflow dependency lockfiles using the official `gh actions-lock` extension when local GitHub CLI access is available. Generate the lockfile with the tool; never hand-edit it.
- Do not store deployment credentials in repository files. Use environment-scoped secrets and approvals only when deployment is introduced.

## 4. Verify after applying

After merging the workflow that first introduces these checks:

1. Confirm the latest successful `main` commit has green `markdownlint`, `workflow-security`, `secret-scan`, `api`, `web`, and `container-build` checks.
2. Confirm CodeQL reports successful `Analyze python` and `Analyze javascript-typescript` checks.
3. Create an active ruleset targeting `main` and add those exact successful check names.
4. Open a test PR and verify direct pushes and force pushes to `main` are rejected.
5. Verify a failing required check blocks merging.
6. Enable the documented Dependabot, secret-scanning, push-protection (where available), and private vulnerability-reporting settings.

Do not require a status check that has not run successfully at least once.
