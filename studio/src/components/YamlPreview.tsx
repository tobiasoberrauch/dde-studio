import { useMemo, useRef, useState } from "react";
import { ContractValue } from "../model/fields";
import { toJson, toYaml, Validation } from "../lib/contract";

interface Props {
  value: ContractValue;
  validation: Validation;
  onLoad: (text: string) => void;
}

export function YamlPreview({ value, validation, onLoad }: Props) {
  const [tab, setTab] = useState<"yaml" | "json">("yaml");
  const [copied, setCopied] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);

  const yamlText = useMemo(() => toYaml(value), [value]);
  const jsonText = useMemo(() => toJson(value), [value]);
  const text = tab === "yaml" ? yamlText : jsonText;
  const id = (value.id as string) || "contract";

  const copy = async () => {
    await navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 1200);
  };

  const download = () => {
    const ext = tab === "yaml" ? "contract.yaml" : "contract.json";
    const blob = new Blob([text], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${id}.${ext}`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const openFile = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    file.text().then(onLoad);
    e.target.value = "";
  };

  const { errors, warnings } = validation;
  const valid = errors.length === 0;

  return (
    <aside className="preview-col">
      <div className="preview-tabs">
        <button className="tab" data-active={tab === "yaml"} onClick={() => setTab("yaml")}>YAML</button>
        <button className="tab" data-active={tab === "json"} onClick={() => setTab("json")}>JSON</button>
        <div className="preview-actions">
          <button className="btn" onClick={() => fileRef.current?.click()} title="Contract-Datei laden">↥ Laden</button>
          <button className="btn" onClick={copy}>{copied ? "✓ Kopiert" : "⧉ Kopieren"}</button>
          <button className="btn primary" onClick={download}>↓ Export</button>
          <input ref={fileRef} type="file" accept=".yaml,.yml,.json,.txt" className="file-input" onChange={openFile} />
        </div>
      </div>

      <div className="code-wrap">
        <pre className="code">{tab === "yaml" ? highlightYaml(yamlText) : text}</pre>
      </div>

      <div className="status">
        {valid && warnings.length === 0 && (
          <div className="status-line ok"><span className="dot" />Gültiger Contract — bereit zum Export.</div>
        )}
        {errors.map((e, i) => (
          <div className="status-line err" key={`e${i}`}><span className="dot" />{e}</div>
        ))}
        {warnings.map((w, i) => (
          <div className="status-line warn" key={`w${i}`}><span className="dot" />{w}</div>
        ))}
      </div>
    </aside>
  );
}

// Minimaler YAML-Tint: Kommentare gedämpft, Schlüssel akzentuiert.
function highlightYaml(src: string) {
  return src.split("\n").map((line, i) => {
    const key = `l${i}`;
    if (line.trimStart().startsWith("#")) {
      return <span className="c" key={key}>{line}{"\n"}</span>;
    }
    const m = line.match(/^(\s*(?:- )?)([\w.$-]+)(:)(.*)$/);
    if (m) {
      return (
        <span key={key}>
          {m[1]}
          <span className="k">{m[2]}</span>
          {m[3]}
          {m[4]}
          {"\n"}
        </span>
      );
    }
    return <span key={key}>{line}{"\n"}</span>;
  });
}
