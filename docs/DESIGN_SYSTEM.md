# Design system and UX standards

**Status:** Target design and accessibility specification; partial implementation only  
**Applies to:** Current public-facing pages and future investigation/review interfaces

> **Current coverage (2027-01-02):** The shipped web interface is a small, light-theme investigation flow with responsive layouts, semantic landmarks, labeled form controls, visible focus and reduced-motion handling. Dark theme, evidence filters, full study/observation cards, review tools, graph exploration and the complete component set below are targets, not shipped features. WCAG 2.2 AA is the design target; conformance has not been established by an audit or user testing.

## 1. Design direction

The interface should feel like a calm, high-trust research workspace: editorial clarity, transparent source trails, and approachable explanations. It must not look like a sensationalist fact-checking site, a medical advice portal, or a social network that rewards outrage.

The design should communicate:

- carefulness rather than certainty;
- evidence rather than popularity;
- clear navigation rather than dashboard density;
- scientific depth without forcing technical complexity onto every reader.

## 2. Visual system

### Color

Use a restrained neutral base with one primary brand accent. Define colors as semantic design tokens rather than hard-coding them in individual components.

Required semantic tokens:

- page background and elevated surface;
- primary and secondary text;
- muted text and borders;
- interactive accent and focus ring;
- evidence supports, contradicts, qualifies, and unclear;
- warning, error, success, and informational states.

Use text labels and icons alongside color. A red color must never independently imply fraud or misconduct. Do not color an unreviewed integrity signal as a confirmed failure.

Every theme must maintain WCAG 2.2 AA contrast for normal and large text, focus indicators, form controls, and status indicators. Support light and dark themes without changing the meaning of any state.

### Typography

Use a readable sans-serif system stack initially to avoid font loading delays, third-party network dependencies, and licensing ambiguity. Establish a clear scale for page title, section title, body, metadata, labels, and code/data.

- Body text should be comfortable at typical mobile and desktop reading sizes.
- Keep paragraphs and line lengths appropriate for long scientific explanations.
- Use tabular numerals for measurements and identifiers where alignment matters.
- Use distinct styling for source quotations and extracted passages.
- Never shrink evidence caveats or source attribution into illegible footnotes.

### Spacing and shape

Use a consistent spacing scale and predictable control heights. Cards should group information, not create endless nested boxes. Borders and subtle surface contrast are preferred over heavy shadows. Use rounded corners consistently, with restrained variation between large panels and small controls.

## 3. Core layouts

### Desktop

- Stable primary navigation with a clear active state.
- Main reading column constrained for comfortable line length.
- Optional right context rail for source details, glossary, and review metadata.
- Evidence cards occupy the primary reading flow; do not make a dense graph the default page.
- Keep the page title, claim scope, assessment state, and most important limitation visible near the top.

### Mobile

- Replace wide navigation with a clear compact menu.
- Stack content into one column.
- Put key evidence and limitations before secondary metadata.
- Make source opening, filters, and contribution actions usable without hover.
- Avoid horizontal scrolling for tables; provide responsive summaries and accessible full data views.

### Responsive breakpoints

Use content-driven breakpoints rather than designing only for named device types. Test narrow phones, large phones, tablets, standard laptops, wide desktop screens, text zoom, and reflow.

## 4. Core reusable components

### ClaimHeader

Contains the exact claim wording, scope, claim type, assessment state, last reviewed timestamp, and primary actions. It must not imply that one assessment applies outside the stated population, condition, outcome, and timeframe.

### AssessmentSummary

Explains the current human/platform assessment and links to the reasoning. It must distinguish not assessed, evidence mixed, insufficient evidence, and evidence supporting or contradicting the scoped claim. Do not show a single truth percentage.

### EvidenceCard

Displays relationship, source, study design, relevant population/model, measured outcome, reported result, important limitations, independence/replication context, and exact source location. The reader should be able to open the source without hunting through a references list.

### SourcePassagePanel

Shows the original source location, excerpt only where rights permit, section/page/table/figure pointer, source version, retrieval date, and source link. If exact location was not found, explicitly say so.

### StudySummary

Separates the study's methods and observations from the authors' interpretation. Exposes sample size and uncertainty where reported; never fabricates absent values.

### IntegritySignalPanel

Shows the signal type, detector version, input material, reproduction method, known false-positive explanations, benchmark information, and review status. The visual treatment must make clear that an automated flag is not a misconduct finding.

### HistoryTimeline

Shows claim wording, evidence relationships, assessments, accepted contributions, and source updates as attributable revisions. It must be possible to inspect prior states.

### GlossaryTerm

Explains technical language inline without losing context. Include a deeper definition, related concepts, and pronunciation only where useful.

## 5. Interaction patterns

- Use expandable sections for details that are useful but not needed by every reader.
- Keep the source link and current assessment visible without expansion.
- Preserve filters and pagination when returning from a source detail view.
- Use explicit confirmation before publishing a contribution.
- Draft contributions privately until submitted.
- Show a clear success, failure, and retry state for every submission.
- Do not use infinite scroll as the only way to navigate evidence; preserve shareable URLs, pagination, and browser history.
- Graph exploration is optional and starts from a small selected neighborhood with clear edge labels and evidence links.

## 6. Evidence visualization

A relationship graph is a navigation aid, not a proof display. Each edge must have a defined relation, scope, provenance, and source. Selecting an edge opens the evidence record.

Charts must:

- state the outcome, population, unit, timepoint, and uncertainty;
- use scales that do not distort interpretation;
- identify missing data and denominators;
- include a text summary and accessible tabular alternative;
- distinguish reported source data from transformed or platform-derived values.

Do not construct a pooled estimate or meta-analysis unless the underlying study data, inclusion criteria, statistical model, heterogeneity, and analysis code are documented and validated.

## 7. States every feature must support

Design and test:

- loading;
- empty (no records found);
- no evidence identified in indexed sources;
- not yet assessed;
- partial provider data;
- conflicting evidence;
- unavailable/restricted source content;
- stale source metadata;
- error and retry;
- successful submission;
- rejected or needs-changes contribution;
- access denied;
- offline/network interruption.

"No evidence identified" is not equivalent to "evidence of no effect" or "no research exists."

## 8. Accessibility

Use WCAG 2.2 AA as the design target and test against the applicable success criteria.

Requirements include:

- semantic landmarks and heading hierarchy;
- all functionality keyboard-operable;
- visible and unobscured focus;
- accessible names and instructions for form controls;
- contrast that does not depend on status color alone;
- charts and graphs with text alternatives and data tables;
- reflow and text resizing without loss of function;
- reduced-motion support;
- accessible validation errors and status announcements;
- touch targets sized and spaced for reliable operation.

Automated audits are only a baseline. Include manual keyboard and screen-reader testing and usability sessions with people who do not have scientific training.

## 9. UX quality gates

A UI change is not complete until:

- screenshots cover desktop and mobile layouts where relevant;
- loading, empty, error, and partial-data states have been checked;
- keyboard navigation and focus order work;
- text remains readable at zoom/reflow;
- source links and caveats are adjacent to the claims they support;
- plain-language content preserves the technical meaning and limitations;
- accessibility automation has no unexplained critical or serious findings;
- at least one reviewer checks that the visual hierarchy does not exaggerate certainty or integrity allegations.
