# domaindriven ↔ Temporal

`domaindriven` beschreibt *was* das System kann (CapabilityContracts) und *unter welchem Vertrag*;
[Temporal](https://temporal.io) liefert *durable execution*. Beide sind komplementär — Temporal
dockt an **zwei bestehenden Nähten** an, ohne den Rest zu ändern:

1. **Worker-Substrat** (`domaindriven/worker.py`, `Worker.submit/result/run`) → `TemporalWorker`.
2. **Prozess-Ebene** (`ProcessSpec`) → generierter Temporal-Workflow.

Modul: `backend/domaindriven/temporal_adapter.py`. Es importiert `temporalio` **nur lazy** — ohne
installiertes SDK bleibt alles importierbar, der Default-`InlineWorker` unberührt; Temporal wird
erst per `set_worker(TemporalWorker(...))` aktiv.

## Mapping

| domaindriven | Temporal | Ableitung |
|---|---|---|
| Function (CapabilityContract) | **Activity** (`domaindriven.dispatch`, generisch) | `timeout` → `start_to_close_timeout` · `retries`(+idempotent) → `RetryPolicy(maximum_attempts)` |
| `invoke(fid)` (durable) | Wrapper-Workflow `DispatchWorkflow` → 1 Activity | es gibt kein `client.execute_activity` → Wrapper ist Pflicht |
| Process / `ProcessSpec` | **Workflow** (dynamisch via `build_workflow`) | Schritte deterministisch orchestriert |
| Step `action` | `workflow.execute_activity(dispatch, …)` | ActivityOptions **beim Bauen eingefroren** (deterministisch) |
| Step `gate` / `human_in_the_loop` | `@workflow.signal approve/reject` + `wait_condition` | menschliches Gate |
| Step `view` | `@workflow.query state()` | Zwischenstand ohne Seiteneffekt |
| Step `input` | `run()`-Argumente | |

## Determinismus (= PTDS)
Temporals Regel „Workflow-Code muss deterministisch sein, alle I/O in Activities" **ist** PTDS:
Handler (I/O, LLM) laufen als Activities; der Workflow-Body macht nur Orchestrierung. Das
`decision`-Feld sagt die Platzierung voraus — `ai_assisted` **muss** Activity sein. Sync-Handler
werden in der Activity via `asyncio.to_thread` ausgelagert, damit der Event-Loop frei bleibt.

## Ausführen (lokal)

```bash
pip install temporalio
temporal server start-dev          # lokaler Dev-Server auf :7233
PYTHONPATH=backend python3 scripts/temporal_demo.py
```

Die Demo (`scripts/temporal_demo.py`) verdrahtet einen Client, stellt per `set_worker` das Substrat
um, startet einen Temporal-Worker (Dispatch-Activity + alle Prozess-Workflows) und zeigt:
- eine **durable Einzel-Funktion** über `invoke("order.validate", …)`,
- den **langlaufenden Prozess** `order.fulfillment` (action→action→**gate**→action) mit Freigabe per
  `handle.signal("approve")` und Zwischenstand per `handle.query("state")`.

Beispiel-Funktionen/-Prozess: `scripts/example_orders.py` (Bounded Context `sales/order-fulfillment`,
Aggregat *Order* — bewusst **außerhalb** der Produktiv-Registry, nur für die Demo geladen).

## Vorsichtshinweise (aus dem adversarialen Review)
- **Sync-Naht blockiert:** `TemporalWorker.run/submit/result` blockieren den aufrufenden Thread bis
  zur Fertigstellung. In async-Kontexten (FastAPI) die nativen `arun/asubmit/aresult` nutzen; `invoke()`
  synchron **nie** aus dem Event-Loop-Thread des Workers aufrufen (→ Deadlock) — sonst via
  `asyncio.to_thread`.
- **Gate-behaftete Prozesse:** nicht über das synchrone `run()` starten (wartet ggf. unbegrenzt) —
  `client.start_workflow(process.id, …)` und per Signal weitertreiben (wie in der Demo).
