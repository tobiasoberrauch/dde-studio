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

    def to_meta(self) -> dict:
        return {
            "id": self.id, "title": self.title, "description": self.description,
            "category": self.category, "entry": self.entry, "permission": self.permission,
            "version": self.version, "tags": list(self.tags),
            "steps": [
                {"ref": s.ref, "title": s.title, "kind": s.kind, "description": s.description}
                for s in self.steps
            ],
        }


def register_process(spec: ProcessSpec) -> ProcessSpec:
    if spec.id in PROCESS_REGISTRY:
        raise ValueError(f"Prozess {spec.id} doppelt registriert")
    PROCESS_REGISTRY[spec.id] = spec
    return spec


def list_processes() -> list[dict]:
    return [p.to_meta() for p in sorted(PROCESS_REGISTRY.values(), key=lambda p: p.id)]


def get_process(pid: str) -> dict | None:
    p = PROCESS_REGISTRY.get(pid)
    return p.to_meta() if p else None
