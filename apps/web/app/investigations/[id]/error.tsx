"use client";

type Props = {
  error: Error & { digest?: string };
  reset: () => void;
};

export default function InvestigationError({ reset }: Props) {
  return (
    <main className="page-main">
      <p className="eyebrow">Investigation temporarily unavailable</p>
      <h1 className="page-heading">We could not load this investigation.</h1>
      <p className="page-subtitle">
        The service may be restarting or temporarily unavailable. This does not mean
        the investigation is missing, and no evidence assessment has been changed.
      </p>
      <button className="primary-button" type="button" onClick={reset}>
        Try again
      </button>
      <p className="helper">
        <a href="/">Return to the investigation start page</a>
      </p>
    </main>
  );
}
