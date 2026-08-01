import { FieldDef } from "../model/fields";

interface FieldProps {
  def: FieldDef;
  value: unknown;
  onChange: (name: string, value: unknown) => void;
}

function Label({ def }: { def: FieldDef }) {
  return (
    <span className="field-label">
      {def.label}
      {def.required && <span className="req-dot" title="Pflichtfeld">*</span>}
    </span>
  );
}

export function Field({ def, value, onChange }: FieldProps) {
  const set = (v: unknown) => onChange(def.name, v);
  const wide = def.type === "text" || def.type === "list";

  return (
    <div className={`field${wide ? " span-2" : ""}`}>
      <Label def={def} />
      {renderControl(def, value, set)}
      {def.help && <span className="field-help">{def.help}</span>}
    </div>
  );
}

function renderControl(def: FieldDef, value: unknown, set: (v: unknown) => void) {
  switch (def.type) {
    case "text":
      return (
        <textarea
          className="control"
          value={String(value ?? "")}
          placeholder={def.placeholder}
          onChange={(e) => set(e.target.value)}
        />
      );
    case "int":
      return (
        <input
          type="number"
          className="control"
          value={Number(value ?? 0)}
          onChange={(e) => set(Number(e.target.value))}
        />
      );
    case "bool":
      return (
        <label className="switch">
          <input type="checkbox" checked={Boolean(value)} onChange={(e) => set(e.target.checked)} />
          <span className="switch-track" />
          <span className="field-help" style={{ marginTop: 0 }}>{value ? "true" : "false"}</span>
        </label>
      );
    case "enum":
      return (
        <select className="control" value={String(value ?? "")} onChange={(e) => set(e.target.value)}>
          {(def.enumValues ?? []).map((opt) => (
            <option key={opt} value={opt}>
              {opt === "" ? "— (keine Angabe)" : opt}
            </option>
          ))}
        </select>
      );
    case "list":
      return <ListField value={(value as string[]) ?? []} onChange={set} placeholder={def.placeholder} />;
    default:
      return (
        <input
          type="text"
          className="control"
          value={String(value ?? "")}
          placeholder={def.placeholder}
          onChange={(e) => set(e.target.value)}
        />
      );
  }
}

function ListField({
  value,
  onChange,
  placeholder,
}: {
  value: string[];
  onChange: (v: string[]) => void;
  placeholder?: string;
}) {
  const update = (i: number, v: string) => onChange(value.map((x, j) => (j === i ? v : x)));
  const remove = (i: number) => onChange(value.filter((_, j) => j !== i));
  const add = () => onChange([...value, ""]);

  return (
    <div className="list-items">
      {value.map((item, i) => (
        <div className="list-row" key={i}>
          <input
            className="control"
            value={item}
            placeholder={placeholder ?? "Eintrag …"}
            onChange={(e) => update(i, e.target.value)}
          />
          <button className="icon-btn danger" onClick={() => remove(i)} title="Entfernen" aria-label="Entfernen">
            ×
          </button>
        </div>
      ))}
      <button className="add-btn" onClick={add}>+ Eintrag</button>
    </div>
  );
}
