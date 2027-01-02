# Product blueprint

**Status:** Target-state product and interaction specification; not a description of shipped capabilities  
**Scope:** Intended public-facing claim-investigation experience

> **Implementation boundary (2027-01-02):** The current application is a local-development foundation. It supports scoped investigation creation, Crossref DOI metadata attachment and normalized source metadata history. It does not yet implement public search, study/observation extraction, evidence assessment, exact source passages, integrity detection, accounts, contributions or scientific review. Sections below describe the intended product and must not be read as available functionality. Track implementation in the linked GitHub issues and keep this boundary current as features ship.

## 1. Product definition

Open Science Engine is a public scientific investigation platform. Its purpose is to let people inspect why scientific claims are believed, investigate the research behind them, surface credible challenges, and understand what remains uncertain.

It is not a truth oracle, an AI chat wrapper, a paper-ranking website, or an encyclopedia whose articles merely contain more citations.

The core product object is an **investigation**: a scoped claim connected to source records, study observations, evidence relationships, integrity signals, assessments, counterarguments, and a version history.

The platform should answer:

- What exactly is being claimed, and in what context?
- Where did the claim originate?
- Which studies and observations support, contradict, or qualify it?
- What did the studies actually measure, and what did their authors conclude?
- Have results been independently replicated or challenged?
- Have sources been corrected, placed under an expression of concern, or retracted?
- Are there reproducible integrity signals that warrant further review?
- What is unknown, disputed, or not yet investigated?

An AI-generated summary, a large number of papers, citation counts, or majority opinion must never be presented as proof of truth.

## 2. Primary users and jobs

| User | Primary job | What success looks like |
| --- | --- | --- |
| Curious member of the public | Understand why a claim is believed and whether its evidence is convincing | Can follow the source trail and explain what is known and uncertain |
| Student or educator | Learn how evidence, methods, and disagreement shape scientific knowledge | Can distinguish observation, interpretation, and hypothesis |
| Researcher | Compare studies, inspect assumptions, and find gaps or conflicting results | Can export a reproducible evidence set with provenance |
| Research-integrity reviewer | Examine potential data, image, citation, or reporting problems | Can reproduce a signal and record a cautious, attributable assessment |
| Contributor | Correct, challenge, or extend an investigation | Can propose changes without overwriting the audit trail |

## 3. Product principles

1. **Claim-first, source-grounded.** Important statements link to a source and, where possible, the exact page, paragraph, table, figure, or data location.
2. **Evidence is not prose.** Store structured claims, study observations, relationships, and assessments; render human-readable explanations from these records.
3. **No universal truth score.** Do not collapse evidence quality, claim support, research-record status, and integrity review into one percentage or badge.
4. **Investigation, not accusation.** A detector produces an explainable signal, not a finding of fraud or intent.
5. **Visible uncertainty.** Missing evidence, weak evidence, conflicting evidence, and lack of assessment are different states.
6. **Same evidence, different explanations.** Reading modes may change vocabulary and depth, never the underlying evidence or its provenance.
7. **Human accountability.** Significant scientific assessments and public allegations require attributable human review.
8. **Versioned knowledge.** Corrections and changes create a visible history; past assessments are not silently erased.

## 4. Information architecture

Keep global navigation small:

- **Investigate:** start a new claim investigation or continue a saved one.
- **Explore:** browse public investigations, topics, and recent revisions.
- **Research records:** search publications, datasets, and trial registrations.
- **Integrity:** understand review methods and browse reviewed integrity cases.
- **Community:** propose corrections, add sources, and participate in review.

An investigation may expose contextual sections:

- Overview
- Evidence
- Studies and source records
- Disagreements
- Integrity review
- History

Do not show empty tabs merely to make every page look comprehensive. Hide a section when it has no meaningful content, but make the absence explicit where it matters. For example, "No independent replication has been identified in the sources indexed here" is not equivalent to "No replication exists".

## 5. Main user journey

### Step 1 — Enter a question or claim

The entry point is a search-like prompt:

**Which scientific claim would you like to investigate?**

Accept natural-language questions, a quoted claim, DOI, PMID, PMCID, trial identifier, or a link to a public research record.

Do not turn every question into a confident normalized proposition. Show the extracted claim wording and ask the user to confirm or refine its scope when ambiguity changes the evidence.

### Step 2 — Clarify scope

For claims where context changes the meaning, capture relevant dimensions:

- Population, species, or model system.
- Exposure, intervention, or mechanism.
- Comparator or baseline.
- Outcome and how it is measured.
- Setting and timeframe.
- Conditions or important exclusions.

For clinical-style questions, use a PICO-like structure where appropriate, but do not force that framework onto every scientific domain.

### Step 3 — Show the evidence map

Present a readable summary first:

- What the strongest directly relevant sources report.
- What evidence supports the claim.
- What evidence contradicts or qualifies it.
- Important study limitations and differences in scope.
- What has not been assessed yet.

Every summary statement must link to the underlying evidence records. AI-generated synthesis must be visibly labeled and cannot be the only available evidence.

### Step 4 — Let the user inspect each study

A study card opens a source detail view with:

- Stable identifiers and publisher/source links.
- Publication and update history.
- Study design, population or model, methods, sample size, outcomes.
- Reported result and uncertainty, where extractable.
- Funding and conflict-of-interest disclosures where available.
- Protocol or registration links where available.
- Exact passages, tables, figures, or data locations.
- Extraction provenance and any human corrections.

Do not infer that a field was absent from the source merely because an extractor failed to find it.

### Step 5 — Explore disagreement and integrity signals

Disagreement view compares studies only after considering whether their populations, methods, outcomes, and contexts are comparable.

Integrity review is a separate workflow. It explains a signal, the method that generated it, the data examined, known limitations, relevant benchmark performance, and review status. Unreviewed signals must not be presented as proven misconduct.

### Step 6 — Challenge or contribute

The user can:

- Add a missing source.
- Challenge a claim's wording or scope.
- Dispute an evidence relationship.
- Report a source correction or retraction.
- Submit a methodological critique.
- Propose an alternative hypothesis.
- Request review of an integrity signal.

All contributions are proposed changes. Accepted changes require review and retain attribution and revision history.

## 6. Claim investigation page layout

The claim page should use progressive disclosure and a stable visual hierarchy.

### First screen

1. **Claim title and scope:** a concise statement, plus key population, context, and measure details.
2. **Assessment summary:** plain-language status such as "Evidence is mixed" or "Not yet assessed", with the latest assessment date.
3. **Why this is the current assessment:** a short rationale with links to the strongest supporting and challenging evidence.
4. **Important limitations:** visible without opening a deep technical panel.
5. **Primary actions:** inspect evidence, compare studies, challenge this claim.

### Evidence section

Use a chronological or grouped list of evidence records, not a large graph by default. Each card should show:

- Relationship: supports, contradicts, qualifies, or unclear.
- Study and source identity.
- Population/model and relevant conditions.
- Study design and outcome.
- Reported observation, effect estimate and uncertainty where available.
- Key limitations.
- Exact source location.
- Whether this is an independent replication or shares underlying data/cohorts.

A relationship must have its own rationale and provenance. Do not equate repeated citations to one original study with independent replication.

### Integrity section

Use a case-based view rather than a public fraud score. Separate:

- Automated signal detected.
- Signal triaged by a reviewer.
- Signal reproduced or not reproduced.
- Author or publisher response, if public and attributable.
- Editorial or institutional outcome, if documented.
- Platform disposition and rationale.

Possible public wording includes "Potential duplicated image region flagged by detector X" or "Concern reviewed; the available evidence does not establish manipulation." Do not infer intent.

### History section

Show changes to the claim, evidence relationships, assessments, and status over time, including who or what made the change and why. Preserve the previous state and source context.

## 7. Reading levels and scientific language

Provide three presentation modes:

- **Plain language:** explain the result and why it matters without assuming scientific training.
- **Detailed:** explain study design, measurements, limitations, and the reasoning behind the assessment.
- **Technical:** expose methods, statistics, source passages, data, and machine-readable details.

A glossary should explain terms in context. Equations, abbreviations, and units should have accessible descriptions. The modes must use the same source records and the same underlying assessment.

Never simplify by removing a critical caveat, changing a population, or making a correlation sound causal.

## 8. Integrity investigation policy in the interface

An integrity signal must include at least:

- Signal type and precise location in the research record.
- Detector name, version, parameters, and input data identifiers.
- Reproduction procedure or explanation of why reproduction is not possible.
- Benchmark information and known false-positive modes.
- Alternative benign explanations.
- Review status, reviewer scope, and timestamp.
- Correction and appeal path.

Do not rank researchers or journals with a universal misconduct score. Do not make a paper-level statement of fraud from a single image similarity, statistical anomaly, citation pattern, or AI classifier.

A lack of detected signals is not a clean bill of health. It means only that the configured checks did not flag an issue in the examined material.

## 9. Visual and interaction design

The interface should feel like a careful research workspace, not a social feed or a sensationalist fact-checking site.

- Prioritize readable typography, comfortable line length, clear section hierarchy, and generous whitespace.
- Use restrained status colors with textual labels and icons; never rely on color alone.
- Keep primary navigation stable and predictable.
- Prefer expandable evidence cards and side panels over a sprawling graph.
- Use graph exploration as an optional view, starting from a small neighborhood and allowing users to expand it.
- Keep citations adjacent to the statement they support.
- Make provenance and limitations visible at the point of use.
- Design mobile-first layouts for reading and investigation, not just desktop dashboards.
- Provide clear loading, empty, partial-result, error, and stale-data states.

### Accessibility

Target WCAG 2.2 AA as the design and test baseline. Include keyboard operation, visible focus, semantic headings and landmarks, screen-reader labels, sufficient contrast, zoom and reflow, accessible charts and graphs, reduced-motion support, and errors that are identified in text. Test with assistive technology and users, not only automated tools.

## 10. First release boundary

The first working release should prove one end-to-end journey:

1. Search for or enter a public biomedical claim.
2. Resolve and show candidate publication records.
3. Link a source to a scoped claim.
4. Preserve exact source passages and provenance.
5. Let a user inspect supporting, contradicting, and qualifying evidence.
6. Show known corrections or retractions from authoritative metadata where available.
7. Allow a user to submit a sourced challenge or correction.
8. Preserve a reviewable revision history.

Start with a narrow biomedical literature pilot because it aligns with the public-life impact goal and has useful literature infrastructure. Keep the platform domain-neutral in its internal model. Do not turn the pilot into a medical advice product.

### Explicitly out of scope for the first release

- A universal scientific truth score.
- Automatic misconduct or fraud verdicts.
- Autonomous research agents.
- Medical diagnosis or treatment advice.
- Unrestricted file or code execution.
- General-purpose simulations.
- Full coverage of all sciences.
- A giant interactive knowledge graph as the default interface.

## 11. Product acceptance criteria

A release is acceptable only if:

- Users can identify the exact claim and the context in which it applies.
- Every displayed evidence relationship has a source or is explicitly labeled as an unverified suggestion.
- Users can open the exact cited source location when available.
- The interface distinguishes an unassessed claim from insufficient evidence.
- Contradictions show the scope and methods needed to compare studies.
- Corrections and assessments preserve history and attribution.
- Integrity flags explain their method and limitations and do not accuse people automatically.
- Keyboard and screen-reader users can complete the main investigation journey.
- A non-specialist user test confirms that users understand the conclusion and its uncertainty.

## 12. Success metrics

Measure mission outcomes, not time-on-site or popularity:

- Percentage of key claims with traceable source passages.
- Accuracy of extracted claims and source locations against expert-annotated sets.
- Correctness of evidence relationship classifications.
- False-positive rate and calibration of integrity detectors on labeled benchmarks.
- Percentage of reviewed claims with clear uncertainty and limitations.
- Time and success rate for non-specialists finding the evidence behind a claim.
- Reproducibility of published analysis runs.
- Resolution time and appeal outcomes for integrity signals.

Popularity, votes, or contributor reputation must never be treated as evidence strength.

## 13. Standards and references

- [W3C Web Content Accessibility Guidelines (WCAG) 2.2](https://www.w3.org/TR/WCAG22/) — W3C Recommendation, 12 December 2024. The design target is level AA; conformance must be validated against the applicable success criteria and use cases.
