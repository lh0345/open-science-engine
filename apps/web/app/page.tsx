import { InvestigationForm } from "@/components/investigation-form";

export default function HomePage() {
  return (
    <>
      <header className="shell topbar">
        <a className="brand" href="/" aria-label="Open Science Engine home">
          <span className="brand-mark" aria-hidden="true">O</span>
          <span>Open Science Engine</span>
        </a>
        <nav className="topnav" aria-label="Main navigation">
          <a href="/" aria-current="page">Investigate</a>
          <a href="#principles">Principles</a>
        </nav>
      </header>

      <main className="shell">
        <section className="hero" aria-labelledby="hero-title">
          <div>
            <p className="eyebrow">Science should be inspectable</p>
            <h1 id="hero-title">Follow a claim back to its evidence.</h1>
            <p className="hero-copy">
              Start with a scientific claim. Find the research behind it. See what
              has and has not been assessed, and keep the sources close to the
              statements they inform.
            </p>
          </div>
          <InvestigationForm />
        </section>

        <section className="section" id="principles" aria-labelledby="principles-title">
          <h2 className="section-heading" id="principles-title">How an investigation begins</h2>
          <div className="principle-grid">
            <article className="principle">
              <strong>01 · Scope the claim</strong>
              <p>Record the proposition and the population or context it concerns. A broad question is not silently turned into a precise finding.</p>
            </article>
            <article className="principle">
              <strong>02 · Attach original sources</strong>
              <p>Resolve a DOI to bibliographic metadata. The platform does not copy an abstract or full text into the repository.</p>
            </article>
            <article className="principle">
              <strong>03 · Keep uncertainty visible</strong>
              <p>A source is not proof. New investigations begin unassessed, and a source link does not imply support or contradiction.</p>
            </article>
          </div>
        </section>
      </main>

      <footer className="shell footer">
        Open Science Engine · Early development · Source metadata is not an evidence verdict.
      </footer>
    </>
  );
}
