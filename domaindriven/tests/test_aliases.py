"""Alias-/Deprecation-Mechanismus: alte ID routet weiter, wird aber nicht gelistet/gelintet."""
from domaindriven import (
    ALIASES,
    FunctionSpec,
    PROCESS_REGISTRY,
    ProcessSpec,
    REGISTRY,
    Step,
    contracts,
    invoke,
    list_processes,
    register,
    register_process,
)


def _spec():
    return FunctionSpec(
        id="rendering.render_report", description="d", category="RENDER", returns="r",
        handler=lambda a, c: {"ok": True}, aliases=("render.pdf",),
    )


def setup_function():
    REGISTRY.clear()
    ALIASES.clear()
    PROCESS_REGISTRY.clear()


def test_alias_routes_to_canonical():
    register(_spec())
    r = invoke("render.pdf")                       # veraltete ID
    assert r["ok"] is True
    assert r["fx"]["id"] == "rendering.render_report"
    assert r["fx"]["deprecated_alias"] == "render.pdf"


def test_alias_not_in_registry_or_catalog():
    register(_spec())
    assert "render.pdf" not in REGISTRY            # Alias steht NICHT im Registry
    ids = [m["id"] for m in contracts()]
    assert ids == ["rendering.render_report"]      # → nicht gelistet, nicht gelintet
    assert "render.pdf" in ALIASES


def test_canonical_still_works():
    register(_spec())
    assert invoke("rendering.render_report")["fx"].get("deprecated_alias") is None


def test_process_alias():
    register_process(ProcessSpec(
        id="assurance.number_assurance", title="t", description="d", category="C", entry="/x",
        steps=[Step(ref="", title="s", kind="view")], aliases=("pdf.verify",),
    ))
    from domaindriven import get_process
    assert get_process("pdf.verify")["id"] == "assurance.number_assurance"
    assert [p["id"] for p in list_processes()] == ["assurance.number_assurance"]
