"""domaindriven — Function-First Framework.

Der Mechanismus, nicht die Fachlogik: eine Registry selbstbeschreibender Funktionen, eine
austauschbare Worker-Schicht (inline/thread/queue), ein Auto-Loader, ein HTTP-Service und
eine Prozess-Ebene darüber. App-agnostisch — eine Anwendung legt ihre Funktionen in einem
eigenen Paket ab und ruft load_package()/serve().

Typische Nutzung in einer App:

    # <app>/__init__.py
    from domaindriven import load_package
    from domaindriven.worker import set_stream_resolver
    load_package(__name__)                 # importiert alle <app>/<kat>/<name>.py

    # Funktion registrieren (in <app>/<kat>/<name>.py):
    from domaindriven import FunctionSpec, Param, register
    register(FunctionSpec(id="demo.hello", ..., handler=_handler))

    # Dienst starten:
    from domaindriven.service import serve
    serve(["<app>", "<app>_processes"])
"""
from __future__ import annotations

from domaindriven.core import (
    ALIASES,
    DECISION_KINDS,
    REGISTRY,
    CapabilityContract,
    FunctionSpec,
    Param,
    invoke,
    list_functions,
    register,
    to_tool_schemas,
)
from domaindriven.catalog import (
    catalog,
    contract_from_yaml,
    contracts,
    load_contract,
    to_json,
    to_yaml,
    traceability_markdown,
    traceability_rows,
)
from domaindriven.loader import load_package
from domaindriven.naming import Finding, lint_contract, lint_registry
from domaindriven.schema import contract_json_schema, scaffold_yaml
from domaindriven.process import (
    PROCESS_REGISTRY,
    ProcessSpec,
    Step,
    get_process,
    list_processes,
    register_process,
)
from domaindriven.worker import (
    Job,
    ThreadWorker,
    Worker,
    get_worker,
    set_stream_resolver,
    set_worker,
)

__all__ = [
    # Function Registry / Capability Contracts
    "REGISTRY", "ALIASES", "CapabilityContract", "FunctionSpec", "Param", "register", "invoke",
    "list_functions", "to_tool_schemas", "load_package", "DECISION_KINDS",
    # Worker
    "Job", "Worker", "ThreadWorker", "get_worker", "set_worker", "set_stream_resolver",
    # Prozesse
    "PROCESS_REGISTRY", "ProcessSpec", "Step",
    "register_process", "list_processes", "get_process",
    # Katalog / Traceability (JSON/YAML-Repräsentation) + Authoring (YAML → Contract)
    "catalog", "contracts", "to_json", "to_yaml",
    "traceability_rows", "traceability_markdown",
    "contract_from_yaml", "load_contract",
    # Authoring-Unterstützung: JSON-Schema + Scaffold (Editor-Autocomplete/Validierung)
    "contract_json_schema", "scaffold_yaml",
    # Naming-Schema (Linter)
    "lint_registry", "lint_contract", "Finding",
]
