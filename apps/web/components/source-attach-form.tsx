"use client";

import { type FormEvent, useState } from "react";
import { useRouter } from "next/navigation";

type Props = {
  investigationId: string;
};

export function SourceAttachForm({ investigationId }: Props) {
  const router = useRouter();
  const [doi, setDoi] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setSuccess(false);

    try {
      const response = await fetch(
        "/api/v1/investigations/" + investigationId + "/sources",
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ doi: doi.trim() }),
        },
      );
      const result = await response.json();
      if (!response.ok) {
        throw new Error(result.detail ?? "The source could not be resolved.");
      }
      setDoi("");
      setSuccess(true);
      router.refresh();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "The source could not be resolved.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit}>
      <div className="field">
        <label htmlFor="attach-doi">Add another DOI</label>
        <input
          id="attach-doi"
          value={doi}
          onChange={(event) => setDoi(event.target.value)}
          maxLength={255}
          required
          placeholder="10.xxxx/example"
        />
      </div>
      <button className="primary-button" type="submit" disabled={busy}>
        {busy ? "Resolving source…" : "Resolve and attach source"}
      </button>
      {success ? <p className="helper" role="status">Source metadata attached. Its relationship remains unassessed.</p> : null}
      {error ? <p className="error-message" role="alert">{error}</p> : null}
    </form>
  );
}
