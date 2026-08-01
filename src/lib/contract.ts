import yaml from "js-yaml";
import {
  ContractValue,
  DECISION_KINDS,
  defaultContract,
  FIELDS,
  ParamValue,
  emptyParam,
  REQUIRED_FIELDS,
} from "../model/fields";

const SCHEMA_HEADER = "# yaml-language-server: $schema=./contract.schema.json";
const FIELD_NAMES = new Set(FIELDS.map((f) => f.name));

// Ist ein Feldwert erwähnenswert? (leere Optionale werden beim Export weggelassen — sauberes YAML.)
function meaningful(name: string, value: unknown): boolean {
  if (REQUIRED_FIELDS.includes(name)) return true;
  if (Array.isArray(value)) return value.length > 0;
  if (typeof value === "string") return value.trim() !== "";
  if (typeof value === "boolean") return value === true; // nur gesetzte Flags zeigen
  if (typeof value === "number") return true;
  return value != null;
}

function paramToObject(p: ParamValue): Record<string, unknown> {
  const o: Record<string, unknown> = { name: p.name, type: p.type };
  if (p.required) o.required = true;
  if (p.description.trim()) o.description = p.description;
  if (p.default !== null && p.default !== undefined && p.default !== "") o.default = p.default;
  if (p.type === "enum" && p.enum.length) o.enum = p.enum;
  return o;
}

// Geordnetes, bereinigtes Contract-Objekt (Feldreihenfolge = FIELDS).
export function toContractObject(v: ContractValue): Record<string, unknown> {
  const out: Record<string, unknown> = {};
  for (const f of FIELDS) {
    if (f.name === "params") continue;
    const val = v[f.name];
    if (meaningful(f.name, val)) out[f.name] = val;
  }
  if (v.params && v.params.length) {
    out.params = v.params.filter((p) => p.name.trim()).map(paramToObject);
  }
  return out;
}

export function toYaml(v: ContractValue): string {
  const body = yaml.dump(toContractObject(v), { lineWidth: 100, noRefs: true, sortKeys: false });
  return `${SCHEMA_HEADER}\n${body}`;
}

export function toJson(v: ContractValue): string {
  return JSON.stringify(toContractObject(v), null, 2);
}

// YAML/JSON → ContractValue (Round-Trip in die UI). Unbekannte Felder werden als Warnung gemeldet.
export interface ParseResult {
  value: ContractValue;
  unknownKeys: string[];
}

export function fromText(text: string): ParseResult {
  const raw = yaml.load(text) as Record<string, unknown> | null;
  if (!raw || typeof raw !== "object") throw new Error("Kein gültiges Contract-Objekt (Mapping erwartet).");

  const value = defaultContract();
  const unknownKeys: string[] = [];
  for (const [k, val] of Object.entries(raw)) {
    if (k === "params") continue;
    if (!FIELD_NAMES.has(k)) {
      unknownKeys.push(k);
      continue;
    }
    value[k] = val;
  }
  const rawParams = Array.isArray(raw.params) ? (raw.params as Record<string, unknown>[]) : [];
  value.params = rawParams.map((p) => ({
    ...emptyParam(),
    name: String(p.name ?? ""),
    type: (p.type as ParamValue["type"]) ?? "string",
    required: Boolean(p.required),
    description: String(p.description ?? ""),
    default: p.default ?? null,
    enum: Array.isArray(p.enum) ? (p.enum as string[]).map(String) : [],
  }));
  return { value, unknownKeys };
}

export interface Validation {
  errors: string[];
  warnings: string[];
}

export function validate(v: ContractValue, unknownKeys: string[] = []): Validation {
  const errors: string[] = [];
  const warnings: string[] = [];

  for (const name of REQUIRED_FIELDS) {
    const val = v[name];
    if (typeof val !== "string" || !val.trim()) errors.push(`Pflichtfeld fehlt: ${name}`);
  }
  const decision = v.decision as string;
  if (decision && !DECISION_KINDS.includes(decision as never)) {
    errors.push(`decision '${decision}' ungültig — erlaubt: ${DECISION_KINDS.filter(Boolean).join(", ")}`);
  }
  v.params.forEach((p, i) => {
    if (!p.name.trim()) errors.push(`Parameter #${i + 1} ohne Namen`);
  });
  for (const k of unknownKeys) warnings.push(`Unbekanntes Feld ignoriert: ${k}`);
  return { errors, warnings };
}
