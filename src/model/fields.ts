// Feldmodell des CapabilityContract — gespiegelt aus domaindriven/core.py (CapabilityContract)
// und domaindriven/schema.py (FIELD_DOCS). Eine Quelle für Formular, Gruppierung und Validierung.

export const DECISION_KINDS = [
  "",
  "deterministic",
  "expert",
  "ai_assisted",
  "ai_forbidden",
] as const;
export type Decision = (typeof DECISION_KINDS)[number];

export type PillarId = "identity" | "ddd" | "ddf" | "ddi" | "ddg" | "runtime" | "params";

export interface Pillar {
  id: PillarId;
  label: string;
  tag: string; // Kurzkürzel für die farbige Marke
  hue: number; // OKLCH-Farbton für die Akzentfarbe der Sektion
  description: string;
}

export const PILLARS: Pillar[] = [
  { id: "identity", label: "Identität & Ergebnis", tag: "ID", hue: 265, description: "Pflichtangaben: was die Fähigkeit ist und zurückgibt." },
  { id: "ddd", label: "Fachliche Einordnung", tag: "DDD", hue: 245, description: "Domänen-Kontext, Verantwortung, Bezeichnung." },
  { id: "ddi", label: "Wissen & Entscheidung", tag: "DDI", hue: 300, description: "Wie darf entschieden werden, auf welchem Wissen." },
  { id: "ddf", label: "Vertrag & Verhalten", tag: "DDF", hue: 175, description: "Vor-/Nachbedingungen, Invarianten, Events, Zustände." },
  { id: "ddg", label: "Zugriff & Kontrolle", tag: "DDG", hue: 60, description: "Rollen, Datenzugriff, Datenschutz, Audit." },
  { id: "runtime", label: "Betrieb & Kanäle", tag: "DDC", hue: 20, description: "Kanäle, Version, Laufzeit, Idempotenz." },
  { id: "params", label: "Eingaben (Parameter)", tag: "IN", hue: 220, description: "Typisierte Eingabeparameter der Fähigkeit." },
];

export type FieldType = "string" | "text" | "int" | "bool" | "list" | "enum" | "params";

export interface FieldDef {
  name: string;
  label: string;
  type: FieldType;
  pillar: PillarId;
  required?: boolean;
  help: string;
  placeholder?: string;
  enumValues?: readonly string[];
}

export const FIELDS: FieldDef[] = [
  // Identität & Ergebnis (Pflicht)
  { name: "id", label: "Function-ID", type: "string", pillar: "identity", required: true, help: "Stabile Funktions-ID, z. B. report.publish.", placeholder: "bereich.aktion" },
  { name: "title", label: "Titel", type: "string", pillar: "identity", help: "Sprechende Bezeichnung (leer → Beschreibung)." },
  { name: "description", label: "Beschreibung", type: "text", pillar: "identity", required: true, help: "Was die Fähigkeit fachlich tut." },
  { name: "category", label: "Kategorie", type: "string", pillar: "identity", required: true, help: "Fachliche Gruppe, z. B. PUBLICATION.", placeholder: "PUBLICATION" },
  { name: "returns", label: "Rückgabe", type: "string", pillar: "identity", required: true, help: "Kurzbeschreibung des Ergebnisses." },

  // DDD
  { name: "owner", label: "Verantwortung (Owner)", type: "string", pillar: "ddd", help: "Fachliche Verantwortung (Rolle/Bereich)." },
  { name: "bounded_context", label: "Bounded Context", type: "string", pillar: "ddd", help: "DDD-Kontext, in dem die Fähigkeit lebt.", placeholder: "Financial Reporting" },

  // DDI
  { name: "decision", label: "Entscheidungsklasse", type: "enum", pillar: "ddi", help: "Wie darf entschieden werden (DDI).", enumValues: DECISION_KINDS },
  { name: "knowledge_sources", label: "Wissensquellen", type: "list", pillar: "ddi", help: "Versionierte Quellen/Regeln, auf denen die Fähigkeit beruht." },
  { name: "human_in_the_loop", label: "Human-in-the-Loop", type: "list", pillar: "ddi", help: "Punkte, an denen eine menschliche Entscheidung zwingend ist." },

  // DDF
  { name: "preconditions", label: "Vorbedingungen", type: "list", pillar: "ddf", help: "Was vor dem Aufruf gelten muss." },
  { name: "postconditions", label: "Nachbedingungen", type: "list", pillar: "ddf", help: "Was nach erfolgreichem Aufruf zugesichert ist." },
  { name: "invariants", label: "Invarianten", type: "list", pillar: "ddf", help: "Regeln, die NIE verletzt werden — DDG leitet daraus Kontrollen ab." },
  { name: "emits", label: "Domain Events", type: "list", pillar: "ddf", help: "Ereignisse (PascalCase, Vergangenheit) — Audit-Spur." },
  { name: "side_effects", label: "Seiteneffekte", type: "list", pillar: "ddf", help: "Beobachtbare Effekte (geschriebene Dateien, Zustandsänderungen)." },
  { name: "errors", label: "Fehlersituationen", type: "list", pillar: "ddf", help: "Definierte Fehler (code: Bedeutung)." },
  { name: "status_transitions", label: "Zustandsübergänge", type: "list", pillar: "ddf", help: "Erlaubte Übergänge, z. B. in_review -> approved." },

  // DDG
  { name: "permission", label: "Berechtigung (Scope)", type: "string", pillar: "ddg", help: "Erforderlicher Scope (Default public).", placeholder: "public" },
  { name: "roles", label: "Rollen", type: "list", pillar: "ddg", help: "Rollen, die aufrufen dürfen." },
  { name: "data_access", label: "Datenzugriff", type: "list", pillar: "ddg", help: "z. B. data/gold (read), data/gold/published (write)." },
  { name: "privacy", label: "Datenschutz-Klassen", type: "list", pillar: "ddg", help: "z. B. financial, market_sensitive." },
  { name: "audit", label: "Auditpflichtig", type: "bool", pillar: "ddg", help: "Aufrufe erzeugen einen Nachweis." },

  // Betrieb / DDC
  { name: "channels", label: "Kanäle", type: "list", pillar: "runtime", help: "Zugelassene Kanäle (leer = alle). Heikle Aktionen bewusst ohne cli." },
  { name: "version", label: "Version", type: "string", pillar: "runtime", help: "Contract-Version (SemVer).", placeholder: "1.0.0" },
  { name: "timeout", label: "Timeout (s)", type: "int", pillar: "runtime", help: "Zeitlimit in Sekunden." },
  { name: "retries", label: "Retries", type: "int", pillar: "runtime", help: "Automatische Wiederholungen bei Fehler." },
  { name: "idempotent", label: "Idempotent", type: "bool", pillar: "runtime", help: "Mehrfacher Aufruf hat denselben Effekt." },
  { name: "sync", label: "Synchron", type: "bool", pillar: "runtime", help: "true = synchron, false = langlaufend/asynchron." },
  { name: "tags", label: "Tags", type: "list", pillar: "runtime", help: "Freie Schlagworte." },

  // Params
  { name: "params", label: "Parameter", type: "params", pillar: "params", help: "Typisierte Eingaben der Fähigkeit." },
];

export const PARAM_TYPES = ["string", "int", "number", "bool", "file", "enum"] as const;
export type ParamType = (typeof PARAM_TYPES)[number];

export interface ParamValue {
  name: string;
  type: ParamType;
  required: boolean;
  description: string;
  default?: unknown;
  enum: string[];
}

export type ContractValue = Record<string, unknown> & { params: ParamValue[] };

export function emptyParam(): ParamValue {
  return { name: "", type: "string", required: false, description: "", default: null, enum: [] };
}

// Default-Werte je Feldtyp — spiegeln die Dataclass-Defaults.
export function defaultContract(): ContractValue {
  const c: ContractValue = { params: [] };
  for (const f of FIELDS) {
    if (f.name === "params") continue;
    switch (f.type) {
      case "list": c[f.name] = []; break;
      case "bool": c[f.name] = f.name === "idempotent" || f.name === "sync"; break;
      case "int": c[f.name] = f.name === "timeout" ? 120 : 0; break;
      case "enum": c[f.name] = ""; break;
      default: c[f.name] = f.name === "permission" ? "public" : f.name === "version" ? "1.0.0" : ""; break;
    }
  }
  return c;
}

export const REQUIRED_FIELDS = FIELDS.filter((f) => f.required).map((f) => f.name);
