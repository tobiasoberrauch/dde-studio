# DDE-Namens- und Schnitt-Schema für Funktionen & Prozesse

Verbindliches Schema für die Benennung und den fachlichen Schnitt der `CapabilityContract`s
(`backend/domaindriven/core.py`) und `ProcessSpec`s (`backend/domaindriven/process.py`).
Ziel: Jede ID ist aus der **Ubiquitous Language** ableitbar, kanalunabhängig und stabil.
Grundlage sind die real bestehenden Nähte: `CapabilityContract.id`, `.bounded_context`,
`.emits` (Domain Events), `.invariants`; `ProcessSpec.id`, `.steps[].ref`.

> Merksatz: **Der Name beschreibt *was fachlich passiert*, nicht *wie* oder *wo* es läuft.**
> `render.pdf` beschreibt ein Format — falsch. `rendering.render_report` beschreibt eine
> fachliche Fähigkeit — richtig; „PDF" ist ein Kanal/Parameter, kein Namensbestandteil.

---

## 1. Funktions-ID-Schema

```
<bounded_context>.<verb>_<objekt>
```

- **Kleinschreibung**, punkt-getrennt für die Kontext-Grenze, `snake_case` im Suffix.
- **Präfix = Bounded Context** (Slug), nicht die technische Kategorie und nicht das Aggregat allein.
- **Suffix = `verb_objekt`**: Verb zuerst (die Absicht), dann das Objekt-Nomen (das Aggregat).
- Genau **ein** Bounded Context pro Funktion. Genau **ein** Verb. Genau **ein** Objekt-Nomen.

### Bounded-Context-Slugs (aus den real vergebenen `bounded_context`-Werten)

| `bounded_context` (Ist) | Slug |
|---|---|
| Document Ingestion | `ingestion` |
| Financial Reporting | `reporting` |
| Narrative Generation → *besser* Reporting-Narrativ | `narrative` |
| Compliance & Assurance | `assurance` |
| Report Rendering | `rendering` |
| Report Composition | `composition` |
| Publication | `publication` |
| Process Orchestration | `orchestration` |
| Capability Catalog / Governance | `catalog` |
| Demo | `demo` |

### Verb-Vokabular je Funktionstyp (geschlossen — kein Synonym-Wildwuchs)

| Funktionstyp | erlaubte Verben | Bedeutung |
|---|---|---|
| **Command** (verändert ein Aggregat) | `extract`, `generate`, `draft`, `assemble`, `sync`, `tune`, `scaffold` | imperativ; erzeugt/ändert genau ein Aggregat |
| **Query** (liest, ohne zu ändern) | `get`, `list`, `preview`, `summary`, `inspect`, `map` | idempotent, seiteneffektfrei |
| **Decision** (fachliche Entscheidung, DDI) | `decide`, `classify` | Ergebnis ist eine Einstufung |
| **Validation** (prüft gegen Invarianten) | `validate`, `verify`, `audit` | liefert Befund, ändert Fachdaten nicht |
| **Calculation** | `compute` | reine Berechnung |
| **Transformation** | `convert`, `render` | Repräsentation A → B |
| **Publication** | `publish`, `export` | verlässt die Systemgrenze |
| **Orchestration** | `build`, `compose` | ruft mehrere Funktionen; kein eigenes Aggregat |

**Query-Typ genau treffen:** `list` → Kollektion (Plural-Objekt), `get`/`preview`/`summary` → ein
Aggregat (Singular). `list` und `preview` sind Query — nie mit einem Command mischen.

### Regeln für das Objekt-Nomen

1. **Aus der Ubiquitous Language**, Fachbegriff: `facts`, `narrative`, `report`, `numbers`,
   `contract`, `catalog`, `charts`, `maps`, `layout` — nie `pdf`, `excel`, `json`, `dict`, `row`.
2. **Numerus folgt dem Ergebnis:** eine Menge → Plural (`extract_facts`, `list_processes`),
   ein einzelnes Aggregat → Singular (`generate_narrative`, `publish_report`).
3. **Ausnahme „Objekt = Aggregat, das den Kontext benennt":** Ist das Objekt identisch mit dem
   Aggregat, das dem Bounded Context den Namen gibt, darf das Objekt entfallen —
   `catalog.export` (statt `catalog.export_catalog`), `demo.showcase`. Sonst nie weglassen.
4. **Format/Kanal gehört NICHT in den Namen** — das ist `channels` / ein `Param`
   (`kanalunabhängig`, siehe `CapabilityContract.channels`).

---

## 2. Event-Namen (Domain Events, Feld `emits`)

```
<Objekt><PartizipPerfekt>          # PascalCase, Vergangenheit, ohne Präfix
```

- Beschreibt eine **abgeschlossene fachliche Tatsache**: `FactsExtracted`, `NarrativeGenerated`,
  `NumbersAudited`, `ReportAssembled`, `ReportPublished`, `ContractDrafted`.
- Objekt und Partizip spiegeln `verb_objekt` der auslösenden Funktion:
  `reporting.extract_facts` → `FactsExtracted`; `assurance.audit_numbers` → `NumbersAudited`.
- **Immer Vergangenheit, nie Imperativ** (`ExtractFacts` ✗). Genau ein Event pro fachlicher
  Zustandsänderung.

> **Real zu korrigieren:** `PageMapbuilt` verletzt PascalCase → **`PageMapBuilt`**.

---

## 3. Prozess-Namen (`ProcessSpec.id`)

```
<kontext>.<ziel>                   # Ziel als ERGEBNIS-NOMEN, nicht als Verb
```

Ein Prozess ist eine benannte Komposition (`steps[].ref` → Funktions-IDs). Sein Name benennt das
**fachliche Ergebnis**, nicht die Tätigkeit — der Prozess ist das *Was*, die Funktionen sind das *Wie*.

| Ist (Verb-orientiert) | Besser (Ergebnis-Nomen) |
|---|---|
| `report.create` | `reporting.report` |
| `pdf.verify` | `assurance.number_assurance` |
| `report.optimize` | `narrative.refinement` |
| `board.pack` | `composition.board_pack` |
| `report.compare` | `assurance.report_comparison` |

`board.pack` ist bereits gut (Ergebnis „Board-Pack"). Titel (`title`) bleibt frei formuliert
(„Bericht erstellen") — die **ID** ist das stabile Nomen.

---

## 4. Granularitäts-Leiter & Schnitt-Regeln

```
Function   <   Subflow        <   Flow            <   Prozess
1 Aggregat     1..n Functions     1..n Subflows       benannte Komposition (ProcessSpec)
```

| Ebene | Definition | Artefakt |
|---|---|---|
| **Function** | Eine Absicht auf **einem Aggregat**, innerhalb **einer Konsistenzgrenze**. | `CapabilityContract` |
| **Subflow** | Feste Kette von Functions ohne Nutzer-Gate (rein technisch zusammengezogen). | interne Komposition / `orchestration.*` Command |
| **Flow** | Fachlicher Abschnitt mit Zwischenergebnis, ggf. `view`-Schritt. | Gruppe von `Step`s |
| **Prozess** | Benannte, gate-fähige Komposition über Aggregat-/Kontextgrenzen. | `ProcessSpec` |

### Schnitt-Regeln (wo endet eine Funktion, wo beginnt ein Prozess?)

1. **Aggregat-orientiert:** Eine **Command-Funktion = genau ein Aggregat / eine Konsistenzgrenze.**
   Berührt eine Operation zwei Aggregate transaktional getrennt → zwei Funktionen + ein Prozess.
2. **Schnitt entlang Invarianten:** Was **atomar zusammen gelten muss** (`invariants` teilen sich
   eine Grenze), gehört in **eine** Funktion. Was nacheinander konsistent wird, ist ein **Prozess**.
3. **Ein Bounded Context pro Funktion.** Überquert Logik eine Kontextgrenze → das ist ein
   Prozess-Schritt (`Step.ref`), keine Funktion.
4. **Kanalunabhängig:** Kein Schnitt nach UI/CLI/REST. Dieselbe Funktion bedient alle Kanäle
   (`channels` leer = alle). Ein `gate`/`view` ist ein **Prozess-Step**, nie Teil einer Funktion.
5. **Gate = Grenze:** Braucht der Ablauf eine menschliche Bestätigung (`human_in_the_loop` /
   `Step.kind = "gate"`), verläuft dort eine Prozessgrenze — nicht in einer Funktion versteckt.

---

## 5. Konsistenz-Regeln

- **Zeitform:** Funktionen/Prozesse **Präsens-Imperativ** im Verb (`extract`), Events **Perfekt**
  (`Extracted`). Nie mischen.
- **Numerus:** Objekt-Nomen im Numerus des Ergebnisses (§1.2). `list_*` immer Plural.
- **Nur Ubiquitous Language:** keine Tech-/Format-/Typ-Begriffe (`pdf`, `json`, `dict`, `row`,
  `dataframe`, `db`, `api`, `handler`) in IDs oder Event-Namen.
- **Ein Verb pro ID:** `compose.assemble` (zwei Orchestrierungs-Verben) ist redundant → ein Verb.
- **Stabilität:** IDs sind ein Vertrag (REST/CLI/Tool). Umbenennen = Version + Alias, nie stiller
  Bruch (`FunctionSpec`-Alias-Muster als Vorbild).
- **Geschlossenes Vokabular:** Nur Verben aus §1. Neues Verb erfordert Aufnahme in diese Tabelle.

---

## 6. Anti-Patterns (mit Gegenbeispiel)

| Anti-Pattern | Beispiel (Ist) | Warum falsch | Besser |
|---|---|---|---|
| **Format als Objekt** | `render.pdf` | PDF ist Kanal, kein Fachobjekt | `rendering.render_report` (+ `channels`/Param) |
| **Objekt.Verb (Reihenfolge)** | `facts.extract` | Absicht kommt zuletzt, Präfix ist kein Kontext | `reporting.extract_facts` |
| **Kategorie statt Kontext** | `report.generate_narrative` | `report` ist Artefakt, kein BC | `narrative.generate_narrative` bzw. `reporting.generate_narrative` |
| **Doppel-Verb, kein Objekt** | `compose.assemble` | zwei Verben, kein Aggregat benannt | `composition.assemble_report` |
| **Aktivität als BC** | BC „Narrative Generation" | benennt Tätigkeit, nicht Domäne | BC „Reporting", Funktion `generate_narrative` |
| **Prozess mit Verb-ID** | `report.create` | Prozess ist ein Ergebnis, kein Befehl | `reporting.report` |
| **Event im Imperativ / falsch geschrieben** | `PageMapbuilt` | kein Perfekt-PascalCase | `PageMapBuilt` |
| **Kanal-Schnitt** | separate `*.rest` / `*.ui`-Funktion | verletzt Kanalunabhängigkeit | eine Funktion, `channels` steuert |

---

## 7. Definition of Done — Checkliste für einen Namen

- [ ] Präfix ist ein **Bounded Context** (Slug aus §1), nicht Kategorie/Aggregat/Kanal.
- [ ] Suffix ist **`verb_objekt`**; Verb aus dem geschlossenen Vokabular (§1).
- [ ] Objekt-Nomen stammt aus der **Ubiquitous Language**, kein Tech-/Format-Begriff.
- [ ] **Numerus** passt zum Ergebnis (`list_*` Plural, Einzel-Aggregat Singular).
- [ ] Funktion berührt **genau ein Aggregat / eine Konsistenzgrenze**, **einen** Bounded Context.
- [ ] Name ist **kanalunabhängig** (keine UI/CLI/REST/PDF-Spur).
- [ ] Passendes **Event** existiert: `<Objekt><Perfekt>`, PascalCase, spiegelt `verb_objekt`.
- [ ] Bei Prozess: ID ist **Ergebnis-Nomen** `<kontext>.<ziel>`, kein Verb.
- [ ] ID ist **stabil**; bei Umbenennung Version + Alias statt Bruch.

---

## 8. Bewertung der bestehenden IDs

Legende: ✅ konform · ⚠️ teilkonform · ❌ Umbenennen empfohlen.

| Ist-ID | Typ | Befund | Vorschlag | Bounded Context |
|---|---|---|---|---|
| `facts.extract` | Command | ❌ Objekt.Verb; Präfix ist Aggregat, kein BC | `reporting.extract_facts` | Financial Reporting |
| `facts.preview` | Query | ⚠️ Reihenfolge; sonst ok | `reporting.preview_facts` | Financial Reporting |
| `facts.summary` | Query | ⚠️ Objekt.Verb | `reporting.summary_facts` | Financial Reporting |
| `report.generate_narrative` | Command | ❌ `report` = Artefakt, nicht BC | `narrative.generate_narrative` | Reporting (nicht „Narrative Generation") |
| `report.provenance` | Query | ⚠️ Verb fehlt | `reporting.get_provenance` | Financial Reporting |
| `validate.facts` | Validation | ⚠️ Verb.Objekt ok, aber Präfix ≠ BC | `assurance.validate_facts` | Compliance & Assurance |
| `validate.compliance` | Validation | ⚠️ Präfix ≠ BC | `assurance.validate_compliance` | Compliance & Assurance |
| `audit.numbers` | Validation | ⚠️ `audit` als Präfix ist Verb, nicht BC | `assurance.audit_numbers` | Compliance & Assurance |
| `audit.preview` | Query | ⚠️ mischt Verb-Präfix + Query-Verb | `assurance.preview_audit` | Compliance & Assurance |
| `audit.structure` | Validation | ⚠️ Präfix ≠ BC | `assurance.audit_structure` | Compliance & Assurance |
| `audit.to_pdf` | Transformation | ❌ `to_pdf` = Format | `assurance.render_audit_trail` (Kanal PDF via Param) | Compliance & Assurance |
| `verify.pdf_numbers` | Validation | ❌ `pdf` im Objekt | `assurance.verify_report_numbers` | Compliance & Assurance |
| `verify.semantic_prep` | Command | ⚠️ `prep` unscharf | `assurance.prepare_semantic_check` | Compliance & Assurance |
| `ai.verify_semantic` | Decision/Validation | ❌ `ai` = Technik, kein BC | `assurance.verify_semantics` (`decision=ai_assisted`) | Compliance & Assurance |
| `ai.optimize_text` | Command | ❌ `ai` als Präfix | `narrative.tune_text` (`decision=ai_assisted`) | Reporting / Narrative |
| `ai.optimize_layout` | Command | ❌ `ai` als Präfix | `rendering.tune_layout` (`decision=ai_assisted`) | Report Rendering |
| `render.pdf` | Transformation | ❌ Format als Objekt | `rendering.render_report` | Report Rendering |
| `render.charts` | Transformation | ⚠️ Verb.Objekt; Präfix ≠ BC-Slug | `rendering.render_charts` | Report Rendering |
| `render.maps` | Transformation | ⚠️ wie oben | `rendering.render_maps` | Report Rendering |
| `render.board_assets` | Transformation | ⚠️ wie oben | `rendering.render_board_assets` | Report Rendering |
| `render.auto_tune` | Command | ⚠️ `auto_` überflüssig | `rendering.tune_layout` | Report Rendering |
| `compose.assemble` | Orchestration | ❌ Doppel-Verb, kein Objekt | `composition.assemble_report` | Report Composition |
| `compose.board_pack` | Orchestration | ⚠️ Verb fehlt | `composition.compose_board_pack` | Report Composition |
| `compose.compare` | Query | ⚠️ Objekt fehlt | `assurance.compare_reports` | Compliance & Assurance |
| `compose.compare_pdfs` | Query | ❌ `pdfs` = Format | `assurance.compare_reports` | Compliance & Assurance |
| `report.publish` | Publication | ⚠️ Objekt.Verb | `publication.publish_report` | Publication |
| `catalog.export` | Publication | ✅ Ausnahme §1.3 (Objekt = BC-Aggregat) | `catalog.export` | Capability Catalog |
| `contract.draft` | Command | ⚠️ Objekt.Verb | `catalog.draft_contract` | Capability Catalog |
| `contract.scaffold` | Command | ⚠️ Objekt.Verb | `catalog.scaffold_contract` | Capability Catalog |
| `ingest.excel` | Command | ❌ `excel` = Format, Verb fehlt | `ingestion.ingest_workbook` (Format via Param) | Document Ingestion |
| `ingest.pdf_to_markdown` | Transformation | ❌ zwei Formate im Namen | `ingestion.convert_document` | Document Ingestion |
| `ingest.inspect` | Query | ⚠️ Objekt fehlt | `ingestion.inspect_documents` | Document Ingestion |
| `pipeline.build_report` | Orchestration | ⚠️ `pipeline` = Technik | `orchestration.build_report` | Process Orchestration |
| `assets.sync` | Command | ⚠️ Objekt.Verb | `assets.sync_assets` → Ausnahme §1.3 → `assets.sync` | Report Rendering / Assets |
| `assets.showcases` | Query | ⚠️ Verb fehlt | `assets.list_showcases` | Report Rendering / Assets |
| `view.page_map` | Query | ⚠️ Verb fehlt | `rendering.map_pages` | Report Rendering |
| `view.page_render` | Transformation | ⚠️ Objekt.Verb | `rendering.render_page` | Report Rendering |
| `demo.showcase` | Query | ✅ Ausnahme §1.3 (BC = Demo) | `demo.showcase` | Demo |
| `process.list` | Query | ⚠️ Objekt.Verb; Präfix = BC ok | `orchestration.list_processes` | Process Orchestration |
| `process.get` | Query | ⚠️ Objekt.Verb | `orchestration.get_process` | Process Orchestration |

**Prozesse**

| Ist-ID | Befund | Vorschlag | Kontext |
|---|---|---|---|
| `report.create` | ❌ Verb-ID | `reporting.report` | Financial Reporting |
| `pdf.verify` | ❌ `pdf` + Verb | `assurance.number_assurance` | Compliance & Assurance |
| `report.optimize` | ❌ Verb-ID | `narrative.refinement` | Reporting / Narrative |
| `board.pack` | ✅ Ergebnis-Nomen | `composition.board_pack` | Report Composition |
| `report.compare` | ❌ Verb-ID | `assurance.report_comparison` | Compliance & Assurance |

---

### Migrations-Hinweis

IDs sind ein öffentlicher Vertrag (REST/CLI/Tool/`Step.ref`). Umbenennungen laufen wie der
bestehende `FunctionSpec`→`CapabilityContract`-Alias: **neue ID einführen, alte als Alias mit
`version`-Bump halten, `Step.ref` nachziehen, dann alte ID deprecaten** — nie still brechen.
