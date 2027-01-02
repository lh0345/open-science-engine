import { notFound } from "next/navigation";
import { SourceAttachForm } from "@/components/source-attach-form";

type SourceUpdateRelation = {
  relationship_type: string;
  update_type?: string;
  doi: string;
  label?: string;
};

type SourceMetadataSnapshot = {
  provider: string;
  doi: string;
  title: string;
  authors: { given?: string; family?: string }[];
  published_year: number | null;
  publisher: string | null;
  container_title: string | null;
  source_url: string | null;
  license_url: string | null;
  provider_indexed_at: string | null;
  update_relations: SourceUpdateRelation[];
  content_policy: {
    abstract?: string;
    full_text?: string;
    figures?: string;
    tables?: string;
  };
};

type SourceRightsAssessment = {
  id: string;
  source_record_version_id: string;
  content_type: string;
  access_classification: string;
  license_identifier: string | null;
  license_url: string | null;
  verification_url: string | null;
  storage_allowed: boolean | null;
  display_allowed: boolean | null;
  text_mining_allowed: boolean | null;
  redistribution_allowed: boolean | null;
  review_status: string;
  review_basis: string | null;
  verified_at: string | null;
  recorded_at: string;
};

type SourcePassageLocator = {
  page_number?: number;
  section?: string;
  subsection?: string;
  paragraph_number?: number;
  table_id?: string;
  figure_id?: string;
  supplement_id?: string;
  element_id?: string;
  fragment?: string;
  offset_start?: number;
  offset_end?: number;
  offset_unit?: "unicode_codepoint" | "utf8_byte";
  offset_basis_sha256?: string;
  row_label?: string;
  column_label?: string;
  dataset_record_id?: string;
  timestamp?: string;
};

type SourcePassage = {
  id: string;
  source_record_version_id: string;
  locator_status: "located" | "unavailable" | "unverified";
  locator_type: string | null;
  locator: SourcePassageLocator | null;
  passage_fingerprint_sha256: string;
  stable_url: string | null;
  status_note: string | null;
  content_sha256: string | null;
  excerpt_text: string | null;
  excerpt_sha256: string | null;
  rights_assessment_id: string | null;
  rights_assessment: SourceRightsAssessment | null;
  extractor_name: string;
  extractor_version: string | null;
  extractor_configuration: Record<string, unknown>;
  extracted_at: string | null;
  recorded_at: string;
};

type SourceRecordVersion = {
  id: string;
  version_sha256: string;
  metadata_snapshot: SourceMetadataSnapshot;
  provider_indexed_at: string | null;
  retrieved_at: string;
  rights_assessments: SourceRightsAssessment[];
};

type SourceRecord = {
  id: string;
  doi: string;
  title: string;
  authors: { given?: string; family?: string }[];
  published_year: number | null;
  publisher: string | null;
  container_title: string | null;
  source_url: string | null;
  license_url: string | null;
  metadata_sha256: string;
  retrieved_at: string;
  versions: SourceRecordVersion[];
};

type EvidenceLink = {
  id: string;
  relationship_type: "supports" | "contradicts" | "qualifies" | "unclear";
  rationale: string | null;
  exact_source_location: string | null;
  created_at: string;
  source: SourceRecord;
  passages: SourcePassage[];
};

type Investigation = {
  id: string;
  claim_statement: string;
  claim_type: string;
  scope: Record<string, string>;
  assessment_state: "not_assessed";
  created_at: string;
  updated_at: string;
  evidence_links: EvidenceLink[];
};

type Props = {
  params: Promise<{ id: string }>;
  searchParams: Promise<{ sourceLookup?: string }>;
};

function authorSummary(authors: SourceRecord["authors"]): string {
  if (!authors.length) return "Author details not supplied";
  const names = authors.slice(0, 3).map((author) =>
    [author.given, author.family].filter(Boolean).join(" "),
  );
  return names.join(", ") + (authors.length > 3 ? " et al." : "");
}

function formatTimestamp(value: string): string {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toISOString();
}

function permissionLabel(value: boolean | null): string {
  if (value === true) return "Permitted";
  if (value === false) return "Not permitted";
  return "Not assessed";
}

function SourcePassagePanel({
  passages,
  versions,
}: {
  passages: SourcePassage[];
  versions: SourceRecordVersion[];
}) {
  if (!passages.length) {
    return <p className="helper">No exact source passage locator has been recorded yet.</p>;
  }

  return (
    <div className="passage-panel">
      <h4>Source passage provenance</h4>
      <ol className="passage-list">
        {passages.map((passage) => {
          const locator = passage.locator;
          const version = versions.find(
            (candidate) => candidate.id === passage.source_record_version_id,
          );
          const rights = passage.rights_assessment;
          const isExcerptDisplayable =
            passage.excerpt_text !== null &&
            rights?.review_status === "verified" &&
            rights.storage_allowed === true &&
            rights.display_allowed === true &&
            rights.redistribution_allowed === true;
          const locationParts = locator
            ? [
                locator.page_number !== undefined ? "Page " + locator.page_number : null,
                locator.section ? "Section " + locator.section : null,
                locator.subsection ? "Subsection " + locator.subsection : null,
                locator.paragraph_number !== undefined
                  ? "Paragraph " + locator.paragraph_number
                  : null,
                locator.table_id ? "Table " + locator.table_id : null,
                locator.figure_id ? "Figure " + locator.figure_id : null,
                locator.supplement_id ? "Supplement " + locator.supplement_id : null,
                locator.element_id ? "Element " + locator.element_id : null,
                locator.fragment ? "Fragment " + locator.fragment : null,
                locator.dataset_record_id ? "Dataset record " + locator.dataset_record_id : null,
                locator.row_label ? "Row " + locator.row_label : null,
                locator.column_label ? "Column " + locator.column_label : null,
                locator.timestamp ? "Timestamp " + locator.timestamp : null,
                locator.offset_start !== undefined && locator.offset_end !== undefined
                  ? "Offsets " +
                    locator.offset_start +
                    "–" +
                    locator.offset_end +
                    " (" +
                    (locator.offset_unit ?? "unit not specified") +
                    ")"
                  : null,
              ].filter((part): part is string => Boolean(part))
            : [];
          const statusLabel =
            passage.locator_status === "located"
              ? "Located"
              : passage.locator_status === "unavailable"
                ? "Locator unavailable"
                : "Locator unverified";

          return (
            <li key={passage.id} className="passage-item">
              <div className="passage-heading">
                <strong>{statusLabel}</strong>
                <span className="helper">
                  {passage.locator_type ? passage.locator_type.replaceAll("_", " ") : "Location"}
                </span>
              </div>
              {locationParts.length ? (
                <p className="passage-location">{locationParts.join(" · ")}</p>
              ) : (
                <p className="helper">No structured location is available.</p>
              )}
              {passage.status_note ? <p className="helper">{passage.status_note}</p> : null}
              {passage.stable_url ? (
                <p className="helper">
                  <a href={passage.stable_url} target="_blank" rel="noopener noreferrer">
                    Open exact source location
                  </a>
                </p>
              ) : (
                <p className="helper">No stable passage URL is supplied.</p>
              )}
              <p className="helper">
                Source version: {version ? version.version_sha256.slice(0, 12) + "…" : "Version " + passage.source_record_version_id}
                {" · "}Passage fingerprint: {passage.passage_fingerprint_sha256.slice(0, 12)}…
                {" · "}Version retrieved: {version ? formatTimestamp(version.retrieved_at) : "timestamp unavailable"}
              </p>
              {passage.content_sha256 ? (
                <p className="helper">Content basis SHA-256: {passage.content_sha256}</p>
              ) : null}
              <p className="helper">
                Recorded parser: {passage.extractor_name}
                {passage.extractor_version ? " · " + passage.extractor_version : ""}
                {passage.extracted_at ? " · Extracted " + formatTimestamp(passage.extracted_at) : ""}
              </p>
              {rights ? (
                <div className="rights-summary">
                  <strong>Rights assessment: {rights.review_status.replaceAll("_", " ")}</strong>
                  <p className="helper">
                    Content type: {rights.content_type.replaceAll("_", " ")}
                    {" · "}Access: {rights.access_classification.replaceAll("_", " ")}
                    {rights.license_identifier ? " · License: " + rights.license_identifier : ""}
                  </p>
                  <ul className="rights-permissions">
                    <li>Storage: {permissionLabel(rights.storage_allowed)}</li>
                    <li>Display: {permissionLabel(rights.display_allowed)}</li>
                    <li>Text mining: {permissionLabel(rights.text_mining_allowed)}</li>
                    <li>Redistribution: {permissionLabel(rights.redistribution_allowed)}</li>
                  </ul>
                  {rights.verification_url ? (
                    <p className="helper">
                      Verification source:{" "}
                      <a href={rights.verification_url} target="_blank" rel="noopener noreferrer">
                        Inspect rights basis
                      </a>
                    </p>
                  ) : null}
                  {rights.verified_at ? (
                    <p className="helper">Recorded as verified {formatTimestamp(rights.verified_at)}</p>
                  ) : null}
                  {rights.review_basis ? <p className="helper">{rights.review_basis}</p> : null}
                  <p className="helper">
                    This is a recorded source-specific rights assessment, not legal advice or a
                    general license for other content versions.
                  </p>
                </div>
              ) : (
                <p className="rights-warning">
                  No rights assessment is recorded. A license URL supplied by a metadata provider
                  does not by itself establish permission to store or display source content.
                </p>
              )}
              {isExcerptDisplayable ? (
                <blockquote className="passage-excerpt">
                  <p>{passage.excerpt_text}</p>
                  <footer>Stored under the version-specific rights assessment shown above.</footer>
                </blockquote>
              ) : passage.excerpt_text ? (
                <p className="rights-warning">
                  Excerpt withheld because the returned rights record does not authorize storage,
                  display and redistribution.
                </p>
              ) : (
                <p className="helper">No excerpt text is stored for this passage.</p>
              )}
            </li>
          );
        })}
      </ol>
    </div>
  );
}

function SourceVersionHistory({ source }: { source: SourceRecord }) {
  const versions = source.versions ?? [];

  return (
    <details className="version-history">
      <summary>
        Source metadata history ({versions.length} {versions.length === 1 ? "version" : "versions"})
      </summary>
      {versions.length ? (
        <ol className="version-list">
          {versions.map((version, index) => {
            const snapshot = version.metadata_snapshot;
            const updateRelations = snapshot.update_relations ?? [];
            return (
              <li key={version.id} className="version-item">
                <div className="version-heading">
                  <strong>{index === 0 ? "Latest recorded metadata" : "Earlier metadata snapshot"}</strong>
                  <span className="helper">SHA-256 · {version.version_sha256.slice(0, 12)}…</span>
                </div>
                <p className="version-title">{snapshot.title}</p>
                <p className="helper">{authorSummary(snapshot.authors ?? [])}</p>
                <p className="helper">
                  {snapshot.published_year ?? "Publication year not supplied"}
                  {snapshot.container_title ? " · " + snapshot.container_title : ""}
                </p>
                {snapshot.publisher ? (
                  <p className="helper">Publisher: {snapshot.publisher}</p>
                ) : null}
                {snapshot.source_url ? (
                  <p className="helper">
                    <a href={snapshot.source_url} target="_blank" rel="noopener noreferrer">
                      Provider record
                    </a>
                  </p>
                ) : null}
                {version.rights_assessments?.length ? (
                  <div className="version-rights">
                    <strong>Recorded rights assessments</strong>
                    <ul>
                      {version.rights_assessments.map((rights) => (
                        <li key={rights.id}>
                          {rights.content_type.replaceAll("_", " ")} ·{" "}
                          {rights.access_classification.replaceAll("_", " ")} ·{" "}
                          {rights.review_status.replaceAll("_", " ")}
                        </li>
                      ))}
                    </ul>
                  </div>
                ) : (
                  <p className="rights-warning">
                    No source-specific rights assessment is recorded for this version. A provider
                    license URL is metadata only and does not establish permission.
                  </p>
                )}
                {snapshot.license_url ? (
                  <p className="helper">
                    License URL supplied by provider (not a rights decision):{" "}
                    <a href={snapshot.license_url} target="_blank" rel="noopener noreferrer">
                      View license metadata
                    </a>
                  </p>
                ) : null}
                <p className="helper">
                  Retrieved{" "}
                  <time dateTime={version.retrieved_at}>
                    {formatTimestamp(version.retrieved_at)}
                  </time>
                </p>
                {version.provider_indexed_at ? (
                  <p className="helper">
                    Provider indexed{" "}
                    <time dateTime={version.provider_indexed_at}>
                      {formatTimestamp(version.provider_indexed_at)}
                    </time>
                  </p>
                ) : null}
                {updateRelations.length ? (
                  <div className="version-relations">
                    <p className="helper">
                      Provider-reported update relationships:
                    </p>
                    <ul>
                      {updateRelations.map((relation, relationIndex) => (
                        <li key={relation.relationship_type + relation.doi + relationIndex}>
                          <span>
                            {relation.update_type ?? relation.relationship_type}
                            {relation.label ? ": " + relation.label : ""}
                          </span>
                          {" · "}
                          <a
                            href={"https://doi.org/" + relation.doi}
                            target="_blank"
                            rel="noopener noreferrer"
                          >
                            {relation.doi}
                          </a>
                        </li>
                      ))}
                    </ul>
                    <p className="helper">
                      These are provider metadata links to related notices. They are
                      not an independent review, a misconduct finding, or an assessment
                      of this investigation&apos;s claim.
                    </p>
                  </div>
                ) : (
                  <p className="helper">No update relationships were supplied in this snapshot.</p>
                )}
                <p className="helper">
                  Abstract and full-text content are not stored in this source snapshot.
                </p>
              </li>
            );
          })}
        </ol>
      ) : (
        <p className="helper">No version history is available for this source record.</p>
      )}
    </details>
  );
}

export default async function InvestigationPage({ params, searchParams }: Props) {
  const { id } = await params;
  const query = await searchParams;
  const apiOrigin = process.env.API_INTERNAL_URL ?? "http://127.0.0.1:8000";
  let response: Response;

  try {
    response = await fetch(apiOrigin + "/api/v1/investigations/" + encodeURIComponent(id), {
      cache: "no-store",
    });
  } catch {
    throw new Error("The investigation service is unavailable. Check that the API is running and try again.");
  }

  if (response.status === 404) notFound();
  if (!response.ok) {
    throw new Error("The investigation could not be loaded. The API returned an unexpected response.");
  }
  const investigation = (await response.json()) as Investigation;

  return (
    <>
      <header className="shell topbar">
        <a className="brand" href="/" aria-label="Open Science Engine home">
          <span className="brand-mark" aria-hidden="true">O</span>
          <span>Open Science Engine</span>
        </a>
        <nav className="topnav" aria-label="Main navigation">
          <a href="/" aria-current="page">Investigate</a>
          <a href="/#principles">Principles</a>
        </nav>
      </header>

      <main className="page-main">
        <p className="eyebrow">Scientific investigation</p>
        <h1 className="page-heading">{investigation.claim_statement}</h1>
        <p className="page-subtitle">
          Claim type: {investigation.claim_type}
          {investigation.scope.population ? " · Population/context: " + investigation.scope.population : ""}
        </p>

        <div className="status-row">
          <span className="status-pill">Not yet assessed</span>
          <span className="status-note">A new claim has no evidence verdict.</span>
        </div>

        {query.sourceLookup === "failed" ? (
          <div className="notice" role="status">
            The investigation was saved, but the first source lookup did not complete.
            You can retry the DOI below. No evidence assessment was created.
          </div>
        ) : null}

        <section className="content-card" aria-labelledby="evidence-heading">
          <h2 id="evidence-heading">Sources and evidence links</h2>
          {investigation.evidence_links.length ? (
            <div>
              {investigation.evidence_links.map((link) => (
                <article key={link.id} className="content-card">
                  <span className="relationship">Relationship: {link.relationship_type}</span>
                  <h3 className="source-title">{link.source.title}</h3>
                  <p className="page-subtitle">{authorSummary(link.source.authors)}</p>
                  <div className="source-meta">
                    <span>{link.source.container_title ?? "Publication venue not supplied"}</span>
                    {link.source.published_year ? <span>{link.source.published_year}</span> : null}
                    <span>DOI: {link.source.doi}</span>
                  </div>
                  <p className="helper">
                    This source is linked for inspection only. Its relationship to the claim
                    has not been assessed; no support or contradiction is inferred.
                  </p>
                  <p className="helper">
                    Legacy location field: {link.exact_source_location ?? "Not recorded"}.
                  </p>
                  <SourcePassagePanel
                    passages={link.passages ?? []}
                    versions={link.source.versions ?? []}
                  />
                  <p className="helper">
                    {link.source.source_url ? (
                      <a href={link.source.source_url} target="_blank" rel="noopener noreferrer">
                        Open publisher record
                      </a>
                    ) : "Publisher link not supplied"}
                    {link.source.license_url ? (
                      <> · <a href={link.source.license_url} target="_blank" rel="noopener noreferrer">License metadata</a></>
                    ) : null}
                  </p>
                  <SourceVersionHistory source={link.source} />
                </article>
              ))}
            </div>
          ) : (
            <div className="empty-state">
              No source records are attached yet. Add a DOI to retrieve bibliographic metadata.
              An empty source list is not evidence that no research exists.
            </div>
          )}
        </section>

        <section className="content-card" aria-labelledby="add-source-heading">
          <h2 id="add-source-heading">Add a source</h2>
          <p className="page-subtitle">
            DOI lookup retrieves metadata from Crossref. It does not retrieve the article
            abstract or full text, and it does not assess the evidence.
          </p>
          <SourceAttachForm investigationId={investigation.id} />
        </section>

        <section className="content-card" aria-labelledby="limits-heading">
          <h2 id="limits-heading">What this investigation does not say</h2>
          <ul>
            <li>A linked publication does not automatically support the claim.</li>
            <li>No automated integrity or misconduct judgement has been made.</li>
            <li>No exact source passage has been identified unless a location is displayed.</li>
            <li>The current assessment remains not assessed until evidence is reviewed.</li>
          </ul>
        </section>
      </main>

      <footer className="shell footer">
        Investigation ID: {investigation.id} · Evidence is not inferred from citation alone.
      </footer>
    </>
  );
}
