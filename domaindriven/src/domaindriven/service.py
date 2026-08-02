"""domaindriven.service — HTTP-Worker-Service, der Transport hinter der Worker-Schnittstelle.

Ein dauerhaft laufender Python-Prozess hält die Function Registry im RAM und führt Jobs
in-process aus (über den aktiven Worker). Aufrufer (Web-Routen, andere Dienste) erreichen
ihn per HTTP — KEIN Subprozess-Spawn mehr an der Grenze.

Endpoints:
  GET  /health                      → { ok, functions, worker }
  GET  /functions[?category=&tag=]  → Katalog (Metadaten)
  POST /invoke   { id, args, scopes } → Ergebnis (JSON)
  POST /stream   { id, args, scopes } → NDJSON-Stream (progress/phase/result)

Eine App startet den Dienst mit ihren Registry-Paketen:
    from domaindriven.service import serve
    serve(["functions", "processes"])          # Port aus FX_WORKER_PORT, Default 7040

Stdlib-only (http.server), threaded. Später gegen einen Queue-Worker austauschbar —
dieselbe Registry, dieselbe Worker-Schnittstelle.
"""
from __future__ import annotations

import importlib
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from domaindriven.core import invoke, list_functions
from domaindriven.worker import get_worker

_CODE_STATUS = {"not_found": 404, "forbidden": 403, "bad_request": 400}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):  # stumm
        pass

    def _cors(self) -> None:
        # Registry-Katalog ist read-safe — Browser-Clients (z. B. DDE Studio) dürfen lesen.
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def do_OPTIONS(self):  # CORS-Preflight (für POST /invoke aus dem Browser)
        self.send_response(204)
        self._cors()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _json(self, obj: dict, status: int = 200) -> None:
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self._cors()
        self.end_headers()
        self.wfile.write(body)

    def _body(self) -> dict:
        n = int(self.headers.get("Content-Length", 0) or 0)
        if not n:
            return {}
        try:
            return json.loads(self.rfile.read(n).decode("utf-8"))
        except json.JSONDecodeError:
            return {}

    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/health":
            self._json({"ok": True, "functions": len(list_functions()), "worker": get_worker().name})
        elif u.path == "/functions":
            q = parse_qs(u.query)
            self._json({"ok": True, "functions": list_functions(
                q.get("category", [None])[0], q.get("tag", [None])[0])})
        else:
            self._json({"ok": False, "error": "not found"}, 404)

    def do_POST(self):
        u = urlparse(self.path)
        body = self._body()
        fid = body.get("id")
        args = body.get("args") or {}
        ctx = {"scopes": body.get("scopes") or ["admin"]}
        if not fid:
            self._json({"ok": False, "error": "id fehlt"}, 400)
            return

        if u.path == "/invoke":
            result = invoke(fid, args, ctx)
            self._json(result, 200 if result.get("ok") else _CODE_STATUS.get(result.get("code") or "", 500))
            return

        if u.path == "/stream":
            # NDJSON: progress/phase kommen über on_event während der Ausführung, dann result.
            self.send_response(200)
            self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "close")
            self._cors()
            self.end_headers()

            def emit(ev: dict) -> None:
                try:
                    self.wfile.write((json.dumps(ev, ensure_ascii=False) + "\n").encode("utf-8"))
                    self.wfile.flush()
                except (BrokenPipeError, ConnectionResetError):
                    pass

            result = invoke(fid, args, ctx, on_event=emit)
            emit({"t": "result", **result})
            return

        self._json({"ok": False, "error": "not found"}, 404)


def serve(app_packages: list[str], port: int | None = None, host: str | None = None) -> None:
    """Lädt die Registry-Pakete (Import-Nebeneffekt: Selbst-Registrierung) und bedient HTTP.

    `app_packages` sind importierbare Paketnamen, deren Import die Funktionen/Prozesse
    registriert (z. B. ["functions", "processes"]). host/port aus den Argumenten oder aus
    FX_WORKER_HOST / FX_WORKER_PORT. Default-Host 127.0.0.1 (lokal sicher); im Container
    FX_WORKER_HOST=0.0.0.0 setzen, damit der gemappte Port erreichbar ist.
    """
    for pkg in app_packages:
        importlib.import_module(pkg)
    port = port or int(os.getenv("FX_WORKER_PORT", "7040"))
    host = host or os.getenv("FX_WORKER_HOST", "127.0.0.1")
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"fx worker service · http://{host}:{port} · {len(list_functions())} Funktionen · "
          f"worker={get_worker().name}", flush=True)
    server.serve_forever()
