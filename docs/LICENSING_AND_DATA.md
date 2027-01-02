# Licensing and research data policy

## Current status

The repository does not yet contain a `LICENSE` file. A public GitHub repository without an explicit license is not automatically open source: default copyright applies, and the public visibility of the files does not grant general permission to reuse, modify, or redistribute them.

Do not add third-party papers, full-text articles, figures, tables, datasets, or model weights to the repository unless their license and redistribution terms explicitly permit it.

## Keep licensing layers separate

The project will need separate decisions for:

1. **Software:** source code and software contributions.
2. **Documentation and explanatory content:** original project-authored prose, diagrams, and tutorials.
3. **Scientific metadata:** bibliographic metadata, abstracts, identifiers, and derived records, each subject to its source terms.
4. **Research content and datasets:** full text, figures, supplementary files, and data, each with its own license and access restrictions.
5. **Models and model outputs:** model weights, training data restrictions, and output terms where applicable.

A license applied to this repository must not be presented as granting rights over third-party source material.

## Software license choices to decide

- **Apache-2.0:** permissive, includes an express patent license, and is generally straightforward for academic and commercial reuse. It does not require network-hosted modifications to publish their source.
- **AGPL-3.0-only:** strong copyleft that includes a network-use source-sharing requirement for modified versions offered over a network. This aligns with reciprocal sharing but can make adoption and integration harder for some institutions and companies.

A final choice should consider contributor expectations, patent and trademark policy, governance, and whether hosted modifications should remain available to the public. Do not select or apply a license silently on behalf of the project owner.

## Data handling rules

- Store source identifiers, retrieval metadata, license identifiers, and permitted-use information with each imported source.
- Prefer stable identifiers and links over copying full texts into Git.
- Use open APIs and repositories according to their terms, rate limits, and attribution requirements.
- Keep access-controlled or non-redistributable source files outside the public Git repository.
- Record whether an analysis can be redistributed, only linked, or run against source material without storing it.
- Keep provenance and extraction metadata even when source content itself cannot be redistributed.

## Version-specific rights assessments and excerpts

A rights record must be scoped to both the exact source metadata version and the content type. Record unknown permissions as unknown/null; do not treat absence of a denial as permission. Keep storage, display, text/data-mining, and redistribution as separate permission fields. Preserve the URL and basis used to verify the relevant content-specific terms, who reviewed it when authenticated review becomes available, and the verification timestamp.

A license URL supplied by Crossref or another metadata provider is a discovery hint, not proof that a particular abstract, full-text version, figure, table, supplement, dataset, or excerpt may be stored or redistributed. Confirm the license and conditions against the authoritative source for the exact item/version. A generic article license must not be applied blindly to third-party figures or other excluded content.

Do not store an excerpt unless the relevant version-bound rights assessment is explicitly verified and permits storage, display, and redistribution. The API currently caps excerpt text at 500 characters to limit accidental copying; this is an application safeguard, not a legal safe harbor or a substitute for permission. When rights are unclear, store the stable locator, content hash, provenance, and source link only. Do not retrieve or store full text, figures, or tables in this implementation.

The present write gate is local-development-only and unauthenticated. A `verified` value is a recorded assertion with a source URL, basis, and timestamp; it is not a platform-wide legal conclusion. Public contribution, reviewer attribution, conflict controls, and a rights appeal process must be implemented before enabling public rights submissions.
