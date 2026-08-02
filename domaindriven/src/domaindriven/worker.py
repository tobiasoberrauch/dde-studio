"""domaindriven.worker — die austauschbare Ausführungs-Substrat des Function-First-Frameworks.

Function-First-Idee: WAS ausgeführt wird (die Funktion) ist vom WIE/WO (inline, Thread-Pool,
verteilte Queue) getrennt. `invoke()` baut einen Job und übergibt ihn dem aktiven Worker.
Der Default ist InlineWorker (gleicher Prozess, kein Subprozess, keine Queue). Später kann man
per set_worker() z. B. einen ThreadWorker oder einen Queue-Worker (Redis/Celery/RQ) einsetzen,
OHNE dass ein einziger Aufrufer sich ändert.

Streaming ist app-agnostisch: eine Anwendung meldet per set_stream_resolver() an, welche
Funktions-IDs eine streaming-fähige run(args, on_event) anbieten. Ohne Resolver läuft alles
über den registrierten Handler.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Callable

EventFn = Callable[[dict], None]
StreamResolver = Callable[[str], "Callable[[dict, EventFn], dict] | None"]


@dataclass
class Job:
    """Eine Ausführungseinheit: Funktion + Argumente + Kontext (+ optionaler Fortschrittskanal)."""
    fid: str
    args: dict = field(default_factory=dict)
    ctx: dict = field(default_factory=dict)
    on_event: EventFn | None = None   # Streaming/Progress-Kanal (worker-agnostisch)


@dataclass
class Handle:
    """Referenz auf einen (evtl. asynchron laufenden) Job. Bei InlineWorker sofort fertig."""
    id: str
    _result: dict | None = None


class Worker:
    """Abstrakte Ausführungsschicht — der Job-Contract, den jeder Transport erfüllt.

    - submit(job) -> Handle   : Job annehmen (inline sofort, Queue: einreihen)
    - result(handle) -> dict  : Ergebnis abholen (inline: da; Queue: warten/pollen)
    - run(job) -> dict         : Bequemlichkeit = submit + result (synchron)
    Streaming läuft über job.on_event (worker-agnostisch).
    Ein konkreter Transport (HTTP-Service, Redis/Celery) implementiert genau diese drei Methoden.
    """
    name = "abstract"

    def submit(self, job: Job) -> Handle:
        raise NotImplementedError

    def result(self, handle: Handle) -> dict:
        raise NotImplementedError

    def run(self, job: Job) -> dict:
        return self.result(self.submit(job))


_seq = 0

# ─────────────────── Streaming-Resolver (app-seitig gesetzt) ───────────────────

_stream_resolver: StreamResolver | None = None


def set_stream_resolver(fn: StreamResolver | None) -> None:
    """App meldet an, wie eine Funktions-ID auf ihre streaming-fähige run(args, on_event) abbildet."""
    global _stream_resolver
    _stream_resolver = fn


def _execute(job: Job) -> dict:
    """Führt die Funktion im Prozess aus — kein Subprozess. Streaming via job.on_event, wenn die
    App für diese fid eine run(args, on_event) anbietet; sonst der registrierte Handler."""
    from domaindriven.core import REGISTRY
    spec = REGISTRY[job.fid]
    last: Exception | None = None
    for _ in range(spec.retries + 1):
        try:
            if job.on_event is not None and _stream_resolver is not None:
                stream_run = _stream_resolver(job.fid)
                if stream_run is not None:
                    return stream_run(job.args, job.on_event)
            return spec.handler(job.args, job.ctx)
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(0.4)
    raise last if last else RuntimeError("unbekannter Fehler")


class InlineWorker(Worker):
    """Standard: führt den Job sofort im selben Prozess aus — kein Subprozess, keine Queue."""
    name = "inline"

    def submit(self, job: Job) -> Handle:
        global _seq
        _seq += 1
        return Handle(id=f"inline-{_seq}", _result=_execute(job))

    def result(self, handle: Handle) -> dict:
        return handle._result if handle._result is not None else {"ok": False, "error": "kein Ergebnis"}


class ThreadWorker(Worker):
    """Wie InlineWorker, aber echt nicht-blockierend über einen Thread-Pool (kein Subprozess).

    submit() reiht ein und kehrt sofort zurück; result() wartet auf das Future. Platzhalter
    für einen späteren verteilten Queue-Worker — DIESELBE Schnittstelle (submit/result)."""
    name = "thread"

    def __init__(self, max_workers: int = 4):
        from concurrent.futures import ThreadPoolExecutor
        self._pool = ThreadPoolExecutor(max_workers=max_workers)
        self._futures: dict = {}

    def submit(self, job: Job) -> Handle:
        global _seq
        _seq += 1
        h = Handle(id=f"thread-{_seq}")
        self._futures[h.id] = self._pool.submit(_execute, job)
        return h

    def result(self, handle: Handle) -> dict:
        fut = self._futures.pop(handle.id, None)
        return fut.result() if fut is not None else {"ok": False, "error": "unbekannter Handle"}


# ─────────────────────── aktiver Worker (austauschbar) ───────────────────────

_active: Worker = InlineWorker()


def get_worker() -> Worker:
    return _active


def set_worker(worker: Worker) -> None:
    """Ersetzt das Ausführungs-Substrat (z. B. gegen einen Queue-Worker) — global, ein Ort."""
    global _active
    _active = worker
