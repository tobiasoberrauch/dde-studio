"""Registry, invoke, Policy, InlineWorker — der Kern in Isolation."""
import pytest

from domaindriven import FunctionSpec, Param, REGISTRY, invoke, register


def _spec(fid="demo.hello", **kw):
    return FunctionSpec(
        id=fid, description="d", category="DEMO", returns="r",
        handler=lambda a, c: {"echo": a.get("name"), "scopes": c.get("scopes")}, **kw,
    )


def setup_function():
    REGISTRY.clear()


def test_register_and_invoke_inline():
    register(_spec(params=[Param(name="name", required=True)]))
    r = invoke("demo.hello", {"name": "x"})
    assert r["ok"] is True and r["echo"] == "x"
    assert r["fx"]["worker"] == "inline" and r["fx"]["id"] == "demo.hello"


def test_required_param_enforced():
    register(_spec(params=[Param(name="name", required=True)]))
    r = invoke("demo.hello", {})
    assert r["ok"] is False and r["code"] == "bad_request"


def test_permission_enforced():
    register(_spec(permission="admin:write"))
    assert invoke("demo.hello", {}, {"scopes": []})["code"] == "forbidden"
    assert invoke("demo.hello", {}, {"scopes": ["admin"]})["ok"] is True


def test_unknown_function_is_not_found():
    assert invoke("nope.nope")["code"] == "not_found"


def test_duplicate_registration_raises():
    register(_spec())
    with pytest.raises(ValueError):
        register(_spec())


def test_invalid_decision_rejected():
    with pytest.raises(ValueError):
        _spec(decision="guess")
