#!/usr/bin/env python3
"""domaindriven.core — Kern der Function Registry: Schema, Registrierung, Aufruf-Durchsetzung.

Enthält KEINE Geschäftslogik und keine App-Pfade. Eine Anwendung legt jede Funktion
isoliert in <app-package>/<kategorie>/<name>.py ab und registriert sie via register().
Ein Loader (domaindriven.loader.load_package) importiert die Module und füllt so das REGISTRY.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field, fields
from typing import Any, Callable


# ─────────────────────────── Metadaten-Schema ───────────────────────────

@dataclass(frozen=True)
class Param:
    name: str
    type: str = "string"          # string | int | number | bool | file | enum
    required: bool = False
    description: str = ""
    default: Any = None
    enum: tuple[str, ...] = ()


# Entscheidungsklassifikation (DDI): wie darf diese Fähigkeit entscheiden?
DECISION_KINDS = ("", "deterministic", "expert", "ai_assisted", "ai_forbidden")


@dataclass
class CapabilityContract:
    """Vollständige fachliche Spezifikation einer ausführbaren, kanalunabhängigen Funktion.

    Die DDF-Säule von Domain-Driven Enterprise: mehr als eine Methode — ein fachlich
    verständlicher, kontrollierbarer, wiederverwendbarer Vertrag. Nur die ersten fünf Felder
    sind Pflicht; alle übrigen sind optionale Metadaten (rückwärtskompatibel). Aus ihnen leitet
    die Governance (DDG) ab: Kontrollen aus `invariants`, Audit aus `emits` (Domain Events),
    Berechtigungen aus `roles` — abgeleitet, nicht separat gepflegt.

    Alias `FunctionSpec` bleibt für Bestandscode erhalten.
    """
    # — Identität & Ausführung (Pflicht) —
    id: str                        # stabiler Name, z. B. "facts.extract"
    description: str
    category: str
    returns: str
    handler: Callable[[dict, dict], dict]
    params: list[Param] = field(default_factory=list)

    # — Fachliche Einordnung (DDD) —
    title: str = ""                        # Bezeichnung (leer → description)
    owner: str = ""                        # fachliche Verantwortung
    bounded_context: str = ""              # DDD-Kontext, in dem die Fähigkeit lebt

    # — Vertrag / Verhalten (DDF) —
    preconditions: tuple[str, ...] = ()
    postconditions: tuple[str, ...] = ()
    invariants: tuple[str, ...] = ()       # → DDG-Kontrollen
    side_effects: tuple[str, ...] = ()
    emits: tuple[str, ...] = ()            # Domain Events → DDG-Audit
    errors: tuple[str, ...] = ()
    status_transitions: tuple[str, ...] = ()

    # — Wissen & Entscheidung (DDI) —
    knowledge_sources: tuple[str, ...] = ()
    decision: str = ""                     # deterministic | expert | ai_assisted | ai_forbidden
    human_in_the_loop: tuple[str, ...] = ()

    # — Zugriff & Kontrolle (DDG) —
    permission: str = "public"
    roles: tuple[str, ...] = ()
    data_access: tuple[str, ...] = ()
    privacy: tuple[str, ...] = ()          # z. B. "pii", "financial"
    audit: bool = False

    # — Betrieb (DDC / Runtime) —
    channels: tuple[str, ...] = ()         # leer = alle Kanäle
    version: str = "1.0.0"
    timeout: int = 120
    retries: int = 0
    idempotent: bool = True
    sync: bool = True
    tags: tuple[str, ...] = ()
    aliases: tuple[str, ...] = ()          # veraltete IDs, die weiter hierher routen (Deprecation ohne Bruch)

    def __post_init__(self) -> None:
        if self.decision not in DECISION_KINDS:
            raise ValueError(
                f"{self.id}: decision '{self.decision}' ungültig — erlaubt: {DECISION_KINDS[1:]}"
            )

    def to_meta(self) -> dict:
        return {
            "id": self.id, "description": self.description, "category": self.category,
            "returns": self.returns, "permission": self.permission, "version": self.version,
            "timeout": self.timeout, "retries": self.retries, "idempotent": self.idempotent,
            "tags": list(self.tags),
            # — Capability-Contract-Erweiterung (DDE) —
            "title": self.title, "owner": self.owner, "bounded_context": self.bounded_context,
            "preconditions": list(self.preconditions), "postconditions": list(self.postconditions),
            "invariants": list(self.invariants), "side_effects": list(self.side_effects),
            "emits": list(self.emits), "errors": list(self.errors),
            "status_transitions": list(self.status_transitions),
            "knowledge_sources": list(self.knowledge_sources), "decision": self.decision,
            "human_in_the_loop": list(self.human_in_the_loop),
            "roles": list(self.roles), "data_access": list(self.data_access),
            "privacy": list(self.privacy), "audit": self.audit,
            "channels": list(self.channels), "sync": self.sync, "aliases": list(self.aliases),
            "params": [
                {"name": p.name, "type": p.type, "required": p.required,
                 "description": p.description, "default": p.default,
                 "enum": list(p.enum)} for p in self.params
            ],
        }

    @classmethod
    def from_dict(cls, data: dict, handler: Callable[[dict, dict], dict]) -> "CapabilityContract":
        """Inverse von to_meta(): baut einen Contract aus einem Metadaten-Dict (z. B. aus YAML) + Handler.

        Der Handler (Code) wird per id verknüpft und NICHT serialisiert. Unbekannte Felder werden als
        Fehler gemeldet (Tippschutz beim Authoring); Listen werden für tuple-Felder normalisiert.
        Zusammen mit to_meta() gilt: from_dict(to_meta(c), c.handler).to_meta() == c.to_meta().
        """
        d = dict(data)
        params = [
            Param(name=p["name"], type=p.get("type", "string"), required=p.get("required", False),
                  description=p.get("description", ""), default=p.get("default"),
                  enum=tuple(p.get("enum") or ()))
            for p in (d.pop("params", None) or [])
        ]
        valid = {f.name for f in fields(cls)} - {"handler", "params"}
        unknown = set(d) - valid
        if unknown:
            raise ValueError(f"CapabilityContract.from_dict: unbekannte Felder {sorted(unknown)}")
        tuple_fields = {f.name for f in fields(cls) if isinstance(f.default, tuple)}
        coerced = {k: (tuple(v) if k in tuple_fields and isinstance(v, list) else v)
                   for k, v in d.items()}
        return cls(handler=handler, params=params, **coerced)  # type: ignore[arg-type]


# Rückwärtskompatibler Alias — Bestandscode nutzt weiter FunctionSpec, neues DDF-Vokabular ist CapabilityContract.
FunctionSpec = CapabilityContract


REGISTRY: dict[str, CapabilityContract] = {}
# Veraltete IDs → kanonische ID. Aliase stehen NICHT im REGISTRY (werden nicht gelistet/gelintet),
# invoke() löst sie aber weiter auf — Umbenennung ohne Vertragsbruch (Deprecation).
ALIASES: dict[str, str] = {}


def register(spec: CapabilityContract) -> CapabilityContract:
    if spec.id in REGISTRY:
        raise ValueError(f"Funktion {spec.id} doppelt registriert")
    REGISTRY[spec.id] = spec
    for old in spec.aliases:
        if old in REGISTRY or old in ALIASES:
            raise ValueError(f"Alias {old} kollidiert mit bestehender ID/Alias")
        ALIASES[old] = spec.id
    return spec


# ─────────────────────────── Cross-Cutting (einmal) ───────────────────────────

def _allowed(spec: CapabilityContract, ctx: dict) -> bool:
    if spec.permission == "public":
        return True
    scopes = set(ctx.get("scopes", []))
    return spec.permission in scopes or "admin" in scopes


def invoke(fid: str, args: dict | None = None, ctx: dict | None = None,
           on_event: Callable[[dict], None] | None = None) -> dict:
    """Zentraler Aufruf: Policy (Permission/Param) hier, AUSFÜHRUNG über den aktiven Worker.

    Kein Subprozess-Spawning — der Worker führt den Handler im Prozess aus. Der Worker ist
    austauschbar (inline/threads/queue), on_event ist der worker-agnostische Streaming-Kanal.
    """
    spec = REGISTRY.get(fid)
    alias_of = ""
    if not spec and fid in ALIASES:            # veraltete ID → kanonische auflösen
        alias_of, fid = fid, ALIASES[fid]
        spec = REGISTRY.get(fid)
    if not spec:
        return {"ok": False, "code": "not_found", "error": f"Unbekannte Funktion: {fid}"}
    ctx = ctx or {"scopes": ["admin"]}
    args = args or {}
    if not _allowed(spec, ctx):
        return {"ok": False, "code": "forbidden",
                "error": f"{fid} erfordert Berechtigung '{spec.permission}'"}
    for p in spec.params:
        if p.required and args.get(p.name) in (None, ""):
            return {"ok": False, "code": "bad_request",
                    "error": f"{fid}: Pflichtparameter '{p.name}' fehlt"}

    from domaindriven.worker import Job, get_worker
    worker = get_worker()
    t0 = time.time()
    try:
        result = worker.run(Job(fid=fid, args=args, ctx=ctx, on_event=on_event))
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": str(e), "fx": {"id": fid, "ms": int((time.time() - t0) * 1000)}}
    result.setdefault("ok", True)
    result["fx"] = {"id": fid, "version": spec.version, "ms": int((time.time() - t0) * 1000),
                    "worker": worker.name}
    if alias_of:
        result["fx"]["deprecated_alias"] = alias_of      # aufgerufen über veraltete ID
    return result


def list_functions(category: str | None = None, tag: str | None = None) -> list[dict]:
    out = []
    for s in REGISTRY.values():
        if category and s.category != category:
            continue
        if tag and tag not in s.tags:
            continue
        out.append(s.to_meta())
    return sorted(out, key=lambda m: (m["category"], m["id"]))


def to_tool_schemas() -> list[dict]:
    """Function-as-Tool: registrierte Funktionen als LLM-Tool-Definitionen (Chatbot/Agent)."""
    _t = {"string": "string", "int": "integer", "number": "number", "bool": "boolean",
          "file": "string", "enum": "string"}
    tools = []
    for s in REGISTRY.values():
        props, required = {}, []
        for p in s.params:
            schema: dict = {"type": _t.get(p.type, "string"), "description": p.description}
            if p.enum:
                schema["enum"] = list(p.enum)
            props[p.name] = schema
            if p.required:
                required.append(p.name)
        tools.append({
            "name": s.id.replace(".", "__"),
            "description": s.description,
            "input_schema": {"type": "object", "properties": props, "required": required},
        })
    return tools
