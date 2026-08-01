import { useState } from "react";
import { ContractValue, FIELDS, Pillar } from "../model/fields";
import { Field } from "./Fields";
import { ParamsField } from "./ParamsField";

interface Props {
  pillar: Pillar;
  value: ContractValue;
  onField: (name: string, v: unknown) => void;
  onParams: (params: ContractValue["params"]) => void;
  defaultOpen?: boolean;
}

export function PillarSection({ pillar, value, onField, onParams, defaultOpen = true }: Props) {
  const [open, setOpen] = useState(defaultOpen);
  const fields = FIELDS.filter((f) => f.pillar === pillar.id);
  const pillStyle = { ["--pill" as string]: `oklch(62% 0.17 ${pillar.hue})` };

  return (
    <section className="pillar" data-open={open} style={pillStyle}>
      <button className="pillar-head" onClick={() => setOpen((o) => !o)} aria-expanded={open}>
        <span className="pillar-tag">{pillar.tag}</span>
        <span>
          <span className="pillar-title">{pillar.label}</span>
          <br />
          <span className="pillar-desc">{pillar.description}</span>
        </span>
        <span className="pillar-chev" aria-hidden>▾</span>
      </button>
      <div className="pillar-body">
        {pillar.id === "params" ? (
          <ParamsField params={value.params} onChange={onParams} />
        ) : (
          fields.map((f) => <Field key={f.name} def={f} value={value[f.name]} onChange={onField} />)
        )}
      </div>
    </section>
  );
}
