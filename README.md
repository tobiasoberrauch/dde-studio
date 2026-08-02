# DDE — Domain-Driven Enterprise

Monorepo für das **Domain-Driven Enterprise**-Ökosystem: Struktur (DDD) → Wissen (DDI) →
Funktionen (DDF) → Kanäle (DDC), quer dazu Governance (DDG). Nichts wird erfunden, alles abgeleitet.

## Pakete

| Pfad | Was |
|---|---|
| [`domaindriven/`](domaindriven/) | **Function-First-Framework** (DDF) — Registry, `CapabilityContract`, Worker, Prozesse, Catalog/Schema, Naming-Linter, Temporal-Adapter. Python-Paket (Kern ohne Pflicht-Deps; `[yaml]`/`[temporal]`-Extras). Ziel: PyPI `domaindriven`. |
| [`studio/`](studio/) | **DDE Studio** — schema-getriebener Editor für CapabilityContracts (Formular statt YAML, Live-YAML/JSON, Registry-Browser, KI-Entwurf). Vite + React + TS. Deploy: GitHub Pages. |
| [`docs/`](docs/) | Der DDE-Rahmen als Referenz: [dde.md](docs/dde.md) (Überblick), [function-first.md](docs/function-first.md), [naming.md](docs/naming.md), [temporal.md](docs/temporal.md). |

## Framework lokal

```bash
cd domaindriven
python3 -m venv .venv && .venv/bin/pip install -e ".[all]"
.venv/bin/python -m pytest tests/ -q      # 20 Tests
.venv/bin/python examples/greeter.py
```

## Studio lokal

```bash
cd studio
npm install
npm run dev        # http://localhost:7050
```

Live: **https://tobiasoberrauch.github.io/dde/**
