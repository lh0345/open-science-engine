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

type SourceRecordVersion = {
  id: string;
  version_sha256: string;
  metadata_snapshot: SourceMetadataSnapshot;
  provider_indexed_at: string | null;
  retrieved_at: string;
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
};

type AssessmentState =
  | "not_assessed"
  | "evidence_supports"
  | "mixed_evidence"
  | "insufficient_evidence"
  | "evidence_contradicts";

type Investigation = {
  id: string;
  claim_statement: string;
  claim_type: string;
  scope: Record<string, string>;
  assessment_state: AssessmentState;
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

function assessmentLabel(state: AssessmentState): string {
  const labels: Record<AssessmentState, string> = {
    not_assessed: "Not yet assessed",
    evidence_supports: "Evidence supports",
    mixed_evidence: "Mixed evidence",
    insufficient_evidence: "Insufficient evidence",
    evidence_contradicts: "Evidence contradicts",
  };
  return labels[state];
}

function assessmentNote(state: AssessmentState): string {
  const notes: Record<AssessmentState, string> = {
    not_assessed: "No evidence verdict has been made.",
    evidence_supports: "Reviewed evidence supports this scoped claim; inspect the sources and limitations.",
    mixed_evidence: "The reviewed evidence does not point in one direction.",
    insufficient_evidence: "The reviewed evidence is not sufficient to assess this claim.",
    evidence_contradicts: "Reviewed evidence contradicts this scoped claim; inspect the sources and scope.",
  };
  return notes[state];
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

        <div className="status-row" aria-label="Investigation assessment">
          <span className="status-pill">{assessmentLabel(investigation.assessment_state)}</span>
          <span className="status-note">{assessmentNote(investigation.assessment_state)}</span>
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
                    Exact passage location: {link.exact_source_location ?? "Not recorded yet"}.
                  </p>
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
