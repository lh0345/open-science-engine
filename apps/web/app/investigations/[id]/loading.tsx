export default function InvestigationLoading() {
  return (
    <main className="page-main" aria-busy="true">
      <p className="eyebrow">Scientific investigation</p>
      <h1 className="page-heading">Loading investigation…</h1>
      <p className="page-subtitle" role="status" aria-live="polite">
        Retrieving the claim and its source records. No assessment is being generated.
      </p>
    </main>
  );
}
