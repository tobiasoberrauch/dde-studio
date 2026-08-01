import { useEffect, useMemo, useState } from "react";
import { ContractValue, PILLARS, defaultContract } from "./model/fields";
import { fromText, validate } from "./lib/contract";
import { PillarSection } from "./components/PillarSection";
import { YamlPreview } from "./components/YamlPreview";
import { RegistryPanel } from "./components/RegistryPanel";
import { AiBar } from "./components/AiBar";
import { RegistryMeta, draftContract } from "./lib/registry";

function starterContract(): ContractValue {
  const c = defaultContract();
  Object.assign(c, {
    id: "report.publish",
    title: "Bericht freigeben & veröffentlichen",
    description:
      "Gibt eine geprüfte Berichtsversion (0 FAIL) im Vier-Augen-Prinzip frei und veröffentlicht sie unveränderlich.",
    category: "PUBLICATION",
    returns: "{ status, version, channel, approved_by, emitted[] }",
    owner: "Vorstand / Investor Relations",
    bounded_context: "Report Publication",
    decision: "expert",
    knowledge_sources: ["data/silver/validation_report.md (0 FAIL)", "HGB §37v"],
    human_in_the_loop: ["Freigabe durch den Vorstand", "Vier-Augen-Prinzip: Ersteller ≠ Freigebender"],
    invariants: [
      "Nach der Freigabe wird kein Zahlenwert mehr verändert (PTDS)",
      "Veröffentlichung erfolgt nie automatisch — nur nach expliziter menschlicher Freigabe",
    ],
    emits: ["ReportApproved", "ReportPublished", "AuditTrailSealed"],
    status_transitions: ["in_review -> approved", "approved -> published"],
    permission: "report:publish",
    roles: ["board", "publisher"],
    privacy: ["financial", "market_sensitive"],
    audit: true,
    channels: ["rest", "worker"],
    idempotent: false,
    params: [
      { name: "version_id", type: "string", required: true, description: "Zu veröffentlichende Version", default: null, enum: [] },
      { name: "approver", type: "string", required: true, description: "Freigebende Person (Rolle board)", default: null, enum: [] },
      { name: "channel", type: "enum", required: false, description: "Veröffentlichungskanal", default: "internal", enum: ["internal", "public"] },
    ],
  });
  return c;
}

type Theme = "light" | "dark";

export default function App() {
  const [value, setValue] = useState<ContractValue>(starterContract);
  const [unknownKeys, setUnknownKeys] = useState<string[]>([]);
  const [parseError, setParseError] = useState<string | null>(null);
  const [registryOpen, setRegistryOpen] = useState(false);
  const [workerUrl, setWorkerUrl] = useState(
    () =>
      localStorage.getItem("dde-worker") ||
      (import.meta.env.VITE_WORKER_URL as string | undefined) ||
      "http://localhost:7040",
  );
  const [aiBusy, setAiBusy] = useState(false);
  const [aiError, setAiError] = useState<string | null>(null);
  const [theme, setTheme] = useState<Theme>(
    () => (localStorage.getItem("dde-theme") as Theme) || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"),
  );

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("dde-theme", theme);
  }, [theme]);

  const setField = (name: string, v: unknown) => {
    setValue((prev) => ({ ...prev, [name]: v }));
    setParseError(null);
  };
  const setParams = (params: ContractValue["params"]) => setValue((prev) => ({ ...prev, params }));

  const load = (text: string) => {
    try {
      const { value: v, unknownKeys: uk } = fromText(text);
      setValue(v);
      setUnknownKeys(uk);
      setParseError(null);
    } catch (err) {
      setParseError(err instanceof Error ? err.message : "Konnte Contract nicht lesen.");
    }
  };

  const reset = () => {
    setValue(defaultContract());
    setUnknownKeys([]);
    setParseError(null);
  };

  const loadFromRegistry = (meta: RegistryMeta) => {
    load(JSON.stringify(meta));
    setRegistryOpen(false);
  };
  const setWorker = (url: string) => {
    setWorkerUrl(url);
    localStorage.setItem("dde-worker", url);
  };

  const draft = async (prompt: string) => {
    setAiBusy(true);
    setAiError(null);
    try {
      const meta = await draftContract(workerUrl, prompt, value.bounded_context as string);
      load(JSON.stringify(meta));
    } catch (err) {
      setAiError(err instanceof Error ? err.message : "Entwurf fehlgeschlagen");
    } finally {
      setAiBusy(false);
    }
  };

  const validation = useMemo(() => {
    const base = validate(value, unknownKeys);
    return parseError ? { errors: [parseError, ...base.errors], warnings: base.warnings } : base;
  }, [value, unknownKeys, parseError]);

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <span className="brand-mark">DDE</span>
          <span className="brand-name">Studio</span>
          <span className="brand-sub">· Capability Contract Editor</span>
        </div>
        <div className="topbar-spacer" />
        <button className="btn" onClick={() => setRegistryOpen(true)} title="Registry eines laufenden Workers durchsuchen">⌕ Registry</button>
        <button className="btn" onClick={() => setValue(starterContract())}>Beispiel</button>
        <button className="btn" onClick={reset}>Neu</button>
        <button className="btn" onClick={() => setTheme(theme === "dark" ? "light" : "dark")} title="Theme wechseln">
          {theme === "dark" ? "☀" : "☾"}
        </button>
      </header>

      <div className="workspace">
        <main className="form-col">
          <div className="intro">
            <h1>Fähigkeit als Vertrag definieren</h1>
            <p>
              Fülle das Formular — kein YAML von Hand. Rechts entsteht live der gültige CapabilityContract
              (JSON/YAML) für Domain-Driven Functions. Bestehenden Vertrag laden, bearbeiten, exportieren.
            </p>
          </div>
          <AiBar busy={aiBusy} error={aiError} onDraft={draft} />
          {PILLARS.map((p) => (
            <PillarSection
              key={p.id}
              pillar={p}
              value={value}
              onField={setField}
              onParams={setParams}
              defaultOpen={p.id === "identity" || p.id === "ddi" || p.id === "ddf"}
            />
          ))}
        </main>

        <YamlPreview value={value} validation={validation} onLoad={load} />
      </div>

      <RegistryPanel
        open={registryOpen}
        workerUrl={workerUrl}
        onWorkerUrl={setWorker}
        onClose={() => setRegistryOpen(false)}
        onSelect={loadFromRegistry}
      />
    </div>
  );
}
