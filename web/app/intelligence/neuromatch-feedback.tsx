"use client";

import { useState } from "react";

type FeedbackValue = "relevant" | "not_relevant";

export default function NeuroMatchFeedback({ slug }: { slug: string }) {
  const [value, setValue] = useState<FeedbackValue | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function submit(feedback: FeedbackValue) {
    setBusy(true);
    setError("");
    try {
      const response = await fetch("/api/v1/intelligence/neuromatch/feedback", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ slug, feedback }),
      });
      if (!response.ok) throw new Error("Não foi possível guardar a avaliação.");
      setValue(feedback);
    } catch {
      setError("A avaliação não foi guardada. Tente novamente.");
    } finally {
      setBusy(false);
    }
  }

  async function clear() {
    setBusy(true);
    setError("");
    try {
      const response = await fetch(
        `/api/v1/intelligence/neuromatch/feedback/${encodeURIComponent(slug)}`,
        { method: "DELETE" },
      );
      if (!response.ok) throw new Error("Não foi possível retirar a avaliação.");
      setValue(null);
    } catch {
      setError("Não foi possível retirar a avaliação. Tente novamente.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="neuromatch-feedback" aria-label="Avaliar recomendação">
      <span>Esta recomendação é relevante para a sua investigação?</span>
      <div>
        <button type="button" className="secondary" disabled={busy || value === "relevant"}
          aria-pressed={value === "relevant"} onClick={() => submit("relevant")}>
          Sim
        </button>
        <button type="button" className="secondary" disabled={busy || value === "not_relevant"}
          aria-pressed={value === "not_relevant"} onClick={() => submit("not_relevant")}>
          Não
        </button>
        {value && <button type="button" className="text-button" disabled={busy} onClick={clear}>
          Retirar avaliação
        </button>}
      </div>
      {value && <small role="status">Avaliação guardada. Obrigado pelo contributo.</small>}
      {error && <small className="error" role="alert">{error}</small>}
    </div>
  );
}
