"""Namensschema-Linter (domaindriven.naming)."""
from domaindriven.naming import (
    lint_contract,
    lint_event,
    lint_function_id,
    lint_process_id,
    slug_for,
    verb_of,
)


def _sev(findings):
    return {f.severity for f in findings}


def test_slug_and_verb_helpers():
    assert slug_for("Financial Reporting") == "reporting"
    assert slug_for("Compliance & Assurance") == "assurance"
    assert verb_of("reporting.extract_facts") == "extract"


def test_conforming_id_is_clean():
    assert lint_function_id("assurance.verify_report_numbers") == []


def test_format_token_is_error():
    assert "error" in _sev(lint_function_id("render.pdf"))
    assert "error" in _sev(lint_function_id("ingest.excel"))


def test_unknown_verb_is_info_not_error():
    findings = lint_function_id("sales.frobnicate_order")
    assert "info" in _sev(findings) and "error" not in _sev(findings)


def test_event_pascalcase():
    assert lint_event("ReportPublished") == []
    assert "warn" in _sev(lint_event("report_published"))


def test_process_id_should_be_result_noun():
    assert "warn" in _sev(lint_process_id("report.create"))
    assert lint_process_id("composition.board_pack") == []


def test_contract_flags_bc_prefix_mismatch():
    meta = {"id": "facts.extract", "bounded_context": "Financial Reporting", "emits": ["FactsExtracted"]}
    assert any("Bounded-Context-Slug" in f.message for f in lint_contract(meta))
