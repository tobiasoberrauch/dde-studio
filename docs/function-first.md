# Function-First — Geschäftsfunktionen, Register & Prozesse

> Kleinste Baueinheit = **eine Geschäftsfunktion** (nicht Controller/Service/Modul).
> Jede Funktion beschreibt sich selbst (Metadaten), liegt **einmal** vor und wird über
> **ein Register** von austauschbaren Aufrufern (API, Worker, KI-Tool) aufgerufen.

## 1. Standortbestimmung — wo ihr schon Function-First seid

| Baustein Function-First | Ist-Zustand im Repo | Lücke |
|---|---|---|
| **Funktion = Logik, genau einmal** | ✅ jede Funktion lebt in `scripts/<name>.py` | — |
| **Aufrufer = dünne Adapter** | ✅ `frontend/src/app/api/*/route.ts` `exec`en die Skripte | teils Logik in der Route (z. B. Zahlensperre) |
| **Selbstbeschreibung (Metadaten)** | ⚠️ nur Docstring + Pfad-Konstanten | kein Schema (Params/Typ/Permission/Version/Timeout/Retry) |
| **Zentrales Register** | ❌ nicht vorhanden | „Was kann das System?" = Code lesen, kein Katalog |
| **Function-as-Tool (KI)** | ⚠️ ad hoc (optimize/verify rufen LLM) | Funktionen nicht als Tools registriert |
| **Cross-Cutting (Auth/Log/Retry)** | ⚠️ pro Route neu | nicht einheitlich an der Funktion |

**Kernaussage:** Die *Substanz* ist da (Logik einmal, Adapter dünn). Es fehlt die
**Verpackung als Register mit einheitlichen Metadaten** — dann bekommt ihr Permissions,
Tracing, Retries und KI-Tools „fast geschenkt".

---

## 2. Function Registry — der Katalog

Metadaten-Karte je Funktion. `id` = stabiler Name, `idem` = idempotent (mehrfach = gleiches
Ergebnis). Timeout/Retry/Permission sind **Zielwerte** (heute noch nicht erzwungen — genau das
liefert das Register).

### Kategorie DATA — Zahlen einlesen

```
id:          facts.extract
beschreibung: Liest alle Lucanet-Excel (Bronze) → normalisierte SSOT-Fakten
input:        bronze/*.xlsx  (Excel-Exporte GuV, Bilanz, Cashflow, Segmente, Kennzahlen)
output:       silver/facts.json  { facts:[{key,label,group,current,prior,unit,basis,source}], index }
kategorie:    DATA · idem: ja · timeout: 60s · retries: 0 · permission: pipeline:write
code:         scripts/extract_facts.py
```

### Kategorie NLG/AI — Texte

```
id:          report.generate_narrative
beschreibung: Erzeugt Auto-Sätze T1/T2 aus Fakten; HGB-Compliance-Vorprüfung
input:        silver/facts.json
output:       silver/generated_narrative.md   (Vergleichsartefakt, NICHT der Bericht)
kategorie:    NLG · idem: ja · timeout: 60s · retries: 0 · permission: pipeline:write
hinweis:      bricht bei CRITICAL-Compliance ab (z. B. HGB-003 Rohergebnis-Marge) — nicht bericht-blockierend
code:         scripts/generate_report.py
```
```
id:          ai.optimize_text
beschreibung: KI verbessert Wortlaut/Struktur der Gold-MD; Finanzzahlen GESPERRT
input:        { prompt, annotations[] }, gold.md, LLM (audius)
output:       gold.md (neu)  — nur wenn diffNumbers() unverändert, sonst verworfen (blocked)
kategorie:    AI · idem: nein · timeout: 300s · retries: 0 · permission: report:edit
guard:        numbers.ts::diffNumbers — jede Ziffer muss zeichengenau erhalten bleiben
code:         frontend/src/lib/llm.ts + api/optimize/route.ts (Guard) · streamt (NDJSON)
```
```
id:          ai.optimize_layout
beschreibung: KI schlägt Layout-Parameter (Ränder, Zeilenabstand, Schrift) als JSON vor
input:        { prompt }, aktuelle overrides, LLM
output:       gold/layout_overrides.json (geklemmt auf Whitelist-Grenzen)
kategorie:    AI · idem: nein · timeout: 120s · permission: report:edit
code:         api/optimize/route.ts (mode=layout)
```

### Kategorie VALIDATION — prüfen

```
id:          validate.facts
beschreibung: Freigabe-Gate. Bilanz-/GuV-Identitäten, Margen nachrechnen, Quellen-Abgleich,
              Text↔Zahl; optionale PTDS-LLM-Schicht (degradiert zu WARN, nie FAIL)
input:        silver/facts.json, gold.md, bronze/Sammlung*.xlsx
output:       silver/validation_report.md  →  { pass, warn, fail }   (FREIGABE nur bei fail=0)
kategorie:    VALIDATION · idem: ja · timeout: 120s · permission: pipeline:read
code:         scripts/validate_facts.py (+ ptds_validator, llm_provider)
```
```
id:          audit.numbers
beschreibung: Zieht JEDE Finanzzahl aus der Gold-MD, gleicht gegen SSOT-Darstellungen ab
input:        gold.md, silver/facts.json
output:       silver/number_audit.json  { total, ok, mismatch, unsourced, coverage, entries[] }
kategorie:    VALIDATION · idem: ja · timeout: 60s · permission: pipeline:read
kernfunktion: audit_text(text) — wiederverwendet von verify.pdf_numbers
code:         scripts/audit_numbers.py
```
```
id:          verify.pdf_numbers
beschreibung: Wie audit.numbers, aber für BELIEBIGES PDF; markiert Fundstellen im PDF
input:        <upload.pdf>  [--out annotiert.pdf]
output:       audit-json (+ page je Eintrag) + annotiertes PDF (rot=Abweichung, gelb=ohne Quelle)
kategorie:    VALIDATION · idem: ja · timeout: 120s · permission: verify:run
code:         scripts/verify_pdf.py (→ audit_numbers.audit_text)
```
```
id:          verify.semantic
beschreibung: KI ordnet Wert↔Kennzahl zu und meldet, wenn ein Wert nicht zur benannten Kennzahl passt
input:        <upload.pdf> → { text, facts[] } (prep) + LLM
output:       findings[] { kennzahl, wert_im_text, referenzwert, bewertung, textstelle }
kategorie:    AI+VALIDATION · idem: nein · timeout: 300s · permission: verify:run
code:         scripts/verify_semantic_prep.py + api/verify-semantic/route.ts · streamt (NDJSON)
```

### Kategorie RENDER — Bericht & Belege

```
id: render.charts        input: gold.md (history-data)      → assets/charts/*.png            idem:ja
id: render.maps          input: gold.md                     → assets/maps/karte_standorte.png idem:ja
id: render.board_assets  input: bronze Druck-PDF, gold.md   → assets/board/*.png (Unterschr.) idem:ja
id: render.pdf           input: gold.md, layout_overrides,  → gold/…_generated.pdf (21 S.)   idem:ja
                                assets/*, cover/backcover
id: audit.to_pdf         input: silver/number_audit.json    → gold/…_audit.pdf (Prüfprotokoll) idem:ja
kategorie: RENDER · timeout: 180s · permission: pipeline:write
code:      scripts/{make_charts,make_maps,make_board_assets,markdown_to_pdf,audit_to_pdf}.py
```

### Kategorie ASSET/VIEW — Frontend versorgen

```
id: assets.sync       → schreibt public/pdf/*.pdf, public/data/dashboard.json           idem:ja
id: assets.showcases  data/showcases/* → public/data/showcases.json                     idem:ja
id: view.page_map     bronze Druck-PDF + gold           → Kapitel↔Seiten-Mapping         idem:ja
id: view.page_render  doc,page                          → public/pdf/pages/<doc>_<n>.png + Wortboxen  idem:ja
kategorie: ASSET/VIEW · permission: pipeline:write / view:read
code:      frontend/sync_assets.py, scripts/{make_showcases,page_map,page_render}.py
```

### Kategorie COMPOSE — Versionen & Vergleich

```
id: compose.assemble  BASE_MD → immutable Version (rendern+validieren)  → gold/versions/  idem:nein
id: compose.compare   bronze Druck-PDF vs gold-PDF     → gold/compare/ (Seiten-Diff)      idem:ja
kategorie: COMPOSE · permission: report:write
code:      scripts/{assemble_report,compare_report}.py
```

---

## 3. Die Prozesse — jeder Schritt eine Funktion

### Prozess A · ERSTELLEN  (Excel → Bericht)   [Persona: Ersteller]

```
[Excel bronze/*.xlsx]
   │ 1  facts.extract              → silver/facts.json
   │ 2  report.generate_narrative  → silver/generated_narrative.md   (⚠ HGB-Check, nicht blockierend)
   │ 3  validate.facts             → { fail=0 }  ◀── FREIGABE-GATE
   │ 4  audit.numbers              → number_audit.json (Deckung %)
   │ 5  assets.showcases           → showcases.json
   │ 6  audit.to_pdf               → …_audit.pdf (Prüfprotokoll)
   │ 7  render.pdf                 → …_generated.pdf (21 S.)
   │ 8  assets.sync                → public/… (dashboard.json, PDFs)
[Bericht + Prüfprotokoll]
```
Aufrufer heute: `POST /api/run` (fehlertolerant, Urteil = `validate.facts.fail==0`).
**Fehlender Adapter:** `ingest.excel(upload)` → legt Datei in Bronze, dann Prozess A.
Vor-/Assets (`render.charts/maps/board_assets`) laufen bei Bedarf vor Schritt 7.

### Prozess B · REVIEWEN  (Wortlaut/Layout, Zahlen gesperrt)   [Reviewer]

```
[Gold-MD]
   │ 1a ai.optimize_text    (prompt/Markierung)  → gold.md′   ── diffNumbers-Guard ──▶ sonst VERWORFEN
   │ 1b ai.optimize_layout  (prompt)             → layout_overrides.json
   │ 2  render.pdf                                → …_generated.pdf
   │ 3  audit.numbers + validate.facts           → 0 FAIL bestätigt
   │ 4  assets.sync                               → Vorschau aktualisiert
[optimierter Bericht]
```
Aufrufer: `POST /api/optimize` (streamt). Unterstützend: `view.page_map`, `view.page_render`.

### Prozess C · PRÜFEN  (beliebiges PDF gegen Lucanet)   [Prüfer]

```
[Upload-PDF]
   │ 1  verify.pdf_numbers   → belegt/Abweichung/ohne-Quelle + annotiertes PDF (markiert)
   │ 2  verify.semantic      → Funde { Kennzahl ↔ Wert ↔ Referenz }   (optional, KI)
[Prüfergebnis + markierte Vorschau]
```
Aufrufer: `POST /api/verify-pdf`, `POST /api/verify-semantic`.

### Prozess D · FREIGEBEN   [Freigeber]

```
   │ 1  validate.facts (Stand)  → fail==0 ?  → frei : gesperrt
   │ 2  compose.assemble        → immutable Version in gold/versions/   (optional)
[freigegebener Bericht]
```
Aufrufer: Workbench liest `dashboard.json`; Versionierung via `compose.assemble`.

---

## 4. Aufrufer = austauschbare Adapter (heute)

| Funktion(en) | REST-Adapter | Worker | KI-Tool |
|---|---|---|---|
| Prozess A (1–8) | `/api/run` | — (könnte Celery/Cron) | — |
| ai.optimize_text/layout | `/api/optimize` | — | ✎ (ist selbst KI) |
| verify.pdf_numbers | `/api/verify-pdf` | — | 🔧 als Tool geeignet |
| verify.semantic | `/api/verify-semantic` | — | ✎ |
| view.page_map / page_render | `/api/page-map` / `/api/page-render` | — | — |
| audit.numbers (lesend) | `/api/audit` | — | 🔧 |

Dieselbe Funktion, drei Bestellwege — genau die „Speisekarte": Gast (API), Lieferdienst
(Worker), Roboter (KI) bestellen vom selben Katalog.

---

## 5. Implementierung — ein Register, sieben Zugriffskanäle

Umgesetzt in `scripts/fx_registry.py` (Kern) + dünne Adapter. **Eine** Funktion, überall
erreichbar; Logik bleibt in `scripts/*.py`.

- **Kern:** `fx_registry.py` — `FunctionSpec` (Metadaten-Schema: id, description, category,
  params[typ/required], returns, permission, version, timeout, retries, idempotent, tags),
  `register()`, `invoke(id, args, ctx)` mit Permission-/Param-/Timeout-/Retry-Durchsetzung,
  `list_functions()`, `to_tool_schemas()`. Aktuell **26 Funktionen** registriert
  (DATA·INGEST·NLG·AI·VALIDATION·RENDER·ASSET·VIEW·COMPOSE).

  Bewusst **nicht** registriert (kein eigenständiger CLI-Entry): `llm_provider`,
  `ptds_validator` (Libraries), `watch_facts` (Daemon), `benchmarking_service` (Service-Klasse).

| Kanal | Zugriff | Wie |
|---|---|---|
| **CLI** | `python3 scripts/fx.py …` | `list` · `describe <id>` · `invoke <id> '{json}'` · `tools` · `run-workflow <datei>` |
| **REST-API** | `GET /api/functions` · `POST /api/functions/invoke {id,args,scopes}` | dünner Next-Adapter, exect `fx.py` |
| **User Interface** | `/functions` | Katalog aus Metadaten + **auto-generiertes Formular** je Funktion → Ausführen |
| **Chatbot-Tool** | `fx tools` | 18 LLM-Tool-Schemas (name/description/input_schema) — direkt als Tools einhängbar |
| **Agent-Tool** | dito | Agent ruft `invoke(id, args)`; jede Funktion ist ein Tool |
| **Workflow** | `fx run-workflow workflows/erstellen.json` | Prozess als Liste von `{id, args, critical}` |
| **Cron** | Scheduler ruft `python3 scripts/fx.py invoke <id>` | z. B. nächtlich `validate.facts` / `audit.numbers` |

**Berechtigungen & Skalierung:** `invoke` prüft `spec.permission` gegen `ctx.scopes`
(403 bei fehlendem Scope), Pflichtparameter (400), setzt Timeout und wiederholt bei
`retries`. Weil Funktionen zustandslos und einheitlich sind, lassen sie sich beliebig
über Worker/Cron parallelisieren; Auth/Logging/Retry sitzen **einmal** im Register,
nicht pro Endpoint.

**Beispiele**
```bash
python3 scripts/fx.py list --category VALIDATION
python3 scripts/fx.py invoke validate.facts
python3 scripts/fx.py invoke verify.pdf_numbers '{"pdf":"data/gold/_TEST_falsche_zahlen.pdf"}'
python3 scripts/fx.py run-workflow workflows/erstellen.json
curl -s localhost:7030/api/functions | jq '.functions | length'
curl -sX POST localhost:7030/api/functions/invoke -d '{"id":"audit.numbers"}'
```

---

## 6. Was noch fehlt (Backlog)

1. **Metadaten-Schema** je Funktion: `{id, description, params[{name,type,required}], returns,
   permission, category, version, timeout, retries, idempotent}` — z. B. `functions/*.yaml` oder Decorator.
2. **Registry** (`function_registry.py`): `register()`, `get(id)`, `list(category|tag)`, `invoke(id, args)`
   — die eine Wahrheit „Was kann das System?".
3. **Adapter dünn machen:** API-Routen/Worker rufen nur noch `invoke(id, args)`; Cross-Cutting
   (Auth, Tracing, Retry, Timeout) einmal im Registry statt pro Route.
4. **Function-as-Tool:** registrierte Funktionen automatisch als KI-Tools exportieren
   (verify.pdf_numbers, audit.numbers, facts.extract sind sofort tool-fähig).
5. **Fehlende Funktion:** `ingest.excel(upload)` — „Original-Zahlen als Excel hochladen" im Erstellen-Modus.
6. **Versionierung:** `render.pdf`/`ai.optimize_text` mit Version + immutabler Ablage (compose.assemble).
