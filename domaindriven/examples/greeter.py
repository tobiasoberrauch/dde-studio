#!/usr/bin/env python3
"""Minimalbeispiel: eine Funktion + ein Prozess, in einer Datei — ohne App-Kontext.

Ausführen:  python examples/greeter.py
"""
from domaindriven import (
    FunctionSpec,
    Param,
    ProcessSpec,
    Step,
    invoke,
    list_processes,
    register,
    register_process,
)


def _greet(args: dict, ctx: dict) -> dict:
    return {"greeting": f"Hallo {args['name']}"}


register(FunctionSpec(
    id="demo.greet", description="Grüßt eine Person", category="DEMO",
    returns="greeting", handler=_greet,
    params=[Param(name="name", type="string", required=True)],
    bounded_context="Demo", decision="deterministic",
    invariants=("verändert keinen Zustand",), emits=("PersonGreeted",),
))

register_process(ProcessSpec(
    id="demo.welcome", title="Begrüßungs-Ablauf",
    description="Fragt den Namen ab, grüßt, lässt bestätigen.",
    category="DEMO", entry="/welcome",
    steps=[
        Step(ref="", title="Name eingeben", kind="input"),
        Step(ref="demo.greet", title="Grüßen", kind="action"),
        Step(ref="", title="Passt so?", kind="gate"),
    ],
))


if __name__ == "__main__":
    print("invoke:", invoke("demo.greet", {"name": "Welt"}))
    print("prozesse:", [p["id"] for p in list_processes()])
