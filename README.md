# DDE — Domain-Driven Enterprise

Monorepo für das **Domain-Driven Enterprise**-Ökosystem: Struktur (DDD) → Wissen (DDI) →
Funktionen (DDF) → Kanäle (DDC), quer dazu Governance (DDG). Nichts wird erfunden, alles abgeleitet.

## Pakete

| Pfad | Was |
|---|---|
| [`studio/`](studio/) | **DDE Studio** — schema-getriebener Editor für CapabilityContracts (Formular statt YAML, Live-YAML/JSON, Registry-Browser, KI-Entwurf). Vite + React + TS. Deploy: GitHub Pages. |

**Geplant:** `domaindriven/` (das Function-First-Framework, ausgezogen aus dem annual-report-Repo,
Ziel PyPI-Paket `domaindriven`), `docs/` (der DDE-Rahmen als Referenz).

## Studio lokal

```bash
cd studio
npm install
npm run dev        # http://localhost:7050
```

Live: **https://tobiasoberrauch.github.io/dde/**
