"""domaindriven.process — Prozess-Ebene über der Function Registry.

Ein Prozess ist eine benannte, selbstbeschreibende Komposition aus Registry-Funktionen.
Jeder Schritt referenziert eine Funktions-ID und hat einen Typ:
  input  — Nutzer liefert etwas (Upload, Metadaten)
  action — Funktion läuft automatisch
  gate   — Nutzer bestätigt, bevor es weitergeht
  view   — Zwischenstand zum Ansehen

Analog zur Function Registry: eigenes Register, selbst-registrierend. Eine App macht die
Prozesse typischerweise über Funktionen wie process.list / process.get als API/CLI/UI erreichbar.
"""
from __future__ import annotations

from dataclasses import dataclass

PROCESS_REGISTRY: dict[str, "ProcessSpec"] = {}


@dataclass(frozen=True)
class Step:
    ref: str                 # Funktions-ID (leer = reiner UI-Schritt)
    title: str
    kind: str = "action"     # input | action | gate | view
    description: str = ""


@dataclass
class ProcessSpec:
    id: str
    title: str
    description: str
    category: str
    steps: list[Step]
    entry: str               # UI-Route zum Starten (z. B. /studio)
    permission: str = "public"
    version: str = "1.0.0"
    tags: tuple[str, ...] = ()
    aliases: tuple[str, ...] = ()          # veraltete Prozess-IDs (Deprecation ohne Bruch)

    def to_meta(self) -> dict:
        return {
            "id": self.id, "title": self.title, "description": self.description,
            "category": self.category, "entry": self.entry, "permission": self.permission,
            "version": self.version, "tags": list(self.tags), "aliases": list(self.aliases),
            "steps": [
                {"ref": s.ref, "title": s.title, "kind": s.kind, "description": s.description}
                for s in self.steps
            ],
        }


# Veraltete Prozess-IDs → kanonische ID (nicht im PROCESS_REGISTRY → nicht gelistet/gelintet).
PROCESS_ALIASES: dict[str, str] = {}


def register_process(spec: ProcessSpec) -> ProcessSpec:
    if spec.id in PROCESS_REGISTRY:
        raise ValueError(f"Prozess {spec.id} doppelt registriert")
    PROCESS_REGISTRY[spec.id] = spec
    for old in spec.aliases:
        if old in PROCESS_REGISTRY or old in PROCESS_ALIASES:
            raise ValueError(f"Prozess-Alias {old} kollidiert")
        PROCESS_ALIASES[old] = spec.id
    return spec


def list_processes() -> list[dict]:
    return [p.to_meta() for p in sorted(PROCESS_REGISTRY.values(), key=lambda p: p.id)]


def get_process(pid: str) -> dict | None:
    p = PROCESS_REGISTRY.get(pid) or PROCESS_REGISTRY.get(PROCESS_ALIASES.get(pid, ""))
    return p.to_meta() if p else None
