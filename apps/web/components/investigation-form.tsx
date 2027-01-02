"use client";

import { type FormEvent, useState } from "react";
import { useRouter } from "next/navigation";

type Problem = {
  detail?: string;
  title?: string;
};

export function InvestigationForm() {
  const router = useRouter();
  const [statement, setStatement] = useState("");
  const [claimType, setClaimType] = useState("descriptive");
  const [population, setPopulation] = useState("");
  const [doi, setDoi] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setSubmitting(true);

    try {
      const response = await fetch("/api/v1/investigations", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          claim_statement: statement.trim(),
          claim_type: claimType,
          scope: population.trim() ? { population: population.trim() } : {},
        }),
      });

      const result = await response.json();
      if (!response.ok) {
        const problem = result as Problem;
        throw new Error(problem.detail ?? problem.title ?? "The investigation could not be created.");
      }

      let sourceFailed = false;
      if (doi.trim()) {
        try {
          const sourceResponse = await fetch(
            "/api/v1/investigations/" + result.id + "/sources",
            {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ doi: doi.trim() }),
            },
          );
          sourceFailed = !sourceResponse.ok;
        } catch {
          sourceFailed = true;
        }
      }

      const suffix = sourceFailed ? "?sourceLookup=failed" : "";
      router.push("/investigations/" + result.id + suffix);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "An unexpected error occurred.");
      setSubmitting(false);
    }
  }

  return (
    <section className="form-card" aria-labelledby="new-investigation-title">
      <h2 id="new-investigation-title">Start an investigation</h2>
      <p className="form-intro">
        Create a scoped claim. You can attach a DOI now or add sources later.
      </p>
      <form onSubmit={submit}>
        <div className="field">
          <label htmlFor="claim-statement">Scientific claim or proposition</label>
          <textarea
            id="claim-statement"
            name="claim-statement"
            required
            minLength={12}
            maxLength={2000}
            value={statement}
            onChange={(event) => setStatement(event.target.value)}
            placeholder="Write the claim you want to examine…"
          />
          <small>Describe one proposition. The first assessment will remain unassessed.</small>
        </div>

        <div className="field">
          <label htmlFor="claim-type">Type of claim</label>
          <select
            id="claim-type"
            value={claimType}
            onChange={(event) => setClaimType(event.target.value)}
          >
            <option value="descriptive">Descriptive</option>
            <option value="causal">Causal</option>
            <option value="predictive">Predictive</option>
            <option value="mechanistic">Mechanistic</option>
            <option value="normative">Normative</option>
            <option value="other">Other / not sure</option>
          </select>
        </div>

        <div className="field">
          <label htmlFor="population">Population or context (optional)</label>
          <input
            id="population"
            name="population"
            maxLength={500}
            value={population}
            onChange={(event) => setPopulation(event.target.value)}
            placeholder="For example: adults, in a laboratory model…"
          />
        </div>

        <div className="field">
          <label htmlFor="doi">Add a research DOI (optional)</label>
          <input
            id="doi"
            name="doi"
            maxLength={255}
            value={doi}
            onChange={(event) => setDoi(event.target.value)}
            placeholder="10.xxxx/example or https://doi.org/…"
          />
          <small>Only DOI identifiers and doi.org links are accepted. No arbitrary URL is fetched.</small>
        </div>

        <button className="primary-button" type="submit" disabled={submitting}>
          {submitting ? "Creating investigation…" : "Create investigation"}
          <span aria-hidden="true">→</span>
        </button>
        {error ? <p className="error-message" role="alert">{error}</p> : null}
      </form>
    </section>
  );
}
