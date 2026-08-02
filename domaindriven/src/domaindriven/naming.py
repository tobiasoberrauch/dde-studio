"""domaindriven.naming — das DDE-Namensschema als prüfbarer Code (nicht nur Doku).

Setzt docs/dde-naming.md durch: Funktions-IDs `<bounded_context>.<verb>_<objekt>`, Events als
PascalCase-Perfekt, Prozess-IDs als Ergebnis-Nomen. Der Linter meldet Befunde in drei Stufen
(error/warn/info), damit man das Schema in CI erzwingen kann, ohne bestehende IDs (öffentlicher
Vertrag!) sofort zu brechen. Das Verb-Vokabular ist absichtlich erweiterbar (per Projekt).
"""
from __future__ import annotations

import re
from dataclasses import dataclass

# Format-/Technik-Begriffe, die NIE in eine fachliche ID/Event gehören (Kanal ≠ Name).
FORBIDDEN_TOKENS = {
    "pdf", "excel", "xlsx", "csv", "json", "xml", "html", "md", "markdown",
    "dict", "row", "dataframe", "db", "sql", "api", "rest", "ui", "cli", "handler", "dto",
}

# Verb-Vokabular je Funktionstyp (DDD). Erweiterbar — unbekannte Verben sind 'info', kein Fehler.
VERB_TYPES: dict[str, set[str]] = {
    "command": {"extract", "generate", "draft", "assemble", "sync", "tune", "scaffold",
                "create", "record", "register", "reserve", "ship", "approve", "reject",
                "cancel", "settle", "allocate", "issue", "publish_draft"},
    "query": {"get", "list", "preview", "summary", "inspect", "map", "find", "search"},
    "decision": {"decide", "classify", "assess", "score"},
    "validation": {"validate", "verify", "audit", "check"},
    "calculation": {"compute", "calculate"},
    "transformation": {"convert", "render", "transform"},
    "publication": {"publish", "export", "dispatch"},
    "orchestration": {"build", "compose", "orchestrate"},
}
ALL_VERBS: set[str] = set().union(*VERB_TYPES.values())

# Bekannte Bounded-Context-Slugs (aus docs/dde-naming.md §1). Unbekannte werden slugifiziert.
BC_SLUGS: dict[str, str] = {
    "Document Ingestion": "ingestion",
    "Financial Reporting": "reporting",
    "Narrative Generation": "narrative",
    "Compliance & Assurance": "assurance",
    "Report Rendering": "rendering",
    "Report Composition": "composition",
    "Report Publication": "publication",
    "Publication": "publication",
    "Process Orchestration": "orchestration",
    "Capability Catalog": "catalog",
    "Demo": "demo",
}

_ID_RE = re.compile(r"^[a-z][a-z0-9]*(\.[a-z][a-z0-9_]*)+$")
_EVENT_RE = re.compile(r"^([A-Z][a-z0-9]+)+$")

Severity = str  # "error" | "warn" | "info"


@dataclass(frozen=True)
class Finding:
    subject: str          # die betroffene ID / das Event
    severity: Severity
    message: str


def slug_for(bounded_context: str) -> str:
    """Bounded-Context-String → ID-Präfix-Slug (bekannte Mappings, sonst letztes Fachwort)."""
    bc = (bounded_context or "").strip()
    if bc in BC_SLUGS:
        return BC_SLUGS[bc]
    words = [w for w in re.split(r"[\s/&_-]+", bc.lower()) if w]
    return words[-1] if words else ""


def verb_of(fid: str) -> str:
    """Das Verb einer Funktions-ID: erstes Token des Suffix nach dem ersten Punkt."""
    suffix = fid.partition(".")[2]
    return suffix.split("_")[0] if suffix else ""


def _forbidden_hits(text: str) -> list[str]:
    tokens = set(re.split(r"[.\s_]+", text.lower()))
    return sorted(tokens & FORBIDDEN_TOKENS)


def lint_function_id(fid: str) -> list[Finding]:
    out: list[Finding] = []
    if not _ID_RE.match(fid):
        out.append(Finding(fid, "error", "ID-Form verletzt <context>.<verb>_<objekt> (klein, punkt-getrennt)"))
    if "." not in fid:
        out.append(Finding(fid, "error", "keine Kontext-Grenze im Namen"))
    for tok in _forbidden_hits(fid):
        out.append(Finding(fid, "error", f"Format-/Technik-Begriff '{tok}' im Namen (gehört in channels/Param)"))
    verb = verb_of(fid)
    if verb and verb not in ALL_VERBS:
        out.append(Finding(fid, "info", f"Verb '{verb}' nicht im Vokabular — ggf. in VERB_TYPES aufnehmen"))
    return out


def lint_event(name: str) -> list[Finding]:
    if not _EVENT_RE.match(name):
        return [Finding(name, "warn", "Event nicht PascalCase-Perfekt (z. B. ReportPublished)")]
    return []


def lint_process_id(pid: str) -> list[Finding]:
    out: list[Finding] = []
    if "." not in pid:
        out.append(Finding(pid, "error", "Prozess-ID ohne Kontext-Grenze"))
    for tok in _forbidden_hits(pid):
        out.append(Finding(pid, "error", f"Format-/Technik-Begriff '{tok}' in Prozess-ID"))
    # Prozess = Ergebnis-Nomen, kein Befehl → zweites Token sollte KEIN Verb sein.
    tail = pid.partition(".")[2].split("_")[0]
    if tail in ALL_VERBS:
        out.append(Finding(pid, "warn", f"Prozess-ID ist verb-orientiert ('{tail}') — besser Ergebnis-Nomen"))
    return out


def lint_contract(meta: dict) -> list[Finding]:
    """Lintet einen Contract (to_meta-dict): ID-Form, BC-Präfix-Bezug, Events."""
    fid = meta.get("id", "")
    out = lint_function_id(fid)
    bc = meta.get("bounded_context", "")
    if bc:
        expected = slug_for(bc)
        prefix = fid.partition(".")[0]
        if expected and prefix != expected:
            out.append(Finding(fid, "warn",
                               f"Präfix '{prefix}' ≠ Bounded-Context-Slug '{expected}' (BC: {bc})"))
    for ev in meta.get("emits", ()):
        out.extend(lint_event(ev))
    return out


def lint_registry(contracts: list[dict], processes: list[dict] | None = None) -> list[Finding]:
    """Lintet den ganzen Katalog (aus domaindriven.catalog). Rückgabe stabil sortiert."""
    findings: list[Finding] = []
    for m in contracts:
        findings.extend(lint_contract(m))
    for p in processes or []:
        findings.extend(lint_process_id(p.get("id", "")))
    order = {"error": 0, "warn": 1, "info": 2}
    return sorted(findings, key=lambda f: (order.get(f.severity, 9), f.subject))
