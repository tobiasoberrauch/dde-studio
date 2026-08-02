"""domaindriven.temporal_adapter — durable Ausführungs-Substrat via Temporal.

Dieselbe Naht wie InlineWorker/ThreadWorker (submit/result/run), aber die Ausführung läuft
durable über einen Temporal-Server: jede Funktion wird als Aktivität eines generischen
Wrapper-Workflows ausgeführt (Retries, Timeouts, Wiederaufnahme nach Crash übernimmt Temporal).
Prozesse (ProcessSpec) bilden 1:1 auf einen langlaufenden Temporal-Workflow ab, inklusive
menschlicher Gates (Signal) und Zwischenständen (Query).

WICHTIG — das Modul ist OHNE installiertes SDK importierbar. `temporalio` wird ausschließlich
lazy importiert; jede Nutzung ohne SDK endet in einem klaren RuntimeError. Der Default-Worker
des Frameworks (InlineWorker) bleibt unangetastet — Temporal wird erst per set_worker() aktiv.
"""
from __future__ import annotations

import asyncio
import uuid
from datetime import timedelta

# Nur Framework-interne, SDK-freie Importe auf Modulebene:
from domaindriven.worker import Handle, Job, Worker

ACTIVITY_NAME = "domaindriven.dispatch"        # eine Aktivität für ALLE Funktionen
DISPATCH_WORKFLOW = "domaindriven.DispatchWorkflow"  # generischer Ein-Funktions-Wrapper


# ─────────────────────────── SDK-Guard (lazy) ───────────────────────────

def _require_temporal() -> None:
    """Stellt sicher, dass das SDK vorhanden ist — sonst klare Handlungsanweisung."""
    try:
        import temporalio  # noqa: F401
    except ImportError as e:  # pragma: no cover - trivialer Guard
        raise RuntimeError(
            "Temporal-Adapter benötigt das SDK. Installation: pip install temporalio"
        ) from e


def _run_sync(coro):
    """Brücke sync→async für die synchrone Worker-Naht (submit/result/run). Ohne laufenden Loop
    genügt asyncio.run(); läuft bereits ein Loop, weichen wir in einen Thread mit eigenem Loop aus.

    WARNUNG (Review-Fund): Diese Brücke BLOCKIERT den aufrufenden Thread bis zur Fertigstellung.
    - run() = execute_workflow wartet auf den KOMPLETTEN Workflow (inkl. menschlicher Gates) —
      für gate-behaftete Prozesse potenziell unbegrenzt. Nutze dafür start_workflow direkt (Demo).
    - Rufe die SYNCHRONE Naht NIEMALS aus dem Event-Loop-Thread auf, auf dem der Temporal-Worker
      selbst läuft → Deadlock. In async-Kontexten (FastAPI) stattdessen die nativen
      arun/asubmit/aresult verwenden oder invoke() via asyncio.to_thread(...) auslagern."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    import concurrent.futures
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as ex:
        return ex.submit(lambda: asyncio.run(coro)).result()


# ─────────────────────────── Retry/Timeout-Ableitung ───────────────────────────

def _max_attempts(contract) -> int:
    """Temporal zählt Versuche inklusive Erstversuch → retries+1. Ist die Fähigkeit NICHT
    idempotent, sind automatische Retries unsicher (Doppel-Seiteneffekte): dann genau 1 Versuch."""
    return contract.retries + 1 if contract.idempotent else 1


def activity_options(contract) -> dict:
    """Leitet die ActivityOptions aus dem Vertrag ab: Pflicht-Timeout aus contract.timeout,
    RetryPolicy aus retries (+ Idempotenz-Sicherung). Rückgabe als kwargs-dict, das direkt an
    workflow.execute_activity(**opts) übergeben werden kann.

    Begründung Timeout-Pflicht: Temporal verlangt für execute_activity mindestens ein Timeout;
    ohne start_to_close_timeout würde der Aufruf abgelehnt. Wir nutzen den fachlichen SLA aus
    dem Contract statt eines willkürlichen Defaults."""
    from temporalio.common import RetryPolicy
    return {
        "start_to_close_timeout": timedelta(seconds=contract.timeout),
        "retry_policy": RetryPolicy(maximum_attempts=_max_attempts(contract)),
    }


# ─────────────────────────── Aktivität (generisch) ───────────────────────────

async def _dispatch_impl(fid: str, args: dict, ctx: dict) -> dict:
    """Die EINE Aktivität: sucht den Contract in der REGISTRY und ruft dessen Handler auf.

    Handler sind laut Framework SYNC (spec.sync == True) und dürfen blockieren (I/O, CPU).
    Eine Temporal-Aktivität läuft im Event-Loop des Workers — ein blockierender sync-Call würde
    den Loop (und damit Heartbeats + andere Aktivitäten) einfrieren. Deshalb lagern wir den
    Handler mit asyncio.to_thread() in den Default-Threadpool aus: der Loop bleibt frei.

    KEIN Inline-Retry hier: die Wiederholung übernimmt Temporals RetryPolicy (siehe
    activity_options). Damit vermeiden wir das doppelte Retry, das _execute() aus worker.py
    hätte — wir rufen den Handler genau einmal auf."""
    from domaindriven.core import REGISTRY
    from temporalio.exceptions import ApplicationError

    spec = REGISTRY.get(fid)
    if spec is None:
        # Unbekannte fid ist ein Programmierfehler, kein transienter — nicht wiederholen.
        raise ApplicationError(f"Unbekannte Funktion: {fid}", type="UnknownFunction",
                               non_retryable=True)
    return await asyncio.to_thread(spec.handler, args, ctx)


def _make_activity():
    """Dekoriert die Aktivität lazy (SDK erst hier nötig). @activity.defn hängt nur Metadaten an
    und gibt die Funktion zurück — daher problemlos zur Laufzeit anwendbar."""
    from temporalio import activity
    return activity.defn(name=ACTIVITY_NAME)(_dispatch_impl)


# ─────────────────────────── Ein-Funktions-Wrapper-Workflow ───────────────────────────

def _bind(fn, cls_name: str, method: str):
    """Setzt __qualname__/__module__ so, dass die Workflow-Dekoratoren die Funktion NICHT als
    'local class' ablehnen (@workflow.run/.signal/.query verbieten '<locals>' im __qualname__,
    weil eine sandbox-re-importierte Klasse global auffindbar sein müsste). Wir bauen die Klasse
    dynamisch via type() und übergeben das Klassenobjekt direkt an den Worker (sandboxed=False),
    also ist die Namensauflösung hier nicht nötig — das Umschreiben ist legitim und sicher."""
    fn.__qualname__ = f"{cls_name}.{method}"
    fn.__module__ = __name__
    return fn


def _build_dispatch_workflow():
    """Generischer Workflow, der EINE Funktion durable ausführt. Timeout/max_attempts werden als
    (serialisierbare) Argumente hereingereicht, damit der Workflow-Body deterministisch bleibt und
    NICHT selbst in die REGISTRY greifen muss.

    sandboxed=False, weil die Klasse lazy (erst bei SDK-Verfügbarkeit) und dynamisch gebaut wird —
    nicht als Modul-Top-Level-Symbol re-importierbar, was die Temporal-Sandbox voraussetzt. Der
    Body ist reine Orchestrierung (nur execute_activity) und damit deterministisch — die Sandbox
    ist hier kein Sicherheitsverlust."""
    from temporalio import workflow
    from temporalio.common import RetryPolicy

    async def run(self, fid: str, args: dict, ctx: dict,
                  timeout_s: int, max_attempts: int) -> dict:
        return await workflow.execute_activity(
            ACTIVITY_NAME,
            args=[fid, args, ctx],
            start_to_close_timeout=timedelta(seconds=timeout_s),
            retry_policy=RetryPolicy(maximum_attempts=max_attempts),
        )

    cls = type("DispatchWorkflow", (object,),
               {"run": workflow.run(_bind(run, "DispatchWorkflow", "run"))})
    return workflow.defn(name=DISPATCH_WORKFLOW, sandboxed=False)(cls)


# ─────────────────────────── Prozess → Workflow (dynamisch) ───────────────────────────

def build_workflow(process):
    """Baut zur Laufzeit eine @workflow.defn-Klasse aus einem ProcessSpec.

    Abbildung der Schritt-Typen:
      input  → run()-Argument (der Nutzer liefert die Daten beim Start; kein Aktivitätsaufruf)
      action → workflow.execute_activity(dispatch, [ref, args, ctx], **activity_options(contract))
      gate / human_in_the_loop → @workflow.signal approve()/reject() + workflow.wait_condition(...)
      view   → @workflow.query state() (Zwischenstand ohne State-Mutation)

    Wie wird @workflow.defn auf eine DYNAMISCH gebaute Klasse angewandt? @workflow.defn ist ein
    gewöhnlicher Klassendekorator, d. h. eine Funktion Klasse→Klasse. Wir bauen den Klassenkörper
    als Namespace-dict, erzeugen die Klasse mit type(name, (object,), ns) und rufen anschließend
    workflow.defn(...)(Klasse) auf — exakt das, was die @-Syntax intern tut. Die Methoden tragen
    ihre Rollen-Marker (@workflow.run/.signal/.query), die defn beim Scannen der Klasse einsammelt.

    Determinismus: Der Workflow-Body macht ausschließlich Orchestrierung (execute_activity,
    wait_condition) — keinerlei I/O, keine Zeit-/Zufalls-/Netz-Zugriffe. Aktivitäts-Optionen werden
    aus dem (statischen) Contract gelesen; das ist über Replays hinweg stabil."""
    from temporalio import workflow

    from domaindriven.core import REGISTRY

    steps = list(process.steps)
    gate_keys = [(s.ref or s.title) for s in steps if s.kind == "gate"]
    # Activity-Optionen je action-Schritt EINMAL beim Bauen einfrieren (Review-Fix): kein
    # REGISTRY-Zugriff im Workflow-Body → deterministisch über Replays hinweg, auch wenn die
    # Registry sich später ändert (Redeploy mit anderem timeout/retries).
    action_opts = {s.ref: activity_options(REGISTRY[s.ref]) for s in steps if s.kind == "action"}

    def __init__(self) -> None:
        self._results = {}
        self._state = "running"
        self._current = ""
        self._gates = {k: None for k in gate_keys}  # None | "approved" | "rejected"

    async def run(self, inputs: dict | None = None) -> dict:
        # 'input'-Schritte kommen als {ref: args, ...} beim Start herein.
        inputs = inputs or {}
        for s in steps:
            if s.kind == "input":
                continue
            if s.kind == "action":
                self._current = s.ref
                res = await workflow.execute_activity(
                    ACTIVITY_NAME,
                    args=[s.ref, inputs.get(s.ref, {}), {}],
                    **action_opts[s.ref],  # beim Bauen eingefroren → deterministisch
                )
                self._results[s.ref] = res
            elif s.kind == "gate":
                key = s.ref or s.title
                self._current = key
                # Auf menschliche Entscheidung warten (Signal setzt den Gate-Status).
                await workflow.wait_condition(lambda k=key: self._gates.get(k) is not None)
                if self._gates[key] == "rejected":
                    self._state = "rejected"
                    return {"ok": False, "state": "rejected", "at": key,
                            "results": self._results}
            elif s.kind == "view":
                # Zwischenstand ist per state()-Query abrufbar; kein Aktivitätsaufruf nötig.
                self._current = s.ref or s.title
        self._state = "done"
        return {"ok": True, "state": "done", "results": self._results}

    def approve(self, gate: str = "") -> None:
        # Signal: KEIN Rückgabewert. gate leer → das aktuell wartende Gate.
        key = gate or self._current
        if key in self._gates:
            self._gates[key] = "approved"

    def reject(self, gate: str = "") -> None:
        key = gate or self._current
        if key in self._gates:
            self._gates[key] = "rejected"

    def state(self) -> dict:
        # Query: sync, KEINE State-Mutation, liefert den Zwischenstand (Kopien, keine Referenzen).
        return {"state": self._state, "current": self._current,
                "results": dict(self._results), "gates": dict(self._gates)}

    cls_name = f"Process_{process.id.replace('.', '_')}"
    namespace = {
        "__init__": __init__,
        "run": workflow.run(_bind(run, cls_name, "run")),
        "approve": workflow.signal(name="approve")(_bind(approve, cls_name, "approve")),
        "reject": workflow.signal(name="reject")(_bind(reject, cls_name, "reject")),
        "state": workflow.query(name="state")(_bind(state, cls_name, "state")),
    }
    cls = type(cls_name, (object,), namespace)
    return workflow.defn(name=process.id, sandboxed=False)(cls)


# ─────────────────────────── Worker-Naht ───────────────────────────

class TemporalWorker(Worker):
    """Durable-Substrat: erfüllt submit/result/run wie die Basisklasse, führt Funktionen aber über
    Temporal aus. Konstruktor nimmt einen bereits verbundenen Client + die task_queue.

    run(job) = ein Aufruf des generischen DISPATCH_WORKFLOW, der die Dispatch-Aktivität mit den
    ActivityOptions des Contracts ausführt → durable, mit Retry/Timeout aus dem Vertrag.

    Hinweis zu job.on_event: der Streaming-Callback ist NICHT serialisierbar und über die
    Temporal-Grenze nicht transportierbar — er wird bewusst weggelassen (Fortschritt liefe sonst
    über Heartbeats/Signale). args/ctx müssen JSON-serialisierbar sein."""
    name = "temporal"

    def __init__(self, client, task_queue: str):
        _require_temporal()
        self._client = client
        self._task_queue = task_queue

    # --- async Kern ---
    async def _run_async(self, job: Job) -> dict:
        from domaindriven.core import REGISTRY
        spec = REGISTRY.get(job.fid)
        if spec is None:
            return {"ok": False, "code": "not_found", "error": f"Unbekannte Funktion: {job.fid}"}
        wf_id = f"dd-{job.fid}-{uuid.uuid4().hex[:12]}"
        return await self._client.execute_workflow(
            DISPATCH_WORKFLOW,
            args=[job.fid, job.args, job.ctx, spec.timeout, _max_attempts(spec)],
            id=wf_id,
            task_queue=self._task_queue,
        )

    async def _submit_async(self, job: Job) -> Handle:
        from domaindriven.core import REGISTRY
        spec = REGISTRY[job.fid]
        wf_id = f"dd-{job.fid}-{uuid.uuid4().hex[:12]}"
        await self._client.start_workflow(   # nur einreihen, nicht auf Ergebnis warten
            DISPATCH_WORKFLOW,
            args=[job.fid, job.args, job.ctx, spec.timeout, _max_attempts(spec)],
            id=wf_id,
            task_queue=self._task_queue,
        )
        return Handle(id=wf_id)

    async def _result_async(self, handle: Handle) -> dict:
        wf = self._client.get_workflow_handle(handle.id)
        return await wf.result()

    # --- native async Naht (bevorzugt in async-Kontexten; vermeidet die blockierende sync-Brücke) ---
    async def arun(self, job: Job) -> dict:
        return await self._run_async(job)

    async def asubmit(self, job: Job) -> Handle:
        return await self._submit_async(job)

    async def aresult(self, handle: Handle) -> dict:
        return await self._result_async(handle)

    # --- synchrone Naht (Worker-Contract; blockiert — siehe _run_sync-Warnung) ---
    def submit(self, job: Job) -> Handle:
        return _run_sync(self._submit_async(job))

    def result(self, handle: Handle) -> dict:
        return _run_sync(self._result_async(handle))

    def run(self, job: Job) -> dict:
        # execute_workflow = start + await result in einem Zug (durable). Blockiert bis Ende.
        return _run_sync(self._run_async(job))


# ─────────────────────────── Worker-Prozess starten ───────────────────────────

async def run_worker(client, task_queue: str, processes: list) -> None:
    """Startet einen Temporal-Worker auf task_queue mit der Dispatch-Aktivität, dem generischen
    Ein-Funktions-Wrapper-Workflow und je einem generierten Workflow pro ProcessSpec. Läuft bis
    zum Shutdown (await worker.run())."""
    _require_temporal()
    from temporalio.worker import Worker as TemporalRuntimeWorker

    activity_fn = _make_activity()
    workflows: list = [_build_dispatch_workflow()]
    workflows.extend(build_workflow(p) for p in processes)

    worker = TemporalRuntimeWorker(
        client,
        task_queue=task_queue,
        workflows=workflows,
        activities=[activity_fn],
    )
    await worker.run()
