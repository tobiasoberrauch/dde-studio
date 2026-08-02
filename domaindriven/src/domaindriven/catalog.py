"""domaindriven.catalog — die Registry als portable Repräsentation (JSON/YAML) + Traceability.

Eine Definition, viele Repräsentationen: Python bleibt die Laufzeit-Quelle der CapabilityContracts,
dieses Modul serialisiert sie deterministisch nach JSON (Maschine/Wire) und YAML (Mensch/Review) und
leitet die DDE-Traceability-Matrix ab (Bounded Context → Entscheidung/Wissen → Funktion → Kanal →
Kontrolle). So können Governance, Fachbereich und andere Sprachen den Vertrag lesen, ohne Python.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Callable

from domaindriven.core import REGISTRY, CapabilityContract
from domaindriven.process import PROCESS_REGISTRY


def contracts() -> list[dict]:
    """Alle CapabilityContracts als Metadaten-Dicts, stabil sortiert (id)."""
    return [REGISTRY[fid].to_meta() for fid in sorted(REGISTRY)]


def processes() -> list[dict]:
    """Alle Prozess-Definitionen als Metadaten-Dicts, stabil sortiert (id)."""
    return [PROCESS_REGISTRY[pid].to_meta() for pid in sorted(PROCESS_REGISTRY)]


def catalog() -> dict:
    """Vollständiger Katalog: Contracts + Prozesse in einem Objekt."""
    return {"functions": contracts(), "processes": processes()}


def to_json(obj: object) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=False)


def to_yaml(obj: object) -> str:
    """YAML-Serialisierung (pyyaml lazy — nur nötig, wenn YAML wirklich verlangt wird)."""
    import yaml  # optionaler Zusatz; nicht am Framework-Import hängen

    return yaml.safe_dump(obj, allow_unicode=True, sort_keys=False, width=100)


# ─────────────────── Authoring / Round-Trip (YAML → Contract) ───────────────────
# Gegenrichtung zum Export: ein Contract wird als Daten (YAML) definiert, der Handler bleibt Code
# und wird per id verknüpft. Muster wie OpenAPI+Impl / k8s-CRD+Controller / dbt-YAML+SQL.

def contract_from_yaml(text: str, handler: Callable[[dict, dict], dict]) -> CapabilityContract:
    """Baut einen CapabilityContract aus YAML-Text + Handler (validiert Felder/decision)."""
    import yaml

    data = yaml.safe_load(text)
    if not isinstance(data, dict):
        raise ValueError("contract_from_yaml: YAML muss ein Objekt (Mapping) sein")
    return CapabilityContract.from_dict(data, handler)


def load_contract(path: str | Path, handler: Callable[[dict, dict], dict]) -> CapabilityContract:
    """Lädt einen als YAML-Datei definierten Contract und verknüpft ihn mit dem Handler-Code."""
    return contract_from_yaml(Path(path).read_text(encoding="utf-8"), handler)


# ─────────────────────────── DDE-Traceability ───────────────────────────
# Ableitungskette: Bounded Context (DDD) → Entscheidung/Wissen (DDI) → Funktion (DDF)
#                  → Kanäle (DDC) → Kontrollen/Audit (DDG). Alles aus dem Contract abgeleitet.

def traceability_rows() -> list[dict]:
    rows = []
    for m in contracts():
        rows.append({
            "function": m["id"],
            "ddd_bounded_context": m.get("bounded_context") or "—",
            "ddi_decision": m.get("decision") or "—",
            "ddi_knowledge": "; ".join(m.get("knowledge_sources") or []) or "—",
            "ddf_invariants": "; ".join(m.get("invariants") or []) or "—",
            "ddc_channels": ", ".join(m.get("channels") or []) or "(alle)",
            "ddg_controls": "; ".join(m.get("invariants") or []) or "—",
            "ddg_events": ", ".join(m.get("emits") or []) or "—",
            "ddg_roles": ", ".join(m.get("roles") or []) or m.get("permission", "—"),
            "ddg_audit": bool(m.get("audit")),
            "ddg_hitl": "; ".join(m.get("human_in_the_loop") or []) or "—",
        })
    return rows


def traceability_markdown() -> str:
    """Prüfbare DDE-Matrix als Markdown — je Funktion eine Zeile über alle Säulen."""
    rows = traceability_rows()
    det = sum(1 for r in rows if r["ddi_decision"] == "deterministic")
    ai = sum(1 for r in rows if r["ddi_decision"] == "ai_assisted")
    hitl = sum(1 for r in rows if r["ddg_hitl"] != "—")
    audited = sum(1 for r in rows if r["ddg_audit"])

    out = [
        "# DDE Traceability-Matrix",
        "",
        "Automatisch aus den CapabilityContracts abgeleitet — nicht von Hand pflegen.",
        f"Ableitungskette je Funktion: **DDD** (Bounded Context) → **DDI** (Entscheidung/Wissen) "
        f"→ **DDF** (Funktion + Invarianten) → **DDC** (Kanäle) → **DDG** (Kontrollen/Events/Audit).",
        "",
        f"**{len(rows)} Funktionen** · {det} deterministic · {ai} ai_assisted · "
        f"{hitl} mit Human-in-the-Loop · {audited} auditpflichtig.",
        "",
        "| Funktion (DDF) | Bounded Context (DDD) | Entscheidung (DDI) | Kontrollen = Invarianten (DDG) | Domain Events (DDG) | Kanäle (DDC) | Audit | HITL |",
        "|---|---|---|---|---|---|:--:|---|",
    ]
    for r in rows:
        out.append(
            f"| `{r['function']}` | {r['ddd_bounded_context']} | {r['ddi_decision']} "
            f"| {r['ddg_controls']} | {r['ddg_events']} | {r['ddc_channels']} "
            f"| {'✓' if r['ddg_audit'] else '·'} | {r['ddg_hitl']} |"
        )
    out.append("")
    return "\n".join(out)
