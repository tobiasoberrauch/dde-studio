# Domain-Driven Enterprise (DDE)

**Vom Domänenmodell zur ausführbaren, kontrollierten Unternehmensfähigkeit.**

DDE verbindet vier Disziplinen zu einer durchgehenden Ableitungskette. Grundprinzip, eine Regel:
**nichts wird erfunden, alles wird abgeleitet.** Struktur folgt aus der fachlichen Realität, Wissen
aus der Struktur, Funktionen aus Struktur und Wissen, Kanäle aus Funktionen, Kontrollen aus
Invarianten. Wo die Kette bricht, entstehen die typischen Enterprise-Pathologien: Fachlogik in der
UI, KI ohne Wissensherkunft, Compliance als nachträgliche Checkliste.

> **Domain-Driven Design endet beim Modell. Domain-Driven Enterprise führt es weiter — über das
> Wissen und die Funktion bis zur kontrollierten Wirkung.**

## Die Säulen

```
  Fachliche Realität
        │
        ▼
  DESIGN ──▶ INTELLIGENCE ──▶ DEV ──▶ CHANNELS
   DDD         DDI            DDF      DDC
  Struktur    Wissen         Können   Wirkung
        └───────────┬───────────┘
              GOVERNANCE · DDG  (Querschnitt)
```

| Säule | Leitfrage | Erzeugt | Umsetzung in diesem Repo |
|---|---|---|---|
| **DDD** — Design | Was ist wahr, wie hängt es zusammen? | Bounded Contexts, Ubiquitous Language, Aggregate, Invarianten, Domain Events | `bounded_context`, `invariants`, `emits` im Contract |
| **DDI** — Intelligence | Woher wissen wir es, wer entscheidet? | Knowledge Assets, Entscheidungsklassifikation, Evidenz/Konfidenz | `decision` (deterministic/expert/ai_assisted/ai_forbidden), `knowledge_sources`, `human_in_the_loop` |
| **DDF** — Dev/Functions | Welche Fähigkeit ist wie ausführbar? | **Capability Contracts**, Subflows, Flows, Prozesse | [`domaindriven`](../domaindriven/): `CapabilityContract`, `ProcessSpec` |
| **DDC** — Channels | Wie wird die Fähigkeit erreichbar? | Adapter, LLM-Tools, Agenten | `domaindriven.service` (REST), CLI, `to_tool_schemas()`, [`studio`](../studio/) |
| **DDG** — Governance | Woran erkennen wir, dass es richtig lief? | Kontrollen, Audit, Berechtigung, Versionierung | abgeleitet: Kontrollen aus `invariants`, Audit aus `emits`, Rechte aus `roles`; `catalog.check_naming`, Traceability-Matrix |

**Ableitungsregel:** Ein Artefakt einer späteren Säule ohne Verweis auf ein Artefakt einer früheren
ist ein Fehler, kein Feature.

## Die DDF-Säule konkret (dieses Repo)

Der **CapabilityContract** ist die vollständige, fachlich verständliche, kanalunabhängige Spezifikation
einer Fähigkeit — mehr als eine Methode. Eine Definition, erreichbar aus jedem Kanal über ein `invoke()`.

- **Naming & Schnitt:** [`naming.md`](naming.md) — durchsetzbar via `domaindriven.naming` / `catalog.check_naming`.
- **Function-First-Prinzip:** [`function-first.md`](function-first.md).
- **Durable Execution:** [`temporal.md`](temporal.md) — `decision="ai_assisted"` MUSS Activity sein;
  das ist exakt Temporals Determinismus-Grenze und der PTDS-Kern (Probabilistisches an die Ränder,
  deterministischer Kern).

## Reifegrad

| Stufe | Merkmal |
|---|---|
| 0 Implizit | Fachlogik in Köpfen/Tabellen |
| 1 Modelliert | DDD-Artefakte existieren |
| 2 Bewusst | Wissen/Entscheidungen explizit (DDI) |
| 3 Ausführbar | Capability Contracts produktiv (DDF) |
| 4 Kontrolliert | Kontrollen/Audit folgen aus dem Modell (DDG) |
| 5 Adaptiv | Agenten handeln sicher im Domänenraum |

## Zehn Prinzipien

1. Alles wird abgeleitet, nichts wird erfunden.
2. Die Domäne ist die führende Quelle, nicht das System.
3. Ein Begriff, ein Kontext, eine Bedeutung.
4. Konsistenzgrenzen klein halten.
5. Wissen ohne Quelle, Version und Gültigkeit ist kein Wissen.
6. Jede Entscheidung wird klassifiziert, bevor sie automatisiert wird.
7. Funktionen sind kanalunabhängig oder sie sind keine Funktionen.
8. Kein Kanal enthält Fachlogik.
9. KI entscheidet nicht, wo Menschen verantworten.
10. Kontrollen entstehen aus Invarianten, nicht aus Checklisten.

*Version 0.1 · Arbeitsstand · Tobias Oberrauch. Die Säulenfolge Design–Intelligence–Functions ergibt
gelesen **D-I-F** — der Markenkern im Aufbau selbst.*
