# Scientific investigation domain model

**Status:** Proposed logical model for the first implementation  
**Storage direction:** PostgreSQL first; add specialized infrastructure only after measured need

## 1. Modeling rule

The platform models a chain of accountable assertions, not a collection of AI-written paragraphs.

A source record is not a study result. A study result is not an author's interpretation. An author's interpretation is not the platform's synthesis. An AI-generated hypothesis is not a finding.

These objects must remain distinct and independently versioned.

## 2. Core entities

### SourceRecord

Represents an externally published or registered information object.

Required concepts:

- Stable identifiers: DOI, PMID, PMCID, NCT ID, accession, URL, or source-specific ID.
- Title, authors, venue, dates, version, publisher/provider.
- Source type: article, preprint, correction, retraction notice, dataset, trial registration, protocol, guideline, or other.
- Retrieval time and source update time.
- License/access classification and terms URL.
- Links to related versions, corrections, retractions, and registrations.

The external source is authoritative for its own record. The platform stores a normalized representation and an append-only application-level retrieval snapshot/hash where permitted. Direct database administrators remain able to modify stored rows; the application exposes no version-edit operation.

### SourceRecordVersion

An append-only snapshot in the normal application workflow of the normalized provider metadata for a SourceRecord.

Store:

- SourceRecord ID and provider.
- SHA-256 hash of the normalized, permitted metadata snapshot.
- Snapshot of bibliographic metadata, provider update relationships, and the license URL supplied by the provider.
- Provider-indexed timestamp when supplied.
- Retrieval timestamp.

Do not store raw Crossref responses in the version snapshot. Abstracts and full text are explicitly excluded. A license URL is recorded as provider metadata; it is not itself a rights assessment. A new version is created only when the normalized snapshot changes. Repeated refreshes of unchanged metadata do not create duplicate versions.

The version history does not itself assess a claim. A correction or retraction relation must link to the notice and remain distinct from an evidence assessment or a misconduct finding.

### Study

Represents the research activity described by one or more source records.

Fields may include:

- Study design and methodology.
- Population, species, organism, cell line, or model system.
- Setting, sample size, selection criteria, and exclusions.
- Exposure/intervention, comparator, and outcomes.
- Measurement methods, instruments, and timepoints.
- Protocol and registry identifiers.
- Funding and conflict-of-interest disclosures.
- Data/code availability statements.
- Risk-of-bias or methodological assessments, each with its method and reviewer.

A paper may report multiple studies; a study may be described across a protocol, primary paper, follow-up, and data publication.

### Claim

Represents a scoped proposition being investigated.

A claim needs:

- Stable internal identifier.
- Human-readable statement.
- Claim type: descriptive, causal, predictive, mechanistic, normative, or other defined type.
- Subject, predicate, object, qualifiers, and domain.
- Scope dimensions: population/model, context, exposure/intervention, comparator, outcome, and timeframe as applicable.
- Origin: source-derived, user-proposed, or platform-synthesized.
- Current version pointer and lifecycle state.

The claim's wording and scope are versioned. Do not silently rewrite the claim when new evidence appears.

### Observation

Represents a result or measurement reported by a source.

Store:

- What was measured and how.
- Population/sample/model and relevant conditions.
- Outcome definition, units, denominator, timepoint.
- Numerical result, effect estimate, interval, uncertainty, and statistical test where reported.
- Exact source location.
- Whether the observation is directly transcribed, extracted, derived, or manually entered.

Do not transform a p-value into evidence of practical or clinical importance. Preserve the source's units and definitions.

### EvidenceLink

Connects a claim to an observation, study, source passage, or other evidence object.

Required fields:

- Claim and evidence target.
- Relationship: SUPPORTS, CONTRADICTS, QUALIFIES, or UNCLEAR.
- Rationale and scope applicability.
- Evidence provenance and reviewer/automation identity.
- Assessment method and version.
- Creation timestamp and supersession history.

The direction belongs to the relationship between the specific evidence and the specific scoped claim. A study does not globally "support a topic."

### SourcePassage

Identifies the exact source location underpinning an extraction or assessment.

Store, when available:

- SourceRecord ID and source version.
- Page, section, paragraph, table, figure, supplement, or dataset location.
- Stable publisher/PMC URL and fragment.
- Text offsets or structured element identifiers.
- Content hash for the extracted passage.
- Retrieval and parsing version.
- License/access constraints governing storage and display.

If an exact location cannot be established, say so. Do not fabricate page numbers or quote locations.

### Assessment

Represents a reasoned judgment about a claim, evidence link, study, source, or integrity signal.

Store:

- Assessed object and assessment dimension.
- Conclusion and rationale.
- Evidence considered and excluded.
- Method/framework and version.
- Assessor identity/type: human, panel, deterministic tool, or model.
- Expertise scope and conflict disclosures when supplied.
- Timestamp, review status, and previous assessment supersession.

Assessment dimensions should be explicit. Examples include relevance, risk of bias, precision, consistency, directness, independence, and applicability. There is no universal one-dimensional quality score.

### IntegritySignal and IntegrityCase

An **IntegritySignal** is a detector output that may warrant review.

Store:

- Signal type and detector/version.
- Input source/data identifiers and preprocessing.
- Exact location and measured features.
- Parameters, output, and reproduction steps.
- Benchmark and validation references.
- Known false-positive explanations and limitations.
- Detection timestamp and sensitivity/confidence information only where calibrated for that task.

An **IntegrityCase** groups related signals, source responses, reviewer notes, and dispositions.

Case states should distinguish new, triaged, under review, reproduced, not reproduced, inconclusive, resolved, and appealed. A case state is not a legal or institutional finding of misconduct.

### Hypothesis

Represents a proposed explanation, not an accepted fact.

Include:

- Hypothesis statement and scope.
- Supporting, contradicting, and qualifying evidence.
- Assumptions and alternative explanations.
- Predictions that would follow if the hypothesis were true.
- Discriminating tests and possible falsification conditions.
- Author/source/model provenance and review status.

### AnalysisRun

Represents a reproducible computational or AI-assisted operation.

Store:

- Analysis type and objective.
- Input IDs and content hashes.
- Code commit, tool/model name and version.
- Prompt/template version where relevant.
- Parameters, configuration, and execution environment.
- Start/end timestamps, resource limits, and status.
- Outputs, logs, and reproducibility instructions.
- Human review and interpretation, if any.

A model output is an artifact of an AnalysisRun. It must not be promoted into a Claim or Assessment without an explicit validation and review step.

### Contribution and Review

A Contribution is a proposed change, not an immediate mutation of public knowledge.

Types include:

- Add source.
- Correct claim scope or wording.
- Add or challenge an EvidenceLink.
- Add a study observation.
- Challenge an integrity signal.
- Propose a hypothesis.
- Improve explanation or glossary.

A Review records the reviewer's scope, decision, comments, conflicts, and timestamp. Accepted contributions create new versions while retaining the prior history.

## 3. Relationship vocabulary

Use a controlled vocabulary, with direction and semantics documented:

- SUPPORTS
- CONTRADICTS
- QUALIFIES
- REPLICATES
- FAILS_TO_REPLICATE
- DERIVED_FROM
- USES_METHOD
- REPORTS_OBSERVATION
- TESTED_BY
- CORRECTS
- RETRACTS
- SUPERSEDES

Do not infer these relations from citation links alone. A citation can be background, criticism, replication, or an incidental mention.

## 4. Separate status dimensions

Do not create a single truth_status enum. Store independent dimensions.

| Dimension | Example values | What it describes |
| --- | --- | --- |
| Claim assessment | not assessed, evidence supports, mixed evidence, insufficient evidence, evidence contradicts | Current review of a scoped claim |
| Claim type | observation, interpretation, synthesis, hypothesis, prediction | Nature of the proposition |
| Source record state | published, corrected, expression of concern, retracted, superseded | Editorial/publisher state |
| Integrity case state | new, triaged, under review, reproduced, inconclusive, resolved, appealed | Progress of an investigation |
| AI provenance | generated, source-grounded, human-reviewed, rejected | Role and review of model output |

"Not assessed" does not mean "no evidence". "No signal detected" does not mean "integrity verified". "Retracted" does not mean every statement in the source is false.

## 5. Provenance model

Every derived object should link to the inputs and activity that created it.

A useful provenance chain is:

### Provenance chain

SourceRecord → SourcePassage → Observation → EvidenceLink → Assessment → ClaimVersion

For model-assisted processing, insert an AnalysisRun between input and output:

### Model-assisted provenance chain

SourcePassage → AnalysisRun → ExtractedObservation (draft) → HumanReview → PublishedObservation

Keep timestamps, versions, identifiers, and hashes. Use W3C PROV concepts such as Entity, Activity, and Agent for interoperability rather than inventing a disconnected provenance vocabulary.

## 6. Initial relational implementation

Start with PostgreSQL tables and foreign keys. Use ordinary indexed columns for common filters and JSONB only for domain-specific optional attributes that are not yet stable.

Recommended early tables:

- source_records
- source_record_versions
- studies
- claims
- claim_versions
- observations
- source_passages
- evidence_links
- assessments
- integrity_signals
- integrity_cases
- hypotheses
- analysis_runs
- contributions
- reviews
- actors

Use join tables for many-to-many relations. Add audit events for consequential changes. Introduce a graph database only when query benchmarks show PostgreSQL relationships are inadequate.

## 7. Data quality invariants

- Every public evidence link must resolve to a source record or be explicitly labeled as an unresolved citation.
- Every AI-derived record must retain its AnalysisRun and source provenance.
- Every correction must preserve the previous version and reason.
- Every integrity signal must identify the detector version and input material.
- Study observations must preserve original units, definitions, and uncertainty.
- The system must permit disagreement between assessments and preserve minority views.
- No popularity, star, vote, or social-reputation field may alter scientific evidence assessments.

## 8. Provenance interoperability reference

- [W3C PROV-O: The PROV Ontology](https://www.w3.org/TR/prov-o/) — W3C Recommendation. Use its Entity, Activity, and Agent concepts to represent source records, processing steps, and responsible people/software. Map internal records to PROV concepts without forcing the relational schema to mirror the ontology literally.
