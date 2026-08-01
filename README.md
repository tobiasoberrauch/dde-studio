# DDE Studio

Schema-getriebener Editor für **CapabilityContracts** aus dem Framework
[`domaindriven`](https://pypi.org/project/domaindriven/) (Domain-Driven Functions / Domain-Driven Enterprise).

Statt eine YAML mit ~30 Feldern blind auszufüllen, führt ein Formular durch den Vertrag — nach
DDE-Säulen gruppiert (DDD · DDI · DDF · DDG · DDC), mit Feld-Doku, `decision`-Dropdown und
Parameter-Editor. Rechts entsteht **live** der gültige Contract als YAML **und** JSON.

## Features (Stufe 1 — standalone, kein Backend)

- **Formular statt YAML** — Felder nach Säule gruppiert, aufklappbar, mit Inline-Hilfe.
- **Live-Vorschau** — YAML/JSON in Echtzeit, mit `# yaml-language-server: $schema=`-Header.
- **Validierung** — Pflichtfelder, `decision`-Werte, Parameter ohne Namen, unbekannte Felder.
- **Round-Trip** — bestehenden Contract (YAML/JSON) laden, im Formular bearbeiten, neu exportieren.
- **Export/Copy/Download** — als `<id>.contract.yaml` oder `.json`.
- **Hell/Dunkel**, responsiv.

Das Feldmodell (`src/model/fields.ts`) spiegelt `CapabilityContract` aus `domaindriven/core.py`;
`public/contract.schema.json` ist das aus derselben Dataclass generierte JSON-Schema.

## Entwicklung

```bash
npm install
npm run dev        # http://localhost:7050
npm run build      # statischer Build nach dist/ (kein Server nötig)
```

## Roadmap

- **Stufe 2:** Live-Registry-Browser gegen einen laufenden `domaindriven`-Worker (`:7040`).
- **Stufe 3:** interaktives Traceability-Dashboard (DDE-Matrix, Filter nach Bounded Context/decision).

## Verwandt

- `domaindriven` — das Function-First-Framework (Registry, Worker, Prozesse, Catalog/Schema).
- `catalog.export` / `make catalog` erzeugt `contract.schema.json`, das dieses Studio nutzt.
