"""domaindriven.schema — JSON-Schema + Scaffold für CapabilityContracts (Authoring-Unterstützung).

Damit niemand eine leere YAML blind ausfüllt: aus DERSELBEN Dataclass wird ein JSON-Schema abgeleitet
(treibt Editor-Autocomplete/Validierung via `# yaml-language-server: $schema=`) und ein kommentiertes
Scaffold-Template erzeugt. Feld-Dokumentation lebt an EINER Stelle (FIELD_DOCS) und speist beides.
"""
from __future__ import annotations

from dataclasses import MISSING, fields

from domaindriven.core import DECISION_KINDS, CapabilityContract

# Eine Quelle der Feld-Doku — sichtbar als Editor-Hover (Schema) UND als Scaffold-Kommentar.
FIELD_DOCS: dict[str, str] = {
    "id": "Stabile Funktions-ID, z. B. 'report.publish' (Pflicht).",
    "description": "Was die Fähigkeit fachlich tut (Pflicht).",
    "category": "Fachliche Kategorie/Gruppe, z. B. PUBLICATION (Pflicht).",
    "returns": "Was zurückkommt — Kurzbeschreibung des Ergebnisses (Pflicht).",
    "title": "Sprechende Bezeichnung (leer → description).",
    "owner": "Fachliche Verantwortung (Rolle/Bereich).",
    "bounded_context": "DDD-Kontext, in dem die Fähigkeit lebt.",
    "preconditions": "Vorbedingungen, die vor dem Aufruf gelten müssen.",
    "postconditions": "Zugesicherte Nachbedingungen nach erfolgreichem Aufruf.",
    "invariants": "Regeln, die NIE verletzt werden — DDG leitet daraus Kontrollen ab.",
    "side_effects": "Beobachtbare Seiteneffekte (geschriebene Dateien, Zustandsänderungen).",
    "emits": "Domain Events (PascalCase, Vergangenheit) — DDG-Audit-Spur.",
    "errors": "Definierte Fehlersituationen (code: Bedeutung).",
    "status_transitions": "Erlaubte Zustandsübergänge, z. B. 'in_review -> approved'.",
    "knowledge_sources": "Genutzte, versionierte Wissensquellen/Regeln (DDI).",
    "decision": f"Entscheidungsklassifikation (DDI). Erlaubt: {', '.join(k for k in DECISION_KINDS if k)}.",
    "human_in_the_loop": "Punkte, an denen eine menschliche Entscheidung zwingend ist.",
    "permission": "Erforderliche Berechtigung/Scope (Default 'public').",
    "roles": "Rollen, die diese Fähigkeit aufrufen dürfen (DDG).",
    "data_access": "Datenzugriffe, z. B. 'data/gold (read)', 'data/gold/published (write)'.",
    "privacy": "Datenschutz-/Sensitivitätsklassen, z. B. financial, market_sensitive.",
    "audit": "true, wenn Aufrufe auditpflichtig sind (Nachweis erzeugen).",
    "channels": "Zugelassene Kanäle (leer = alle), z. B. rest, worker. Bewusst NICHT cli für heikle Aktionen.",
    "version": "Contract-Version (SemVer, Default 1.0.0).",
    "timeout": "Zeitlimit in Sekunden (Default 120).",
    "retries": "Automatische Wiederholungen bei Fehler (Default 0).",
    "idempotent": "true, wenn mehrfacher Aufruf denselben Effekt hat.",
    "sync": "true = synchron; false = langlaufend/asynchron.",
    "tags": "Freie Schlagworte.",
    "aliases": "Veraltete IDs, die weiter auf diese Funktion routen (Umbenennung ohne Vertragsbruch).",
    "params": "Eingabeparameter (Liste). Je Param: name, type, required, description, default, enum.",
}

_PARAM_SCHEMA = {
    "type": "object",
    "required": ["name"],
    "additionalProperties": False,
    "properties": {
        "name": {"type": "string"},
        "type": {"type": "string", "enum": ["string", "int", "number", "bool", "file", "enum"]},
        "required": {"type": "boolean"},
        "description": {"type": "string"},
        "default": {},
        "enum": {"type": "array", "items": {"type": "string"}},
    },
}


def contract_json_schema() -> dict:
    """JSON-Schema (draft-07) für einen CapabilityContract — aus der Dataclass abgeleitet."""
    props: dict = {}
    required: list[str] = []
    for f in fields(CapabilityContract):
        if f.name == "handler":
            continue
        doc = FIELD_DOCS.get(f.name, "")
        if f.name == "params":
            props[f.name] = {"type": "array", "items": _PARAM_SCHEMA, "description": doc}
        elif f.name == "decision":
            props[f.name] = {"type": "string", "enum": list(DECISION_KINDS), "description": doc}
        elif isinstance(f.default, bool):
            props[f.name] = {"type": "boolean", "description": doc}
        elif isinstance(f.default, int):
            props[f.name] = {"type": "integer", "description": doc}
        elif isinstance(f.default, tuple):
            props[f.name] = {"type": "array", "items": {"type": "string"}, "description": doc}
        else:
            props[f.name] = {"type": "string", "description": doc}
            if f.default is MISSING and f.default_factory is MISSING:  # type: ignore[misc]
                required.append(f.name)
    return {
        "$schema": "http://json-schema.org/draft-07/schema#",
        "$id": "https://domaindriven/capability-contract.schema.json",
        "title": "CapabilityContract",
        "description": "Domain-Driven Functions — vollständiger, kanalunabhängiger Fähigkeits-Vertrag.",
        "type": "object",
        "required": required,
        "additionalProperties": False,
        "properties": props,
    }


def scaffold_yaml(fid: str = "meine.funktion", schema_ref: str = "./contract.schema.json") -> str:
    """Kommentiertes Contract-Template — jedes Feld erklärt, Pflichtfelder aktiv, Rest auskommentiert.

    Der $schema-Header aktiviert Editor-Autocomplete/Validierung (VS Code YAML-Extension o. ä.).
    """
    schema = contract_json_schema()
    req = set(schema["required"])
    lines = [
        f"# yaml-language-server: $schema={schema_ref}",
        "# CapabilityContract — Pflichtfelder sind aktiv, optionale auskommentiert. Der Editor zeigt",
        "# beim Tippen Doku, erlaubte Werte und Fehler (dank $schema-Header oben).",
        "",
    ]
    for f in fields(CapabilityContract):
        if f.name == "handler":
            continue
        doc = FIELD_DOCS.get(f.name, "")
        lines.append(f"# {doc}")
        if f.name in req:
            example = fid if f.name == "id" else "…"
            lines.append(f"{f.name}: {example}")
        elif f.name == "decision":
            lines.append(f'# decision: deterministic   # {" | ".join(k for k in DECISION_KINDS if k)}')
        elif f.name == "params":
            lines.append("# params:")
            lines.append("#   - name: version_id")
            lines.append("#     type: string        # string|int|number|bool|file|enum")
            lines.append("#     required: true")
            lines.append("#     description: …")
        elif isinstance(f.default, bool):
            lines.append(f"# {f.name}: {str(f.default).lower()}")
        elif isinstance(f.default, int):
            lines.append(f"# {f.name}: {f.default}")
        elif isinstance(f.default, tuple):
            lines.append(f"# {f.name}:")
            lines.append("#   - …")
        else:
            default = f.default if f.default not in (MISSING, "") else "…"
            lines.append(f"# {f.name}: {default}")
        lines.append("")
    return "\n".join(lines)
