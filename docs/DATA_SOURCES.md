# Scientific data sources and connector policy

**Status:** Initial source landscape reviewed on 2027-01-02  
**Implementation rule:** Integrate one source at a time, preserve provider provenance, and verify terms before storing or redistributing content.

## 1. Connector priorities

### Priority 1 — Core scholarly identity and update metadata

| Source | Use | Initial role | Important constraints |
| --- | --- | --- | --- |
| Crossref REST API | DOI metadata, references, funding, licenses, update relations, corrections and retractions | Resolve and refresh publication records | Metadata reuse is broadly permissive; abstracts remain under publisher/author copyright |
| OpenAlex API | Works, authors, sources, institutions, topics, citations and scholarly graph | Discover related works and normalize relationships | OpenAlex data is CC0; API usage has a daily budget and current pricing model |
| Europe PMC REST API | Life-science publications, references, database links, annotations and selected full text | Biomedical literature search and open-access XML where licensed | Full-text retrieval and redistribution depend on access and article license |
| PubMed E-Utilities | Biomedical bibliographic records and identifiers | Cross-check PubMed IDs and literature metadata | Respect NCBI rate limits and tool/email registration guidance |

### Priority 2 — Research status and registered protocols

| Source | Use | Initial role | Important constraints |
| --- | --- | --- | --- |
| Crossref Retraction Watch data | Retraction notices and links to affected works | Keep retraction/update state visible | Crossref provides REST API access and a CSV dataset; retraction data is CC0 |
| ClinicalTrials.gov API v2 | Trial registration, protocol fields, status and results | Compare published claims with registered study records | Use the modern v2 API; legacy API shapes differ and have migration guidance |
| ORCID Public API | Public researcher identifiers and public profile records | Disambiguate authors where identifiers exist | Use public API OAuth and follow ORCID terms; do not infer identity from names alone |

### Later sources

- PubMed Central Open Access subset for licensed full-text retrieval via approved NCBI services.
- Open datasets and domain repositories such as UniProt, Gene Ontology, RCSB PDB, BioModels, ChEMBL, and other sources selected for the pilot domain.
- Publisher and institutional correction pages where the primary source has not yet propagated an update record.
- Post-publication peer review resources such as PubPeer only after official access, terms, and data handling have been reviewed. Do not scrape or bulk copy community comments without permission.

## 2. Source-specific notes

### Crossref and Retraction Watch

Crossref's REST API exposes scholarly metadata deposited by members and trusted sources, including update relations and Retraction Watch information. The Retraction Watch dataset is available through Crossref's API and as a CSV dataset that is updated on working days.

The affected article can carry an updated-by relation and a retraction notice can identify the affected work through an update-to relation. The first implementation preserves normalized Crossref update-to and DOI relation metadata inside append-only application-level source versions, along with retrieval and provider-indexed timestamps. It does not interpret those relations as an evidence verdict or misconduct finding. Preserve the notice DOI and source relationship so a later review can inspect the primary notice.

Most Crossref bibliographic facts and Crossref-generated data are reusable; its documentation notes that abstracts remain copyrighted by the publisher or author. Do not apply a blanket CC0 label to every field in a Crossref response.

### OpenAlex

OpenAlex provides an interconnected scholarly metadata graph for works, authors, sources, institutions, topics, and citations. Its current documentation states that the data are released under CC0 and that API usage has a daily free budget with paid service tiers for higher usage or more frequent synchronization.

Use it for discovery and entity linking, not as the final authority on a paper's contents or research integrity. Track retrieval time and the OpenAlex record ID because entity merges and metadata corrections can change graph relationships.

### Europe PMC

Europe PMC provides search and metadata, reference lists, citation information, text-mined annotations, and full-text XML for eligible records. Its service includes biomedical and life-science literature from multiple sources.

Do not assume that every indexed full-text article can be stored, displayed, or redistributed. Retrieve through supported endpoints and inspect the license/access metadata for the exact article version. Store a link and metadata rather than copying content where rights are unclear.

### PubMed E-Utilities

NCBI documents a default rate limit of three requests per second, with up to ten requests per second when an API key is used. It also recommends identifying the software and contact details for automated clients and using batching/history for large jobs.

Implement client-side throttling, exponential backoff on rate limits, a descriptive User-Agent/contact configuration, and caching. Do not let every user request trigger independent calls to NCBI.

### ClinicalTrials.gov

Use the modern REST API v2. Its data are refreshed on weekdays; the API exposes a data timestamp so the connector can record when its data snapshot was current. The API migration guide explains that the modern endpoint and legacy schemas differ significantly.

The first useful integrity-oriented use case is comparing a publication's reported outcomes with public registered protocol/result records when a reliable trial identifier match exists. Treat discrepancies as candidates for methodological review, not proof of selective reporting or misconduct.

### ORCID

Use public ORCID records as an author-supplied identifier, not as proof of the truth or quality of someone's research. Use the public API's OAuth flow and respect visibility settings. Do not claim that a missing ORCID record means a researcher is fictitious or unqualified.

## 3. Licensing and access model

Each imported object must carry field-level or record-level rights metadata where practical:

- Provider and source record ID.
- Content type (metadata, abstract, full text, figure, table, supplement, dataset).
- License identifier and license URL.
- Access classification (public metadata, open access with license, restricted, unknown).
- Attribution requirements.
- Redistribution and text/data-mining permissions where specified.
- Retrieval timestamp and original source URL.

Do not assume that "free to read", "available on a website", or "indexed in PubMed Central" means the content can be republished. For uncertain rights, store identifiers, factual metadata, and links; do not store or expose copied full text, figures, or tables.

Do not upload third-party PDFs or datasets into Git. Any future document-processing service must have an explicit permitted-use check, quarantine, and deletion policy.

## 4. Connector engineering pattern

The following describes the intended connector lifecycle. It is not a claim that every stage has been implemented.

### Current Crossref implementation

The current DOI connector:

- accepts normalized DOI identifiers and resolves them through a fixed HTTPS Crossref endpoint;
- uses a bounded request timeout and disables redirects;
- checks that the returned DOI matches the requested DOI;
- maps an allowlisted subset of bibliographic fields into a normalized snapshot;
- records a SHA-256 hash of that normalized snapshot, the retrieval time and the provider-indexed timestamp when supplied;
- captures provider-reported DOI update relationships as metadata, not as a verified editorial status or scientific conclusion;
- appends a source-version event when the current normalized snapshot changes, while leaving previous application-level snapshots available;
- excludes raw provider responses, abstracts, full text, figures and tables from storage.

A provider-supplied license URL is retained as metadata only. The current implementation does not verify the license, establish redistribution rights, retain the raw Crossref response, record a connector software version, or perform automated retry/backoff and rate-limit scheduling. These remain follow-up work.

### Requirements for future connectors

Before a provider is enabled beyond a deterministic development integration, its connector should document and test:

1. **Resolve:** accepted identifiers and query forms, normalization rules, candidate matching and ambiguity handling.
2. **Fetch:** fixed provider endpoints, bounded timeouts, rate limits, contact/User-Agent requirements and safe redirect policy.
3. **Normalize:** explicit allowlisted fields, schema validation and field-level provenance.
4. **Version:** normalized snapshot hash, retrieval timestamp, provider update timestamp where available, connector name/version and a documented change policy. Raw response retention is a separate decision requiring a storage, privacy and rights justification.
5. **Relate:** source versions, corrections, expressions of concern, retractions and citations using provider identifiers without inventing relationships.
6. **Rights-check:** assess the exact content type and source version before persistence or excerpt display. A license URL by itself is not a rights decision.
7. **Refresh:** idempotent refresh, bounded retry/backoff, stale-data handling and concurrency-safe version creation.
8. **Audit:** structured provider errors and refresh outcomes without logging credentials, unnecessary personal data or copied restricted content.

A connector failure must not silently erase a previously stored record. A missing result from one provider must not be reported as proof that no publication exists. Provider metadata relationships must remain distinct from claim assessment and misconduct findings.

## 5. Initial integration sequence

1. Crossref for DOI resolution, publication metadata, and update/retraction relations.
2. OpenAlex for discovery and author/work relationships.
3. Europe PMC for biomedical search, reference/citation data, annotations, and license-eligible full text.
4. PubMed E-Utilities as a complementary biomedical metadata source with strict rate control.
5. ClinicalTrials.gov when the pilot requires registered protocol and outcome comparisons.
6. ORCID public identifiers for author disambiguation where available.

Build connectors behind provider interfaces, but do not implement every connector before the first claim investigation can be completed.

## 6. Official provider documentation

Use these official references as the connector implementation contracts and re-check them before implementation because provider APIs and terms can change:

- [Crossref REST API](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) and [Crossref metadata licensing](https://www.crossref.org/documentation/retrieve-metadata/rest-api/rest-api-metadata-license-information/).
- [Crossref Retraction Watch integration](https://www.crossref.org/documentation/retrieve-metadata/retraction-watch/).
- [OpenAlex pricing and data license](https://help.openalex.org/access/pricing/).
- [Europe PMC REST web service](https://dev.europepmc.org/RestfulWebService).
- [NCBI E-Utilities usage guidelines and API key](https://eutilities.github.io/site/API_Key/usageandkey/).
- [PMC OAI-PMH API and permitted full-text retrieval](https://pmc.ncbi.nlm.nih.gov/tools/oai/).
- [ClinicalTrials.gov API v2](https://clinicaltrials.gov/data-api/about-api).
- [ORCID Public API](https://info.orcid.org/what-is-orcid/services/public-api/) and [public-data OAuth tutorial](https://info.orcid.org/documentation/api-tutorials/api-tutorial-read-data-on-a-record/).
