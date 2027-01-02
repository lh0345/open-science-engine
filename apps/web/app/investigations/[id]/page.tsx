import { notFound } from "next/navigation";
import { SourceAttachForm } from "@/components/source-attach-form";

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
};

type EvidenceLink = {
  id: string;
  relationship_type: "supports" | "contradicts" | "qualifies" | "unclear";
  rationale: string | null;
  exact_source_location: string | null;
  source: SourceRecord;
};

type Investigation = {
  id: string;
  claim_statement: string;
  claim_type: string;
  scope: Record<string, string>;
  assessment_state: "not_assessed";
  created_at: string;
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
