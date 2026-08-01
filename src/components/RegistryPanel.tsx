import { useEffect, useMemo, useState } from "react";
import { fetchRegistry, RegistryMeta } from "../lib/registry";

interface Props {
  open: boolean;
  workerUrl: string;
  onWorkerUrl: (url: string) => void;
  onClose: () => void;
  onSelect: (meta: RegistryMeta) => void;
}

const decisionHue: Record<string, number> = {
  deterministic: 175,
  expert: 60,
  ai_assisted: 300,
  ai_forbidden: 25,
};

export function RegistryPanel({ open, workerUrl, onWorkerUrl, onClose, onSelect }: Props) {
  const [url, setUrl] = useState(workerUrl);
  const [items, setItems] = useState<RegistryMeta[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [query, setQuery] = useState("");
  const [tick, setTick] = useState(0);

  useEffect(() => {
    if (!open) return;
    let alive = true;
    setLoading(true);
    setError(null);
    fetchRegistry(url)
      .then((fns) => alive && setItems(fns))
      .catch((e) => alive && setError(e.message))
      .finally(() => alive && setLoading(false));
    return () => {
      alive = false;
    };
  }, [open, url, tick]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    const list = q
      ? items.filter((m) =>
          [m.id, m.category, m.bounded_context, m.decision].some((v) =>
            String(v ?? "").toLowerCase().includes(q),
          ),
        )
      : items;
    return [...list].sort((a, b) => a.id.localeCompare(b.id));
  }, [items, query]);

  if (!open) return null;

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        <header className="modal-head">
          <div>
            <h2>Registry durchsuchen</h2>
            <p className="field-help">
              Lädt die Contracts eines laufenden <code>domaindriven</code>-Workers. Auswahl öffnet sie im Editor.
            </p>
          </div>
          <button className="icon-btn" onClick={onClose} aria-label="Schließen">×</button>
        </header>

        <div className="modal-toolbar">
          <input
            className="control"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder="http://localhost:7040"
            aria-label="Worker-URL"
          />
          <button
            className="btn primary"
            onClick={() => {
              onWorkerUrl(url);
              setTick((n) => n + 1);
            }}
          >
            {loading ? "…" : "Verbinden"}
          </button>
        </div>

        {!error && (
          <input
            className="control modal-search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder={`${items.length} Funktionen — filtern nach id, Kontext, decision …`}
          />
        )}

        <div className="modal-list">
          {loading && <div className="field-help" style={{ padding: "1rem" }}>Verbinde …</div>}
          {error && (
            <div className="status-line err" style={{ padding: "1rem" }}>
              <span className="dot" />
              {error}
            </div>
          )}
          {!loading && !error && filtered.length === 0 && (
            <div className="field-help" style={{ padding: "1rem" }}>Keine Treffer.</div>
          )}
          {filtered.map((m) => (
            <button key={m.id} className="reg-item" onClick={() => onSelect(m)}>
              <span className="reg-id">{m.id}</span>
              <span className="reg-meta">
                {m.decision && (
                  <span
                    className="reg-badge"
                    style={{ ["--pill" as string]: `oklch(60% 0.16 ${decisionHue[m.decision] ?? 265})` }}
                  >
                    {m.decision}
                  </span>
                )}
                {m.bounded_context && <span className="reg-ctx">{m.bounded_context}</span>}
                <span className="reg-cat">{m.category}</span>
              </span>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
