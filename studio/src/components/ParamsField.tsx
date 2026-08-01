import { ParamValue, ParamType, PARAM_TYPES, emptyParam } from "../model/fields";

interface Props {
  params: ParamValue[];
  onChange: (params: ParamValue[]) => void;
}

export function ParamsField({ params, onChange }: Props) {
  const update = (i: number, patch: Partial<ParamValue>) =>
    onChange(params.map((p, j) => (j === i ? { ...p, ...patch } : p)));
  const remove = (i: number) => onChange(params.filter((_, j) => j !== i));
  const add = () => onChange([...params, emptyParam()]);

  return (
    <div className="field span-2">
      <div className="list-items">
        {params.map((p, i) => (
          <div className="param-card" key={i}>
            <div className="param-head">
              <span className="param-idx">Parameter #{i + 1}</span>
              <button className="icon-btn danger" onClick={() => remove(i)} title="Parameter entfernen" aria-label="Entfernen">
                ×
              </button>
            </div>
            <div className="param-grid">
              <div className="field">
                <span className="field-help">Name</span>
                <input
                  className="control"
                  value={p.name}
                  placeholder="z. B. version_id"
                  onChange={(e) => update(i, { name: e.target.value })}
                />
              </div>
              <div className="field">
                <span className="field-help">Typ</span>
                <select
                  className="control"
                  value={p.type}
                  onChange={(e) => update(i, { type: e.target.value as ParamType })}
                >
                  {PARAM_TYPES.map((t) => (
                    <option key={t} value={t}>{t}</option>
                  ))}
                </select>
              </div>
              <label className="switch" style={{ paddingBottom: "0.5rem" }}>
                <input
                  type="checkbox"
                  checked={p.required}
                  onChange={(e) => update(i, { required: e.target.checked })}
                />
                <span className="switch-track" />
                <span className="field-help" style={{ marginTop: 0 }}>required</span>
              </label>
            </div>
            <div className="field">
              <span className="field-help">Beschreibung</span>
              <input
                className="control"
                value={p.description}
                onChange={(e) => update(i, { description: e.target.value })}
              />
            </div>
            {p.type === "enum" && (
              <div className="field">
                <span className="field-help">Erlaubte Werte (enum, kommagetrennt)</span>
                <input
                  className="control"
                  value={p.enum.join(", ")}
                  placeholder="internal, public"
                  onChange={(e) =>
                    update(i, { enum: e.target.value.split(",").map((s) => s.trim()).filter(Boolean) })
                  }
                />
              </div>
            )}
          </div>
        ))}
        <button className="add-btn" onClick={add}>+ Parameter</button>
      </div>
    </div>
  );
}
