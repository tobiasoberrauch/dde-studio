import { useState } from "react";

interface Props {
  busy: boolean;
  error: string | null;
  onDraft: (prompt: string) => void;
}

const EXAMPLE =
  "Eine Fähigkeit, die eine geprüfte Rechnung im Vier-Augen-Prinzip freigibt und an das ERP übergibt.";

export function AiBar({ busy, error, onDraft }: Props) {
  const [prompt, setPrompt] = useState("");

  const submit = () => {
    const p = prompt.trim();
    if (p && !busy) onDraft(p);
  };

  return (
    <div className="ai-bar">
      <div className="ai-head">
        <span className="ai-spark" aria-hidden>✳</span>
        <span className="ai-title">Aus Beschreibung entwerfen</span>
        <span className="ai-sub">· KI schlägt den Vertrag vor — du prüfst und gibst frei (PTDS)</span>
      </div>
      <div className="ai-row">
        <textarea
          className="control"
          value={prompt}
          placeholder={`Beschreibe die Fähigkeit … z. B. „${EXAMPLE}“`}
          onChange={(e) => setPrompt(e.target.value)}
          onKeyDown={(e) => {
            if ((e.metaKey || e.ctrlKey) && e.key === "Enter") submit();
          }}
        />
        <button className="btn primary" onClick={submit} disabled={busy || !prompt.trim()}>
          {busy ? <span className="spin" /> : "✳"} {busy ? "Entwerfe …" : "Entwerfen"}
        </button>
      </div>
      {error ? (
        <div className="status-line err"><span className="dot" />{error}</div>
      ) : (
        <div className="ai-note">
          ⌘/Ctrl + ↵ zum Entwerfen. Benötigt einen laufenden <code>domaindriven</code>-Worker mit LLM-Zugang.
        </div>
      )}
    </div>
  );
}
