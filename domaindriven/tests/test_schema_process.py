"""JSON-Schema + Scaffold + Prozess-Registry."""
from domaindriven import (
    PROCESS_REGISTRY,
    ProcessSpec,
    Step,
    contract_json_schema,
    get_process,
    list_processes,
    register_process,
    scaffold_yaml,
)


def test_schema_has_required_and_decision_enum():
    s = contract_json_schema()
    assert {"id", "description", "category", "returns"}.issubset(set(s["required"]))
    assert s["additionalProperties"] is False
    assert "ai_assisted" in s["properties"]["decision"]["enum"]


def test_scaffold_has_schema_header_and_id():
    y = scaffold_yaml("demo.greet")
    assert y.startswith("# yaml-language-server: $schema=")
    assert "\nid: demo.greet" in y


def test_process_register_list_get():
    PROCESS_REGISTRY.clear()
    register_process(ProcessSpec(
        id="demo.flow", title="t", description="d", category="DEMO", entry="/x",
        steps=[Step(ref="demo.greet", title="s", kind="action"),
               Step(ref="", title="ok?", kind="gate")],
    ))
    assert any(p["id"] == "demo.flow" for p in list_processes())
    meta = get_process("demo.flow")
    assert meta["steps"][0]["kind"] == "action" and meta["steps"][1]["kind"] == "gate"
