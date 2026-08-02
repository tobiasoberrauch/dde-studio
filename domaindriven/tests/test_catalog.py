"""Catalog: to_meta ↔ from_dict Round-Trip, JSON/YAML, contracts()."""
import pytest

from domaindriven import CapabilityContract, Param, REGISTRY, contracts, register, to_json
from domaindriven.catalog import contract_from_yaml, to_yaml


def _noop(a, c):
    return {}


def _rich():
    return CapabilityContract(
        id="reporting.extract_facts", description="d", category="DATA", returns="r", handler=_noop,
        bounded_context="Financial Reporting", decision="deterministic",
        invariants=("verändert keinen Zahlenwert",), emits=("FactsExtracted",),
        roles=("pipeline",), audit=True,
        params=[Param(name="mode", type="enum", enum=("fast", "full"), required=True)],
    )


def test_meta_roundtrip_is_lossless():
    c = _rich()
    m1 = c.to_meta()
    assert CapabilityContract.from_dict(m1, _noop).to_meta() == m1


def test_yaml_roundtrip_is_lossless():
    m1 = _rich().to_meta()
    assert contract_from_yaml(to_yaml(m1), _noop).to_meta() == m1


def test_from_dict_rejects_unknown_field():
    with pytest.raises(ValueError):
        CapabilityContract.from_dict(
            {"id": "a.b", "description": "d", "category": "C", "returns": "r", "bogus": 1}, _noop
        )


def test_contracts_lists_registered():
    REGISTRY.clear()
    register(_rich())
    ids = [m["id"] for m in contracts()]
    assert "reporting.extract_facts" in ids
    assert to_json(contracts()).startswith("[")
