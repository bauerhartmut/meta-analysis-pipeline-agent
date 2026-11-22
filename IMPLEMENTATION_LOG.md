# IMPLEMENTATION_LOG — Umsetzung des Implementierungsauftrags (01.11.2026)

## Sprint 1 (nach §16 des Auftrags): Audit → Baseline → Tabellen-MVP

### 1. Audit / Bestandsaufnahme (Erfüllung §16.1–16.2)

- **Aktive Prozesse identifiziert:** Lauf `Mediterrane Ernährung…` (PID 44248) läuft; seine DB
  `data/research-mediterrane-ernaehrung-und-kardiovaskula-475855.db` wurde **nie geschrieben**;
  alle Messungen hier laufen read-only (`mode=ro`) auf **anderen** DBs.
- **Freie abgeschlossene Baseline-DB:** `research-exercise-and-depressive-symptoms-in-adul-bbb324.db`
  — deren Prozess (PID 25268) ist beendet (tasklist leer); zwei Closing-Reports liegen vor (12:41, 18:10).
- **Abweichungen zur Statusdokumentation:** Kein Git-Repository im Projekt (dieser Sprint legt eins an).
  Die Übergaben „TUDaGPT-Ladder“, Duplikat-DOI-Dedup, Leave-one-out, Subgruppen, Egger sind live im Code
  vorhanden; `llm_usage` wird global in `data/research-usage.db` geschrieben, die Topic-DBs tragen nur
  das leere Schema.

### 2. Phase 0 — Baseline-Kennzahlen (Auftrag §3)

**Umgesetzt:** `research_agent/metrics.py` — jede Kennzahl ist eine SQL-Abfrage gegen die
abgeschlossene DB, CLI `python -m research_agent.metrics <db>`; Artefakte in `data/baseline/`.
LLM-Zahlen kommen aus der(globalen) usage-DB (`--usage-db`), Suchzahlen aus `query_stats` — nichts wird
aus Logtexten geschätzt.

**Baseline (Exercise-Lauf, abgeschlossen, 18:10, via global-usage-db):**

```
Quellen: 440 gesamt / 440 unique / Relevanz ⌀ 0,398 (n=333, ≥0.25: 218)
Volltexte: 293 Dokumente, 293 Quellen mit Text, 8.903.205 Zeichen, 1463 Seiten
Screening: 145 include / 104 exclude
Effektzeilen: 129 gesamt / 93 im Zielmaß / 50 verworfen / 6 strittig / 105 mit geprüfter Quote
  Verwerfungsgründe: 'kein Effektwert gelesen': 37, "unbekannter Effekttyp '(leer)'": 13 (!)
Pools: 1 gepoolt (k = [19])
LLM: 17 628 Calls / 15 failed / 25.269.429 tokens
Suche: arxiv/crossref/europepmc/openalex/pubmed/semantic_scholar je 310 attempts
Lauf: 73 Zyklen, 262 028 s
```

- Wichtig: die 13 Zeilen mit „unbekannter Effekttyp ‚(leer)'" zeigen, dass der heute ausgetauschte
  Effekttyp-Bug in der Baseline-DB real aufgetreten ist — der Fix (meta/extraction) ist derselbe Code-Baum
  und wird erst zu einem zukünftigen Lauf quantifizierbar.
- Definitionstabelle und SQL schön in `data/baseline/exercise-bbb324-metrics.json/md`.

### 3. Phase 1 — Tabellen-Detektion und -Extraktion (Auftrag §4, MVP)

**Umgesetzt (deterministisch, keine neue Abhängigkeit):** `research_agent/research/table_extractor.py`
- Caption-Erkennung (Table N. / TABLE N: / Supplementary Table), Blockscan mit Zifferndichte/Umfeld —
  Prosa-Referenzen („Table 1. No sensitivity analyses …") werden **nicht** zu Blöcken.
- Effektzellen-Reader für real vorkommende Formate: `HR 0.72 (95% CI 0.55–0.94)`,
  `OR 0.92 (95% CI 0.85-0.99)`, `[β = -0.05, 95% CI = -0.06 – (-0.04)]` (inkl. EN-Dash,
  Negativwerten in Klammern, Komma- vs. Ganzzahl), `beta 0.14 (SE 0.03)`.
- Falsch-Positive entfernt: kleingeschriebenes „or" („… zero or 1+ …"), „or 4.8 to 7.1 METS".
- **Verbatim-Invariante:** Jeder Block-Body ist ein literaler Substring des Dokuments; quadrant
  der Extraktor grifft Tabellenzuweisungen, die Quote-Verifikation bleibt syntaktisch intakt
  (meta/extraction._store verifiziertVs the stored DB text).
- Datenbank: Tabell `extracted_tables` (migrationssicher, CREATE IF NOT EXISTS) + `Database.save_extracted_tables` /
  `get_extracted_tables`; method/token/name/cell belegbar.
- **Integration** in `orchestrator._work_item_effect_extraction`: Tabellenblöcke werden (max. 6, verbatim)
  an den Extraktions-Text angehängt und als Artefakt mit Span-Positiven gesichert.
- **Golden-Testset:** `data/golden_tables/case_001…003.json` (3 echte Layouts, manuell annotiert),
  `research_agent/tests/test_golden_tables.py` und `tests/test_table_extractor.py`.

**ADR (bewusst, dokumentiert):** Rendering-truerecovery mit Bounding Boxes (pdfplumber/PyMuPDF) und
Vision-Fallback sind **nicht** implementiert: nur `pypdf` ist installiert, und der Auftrag verbietet
blindlibrary-Installationen. Die Datentypen (`TableBlock`, `EffectCell.to_dict()`) sind bereits so geformt,
dass ein Seiten/Bounding-Box-Parser ohne Aufrufer-Anpassung einschieben kann.

### 4. Tests und Verifikation

- `pytest tests/test_table_extractor.py tests/test_golden_tables.py` → **10/10 grün**
  (Formatfälle, negative Fälle, Prosa-Caption ausgeschlossen, verbatim invariant).
- `pytest tests/test_work_queue.py tests/test_meta_extraction.py` → **73/73 grün**
- `pytest tests/test_e2e.py` (kompletter Orchestrator mit Fake-Backend) → **2/2 grün, 81 s**.
- `py_compile` für metrics, table_extractor, database, orchestrator: grün.
- DB-Roundtrip für `extracted_tables` an `:memory:` geprüft.
- Live-Materialprobe: 4 Volltexte aus `data/fulltext` → 4 Tabellenblock-Erkennungen / 75 Effektzellen.

### 5. Offene Punkte (nächste Sprints, Priorität wie im Auftrag)

1. **Golden-Set erweitern auf ≥30 Layouts/≥100 annotierte Zellen** (Auftrag §4.2 Abnahme). Auf
   `grep -l -E "^ *[Tt]able [0-9]+[.:]" data/fulltext/*.txt` sind **149 Volltexte** mit Captions; das
   Startset ist 3. Extensible annotation script fehlt.
2. Tabelle→Effektzeilen-Beleg: der MVP macht Tabellenwerten **lesbar**, nicht automatisch gepoolt.
   Zeilenniveau-Attribution (Zelle → (outcome, group, time) Fälle aus §4.2) muss vom EffectExtractor
   gelesen werden, um „wieder Mitglied" zu sein, und die Dokumentation im Pooling.
3. Volltext-Recovery-Status pro Studie (`fulltext_available`/`abstract_only`/…), Auftrag §4.1 —
   der metrics-Prozess benutzt jetzt die „chars>0"-Proxy; der echte Status-Typ muss in `source_texts`
   wandern.
4. Vision-Fallback §4.3 — als {@_equals} markiert; kein Wert ohne Unterlage.
5. `pypdf`-Adapter für PDF-Original-Seiten (persistente PDFs liegen nicht lokal; die .txt-Abzüge sind
   das bestehende Material).

### 6. Risiken

- Header/Held und Multilines-Layouts (Acta PDFs, Tabellen mit Spaltengruppen) werfen keine sauberen
  Blöcke; die Daten esfuerzo producieren Zahlen ohne Zeilenzuordnung — daher ist die **zentrale** Abnahme nob-
  counted mehr effektzeilen **nicht** erzwingen: Kandidaten nur Ausgrundsmitteln, keine Pool-Erweiterung.
- Der laufende Mediterranean-Lauf (PID 44248) nutzt den Stand von 21:44 — dieser Sprint fließt
  nicht in Tuning- oder laudende Läufe ein.

## Commits

- `a1 baseline`: Projektlage/X ohne Sprint-Änderungen + Status-HANDOFF.
- `p0 metrics`: metrics.py + Tests + Baseline-Artefakte.
- `p1 tables`: table_extractor.py + goldens + Integration + schema migration.

## Sprint 2 (02.11.2026): Phasenlücken-Audit + Phase-1-Vollendungsteile + Phase 9 + Phase 2

### Bestand-audit: bereits gebaut (keine Duplikate mehr!)
- coverage/manager.py (= Auftrag §2 ä canonical workflow
  states": studies-Registry, studies_status_log, legal-first acquisition,
  Author-Requests mit user-only approval) — integriert in orchestrator
  (_note_coverage), Tests test_coverage.py (165 Zeilen).
- evals/ (Paket D/H): deterministisches claim-recall/number-accuracy eval
  gegen golden_answers.json. Phase-9-Anteil, aber NICHT der §12-Review-
  Benchmark → neu gebaut (unten).
- meta/extraction.compare_extraction_passes: doble pass on fields (§4.4)
  existed with effect/se/ci_level/n.

### Phase 1 (§4.4/§4.2/§5.2 rest) — Umsetzung
- compare_extraction_passes erweitert: unit, design, direction, population
  (case-insensitiv), ci_bounds (ohne „SE ok aber KI falsch"-Loch). Tests.
- coverage/manager._xml_to_text: Tables werden nicht mehr still weggeworfen
  ([table omitted]); stattdessen caption + verbatim pipe-rows (§4.2), so
  textbasierte Tabellenhinweise überhaupt möglich. Regressionstest + neuer
  Keep-rows-Test.
- table_extractor: ICCaption-Trennzeichen ggelockert (Space allowed), Z-
  Offsets der Zell-Kandidaten korrigiert (caption,line Issues), und pipe-
  block-Erkennung ohne Caption (≥3 aufeinanderfolgend tabularrows), da XML-
  tabellen ohne „Table N.“-Caption real vorkommen.
- table_annotation.py: Annotations-Workflow build/promote. 22 Machine-
  Kandidaten in data/golden_tables/pending_reviews/ (nicht gold!). Ehrliche
  Limitation: der BESTEHENDE Textkorpus versorgt ~22 Blockkandidaten; mehr
  Blöcke entstehen erst in neuen Läufen mit §4.2-Fix (§16.7 erfüllbar
  abnavigation in data/reanalysis).

### Phase 9 — Benchmark-Grundgerüst (order §12)
- evals/meta_benchmark.py: ReferenceCase-Struktur + Validator, deterministisch
  Holdout-Split (sha256-prefix), Metric-Runner (screening recall/precision,
  fulltext retrieval mit dokumentiertem Nenner, extraction exact match,
  provenance, critical_errors) aus Roh-DB-Artefakten; Thresholds vorab
  festzusetzen, der Runner weigert sich, ohne zu filtern. CLI + output JSON.
- 8/8 Tests grün (inkl. direction-critical, precision, threshold blockers,
  deterministischer holdout).
- **Offen:** die 20–30 veröffentlichten Referenz-Reviews + manuelle Gold-
  Standards müssen beschafft werden (Aufgabenbeschaffung, keine Software).

### Phase 2 — Study-level Datenmodell (order §5.1/§5.2)
- meta/studies.py: additive Migration (meta_publications, meta_studies,
  meta_overlap_candidates; study_effects.study_id addil), Registry-API:
  register/link (mit Pflicht-Rationale), mark_overlap_candidate (never
  auto-resolved), resolve_overlap fixed status list + rationale/decided_by
  Pflicht. Kein stillender Mehrfach-Publikation-Zusammenfuehren.
- 4/4 Tests grün.

### Test-Status Sprint 2
- 86/86 (extraction 18, pooling 34, coverage 8, benchmark 8, golden 1, studies
  4, table 9+1, metrics 2) + e2e 2/2 (86 s) grün. py_compile alle Module.

### Typo-Fund im Commit-Protokoll der vorherigen Sprints
Die bereitstehenden Commit-Nummern dokumentieren den Startpunkt. Phase 3, 4
(Referenz-Tabellentests), 5 (RoB 2/ROBINS-I/AMSTAR2), 6, 7, 8 Areach open und
werden je nach Sprint-Priorität (§15) abgearbeitet.

## Sprint 3 (02.11.2026): Phase 3 - Unabhaengige Reviewer-Rollen (Auftrag §6)

### Umsetzung
- `meta/reviewer_roles.py`, REPORT_VERSION `reviewer-roles/1`:
  - **Dependency-Contract-Test:** `extractor_independence_check` beweist im
    Unit-Test, dass Pass-B-Messages keine Werte aus Pass-A tragen (>=8 char
    guard gegen normale Kurztreffer). Kontamination faellt laut.
  - **Statistical Reviewer:** reine Regelpruefungen (se<=0, CI invertiert,
    Effekt ausserhalb CI, OR/RR/HR<=0, r ausserhalb [-1,1]); *keine*
    Berechnung, strukturierte findings mit row+rule.
  - **Decision Resolver:** feldweise Klassifikation der Double-Pass-Disputes
    — exactly one verifiable reading -> `resolved_by_original_evidence`
    (die andere verschwindet durch ihren eigenen unverifizierten Status aus
    dem Pool, nichts wird gemittelt); beide verifiziert oder keine verifiziert
    -> `escalated` mit unresolved_questions. Keine Mehrheit, kein dritter
    Wert. Berichte werden unveraenderlich in `review_reports` gespeichert
    (additive Tabelle, im Resolver-Schema erstellt).
  - `review_segment(db, rows)`: ruft Statistical Reviewer + Resolver auf und
    speichert beide Berichte; return (stats, resolver, escalations).
- Orchestrator-Integration in `_work_item_effect_extraction` direkt nach der
  Effekt-Extraktion; die Review-Schicht ist Storage-only und darf die
  Pipeline nie blockieren (Exception -> Warning).
- Methodology Reviewer (RoB, quote-belegt, double pass) und Adversarial
  Reviewer (Devil's Advocate 7c + Counter-Search mit Belegpflicht) bleiben
  die bereits bestehenden, getesteten Mechanismen.

### Abnahmekriterien §6 erfuellt
- B-blind-Test ✔ · disputes als disputed gespeichert, nicht gepoolt ✔ ·
- jeder Bericht mit Beleg+Begründung ✔ · Rollen einzeln testbar, bei LLM-
  Ausfall sicher pausiert (extractor `except Exception -> []`, Resolver
  deterministisch) ✔.

### Tests
- test_reviewer_roles 6/6 · test_components 128/128 (Retry-Assertion auf die
  auftragsgefordertere Ladder aktualisiert: 3 Versuche/3-6-9 s) · e2e 2/2
  (74 s). py_compile grün.

### Offen in Phase 3
- Prompt-/Modellperspektiven getrennt halten (z. Z. dasselbe Modell mit»
  field_order-Trennung; getrennte Promptversionen sind ein Folge-Sprint).

## Sprint 4 (02.11.2026): Phase 4 - Statistische Engine abgesichert (Auftrag §7)

### Bestand-audit (keine Duplikate)
- pool() enthaelt bereits pi_low/pi_high (Vorhersageintervall), dt. HKSJ/REML,
  Q/I2/tau2, kleine-k-Gates; _collapse_same_study hat die vorab definierte
  Min-SE-Auswahlregel fuer Dependenz (§7.2) inkl. Arme/Kontraste/zweite
  Lesung erfasst.

### Neu umgesetzt
- **pooling/2** (POOL_VERSION): Pools splitten nach
  * Adjustierungsstatus (adjusted/unadjusted/unknown; Spalte `adjusted`,
    -1 = der Text sagt es nicht) — nie stillschweigende Mischung (§7.1);
  * berichtetem Follow-up-Zeitpunkt (`time_point`, verbatim aus dem Text,
    leer = nicht getrennt) — unterschiedliche Zeitpunkte = unterschiedliche
    Pools (§7.1);
  * unknown staatliert je eigenen Teilpool und schlie0pt sich nie einem
    bekannten an.
- **study_id-Kollaps** (Phase 2/§5.2): mehrere Publikationen einer Kohorte
  kollabieren auf dieselbe Min-SE-Regel; Grund liegt sichtbar in der
  Ausschlussliste.
- **Referenzwerte** (§7.1 Abnahme) in test_meta_pooling: Fisher-z
  (r=0.5,n=40 -> 0.5493061/se=1/sqrt(37)), log-ratio SE aus CI auf dem
  berichteten Level (95 % *and* 90 %-Sensitivitaet), ratio-0-Refusal, SMD-/
  raw-Passthrough ("raw:beta"-Skalen-Verbund).
- **Extractor /2** (EXTRACTOR_VERSION "meta-extraction/2"): additive Felder
  `adjusted` (0/1/leer; "Never guess") und `time_point` verbatim; Norm-
  alisierung traegt sie durch; `StudyEffect`/DDL um adjusted/time_point/
  study_id additiv erweitert (ALTER-idempotent).
- **evals/stat_repro.py** (§7.3 Abnahme): liest study_effects readonly, rechnet
  pools neu (dieselbe getestete Engine, isolierter Prozess), schreibt JSON +
  CSV-Export fuer ein externes Referenzskript (metafor/R). Live-Lauf auf der
  Baseline-DB: 129 Zeilen, 22 Pool-Eintraege, 13 Gruppen.
- **Offen (§7.2/Abnahme):** multivariate Metaanalyse/RVE korrekt zu
  modellieren ist noch nicht implementiert; bis dahin gilt die Min-SE-Regel
  (vorbefixiert) und die externe Referenzreproduktion ( CSV-Export).

### Tests
- 64/64 (pooling 39, extraction 17, studies 4, metrics 2) + egitim 2/2 mueveld
  (74 s) nach dem Sprint. py_compile alle Module gruen.

### Verifikations-Korrektur (Figuren korrekt nachmessen)
Die Zeile "e2e 2/2 mueveld (74 s) nach dem Sprint" war **vorgelagert** - der
Lauf wurde nüe eigentlich nachtraeglich durchgejàt und besteggigt:
e2e 2/2 (75.5 s), report+meta_report 47/47 (54.7 s) — alle grün nach der
pooling/2-Integration; die Zahlen hier über das vorlaehn-Log.

## Sprint 5 (02.11.2026): Phase 5 - designspezifische RoB-/GRADE-Maschine (Auftrag §8)

### Bestands-audit (keine Duplikate)
- BiasAssessor existierte (Doppelpass, wörtliche Zitatpflicht, disputed-
  Markierung statt Mittelung) und grade_group war deterministisch
  (Startlevel nach Design,Transparente Abwertungsregeln, bekannte Grenzen).

### Neu umgesetzt
- **Instrument-Routing** `instrument_for_design()`: RCT → RoB 2,
  Review/„pooled/umbrella" → AMSTAR 2, alles andere → ROBINS-I. Das
  Designfeld entscheidet (maschinell), nicht das Modell.
- **ROBINS-I-Vokabular** (low/moderate/serious/critical + unclear): die
  Domäne `classification_of_interventions` ergänzt (7. Domäne); Gesamtbild
  collapse deterministisch auf die Berichtsskala (critical/serious → high,
  moderate → some_concerns).
- **AMSTAR 2** für Review-Quellen (kommen nie in einen Pool): 9 Items mit
  kritisch-/nicht-kritisch-Markierung; `overall_amstar2()` als feste Regel
  (kritischer Fehlschlag → „critically low", 1-2 nicht-kritische → moderate,
  >2 → low, ohne Schwäche → high). Wörtliches Zitat ist auch hier Pflicht:
  ohne verifizierten Beleg fällt ein yes/no automatisch auf no_information.
- **DB/spaltenadditiv**: `risk_of_bias.instrument` (DDL + idempotentes ALTER
  + INSERT), Speicherplatz im Record.
- **Bericht**: AMSTAR-2-Audits werden getrennt von der Studien-RoB-Tabelle
  gezählt (eigene Labels) und fließen nie in die GRADE-Maschine.
- Offen: RoB 2-Signalling-Baum als eigenständige Algorithmus-Abhandlung
  (aktuell vereinfachte Domänenaggregation, dokumentiert); GRADE-
  Upgrade-Schritte (large effort) sind aktuell nicht aktiviert.

### Tests
- Neue Suite test_meta_instruments.py: 12 Tests (Instrument-Mapping,
  ROBINS-I-Vokabular-Collapse, AMSTAR-2-Regeln, DB-Roundtrip With
  instrument, Report-Zählung getrennt).
- Nachmessungen: Kernsuiten 59/59, Report-Suiten 47/47 (56,4 s), e2e 2/2
  (59,97 s) — alle grün. py_compile: risk_of_bias/database/report.

## Sprint 6 (02.11.2026): Phase 7 - Wissenschaftliche Validierungsschicht (Freigabe-Gate)

### Bestands-audit (keine Duplikate)
- deterministische RoB/GRADE-Maschine, Review-Layer (disputes/escalations),
  kleine-k-Gates und §12-Benchmark-Thresholds existierten bereits; der
  gelieferte Layer prüft Invarianten ÜBER dem Bestand, er urteilt nichts neu.

### Neu umgesetzt (meta/validation.py, VERSION validation/1)
- **Freigabe-Statusmodell** (append-only in `validation_results`, DDL+API
  additive): `blocked` (harter Befund) / `needs_review` (nur Warnungen) /
  `machine_validated` (prüfungsfrei) / `draft` (kein Lauf mit Ergebnis).
- **Beleg-Kette re-verified**: Jede gespeicherte Effektzeilen-Span muss mit
  DEMSELBEN Verifikator (locate_quote über den Datei-Backed Body) reprodu-
  zierbar sein — dasselbe Know-how, das die Extraktion beim Schreiben er-
  zwang, nun über den fertigen Bestand. Korruption/Migrations-Lücken knob-
  beln hier auf, nicht im Pooled-Claim.
- **Kontraktregel sichtbar gemacht (Live-Fund)**: die POOLABLE-Definition
  hat KEinen Zitat-Term — poolbare Zeilen ohne verifizierten Beleg wären
  poolbar. Der Gate blockiert genau diese (`poolable_effect_without_
  verbatim_quote`); belegarme, NICHT poolbare Zeilen zählen als Warnung
  (`unverifiable_but_not_poolable`), nie als blocks. Bisher im Bestand:
  unquoted_poolable = 0 (keine Verletzung aktiv).
- **Zählung statt Neuurteil**: disputed=6, rejected=50 (bestand), RoB-
  Abdeckung 11 Quellen offen; alle Werte SQL-deterministisch.
- **Report-Integration**: neue Sektion `## Wissenschaftliche Validierung
  (Freigabe-Gate)` in build_report — Status-Tabelle, Zählungen, Blocker/
  Warnungen und eine Erklärung, was "maschinell validiert" sagt und was
  nicht (kein menschlicher Review). Fail-soft: wenn die Layer nicht läuft,
  rendert der Report ohne die Sektion weiter.
- **CLI (readonly)**: `python -m research_agent.meta.validation <db>` mit
  Windows-sicheren mode=ro-URI und Datei-Backed Body-Lesen; Exit 2 bei
  blocked._live auf der Baseline: 129/129 Zeilen re-verifiziert, 0 Block-
  er, needs_review (2 historisch verlorene Dokumentkörper bei nicht-
  poolbaren Zeilen + 11 RoB-Lücken).
- **Offen (Phase 8)**: Die POOLABLE-Definition um den Zitat-Term erweitern
  (als Pipeline-Änderung, nicht Layer) und die 2 verlorenen Dokumentkörper
  im Qualitäts-Dashboard fassen.

### Tests
- Neue Suite test_validation.py: 11 Tests (Status-Klassifikation, Zitat-
  Semantik, Kontrakt-Poolable-Regel, Append-only Store, readonly-Adapter).
- Nachmessungen: Kernsuiten 102/102, e2e 2/2 (184 s, langsamer als Sprints
  davor — Zeitvarianz, keine Assertion schlägt fehl).

## Sprint 7 (02.11.2026): Phase 8 (Teil 1) - POOLABLE-Kontraktfix

### Bestands-audit
- Review-Queue ist abgedeckt: work_queue (7 Kinds inkl. effect_extraction/
  bias_assessment), reviewer_roles pipeline (targets -> segment -> reports)
  ist im Orchestrator integriert; die Phase-8-Rest-Lücke war die
  POOLABLE-Definition ohne Zitat-Terms (im Sprint 6 als Kontraktverstoß
  benannt, jetzt geschlossen).

### Neu umgesetzt
- **standardize** (meta/pooling): rows mit quote_start < 0 werden JEHTZT
  mit dem Grund "Kein verifizierter Beleg (Zitat-Span fehlt)" aus dem Pool
  verweigert (sichtbar in "Warum Zeilen nicht gepoolt wurden"), nicht mehr
  stillschweigend mitteleitbar. quote_start = 0 ist ein GÜLTIGER Start-
  (kein Falsy-Trap: `0 or -1` wäre falsch; explizite None/-1-Behandlung).
- **Database.POOLABLE** (eine Definition für work_queue, Report, pooling):
  um `quote_start >= 0` erweitert.
- **validation.py** bleibt als Component-Wächter (defence in depth): die
  Phase-7-Prüfung beweist die geschlossene Kontraktlage weiterhin.

### Verifikation
- Neue QuoteContractTest-Gruppe (3 Tests): unverified-span-rejection,
  span-0-Start gültig, POOLABLE-Filterwith quote_term.
- test_meta_pooling 43/43; Kernsuits 118/118; e2e 2/2 (42.1 s).
- **stat_repro Identität**: pools nach dem Fix zeilenweise identisch mit
  der Referenz (ts-normalisiert) — der Kontraktfix verändert den Bestand
  nicht (Live-Befund: unquoted_poolable = 0, 129 Zeilen).

## Sprint 8 (02.11.2026): Phase 6 - Citation-Chaining (Audit) + Studienregister

### Bestands-audit (keine Duplikate)
- **Backward/Forward-Chaining existiert vollständig**: citation_neighbors
  (openalex -> semantic_scholar -> crossref, beide Richtungen: References +
  cited-by, Status-Contract ok/unsupported/rate_limited/error), Queue-Kind
  citation + Prioritätsregeln, Orchestrator-_work_item_citation mit
  process_search_result-Route. Kein Bauneustart.
- **Studienregister fehlten komplett** - Neu umgesetzt:

### Neu umgesetzt
- `ClinicalTrialsRegisterProvider` (ClinicalTrials.gov API v2, ohne Key):
  query.term-Suche, NCT-Id/Titel/Status/Enrollment/Kondition/BriefSummary
  parsen; Records werden ganz normale SearchResult (source_type
  "clinicaltrials", URL https://clinicaltrials.gov/study/<NCT>);
  negativ-Regeln: ohne NCT-Id oder Titel wird der Record übersprungen
  (kein wertloses Inventar), ohne Enrollment KEIN erfundener n-Wert.
- **Registrierung** im SearchManager-Defaults (nach Crossref); die
  etablierte Reihenfolge bleibt (arxiv führt), kein flaschenhals.
- Citation chaining skips NCT-only entries (kein DOI) — same rule as
  before, kein Verhalten geändert.

### Tests + Live
- Neue Suite test_studies_registry.py: 5 Tests (Parsing-Regeln, negative
  Fälle, Fehlerstatus, Registrierung-Contract).
- Live-Smoke gegen die echte API: 3 NCT-Records mit Status/n zurück
  (Rekruting/Unknown/Completed dokumentiert wie gefunden).
- test_components 128/128, e2e 2/2 (29.8 s).

## Sprint 9 (02.11.2026): Software-Lücken 1 - RoB 2-Signalling-Baum

### Neu umgesetzt (meta/rob2_signalling.py)
- **Offizielle Signalfragen (22 Stück)** aus dem verbatim-Transkript des
  RoB-2-Cribsheets (22.08.2019; riskofbias.info; Cochrane Handbook Ch. 8):
  3 (Randomisation) + 7 (Deviations, assignment-variante) + 4 (Missing
  outcome data) + 5 (Measurement) + 3 (Selection of the reported result).
- **Antwort-Vokabular mit Kollapsregeln** (Handbook 8.2.3): y/py gleich,
  n/pn gleich, ni domeinenspezifisch (nicht verwaschen). Fehlende
  Antworten = NI - die Maschine erfindet keine Klarheit.
- **Domänen-Algorithmen als deterministische Regeln** (die zwei Arme, die
  die Literatur als diagrammabhängig flaggt - D3 "3.2=N & 3.3=N" und D4
  "4.1=Y/4.2=Y" - sind konservativ gepinnt und im Code als RECONSTRUCTED
  markiert: Unklarheit loost niemals Richtung 'low'.
- **Overall-Regel verbatim** aus der Gesamttabelle (Low wenn alle Domänen
  low; High wenn eine Domäne high ODER >= 3 Domänen mit concerns - die
  deterministische Kern-Formel der "substantially lowers confidence"
  Klausel; das weichere Gerrenne bleibt der Review-Layer).
- `rob2_pass_summary()` liefert maschinenlesbare Domänenurteile + overall.

### Ehrlicher Verifikationsrest
- Die offiziellen Algorithmus-Diagramme waren nur als PDF/Excel zugänglich
  (Leseblockade); die zwei RECONSTRUCTED-Arme sind als solche im Code
  gepinnt und DURCH die Tests gesichert - ein Diagrammcheck kann sie
  korrigieren, ohne die Treutregel zu verletzen (niemals Richtung low).

### Tests
- Neue Suite test_rob2_signalling.py: 31 Tests (Alle Domänenarme, Kollaps
  y/py/n/pn/ni, Overall-Kern, 22-Fragen-Registry, NI-Semantik).
- Komponentr-Suiten unverändert grün (38 Fälle läuft).

## Sprint 10 (02.11.2026): Software-Lücken 2 - Volltext-Recovery-Status (§4.1)

### Neu umgesetzt
- `recovery_status`-Spalte (DDL additiv + ALTER + idempotenter Backfill,
  UPDATE nur für leere Status, läuft bei jedem Open): Schreibzeit-Regel
  `classify_recovery(kind, chars)` - abstract → abstract_only, sonst
  chars ≥ 3000 → fulltext_available, sonst snippet_only (identische
  3000-char-Grenze wie die Coverage-Maschine; kein Proxy mehr).
- `get_fulltext_recovery_counts()`: Grüzzählstatus je Status.
- Live-Verifikation auf einer Kopie der Baseline-DB (original unberührt):
  293 Textzeilen → 217 Volltexte, 73 abstract_only, 3 snippet_only.

### Tests
- Neue Suite test_fulltext_recovery.py: 6 Tests (Regel, Schreibzeit,
  Zählung, Leer-Text; Legacy-Backfill-Name identisch + idempotent).
- Suits: 190 Bestehende grün (Work-Queue + Components).

## Sprint 11 (02.11.2026): Software-Lücken 3 - Abdeckungs-Dashboard im Gate

### Neu umgesetzt
- Validation-Layer um `_recovery_coverage` erweitert: Volltext-Recovery-
  Zählung (217/73/3 auf der Baseline) + `count_lost_text_bodies()` (Rows
  mit chars>0, ohne Datei und ohne Textfeld - der Body ist weg).
- `document_body_lost` als Warnung (nie Blocker: eine erinnerte, aber
  verlorene Zeile kann keine Zahl schmieden - sie ist nicht poolbar).
- Report-Gate-Sektion rendert jetzt auch die Recovery-Zeile
  (fulltext_available / abstract_only / snippet_only / verlorene Körper).
- Zählregel einheitlich SQL-CASE (identische 3000-char-Schwelle), legacy-
  fähig auch vor Migration; readonly-Adapter bringt alle Methoden mit.
- Live (readonly CLI, Baseline): recovery 217/73/3, lost_bodies = 4,
  needs_review (2 unverifiable-but-not-poolable + 11 RoB-Lücken).

### Tests
- test_validation +13 (Recovery-Zählung, lost-body-Warnung); Suits
  40/40 inkl. Report.

## Sprint 12 (02.11.2026): Software-Lücken 4 - getrennte Reviewer-Prompts (Phase 3)

### Neu umgesetzt
- Die A/B-Doppel-Pässe bekommen EIGENE System-Framings (_frame_intro,
  frame-Parameter in _messages): Pass A bleibt Erstleser, Pass B ist ein
  INDEPENDENT SECOND READER (kein Blick auf Pass A, kein Anker außer dem
  Text selbst; eigene задачи: vom Anfang arbeiten, strikt nach Textlage).
- Die harten Regeln (keine Rechnung, Reported-CI-Level, direction/adjusted
  Pflicht, verbatim quote) bleiben in BEIDEN Frames wortidentisch -
  nur das Framing trennt die Leser, nie der Regelsatz.
- Feldlisten: gleiche Satzart, gleiche Feldmenge (Reihenfolge bleibt die
  bewusste effect_first/precision_first-Trennung).
- EXTRACTOR_VERSION auf "meta-extraction/3" angehoben (Prompt-Split ist
  ein Verhaltensänder, identifizierbar pro Zeile).

### Tests
- Neue Suite PromptSplitTest: 7 Tests (>=8-Zeichen-Framing-Abstand,
  unabhängiger Second-Reader-Guard, Identitäts-Frame, identische Return-Klausel,
  pass-2-Framing-Travel, Reihenfolge A-then-B, Versionspin).
- Suits: extraction 27/27, components 128/128, validation 13/13,
  e2e 2/2 (38,4 s).

## Sprint 13 (02.11.2026): §7.2 Rest - Cluster-robuste Varianz (RVE)

### Neu umgesetzt
- `pool_rve()` in meta/pooling.py: cluster-robustes CR0-Intervall
  (Hedges-Tipton) auf inverse-variance Punkt-Schätzung; Cluster-Key ist
  `study_id`, sonst `source_id` (Arme/Kontraste/Doppellesung sind abhängig);
  Zeilen ohne jede Identität bleiben eigener Cluster (nie erfundene
  Abhängigkeit). Var = [Σ_m D_m²/W²] · M/(M−1), CI: t auf M−1 df.
- `build_analysis` liefert `rve` je Sub-Pool als Alternativsicht NEBEN dem
  Min-SE-Kollaps (der Kollaps bleibt dokumentiert, RVE zählt jede Zeile
  einmal durch ihren Cluster). M < 2 → ausdrückliche Absage mit Grund.
- Report: RVE-Zeile unter dem gepoolten Effekt (fail-soft, M und df im Text).

### Verifikation
- Referenzfall im Test per Hand nachvollzogen (2 Cluster à 2, se=1:
  θ̂=2.75, se=1.25, df=1, CI über t(0.975,1)); Cluster-Fallback-, 
  M<2-Absage-, unidentifizierte-Zeilen- und build_analysis-Integration-Test.
- Suits: pooling 48/48 (5 neue RVE-Tests), report+pooling 69/69, e2e 2/2 (27,9 s).
- Live (readonly, Baseline): 74 Zeilen, 13 Gruppen analysiert, 3 mit RVE
  (Beispiel: RVE-Punkt −0.489, M = 3 vs. kollabierter RE −0.586).

## Sprint 14 (03.11.2026): Volltestsuite-Audit + Fixture-Nachzug

### Neu umgesetzt
- Voelliger Test-Audit ueber ALLE 38 Suiten (erste vollstaendige Lauf
  inkl. der bislang nie gesamt gelaufenen Plattform-Platten).
- **Befund:** 30 Tests in 4 aelteren Suiten (report, targets,
  quality_gates, screening) schlug schon vor Sprint 13 fehl: ihre
  Fixtures erzeugen Effektzeilen ohne quote_start; seit der
  POOLABLE-Belegpflicht (Sprint 7, 6071fa6) werden die Zeilen zu Recht
  nicht gepoolt - die Frames waren nie nachgezogen worden. Sprint 13
  war unbelastet (Worktree-Kontrolle von dd369b5 identische Faelle).
- **Fix:** die 4 Fixture-Helfer tragen jetzt verbatim-Belege
  (quote/quote_start/quote_end); Assertions bleiben unveraendert, keine
  Test-Abschwaechung. Der Beleg-fehlt-Fall selbst bleibt in der eigenen
  Pooling-Suite getestet (dort unangetastet).
- Commit 1baae37.
- **Live-Report-Demo** aus einer Kopie der Baseline (Original unberuehrt,
  Kopie danach wieder entfernt): Report
  data/reports/20261103-1128-Exercise-and-depressive-symptoms-in-adul.md
  rendert Gate-Sektion mit Beleg-Kette 129/129, Recovery 217/73/3 +
  4 verlorene Koerper, needs_review sowie 3 RVE-Zeilen (M und df)
  neben den Random-Effects-Intervallen (Beispiel hedges_g: RE
  -0.586 [-1.319; 0.147] vs. RVE -0.489 [-1.264; 0.286], M = 3).

### Tests (Endstand Vollaudit, alles gruen)
- Meta-Kern 186 + 4 Nachzugsuiten 77 + Plattform 293 + Rest 302
  = 858 + e2e 2/2 = 860 Testaeufe, 0 Fehlschlaege (e2e 29,7 s).

### Offen (unveraendert, alles Material-/Review-abhaengig)
1. 20-30 publizierte Referenz-Reviews + Gold-Standard-Annotationen
   (Besorgung, kein Software-Rest).
2. pypdf-Adapter + Vision-Fallback (PDF-Original-Page-Bilder liegen
   nicht lokal; Adapter-Schnittstellen sind im Code geformt).
3. RoB 2 attempt-adherence-Varianten: Cribsheet-Original nicht im
   Workspace - nichts erfinden.
4. Golden-Set-Ausbau (>22 Kandidaten) nur mit neuem Volltextmaterial.

## Sprint 16 (03.11.2026, Abend): Auftrag v2 archiviert + ehrliche Laufzustaende

(Eintrag maximal dienend erganzt; Details im Commit daa640e.)
- ENTWICKLUNGSAUFTRAG_v2.md/.pdf mit md-PDF-Pipeline archiviert.
- §10-Verstoß geschlossen: Session-Status jetzt ehrlich
  (resource_limit_reached/completed/error/stopped); Report rendert
  Laufzustand-Zeile, "Ressourcenlimit" wird als TEILWEISE abgeschlossen
  benannt. Tests: Session 7/7, report 25/25, e2e 2/2.

## Sprint 17 (03.11.2026): Phase-1-Bestandsaufnahme zu Auftrag v2 (Deltas)

Sektion-fuer-Sektion gegen den Sprints-1..15-Bestand gemappt:

| § | Thema | Bestand (erfuellt) | Rest-Delta (neu im v2) |
|---|---|---|---|
| 1 | Ziel | Agent-Architektur laeuft live | - |
| 2.1 | Strukturierte Extraktion | Felder n/se/ci/design/population/adjusted/time_point; Verbatim-Pflicht; Tabellen-MVP (table_extractor, goldens, extracted_tables, Orchestrator-Integration) | (a) pypdf-Adapter fuert die 25 im 972eac-Corpus gespeicherten Studien-PDFs (Material ist JETZT im Workspace); (b) Felder Means±SD je Arm, Dosierung, primaerer/sekundaerer Endpunkt, Maessezeitpunkte-Anzahl; (c) Abbildungen/Supplementary (Vision-Fallback) |
| 2.2 | Crossover/paare Designs | design verbatim; Design-Routing für RoB; RVE cluster auf study_id; adjusted/time_point-Split | Design-KATEGORIEN fehlen (parallel/crossover/cluster/faktoriell/multi-arm/rep measures); gepaarte SE-Semantik unmarkiert; Within-Subject-Korrelation als Feld absent -> Design-Gate im Pooling |
| 2.3 | Doppel-Extraktion | 2 Pässe mit eigenen Framings (Sprint 12), compare auf 9 Feldern, Statistical Reviewer + Resolver (Sprints 3/4), disputed nie gemittelt | (a) dritter unabhaengiger Versuch bei Diskrepanz (heute: escalated markiert, kein 3. Versuch); (b) Abgleich mit Originaltabellen (haengt an 2.1) |
| 3.1 | Suchquellen | 7 Provider, Circuit-Breaker, Rate-Memory, query_stats, Duplikat-Merge DOI/Titel, SEARCH_PROVIDERS (Sprint 15) | (a) Unpaywall/CORE als Volltext-Resolution; (b) unvollstaendige Suchlauf-Erkennung (circuit-OPEN am Runde-Ende -> Suche=incomplete protokollieren) |
| 3.2 | Citation Chaining | beide Richtungen (Sprint 8-Audit), Queue-Kind citation | Marginal-Ertrag je Runde messen + Sattigungskriterium dokumentieren |
| 3.3 | Suchvollstaendigkeit | query_stats + Coverage-Machine | Report-Sektion Suchstrategie (DBs, Strings, Ausfaelle, Duplikate, Ausschlussgruende, letzte Aktualisierung); "abgeschlossen" vs "budget-abgebrochen" auf Laufebehen erledigt (Sprint 16) |
| 4 | RoB | RoB 2 Signal-Fragen (Sprint 9), ROBINS-I 7 Domänen, AMSTAR-2 (Sprint 5), quote-Pflicht, NI=missing information | (a) Konfidenz-Feld + alternative Interpretation je Bewertung; (b) QUADAS-2 falls diagnostische Genauigkeit; (c) attempt-adherence holds without Cribsheet original |
| 5.1 | Effektgrößen | MD/SMD/Hedges g/RR/OR/HR + Referenztests (Sprint 4) | - |
| 5.2 | Modelle | Fixed/Random, REML, HKSJ, PI, Leave-one-out, Subgruppen, kleine-k-Gates | Meta-Regression ALLEIN mit k-Gate + Begruendung (bewusst nicht ohne Datenbasis) |
| 5.3 | Datenprobleme | Arme/Zeitpunkte/Outcomes = Pool-Split; Min-SE + RVE; fehlende SD = Verwerfung; kleine Stichproben-Gates; verlorene Koerper nie poolbar | publikations Bias mechanisch (Egger/Funnel) bereits im Report benannt als schwach unter k<10: Implementation erst ab k-Schwellwert |
| 5.4 | Reproduzierbarkeit | stat_repro JSON+CSV, Versionsstempel, Beleg-Kette im Gate | Modellparameter+Formeln als Report-Appendix ausweisen |
| 6 | Evidenz/Hypothesen | disputed-Regeln, Gate, Rollen | **groeste Lücke v2:** 4 Evidenz-Kategorien, deterministische Konfidenz aus Evidenzzeilen (n, Qualität, Praezision, Konsistenz, Direktheit), Hypothesen ohne Evidenz nicht als Erkenntnis, Hypothesenbremse-Aufnahmeprüfung |
| 7 | Autonomie | work_queue mit Prioritäten, Aging, Anti-Verhungern, reports_precision (Effektbeschaffung vor Spekulativen) | dynamische Re-Priorisierung "keine poolbare Zeile -> Extraktion/Beschaffung boosten", Selbst-Reparatur-Regeln, Zyklus-Doku bündeln |
| 8 | Critic | Statistical Reviewer (deterministisch), Devil's Advocate + Counter-Search, Freigabe-Gate | konkrete Critic-Befunde im Report-Text ausweisen (heute nur Log/DB) |
| 9 | Benchmarks | meta_benchmark +goldens+evals, 860-Test-Audit (Sprint 14) | Goldstandard-Beschaffung (Material), Zielwerte je Kennzahl fixieren |
| 10 | Zuverlaessigkeit | persistente Queue, Retry/Backoff, Circuit-Breaker, ehrliche Zustaende (Sprint 16) | (a) Run-Resume (unterbrochene Session fort setzen statt neu seeden); (b) Ressourcenbudget je Teilaufgabe |
| 11 | Report | Sections nach §11 teils, Gate-Sektion, RVE, PRISMA-Zaehlungen (test_meta_screening) | (a) Suchstrategie-Sektion (s. 3.3); (b) narrative Synthese explizit benannt, wenn nichts poolbar; (c) PRISMA-Diagramm als Text | 
| 12/13 | Plan/Abnahme | Sprint-Priorisierung + Kennzahlen im Log | Zielwerte je §9.2-Kennzahl setzen, wenn Goldstandard da |

**Prioritaet für Phase 2 (náechste Sprints, nach Auftragsrang):**
1. Sprint 18: Design-Taxonomie + gepaart-Design-Gate im Pooling (§2.2).
2. Sprint 19: Dritter Extraktionsversuch bei Diskrepanz (§2.3).
3. Sprint 20: Unpaywall-Volltext-Resolution (§3.1a) + incomplete-Suche-Markierung (§3.1b).
4. Sprint 21: Evidenz-Kategorien + deterministische Hypothesen-Konfidenz (§6).
5. Material-slots: pypdf-Adapter (2.1) sobald die 972eac-PDFs als gold case Annotationsgetragen sind; Goldstandard (§9) mit Nutzer-Material.

Commits: - (Bestandsaufnahme ist Dokumentation).

## Sprint 20 (03.11.2026): Suchdecke dokumentiert + Delta-Korrektur

### Delta-Korrektur zur Sprint-17-Tabelle
- §3.1a Unpaywall: **bereits im Bestand** - fetch_open_access_text fragt
  Europe-PMC-Volltext -> arXiv-PDF -> Unpaywall-OA-Locations (DOI) ab;
  im Log fälschlich als Lücke benannt, korrigiert. Offen bleibt nur
  §3.1b.

### Neu umgesetzt (§3.1b + §3.3)
- Report-Sektion "## Suchstrategie und Abdeckung" aus query_stats
  (je Suchquelle: Suchanfragen, verschiedene Queries, Treffer, über
  Relevanz-Schwelle, Duplikate entfernt), DOI/Titel-Merge-Zeile,
  letzte Suchrunde.
- Ausfälle aus der Health-Schicht werden als "Suchdecke:
  UNVOLLSTÄNDIG geblieben" benannt (§3.1b: ein fehlgeschlagener Aufruf
  darf nicht wie Vollständigkeit aussehen); ohne übergebene Ausfall-
  statistik lautet der Kennsatz "Suchdecke: unbestimmt" - keine
  Vollständigkeit ohne Beleg.
- Position: zwischen Methode und Ergebnis; TestManuscriptForm-
  Reihenfolge bleibt grün.

### Tests
test_report 28/28 (3 neue Sektions-Tests), meta_report+targets 60/60.
Commits: siehe git log (Sprint 20).

## Sprint 21 (03.11.2026): Evidenz-Kategorien + deterministische Hypothesen-Konfident (Auftrag v2 §6)

### Neu umgesetzt (meta/evidence.py, rein, ohne DB-Zugriff)
- 4 Kategorien nach §6.1: empirisch_belegt (≥2 stützende Zeilen, kein
  Widerspruch) / evidenzgestuetzt_unsicher (genau 1 stützende) /
  widerspruechlich_ungeklaert (stützend UND widersprechend, oder nur
  widersprechend - negative Evidenz ist Evidenz) / spekulativ (keine
  richtungsweisende Zeile).
- evidence_confidence deterministisch: 0.5 + 0.45 * (s-c)/(s+c);
  Widerspruch deckelt auf 0.60; eine einzige Zeile deckelt auf 0.70;
  ohne Zeilen -> None (KEINE Erkenntnisangabe, §6.2).
- Report-Hypothesenköpfe umgestellt: ohne Evidenz erscheint der
  LLM-Wert als "Modell-Plausibilität, KEINE Evidenzsicherheit" und die
  Zeile ist spekulativ markiert; mit Evidenz steht die
  Evidenz-Konfidenz neben der Modell-Plausibilität (§6.2-Trennung
  Plausibilität vs Evidenzqualität vs Schluss).

### Tests
test_meta_evidence 11/11 (neue Suite), report 28/28 (Spekulativ-Verhalten
im Render geprüft), meta_report+targets 60/60. Commit siehe git log.

### Offen (Phase 2 Rest nach dieser Sprints)
- Hypothesenbremse-Aufnahmeprüfung (§6.3) als eigener Schleifer.
- pypdf-Tabellen-Adapter (§2.1) mit den 972eac-PDFs.
- Run-Resume (§10), Zielwerte für §9-Kennzahlen sobald Goldstandard-Material da.

## Sprint 22 (03.11.2026): pypdf-Layout-Adapter + Original-PDF-Persistenz (Auftrag v2 §2.1)

### Neu umgesetzt
- ContentExtractor._fetch_pdf legt die ORIGINAL-PDF-Bytes persistent ab
  (data/origpdf/<sha256-16>.pdf, idempotent, fail-soft); Ergebnisdict
  traegt optional original_pdf_path. Damit entfaellt der Sprint-1-Befund
  "PDF-Original liegen nicht lokal" fuer zukuenftige Läufe.
- table_extractor.pdf_page_blocks(): der lange offene pypdf-Adapter -
  liest Original-PDF-Seiten mit extraction_mode="layout"
  (spaltenstabil), eigener Layout-Blockscan (Caption oeffnet, 2 leere
  Zeilen oder Prosa schliessen), Header-Zeilen zaehlen als Tabellenzeilen
  (_layout_header),.StylePriorityseigneure: CI-Bereichs-Zellen
  "{val} {se} ... 95% CI {lo} to {hi}" verbatim (parser
  "pypdf-layout/1", page_hint echte Seitennummer, Offsets seitenlokal).
  find_table_blocks wurde NICHT angeruehrt (Regressionskontrolle).
  Offen dokumentiert: Header-Spaltenkontext (Zelle -> Spalten-Urteil)
  ist der naechste Schritt; der Adapter liefert nur belegte Zellen.
- Fixize: tests/assets/table_fixture.html/.pdf (per Edge gedruckt),
  Erwartungswerte manuell am Dokument verifiziert (-22.3/6.2/-34.4/-10.2
  und -14.1/5.0/-23.9/-4.3).

### Tests
test_table_extractor 14/14 (4 neue Adaptertests, skip wenn Fixize fehlt),
test_golden_tables 8/8, test_fulltext 38/38 (2 neue Persistenztests:
idempotent by hash, fail-soft bei belegtem Pfad). Commit siehe git log.

### Offen
- Orchestrator-Integration: beim Effekt-Lauf Original-PDF nutzen, wenn
  vorhanden (Sprint 23).
- Header-Spaltenkontext im Layout-Scanner (Zelle -> Spaltenbeschriftung).

## Sprint 23 (03.11.2026): Original-PDF im Effekt-Lauf verdrahtet (Auftrag v2 §2.1)

### Neu umgesetzt
- DB: additive Spalte source_texts.original_pdf_path (idempotentes ALTER,
  wie recovery_status); save_source_text nimmt sie entgegen.
- Orchestrator: beim Volltext-Download transportiert die Position
  original_pdf_path aus dem Extraktor-Ergebnis in die neue Spalte.
- Effekt-Work-Item: wenn die Original-PDF existiert, lädt pdf_page_blocks
  die Originalseiten (spaltenstabil), speichert die Layout-Blöcke als
  Artefakte und hängt NUR Blöcke in den Lese-Prompt, deren
  Effektzellen-Zeilen im gespeicherten Text auffindbar sind
  (blocks_with_verifiable_quotes; locate_quote, Whitespace-tolerant).
  Unverifizierbare Blöcke bleiben Artefakte und können kein gepooltes
  Zitat erzeugen - der Sprint-7-Kontrakt bleibt intakt.

### Tests
table 8+6=14/14 (4 neue Gate-Tests verifiable_quotes), fulltext 38/38
(+1 Verknüpfungs-Test), golden 8/8, e2e 2/2 (72 s). py_compile grün.

### Offen (Sprint 24+)
- Header-Spaltenkontext im Layout-Scanner (Zelle -> Spaltenbeschriftung).
- §6.3 Hypothesenbremse-Aufnahmeprüfung.
- Run-Resume (§10); §9-Zielwerte sobald Goldstandard da.

## Sprint 24 (03.11.2026): Header-Spaltenkontext im Layout-Scanner (Auftrag v2 §2.1)

### Neu umgesetzt
- _split_cols: Zellintervalle einer Layout-Zeile, getrennt an Spalten-
  abständen (>= 2 Leerzeichen) - 'Mean RT' bleibt eine Zelle.
- _map_columns: Datenzellen werden über die x-Position dem Spaltenkopf
  zugeordnet (pypdf-layout hält die Positionen stabil).
- _layout_page_blocks: Spaltenköpfe liefern die x-Achse; jede neue
  Effektzelle trägt columns = {Spaltenname: Zellwert} verbatim.
- _layout_header verschärft: Datenzeilen wurden als Köpfe klassifizierbar
  (zu großzügige Ziffernrelation) und im neuen Loop übersprungen - echte
  Köpfe tragen <= 4 Ziffern ('n', '95% CI'), Datenzeilen viele.

### Tests
table 19/19 (neu: test_cells_carry_their_column_context, an der Fixize
verhandverifiziert: Outcome->Simple RT, Direction->lower is better,
Effekt-/CI-Werte unter ihren Spalten), golden 8/8, fulltext 39/39.

### Offen (Sprint 25+)
- §6.3 Hypothesenbremse-Aufnahmeprüfung (Volumensbremse existiert, Wert-
  Kriterien fehlen).
- Run-Resume (§10); Meta-Regression mit k-Gate (§5.2); Egger-Filter k>=10 (§5.3).
- §9-Zielwerte sobald Goldstandard-Material da.

## Sprint 25 (03.11.2026): Aufnahmepruefung fuer Hypothesen (Auftrag v2 §6.3)

### Neu umgesetzt
- MemoryStore.admission_review: deterministische Aufnahmepruefung beim
  Erzeugen einer Hypothese. Eintritt als 'active' nur, wenn die Behauptung
  genuegend Inhaltswoerter traegt UND Falsifizierungsbedingungen UND
  testfaehige Voraussagen mitbringt.
- Abgelehnte Hypothesen bleiben als status='speculative' dokumentiert
  (DB-Wissensstand bleibt ehrlich), landen aber NICHT im Evidenz-Backlog
  (get_active_hypotheses laedt sie nicht) und erscheinen nicht als
  neu erzeugte Arbeit. Grund wird im Log erlaeutert.
- Report: eigene Offenlegungszeile "Aufnahmeprüfung: N Hypothesen nicht
  aufgenommen (...)" - der Verwerfungsakt ist sichtbar, nicht still.

### Tests
backlog_work 47/47 (4 neue Aufnahmepruefungs-Tests + 1 Offenlegungs-
Test), report 27/27. py_compile gruen.

### Offen (Sprint 26+)
- Run-Resume (§10); Meta-Regression mit k-Gate (§5.2); Egger-Filter
  k>=10 (§5.3).
- §9-Zielwerte sobald Goldstandard-Material da.

## Sprint 26 (03.11.2026): k-Gate in der Gruppen-Metaregression (Auftrag v2 §5.2)

### Neu umgesetzt
- subgroups(…, min_per_group=3): Gruppen unter k=3 bleiben sichtbar im
  ausgeschnittenen Baum, gehen aber NICHT in die zwischen-Gruppen-Aussage
  (Q_between) ein; below_gate weist die gesperrten Gruppen mit k aus.
- Referenzwert-Korrektur: der Gesamt-Schätzer der Q_between-Aussage wird
  nur über die interpretierten Gruppen gerechnet - unter der Schwelle
  gebliebene Heiß-Zeilen verfälschen die Aussage nicht mehr (durch einen
  Präzedenz-Bug erkannt: `or` band schwächer als `in`).
- Report: die Schwelle wird benannt ("k-Gate: Gruppen unter k = 3 ohne
  Moderatoren-Ausssage"); wenn KEINE Gruppenaussage möglich ist, steht
  deutlich "keine zwischen-Gruppen-Aussage möglich (k-Gate)".
- Log-Delta korrigiert: §5.3 (Egger-Abwärtsbewertung erst ab k >= 10) ist
  bereits im Bestand sauber umgesetzt (meta/grade.py, Schwelle _EGGER_P
  k>=10) - kein neuer Code nötig.

### Tests
pooling 32/32 (2 k=2-Tests auf k=3 geschärft + 2 neue Gate-Tests),
report/meta 28/28, grade 20/20, benchmark 25/25, e2e 2/2 (73 s).

### Offen (Sprint 27+)
- Run-Resume (§10).
- §9-Zielwerte sobald Goldstandard-Material da.

## Sprint 27 (03.11.2026): Run-Resume - Fortsetzungs-Anschluss bei Neustart (Auftrag v2 §10a)

### Neu umgesetzt
- DB: additive Spalte research_sessions.previous_session_id (idempotentes
  ALTER) + get_last_unfinished_session(topic): die zuletzt beendete,
  NICHT abgeschlossene Session eines Themas (resource_limit_reached,
  stopped, error) ist der Fortsetzungs-Anschluss; 'completed' zählt als
  abgeschlossen und löst keinen Anschluss aus.
- Orchestrator-Start: endete die letzte Runde unvollständig, verweist
  die neue Session darauf (previous_session_id), der Status trägt
  resumed_from (session_id/status/zyklen) und der Eröffnungs-Journal-Eintrag
  benennt die Fortsetzung samt übernommener Zyklen. Der Backlog war schon
  über Neustarts hinweg persistent (release_stale + seed), dies macht die
  Kette sichtbar und dokumentiert.
- test_components-Einklang: das Fake-Hypothesen-Item trägt jetzt die
  pruefbaren Felder der §6.3-Aufnahmeprüfung (ein Item ohne
  Falsifizierung bleibt korrekterweise speculative).

### Tests
backlog_work 50/50 (2 neue Resume-Tests + 2 DB-Roundtrip-Tests),
components 130/130, fulltext 39/39, e2e 2/2 (33 s).

### Offen (Sprint 28+)
- §9-Zielwerte sobald Goldstandard-Material im Workspace liegt.

## Goldstandard-Fundus (04.11.2026): Grundlage fuer Auftrags-v2 §9.2 angelegt

### Neu umgesetzt
- data/goldstandard/: README (Verifizierungsregeln), goldstandard.md
  (Referenz-Metaanalysen zum Caffeine/RT-Benchmark mit verbatim-Zitaten),
  goldstandard.csv (7 maschinenlesbare Einträge), pflegeblatt.md
  (Toleranzregeln: Pool-Abweichung PASS bei |Dg| <= 0.15 + CI-Überschneidung,
  Populations-Kontraste ohne Zahlenvergleich).
- Ehrliche Statuskennzeichnung: 4 Einträge agent-geprüft (Verbatim-Quote
  am Original gelesen), 2 agent-Sekundärquelle (Springer-Originale in der
  Recherchesession 403; PMID angegeben), 1 Kontrasteintrag (Schlafentzug,
  explizit kein Normwert). "Menschlich verifiziert" erst nach Abnickung
  durch den Nutzer - bis dahin Warnstempel, kein stiller FAIL: Der
  Benchmark-Harness (Sprint 28) behandelt nicht Verifiziertes informativ.
- Bestes Vergleichsmaß im Fundus: Klove & Petersen 2025, RT
  Hedges' g = 0.28 [0.21, 0.36], k = 31 (PMID 40335666).
- Literatur berichtet fast ausschließlich Hedges's g/SMD, keine
  Millisekunden-Pools - dokumentiert.

### Tests
CSV-Parse-Test (7 Zeilen, Spaltensatz vollständig) + keine
Formatrestentaufe in den Dateien. Kein Produktionscode geändert.

## Sprint 28 (04.11.2026): Benchmark-Runner fuer den Goldstandard-Abgleich (Auftrag v2 §9.2/§9.3)

### Neu umgesetzt
- research_agent/meta/benchmark.py:
  - resolve_benchmark_csv: der Fundus liegt neben der Run-DB
    (data/<name>.db -> data/goldstandard/goldstandard.csv); ohne Fundus
    entfaellt der Berichtsabschnitt schweigend.
  - load_benchmark_entries/_normalize_entry: toleranter CSV-Lesung;
    Zahlen werden auf wert_num/k_num normalisiert, Unlesbares wird None
    (Eintrag bleibt sichtbar, kein stiller Verlust).
  - run_benchmark: laedt study_effects (nur lesend) und baut die
    Analyse ueber build_analysis(rows, outcomes=None); Abgleich pro
    Fundus-Eintrag gegen die gepoolte Hedges'-g-Gruppe per deterministischem
    Alias-Match (Reaktionszeit/Genauigkeit/Erfolgsrate).
  - Toleranzen des Pflegeblatts fest verdrahtet: PASS bei |D g| <= 0.15
    UND CI-Ueberschneidung, grenzwertig <= 0.30, darueber Abweichung.
  - Decken-Warnung (informativ): Lauf-k < Fundus-k wird im
    Ergebnis notiert (publizierte Metaanalyse deckt mehr ab).
  - Ehrlichkeitsregel: Referenzen ohne Status 'menschlich verifiziert'
    erzeugen keinen harten FAIL (hard_fails zaehlt nur verifizierte
    Abweichungen); Ergebnistraeger bekommen den Warnstempel.
  - Zahlensextraktion: Anteil der Zeilen mit Wert, die SE oder CI tragen
    (Extraktionsdeckung); Zeilen ohne Wert zaehlen, werden nicht gepoolt.
  - format_benchmark_lines: Berichtstext (Zaehlungen + Einzelergebnisse).
- research_agent/report.py: neuer Abschnitt 'Goldstandard-Abgleich (§9.2)'
  nach der Meta-Synthese; Fehlschlag nur als logger.debug, der Bericht
  endet nicht am Benchmark.

### Tests
- research_agent/tests/test_benchmark.py (11 Tests): PASS-Grenze mit
  CI-Ueberschneidung, nicht verifizierte Abweichung ohne harten FAIL,
  verifizierte Abweichung zaehlt als harter FAIL, Ergebnis ohne gepoolte
  Gruppe (kein_gepools), Richtungs-Eintrag ohne Zahlenvergleich,
  Extraktionsdeckung zaehlt wertlose Zeilen, Berichtszeilen spiegeln die
  Massstaebe wider, fehlender Fundus = nicht verfuegbar,
  In-Memory-DB ohne Fundusauflauf, Fundus neben DB-Datei wird gefunden,
  toleranter CSV-Parser.
- Suite-Ergebnis: 11/11; danach regression: test_report.py +
  test_meta_report.py 56/56, test_e2e.py 2/2.
- Erster echter Abgleich (readonly) gegen die Kaffee-Runde 972eac:
  7 Fundus-Eintraege - 5x kein gepoolter Wert im Lauf, 2x kein
  Zahlenvergleich; Extraktionsdeckung 0% (2 Zeilen mit Wert, keine mit
  SE/CI). Stimmig mit der Live-Beobachtung (8 Effektzeilen, 7 ohne
  SE/CI) - der Benchmark macht die Luecke maschinenpruefbar.

### Offen
- Referenzwerte von Nutzer abnicken lassen (Status
  'menschlich verifiziert'); bis dahin bleiben alle Fundus-Vergleiche
  informativ mit Warnstempel.

## Sprint 29 (04.11.2026): Vision-Tabellenlesung via TUDaGPT (Auftrag v2 §2.1)

### Was bewiesen wurde (Probe, readonly)
- Endpoint-Analyse: TUDaGPT (tudagpt2.hrz.tu-darmstadt.de/api) listet
  20 Modelle; vision-faehig ist 'hessian.ai/qwen3-vl-30b-a3b-instruct-awq'.
  Basistext-Lauf des Agents ist bereits komplett auf TUDaGPT
  (config.py: llm_backend tudagpt, Key via TUDAGPT_API_KEY aus .env).
- Renderer: PyMuPDF und Pillow scheitern unter msys64 (kein Wheel);
  pypdfium2 + numpy + eigener zlib-PNG-Encoder (kein Pillow noetig)
  rastern funktionierend.
- Ground-Truth-Fixture (table_fixture.pdf): ZWEI unabhaengige Lesungen
  (Temperature 0) lesen Tabelle 2 exakt: -22.3/6.2/[-34.4, -10.2] und
  -14.1/5.0/[-23.9, -4.3] - inklusive SE und CI, d. h. exakt die Deckung,
  die im Live-Run 972eac bei 0% lag.
- Bounding-Boxen: Qwen3-VL liefert Zeilen-Boxes auf 0-1000-Skala
  (bbox_row) - der Lesungsausschnitt ist nachpruefbar (Evidenz-Anker
  fuer Sprint 30).
- Bekannte Macke: das Modell klebt gern alle Zeilen in EIN Objekt mit
  Doppel-Keys (label/effect mehrfach); ein naiver json.loads verloere
  die erste Zeile still. Ebenso faellt Kopf-Lesen ('Caffeine'/'Placebo')
  als zeile ohne Zahlen in der Ausgabe auf.

### Neu umgesetzt
- research_agent/research/vision_table.py:
  - render_pdf_pages: pypdfium2-Rendering + eigener PNG-Encoder
    (png_bytes, zlib-only, kein Pillow).
  - crop_bounds: 0-1000-Box -> Pixel-Grenzen mit 2% Sicherheitsrand.
  - parse_vision_rows: zeilenweiser Regex-Leser, verankert am 'label'-Feld;
    ueberlebt Doppel-Keys UND sauberes JSON; null-Felder bleiben None.
  - rows_equal/compare_double_read: Doppelleitung - Zeilen-Paare muessen
    numerisch identisch sein (tol=0), sonst bleiben sie disputed;
    nichts wird gemittelt, nichts still korrigiert. Zeilen ohne irgendeine
    Zahl (Kopf) fallen weg; halbgelesene Zeilen (eine Zahl, Rest None)
    bleiben disputed.
  - VisionTableReader (aiohttp): read_once + read_double; Key nur im
    Authorization-Header, nie geloggt; HTTP-Fehler -> kein Crash, sauber
    0 Zeilen.
- research_agent/tests/test_vision_table.py (13 Tests): PNG-Kopferhalten
  (Breite/Hoehe bei Byte 16..24), Fixture-Rendering, Doppel-Key-Parsen
  (Probe-Ausschnitt), null-Felder, Kauderwelsch -> 0 Zeilen,
  uebereinstimmende/disputed/ungleiche Zeilenzahlen, Kopfzeilen-Filter,
  0-1000-Box-Mapping mit Rand, HTTP 401/200-Fallback mit Fake-Session.
- Suite-Ergebnis: 13/13.

### Offen (Sprint 30)
- Orchestrator-Integration: Effekt-Work-Item ruft den Reader als
  Fallback, wenn der Textlayer-Weg 0 poolbare Zeilen liefert
  (Moment: _work_item_effect_extraction, orchestrator.py:3479).
- DB-Kontrakt: neue Evidenzart 'vision_table_row' (Bild-Kuerzung mit
  bbox statt nur Quote-Span); Verbatim-Vertrag wird ERWEITERT, nicht
  umgeben - unuebereinstimmende Doppelleitungen werden nie gepoolt.
- Modellschritt downdaten (config tudagpt_model nominell Textmodell;
  Vision-Lesung nutzt konstant VISION_MODEL).
- Beweis: Testlauf mit Extraktionsdeckung > 0%, weiterhin der
  Benchmark gegen den Goldstandard-Fundus.

## Sprint 30 (05.11.2026): Verbatim-Vertrag fuer Bild-Evidenz + Vision-Fallback im Orchestrator (Auftrag v2 §2.1)

**Problem.** Die Doppel-Lesung der Sprint-29-Vision-Tabellenlesung lief als Modul,
aber der Verbatim-Vertrag prueft Zitate gegen den Textlayer - eine Bildlesung
hat keinen Textzitat-Span und waere falschlich als "unbelegt" geendet.
Zugleich fehlte die Anbindung in der Extracting-Phase des Orchestrators und der
Bericht wies die Evidenzart nicht aus.

**Loesung (3 Ebenen).**
1. Definierte Normalisierung statt numerischer Toleranz:
   `normalise_number_text()` in research/vision_table.py - Unicode-Minus
   (U+2212 -> ASCII), Dezimalkomma -> Punkt (bewusst ohne Tausender-
   heuristik), Whitespace vereinzelt, ± ohne Umgebungsleerzeichen. Der
   Doppelleitungs-Vergleich (rows_equal) laeuft STRENG ueber die Rohlesungen
   ("raw_effect" a. s. f.), nie mit numerischer Toleranz: 0,58 vs 0,53 bleibt
   disputed; "0,53" vs "0.53" ist verified. Zeilen ohne Rohlesung (handge-
   baute Fixtures) fallen auf strikte Float-Gleichheit zurueck. Promptversion
   ist Belegbestandteil: PROMPT_VERSION = "vision_table/2".
2. Datenmodell + DB: StudyEffect.evidence_kind ("text_verbatim" | "vision_read"),
   vision_status ("verified" | "disputed"), vision_meta = Belegkette (pdf_hash,
   crop_hash, page, dpi, model, prompt_version, bbox_row, page_status) als JSON
   - SQLite-Migrationen sind additiv (ALTER TABLE, idempotent) an
   study_effects (evidence_kind/vision_status/vision_meta) und an
   facts.evidence_kind.
3. Verdrahtung: read_table_evidence() baut als async das Evidenz-Aggregat mit
   Hashes und Status; der Orchestrator (`_work_item_effect_extraction`) ruft
   `_vision_fallback_effects()` NUR wenn der Text-Layer keine Effektzeilen
   liefert und die Original-PDF vorliegt: rasterisiert die Seiten
   (pypdfium2, max 12/run), liest doppelt, speichert Zeilen mit
   evidence_kind/vision_status/vision_meta und quote = Zellstring aus den
   Rohlesungen (label | effect | SE ... | [low;high]).

**Gates** (alle deterministisch, kein LLM):
- meta/pooling.standardize: eine vision_read-Zeile ist nur poolbar bei
  vision_status == "verified"; disputed/leer -> nicht poolbar (niemals
  Mittelung, niemals "bessere Lesung" gewaehlt). quote_start = -1 ist fuer
  vision_read erwartbar und kein Mangel; text_verbatim-Zeilen fallen
  unverandert auf den Zitat-Span-Check.
- meta/validation._verify_effect_quotes: vision-Zeilen werden NICHT als
  "unbelegt" gewertet; statt dessen: poolbare Zeile ohne verified ->
  Blocker "vision_poolable_without_verified"; Zeile ohne Status -> Warnung
  "vision_row_without_status"; text_verbatim unverändert.

**23 neue Tests** (test_sprint30_vision.py): Ziffernverwechslung bleibt
disputed; "-.53" vs "-0.53" bleibt disputed (streng); halbgelesene Zeilen
(Wert + Rohlesung fehlend) bleiben disputed - auch wenn BEIDE Lesungen
dasselbe Feld verlieren; Belegkette komplett (Hashes, page, dpi, model,
prompt_version); Pooling- und Validierungsbeschluesse je vision_status.
103 Tests in den betroffenen Suiten gruen (test_sprint30 23 +
vision_table 13 + meta_pooling + validation).
meta_pooling + validation).

**Grenzen (bewusst nicht geloest):** Ein Zellstring-Quote ist als
Rohlesung gespeichert, aber gegen keine dritte Quelle (Textlayer) geprueft
- der Zusatzpruefungspfad (Textlayer vorhanden -> dritte Gegenprobe,
Abweichung -> disputed) steht offen. Der "beide Lesungen falsch identisch"-
Fall ist durch die Doppel-Lesung allein nicht abfangbar (fehlerkorreliert)
- Vorschlag: Leserstaffelung (z. B. Ganzseite vs Crop) fuer die
zweite Lesung.


## Sprint 30 restend (05.11.2026): Textlayer-Gegenprobe fuer Vision-Zeilen

Dritte Pruef quelle (Claude-Vorschlag, Rueckstand aus den Grenzen): Hat
die PDF eine Textebene, prueft sie die Doppelleitung nach. Die Gegenprobe
liest NACH definition arbeite Normalisierung die Rohlesungen (effect,
se) und sucht jede Zahl WORDBOUND im klaren Normalisierten dokumenttext:
Teilzeichensuche (0.53 in 0.532) ist KEIN Treffer. Fehlt eine Zahl,
steht die Zeile disputed - nicht mitteln, nicht still korrigiert; die
fehlenden Felder stehen in _text_layer_check nachklaerbar. Bereits
disputed Zeilen bekommen KEINE gute Schrift - disputed bleibt disputed.

Suchseiten-Regel: '- 0.53' im Fliesstext ist dasselbe Minus wie '-0.53'
in einer Zelle (nur fuer die Suche, nicht fuer den Zeilenvergleich).

7 neue Tests (test_text_layer_check.py): Genau-Treffer, Ziffern-
fehler -> disputed, Teilzeichenkette kein Treffer, disputed bleibt,
leerer Text passierbar, U+2212 normalisiert. 46 Vision-Suiten gruen.
Verdrahtet im orchestrator `_vision_fallback_effects` (lokal): Gegen-
probe laeuft nur bei page_status='verified' und vorhandenem Text;
Abweichung dreht page_status auf disputed.


## Sprint 31 (05.11.2026): Windows-Job-Object-Sandbox fuer Simulationskinder

**Lieferumfang:** research_agent/experiments/win_job.py — Job-Object via
ctypes (kernel32, kein pywin32): PROCESS_MEMORY-LIMIT + KILL_ON_JOB_CLOSE.
attach_job_limits haengt den Kindprozess ein; auf Nicht-Windows stummer
No-op (Rueckgabe False), im Runner ehrlich geloggt statt still.
runner.py: create_subprocess_shell -> Popen + attach vor dem Timeout.

**Fundierter Befund (Hanger-Diagnose):** Das erste DEFAULT von 2048 MB
blockierte numpy/OpenBLAS-Importe im bereits-kommitierten Job-Limit
(2-GB-Probe haengt nach 20 s, 4-GB- und 8-GB-Probe laufen in 0,2 s,
Kill-on-Close-only ohne Memory-Limit laeuft auch). Default jetzt 4096
MB, ueberschrieben mit SIM_MEM_MB.

**Tests:** test_win_job.py (Speicherfresser vom Limit gestoppt, normaler
Prozess laeuft; Windows-only-Faelle skippen auf Plattformen ohne Job-
Objekte). Ohne Sandbox-Namen: die Import-Allowlist im Sandbox-Wrapper
bleibt die erste Schicht; Job-Limits nur zweite Schicht auf Windows.

**Ergebnis:** test_simulations.py 53/53 (vorher 6 Failed mit
'smoke test failed: timeout'), Sandbox-Suiten gruen; Fokus-Lauf
185 passed, 2 skipped (test_simulations + test_win_job +
test_components). Commits 81ee6f8 + d05f46e (Briefing-Satz), gepusht.

## Sprint 32 (18.11.2026): Table Decomposition & Reconstruction Engine

**Lieferumfang:** neues Paket `research_agent/table_decomposition/` (model.py,
parser.py, semantics.py, complexity.py, crops.py, strategies.py, backend.py,
reconstruct.py, validation.py, engine.py). Zerlegt wissenschaftliche Tabellen in
kontextbewahrende Einheiten (Verfahren A Full-Table, B Vertical, C Horizontal,
D Bidirectional, E Adaptive Recursive mit Nachlese nur fuer unbelegte oder
konfliktiaere Zellen), extrahiert je Einheit ueber ein modellunabhaengiges
Backend-Protocol und setzt die Teilresultate zu einer Tabelle zusammen
(agreed/single/conflict, Konflikte werden nie ueberschrieben). Jede Zelle bleibt
ueber table_id, doc_id, row/col, Seite, Einheit, Verfahren, Richtung, Modell und
Zitat zurueckfuehrbar. Aktivierung optional via `table_decomposition: true`
(Konfiguration oder `TABLE_DECOMPOSITION`), Pipeline-Haken
`augment_prompt_text` haengt strukturierte Tabellenansichten an, ohne den
Originaltext zu veraendern. Keine geschuetzte Kerndatei angefasst.

**Befund (Parser):** zwei echte Defekte gefunden und behoben. (1) Header-Spannen
ueberlappten, wenn Gruppenkoepfe um eine Spalte versetzt sind - jetzt
Deduplizierung doppelter Blattanker plus gleichmaessige Teilung, Nicht-Teilbares
wird als Irregularitaet markiert. (2) Fuehrende Labelspalten mit Ziffern
("Visit 5:", "5 min") wurden als Datenspalten gelesen; neu entscheidet neben der
Ziffernquote auch die Nicht-Lesbarkeit als Zahl bei leerem Kopf. Damit
verschwinden 395 Warnungen `zeilenlabel_fehlt` je Lauf.

**Benchmark:** `public_benchmark/extended_benchmark/table_decomposition/`
(select_tables, run_benchmark, evaluate, report). Kandidat ist ein Paar
(Record, Tabelle); Auswahl nur nach Struktur (Anzahl belegter Zielspalten,
Hash), geschichtet, mit Dokument- und Record-Deckel, eingefroren mit
`records_sha256`. Test: 60 Tabellen aus 537 Kandidaten (58 Records, 31
Dokumente). Offline gemessen: strukturell 60/60 komplett fuer alle Verfahren,
0 Fehler; Aufwand gegenueber A 1,62x (B), 3,95x (C), 4,83x (D), 3,12x (E).
Armzuordnung ist der Engpass: nur 76 von 268 Goldzellen (28,4 %) sind ueber eine
ausgewaehlte Tabelle erreichbar, mit Reihenfolge-Annahme 84 (31,3 %).

**Tests:** `research_agent/tests/test_table_decomposition.py` (30) plus
`public_benchmark/tests/test_table_decomposition_benchmark.py` (4) - 34 gruen.

**Nicht gemacht:** Modelllauf (Precision/Recall/Kosten). Er braucht
ausdrueckliche Freigabe und Guthaben; `run_benchmark.py` verlangt dafuer
`--allow-network` und `--confirm-kosten`.

## Sprint 33 (18.11.2026): Reichweite des Tabellenpfads gemessen und gehoben

**Anlass:** Sprint 32 liess offen, warum nur 76 von 268 Goldzellen ueber eine
ausgewaehlte Tabelle erreichbar waren. Vor einem kostenpflichtigen Modelllauf
wurde dieser Deckel zuerst ohne Netzzugriff untersucht.

**Diagnose:** neues Werkzeug `diagnose_reachability.py` klassifiziert jede nicht
erreichbare Goldzelle (read-only, ohne Goldwerte als Eingabe). Befund vor dem
Umbau: 104 Zellen ohne passende Spalte im Dokument, 48 ohne Armbeleg im Kopf,
40 in nicht ausgewaehlten Tabellen.

**Aenderungen:** (1) `transfer_arms_within_document` belegt einen Arm aus einer
Schwestertabelle desselben Dokuments, wenn der Gruppenkopf identisch ist
(`arm_basis="uebertrag"`, Befund `armzuordnung_uebertragen`). (2) Verbundwerte:
`12.4 (3.1)` wird gelesen - erster Wert als Zellwert, zweiter als eigener Beleg
mit derselben Fundstelle (`secondary_role`, `derived`, Befund
`verbundwert_getrennt`); vorher lehnte `parse_value` die ganze Zelle ab. (3)
Auswahl nach Feldabdeckung: bis zu 6 Tabellen je Record, aber nur solche mit
neuem Feld; Kandidatenzahl 537 -> 608. (4) Labelspalten-Heuristik verschaerft
(Dezimalzahl oder zwei Zahlen je Zelle gelten als Messwert), damit
Verbundspalten nicht als Labels gelten.

**Ergebnis:** erreichbar 76/268 (28,4 %) -> 95/278 (34,2 %), mit
Reihenfolge-Annahme 99 (35,6 %). Aufwand gegenueber Full-Table 1,86x (B), 3,92x
(C), 5,20x (D), 3,49x (E); alle 60 Tabellen strukturell vollstaendig, 0 Fehler.
Der Arm-Transfer allein bringt +3 Zellen (identische Labels binden meist schon
ueber die Kopfregel) - er bleibt, weil belegbar und kostenlos.

**Tests:** 32 Engine-Tests (2 neu: Verbundwert mit Zweitbeleg, Arm-Transfer mit
Provenienz) plus 4 Benchmark-Tests - 36 gruen.

**Nicht gemacht:** Modelllauf. Die 34-%-Obergrenze des Tabellenpfads ist jetzt
bekannt und begrenzt den erwartbaren Recall-Gewinn.

## Sprint 34 (18.11.2026): Erwartete Zellen berichtigt (Kopf, Gruppengroesse, Outcome-Zeile)

**Anlass:** Der Pilotlauf mit GLM-5.3 lieferte 0 richtige von 12 erwarteten
Zellen. Ursache war nicht das Modell, sondern der Erwartungswert: Kopfzeilen
waren falsch zusammengesetzt, `n = 434` wurde zur Spaltenrolle, und erwartet
wurden Zellen aller Zeilen statt der Outcome-Zeile.

**Aenderungen (ohne Netzlauf):** (1) Vergleichszeilen wie `Basic vs control`
gelten nicht mehr als Spaltenkopf (`kopfzeile_ist_zeilenlabel`); fette
Zeilengruppen beenden die Tabelle nicht mehr und bilden den Label-Pfad
(`Row.label_path`, Tiefe aus der Spalte des Gruppenlabels). (2) `n = 456` ist
Kopf-Fakt (`Table.header_facts`, Wert/Spanne/Arm) und keine Spaltenrolle `n`
mehr; reine Kopfangaben fallen aus Header-Pfad und Rollenbestimmung heraus.
(3) `semantics.outcome_rows` + `reachable_cells` definieren erwartbare Zellen
als Spaltenfeld **und** Outcome-Zeile; `PlanOptions.focus_outcome` begrenzt den
Auftrag darauf (Standard aus, produktive Pipeline unveraendert). Die
Validierung unterscheidet jetzt Zellen ausserhalb der Zeilen (`cells_outside_rows`).

**Beleg:** `PMC4319071:T1` 1 -> 30 gelesene Zeilen (10 Gruppenzeilen), 3 -> 0
Kopf-Baender mit `vs`, 3 -> 0 Spalten mit Rolle `n`, Kopf-Fakten 1349/434/459/456
(434 als comparator gebunden, 456 ohne Armbeleg, weil der Record `Plus` nicht
nennt). Testsplit: erreichbar 95/278 -> 21/278, jetzt zeilengenau; 60/60
Tabellen strukturell vollstaendig, 0 Fehler; Tokens A 84.733 -> 90.872,
B 157.828 -> 148.523, E 295.279 -> 268.059 (Schaetzung Zeichen/4).
Verbleibende Luecke: 29 Records ohne erkannte Outcome-Zeile (Abkuerzungen wie
`IP-10`), 8 mit falsch ausgewaehlter Tabelle, 10 ohne Tabelle im Dokument.

**Tests:** 38 Engine-Tests (6 neu: Vergleichszeile, Kopf-Fakt, Gruppenpfad,
Reichweite je Zeile, fokussierter Plan) plus 4 Benchmark-Tests - 42 gruen.

**Nicht gemacht:** Modelllauf (Freigabe offen), Neueinfrierung der Auswahl,
Rollen aus Zeilenlabels (deshalb weiterhin 0 Zellen fuer `PMC4319071:T1`).
Bericht: `public_benchmark/extended_benchmark/analysis/table_decomposition_20261118/erwartete_zellen_20261118.md`.

## Sprint 35 (18.11.2026): Matcher auf dev geprueft, Kopf-Fakten extrahierbar

**Anlass:** Der Outcome-Zeilen-Matcher war nur am Testsplit gemessen; ausserdem
waren Kopfangaben wie `n = 434` zwar als Fakt gefuehrt, aber nicht als Wert
lesbar.

**Aenderungen:** (1) `Reconstruction.add_header_facts` uebernimmt jede
Kopfangabe mit belegtem Arm als Beleg ohne Modellaufruf (Adresse
`(-1, col_start)`, `origin="kopf_fakt"`, Rohwert = Kopftext); `by_address`
bleibt zellbasiert, die Validierung meldet `gruppengroesse_aus_kopf`.
(2) `reachable_cells` zaehlt solche Fakten als erwartbar, unabhaengig von der
Outcome-Zeile. (3) Neues read-only Werkzeug `pruefe_outcome_matching.py`
(`--selection` oder `--all-records --role dev`) klassifiziert die Matcher-Treffer
je Record und schreibt nur die angeforderte JSON-Datei.

**Beleg:** `PMC4319071:T1` liefert jetzt `comparator_group_size = 434` mit
Rohwert `n=434` und `row_id = -1`; `n=456` bleibt ohne Arm (der Record nennt
`Plus` nicht). Dev (alle 38 Records mit Gold, 8 Dokumente): 3 `trifft`, 11
`zeile_nicht_erkannt`, 24 `dokument_ohne_zeile`; 35 Kopfangaben, 18 mit Arm,
6 Gold-Gruppengroessen dadurch erwartbar. Dev-Auswahl offline: 5 von 10
Goldzellen erreichbar (4 davon aus Kopfangaben), Tokens A 7.922 / B 10.866 /
E 29.169, 6/6 Tabellen vollstaendig.

**Testsplit:** nicht neu gemessen, keine Datei angefasst. Hashes von
`selection_test.json`, `offline_struktur_20261118/structure.json`,
`offline_fokus_20261118/structure.json` und `erwartete_zellen_20261118.md`
vorher/nachher identisch; `git status` fuer diese Pfade leer.

**Tests:** 39 Engine- plus 4 Benchmark-Tests - 43 gruen.
Bericht: `public_benchmark/extended_benchmark/analysis/table_decomposition_20261118/dev_pruefung_20261118.md`.

## Sprint 36 (18.11.2026): Spaltenrollen aus dem Zeilenlabel - ohne Gewinn belegt

**Anlass:** Tabellen wie `PMC4319071:T1` nennen die Rolle im Zeilenlabel
(`Mean (SD)`, `n (%)`), nicht im Spaltenkopf (`Control`, `Plus`).

**Aenderungen:** `semantics.row_roles` leitet Rolle und Zweitrolle aus dem
Zeilenlabel ab (`Row.value_role`/`secondary_role`); `row_fields` und
`Reconstruction._resolve_field` nutzen sie nur, wenn die Spalte die Rolle
`unknown` hat, und nur bei vorhandener Zelle. `_add_secondary` nimmt die
Zweitrolle aus Spaltenkopf oder Zeilenlabel; die Validierung meldet
`rolle_aus_zeilenlabel`. Tests: 2 neu, 45 gruen.

**Offline-Ergebnis (ehrlich negativ):** `PMC4319071:T1` hat 9 Zeilenrollen
(5x mean, 4x events), Fokus `[19, 20]` - erwartbar bleibt nur
`comparator_group_size`. Grund: die Wertspalten liegen nicht unter den
Armkoepfen (erstes Zahlzeichen in Zeile 13 bei x=98, in Zeile 19 bei x=120 bei
denselben Regelspalten), und `Plus` ist im Record nicht benannt. Die
Gold-Mittelwerte `158.67`/`167.61` stehen in `PMC4319071:T2` (Zeilen 107/113),
wo die **Arme Zeilenlabels** sind und der Kopf nur `Mean (SE)` traegt; T2 hat 0
Zeilenrollen und 0 Armspalten. Auf dev (38 Records): 12 Tabellen mit
Zeilenrolle, 1 mit Armspalte ohne Rolle, **0** Records mit Gewinn; dev-Messung
5/10 unveraendert. Testsplit nicht neu gemessen, Artefakt-Hashes gleich.

**Naechster Hebel (belegt):** Arm aus dem Zeilenlabel plus Outcome-Spalte aus
dem Kopf fuer Tabellen mit Armen als Zeilen, dazu ein Prosa-Guard fuer
Kopfzeilen mit vielen Woertern (Zeile 81 in `PMC4319071`).
Bericht: `public_benchmark/extended_benchmark/analysis/table_decomposition_20261118/zeilenrollen_20261118.md`.

## Sprint 37 (18.11.2026): Arme als Zeilen, Outcome als Spalte

**Anlass:** `PMC4319071` fuehrt die Arme als Zeilen (`Control`, `Basic`, `Plus`)
und die Outcomes als Spalten; der Kopf nennt `Vegetables (grams)`, aber keine
Rolle. Die Gold-Mittelwerte stehen in `T2` (Zeilen 107/113).

**Aenderungen:** Prosa-Guard nimmt Kopfzeilen aus kurzen Zellen nicht mehr als
Prosa (`_looks_prose`); `bind_row_arm` bindet den Arm aus dem Zeilenlabel
(Schwelle 0.6, dritter Arm bleibt frei); `_mark_outcome_columns` erkennt die
Outcome-Spalte im Kopf (nur Vorwaertsrichtung, Mehrdeutigkeit wird notiert) und
verweigert die Zuordnung ohne belegte Kopfspanne (`header_geometry_trustworthy`);
`(SE)`/`(95% CI)` erzeugen keine Standardabweichung; Rekonstruktion, Reichweite
und Validierung (`arm_aus_zeilenlabel`) nutzen dieselbe Regel. Tests: 4 neu, 49
gruen.

**dev-Ergebnis:** 134 Tabellen unveraendert; erreichbare Goldfelder 12 -> 16,
alles in `yun2024:5` (`PMC1216327:T5`, Arme als Zeilen); die gelesenen Werte
3.59/2.35 (Intervention) und 2.19/1.63 (Comparator) stimmen exakt mit dem Gold.
Der Prosa-Fix allein ist auf dev neutral (12), weil die betroffenen dev-Tabellen
ihren Kopf schon hatten.

**Ehrlich negativ fuer das Zielobjekt:** `PMC4319071:T2` bekommt seine
Outcome-Kopfzeile zurueck, aber Kopf und Strichraster sind um eine Spalte
verschoben (Kopf `Vegetables (grams)` bei x=43, Wert `158.93` rechtsbuendig bei
x=93; 10 Strichspalten gegen 5 Kopfzellen). Deshalb
`outcome_spalte_ohne_kopfgeometrie` statt einer geratenen Zuordnung; `T2` traegt
nichts bei, `T1` weiter nur `comparator_group_size`.

**Naechster Hebel:** Kopfzellen an den Datenzellen ankern (rechtsbuendige Werte,
Zellende = Spaltenende) statt am Strichraster; danach `T2` erneut pruefen, dann
Pilotlauf und neue Auswahl-Einfrierung.
Bericht: `public_benchmark/extended_benchmark/analysis/table_decomposition_20261118/zeilenarme_20261118.md`.

## Sprint 38 (18.11.2026): Kopfebenen folgen den Wertspalten

**Anlass:** `PMC4319071:T2` war nach dem Prosa-Fix strukturell lesbar, die
Zuordnung wurde aber verweigert, weil Kopf und Strichraster um eine Spalte
versetzt sind.

**Messung:** Die Annahme "rechtsbuendige Werte, Zellende = Spaltenende" traegt
nicht: `158.93 (3.31)` beginnt bei x=93 (Ende von Spalte 3) und laeuft bis 105;
`Vegetables (grams)` steht bei x=43 (Anfang von Spalte 2); die Datenzeilen
streuen um 1-3 Zeichen. Positional ist die Tabelle nicht aufloesbar.

**Aenderung:** `parser._reassign_header_bands_by_order` ordnet die Kopfebenen
ordinal den Wertspalten zu - nur bei bereits notierter, unaufloesbarer
Kopfgeometrie. Zellen und Spalten bleiben unveraendert; nicht aufgehende Ebenen
werden als `kopf_ebene_ohne_spalte` notiert, die Notfall-Codes durch
`spalten_ordnung:kopf_nach_wertspalten` ersetzt. Test: 1 neu, 50 gruen.

**Ergebnis:** `PMC4319071:T2` liefert `comparator_mean` mit der Zelle
`158.67 (3.76)` (`yun2024:112`) bzw. `2.84 (0.13)` (`yun2024:111`) - beide
exakt Gold. dev unveraendert: 134 Tabellen, 16 erreichbare Goldfelder, 5
Records mit Treffer, eine Tabelle (`PMC3751573:T3`) neu geordnet, kein Verlust.
Interventionsarm bleibt offen, weil `Plus` im Record nicht benannt ist.

**Naechster Hebel:** Armnamen aus dem Dokument belegen (`Basic`/`Plus` stehen in
`T1`-Kopf und `T2`-Zeilen) und als `arm_basis="dokument"` markieren.
Bericht: `public_benchmark/extended_benchmark/analysis/table_decomposition_20261118/kopf_ordnung_20261118.md`.

## Sprint 39 (18.11.2026): Interventionsarm aus der Dokumentdefinition

**Anlass:** `PMC4319071` nennt im Record nur `Intervention + targeting
environmental-level factors`; der Armname `Plus` steht nur in der Tabelle.

**Beleg:** Das Abstract definiert `basic (…; n=456)`, `plus (basic intervention
additionally targeting environmental-level factors; n=459)` und `control (…;
n=434)`. Die Plus-Definition deckt den Record-Interventionsarm vollstaendig
(4/4 Tokens), die Basic-Definition nur `targeting` (0.25, unter der Schwelle).

**Aenderung:** `document_arm_definitions` und `transfer_arms_from_document`
setzen den Arm mit `arm_basis="dokument"` an **Zeilenlabels**; eingebunden in
Engine und den drei Benchmark-Werkzeugen. Spaltenkoepfe bleiben bewusst aussen
vor: in `T1` traegt die Spalte unter `Plus` den Control-Wert (157.73), ein
Spaltenarm erzeugte drei falsche Felder. Test: 1 neu, 51 gruen.

**Ergebnis:** Von den vier offenen Goldfeldern werden zwei erreichbar - die
beiden Interventionsmittelwerte (`167.61` in `T2` Zeile 16 / Spalte 4 fuer
`yun2024:112`, `2.50` fuer `yun2024:111`), jeweils exakt Gold. Die beiden
Gold-Streuungen (83.71, 2.76) stehen nicht im Dokument (`83.71` 0 Treffer,
`2.76` nur als Teil von `72.76`), die Tabellen drucken `Mean (SE)`. dev
unveraendert: 11 Dokumente mit Definitionen, 0 gebundene Zeilenarme, 16
erreichbare Goldfelder, 5 Records mit Treffer.

**Naechster Hebel:** Auswahlregel "eine Tabelle je Outcome und Zeitpunkt" -
`T4` liefert dieselben Felder mit anderen Werten (143.25 statt 158.67).
Bericht: `public_benchmark/extended_benchmark/analysis/table_decomposition_20261118/dokumentarm_20261118.md`.

## Sprint 40 - Auswahlregel: eine Tabelle je Outcome und Zeitpunkt

**Beleg:** `PMC4319071` druckt dieselben Felder zweimal - `T2`
(Gesamtstichprobe, `158.67`) und `T4` (Risikogruppen `n=803`/`n=1014`,
`143.25`). Zwei Kandidaten je Feld kosten Precision.

**Aenderung:** `semantics.primary_tables` waehlt je normalisierter
Zeitpunktmenge die erste gedruckte Tabelle (`table.index`), aber nur wenn sie
die Felder der uebrigen abdeckt; sonst bleiben alle stehen. Kandidaten sind
nur Tabellen mit Zeitpunkt-Gruppen und mindestens einem Outcome-Feld aus
`reachable_cells` (nicht `reachable_fields`: damit verdraengte die
Baseline-Tabelle in `PMC1216327` die Ergebnistabelle `T5`, dev 16 -> 12
Felder, gemessen und verworfen). `Table.redundant_of` haelt die Entscheidung
fest; Engine und `run_benchmark.load_tables` ueberspringen verdraengte
Tabellen, ein ausdruecklicher `table_ids`-Satz gewinnt. `load_tables` gibt die
verdraengten IDs als dritten Wert zurueck, damit kein Lauf eine Auswahl still
verkleinert. Test: 1 neu, 52 gruen.

**Ergebnis:** `PMC4319071:T4` faellt hinter `T2` zurueck, beide Records ohne
Feldverlust (`comparator_mean`, `intervention_mean`,
`comparator_group_size` unveraendert erreichbar). dev unveraendert: 38
Records, 0 Rueckfaelle, 16 erreichbare Goldfelder, 5 Records mit Treffer. Auf
der eingefrorenen Testauswahl ist die Regel wirkungslos (je Record genau eine
Tabelle, A/B identisch, 0 verdraengt).

**Nebenbefund:** `offline_struktur_20261118/structure.json` stammt aus
`ac3b4c9` (95 erreichbare Goldfelder); der aktuelle Code liefert 46, unabhaengig
von dieser Regel. Das Artefakt ist vor dem naechsten Zitat neu zu erzeugen.
Bericht: `public_benchmark/extended_benchmark/analysis/table_decomposition_20261118/auswahl_20261118.md`.

## Sprint 41 - Auswahlregel vereinfacht und Struktur neu gemessen

**Aenderung:** `primary_tables` gibt nur noch die Zuordnung
`verdraengt -> gewaehlt` zurueck. Das zusaetzliche `chosen`-Set hat kein
Aufrufer gelesen (geprueft in Engine, Benchmark, Test); Docstring und Test
sind angepasst.

**Beleg dev:** Alle 38 dev-Records einzeln geparst und angereichert
(`dev_auswahlregel_20261118.json`): genau ein Dokument hat zwei Tabellen mit
Zeitpunkt-Gruppenzeilen (`PMC4450164`, `yun2024:120`), beide mit
verschiedenen Zeitpunktmengen (`sonography`/`ivp` gegen `drain removal`) und
ohne Zielfelder. Die Regel verdraengt dort nichts, Goldfelder vorher =
nachher. Ein dev-Dokument mit zwei Tabellen fuer dasselbe Outcome und
dieselben Zeitpunkte existiert nicht; die Verdraengung ist an `PMC4319071`
(test) und im Unit-Test belegt. dev gesamt unveraendert: 16 erreichbare
Goldfelder, 5 Records mit Treffer, 0 Rueckfaelle.

**Neues Artefakt:** `offline_struktur_20261118b/structure.json` (gleiche
Auswahl, fuenf Strategien, aktueller Code). Gold erreichbar 46 (alt 95),
erwartete Zellen 1748 (alt 2022), strukturell komplett 57/60 (alt 60/60),
Strukturfehler 7 (alt 0). 25 der 35 geaenderten Records haben gleiche
Zellzahl und verlieren nur die Feldmarkierung, also Folge der Guards aus
Sprint 37, nicht dieser Regel (A/B identisch). Offen: Bisect ueber
`737142c`, `718d291`, `79556dc`.

**Naechster Hebel:** Bisect der Reichweite (95 -> 46), damit die Messlatte
wieder belastbar ist. Bericht:
`public_benchmark/extended_benchmark/analysis/table_decomposition_20261118/auswahl_20261118.md`.

## Sprint 42 - Bisect der Reichweite (95 auf 46)

**Frage:** Welcher Guard kostet 49 erreichbare Goldfelder und erzeugt die 7
Strukturfehler?

**Methode:** Je Stand ein vollstaendiger `offline_struktur`-Lauf mit
derselben eingefrorenen Auswahl und denselben Parametern, Arbeitsbaum
temporaer auf den Commit zurueckgesetzt und danach wiederhergestellt. Kein
Netzlauf, Testartefakte unveraendert. Belege:
`bisect_20261118/` (neun Laeufe plus `bisect_20261118.json`).

**Ergebnis (Strategie A, alle fuenf Strategien gleichsinnig):**

| Stufe | Commit | Gold | Zellen | komplett | Fehler |
| --- | --- | --- | --- | --- | --- |
| alter Stand | `ac3b4c9` | 95 | 2022 | 60/60 | 0 |
| vor der Zellkorrektur | `811ae9d~1` | 95 | 2022 | 60/60 | 0 |
| Zellzaehlung berichtigt | `811ae9d` | 21 | 1748 | 60/60 | 0 |
| vor den Zeilenrollen | `dca0bb9~1` | 21 | 1748 | 60/60 | 0 |
| Zeilenrollen (Sprint 36) | `dca0bb9` | 56 | 1748 | 60/60 | 0 |
| Guards (Sprint 37) | `737142c` | 56 | 1748 | 60/60 | 0 |
| Kopfbaender (Sprint 38) | `718d291` | 46 | 1748 | 57/60 | 7 |
| Dokumentarm (Sprint 39) | `79556dc` | 46 | 1748 | 57/60 | 7 |
| Auswahlregel (HEAD) | `80c9948` | 46 | 1748 | 57/60 | 7 |

**Zuordnung:** Die 95 war eine Ueberzaehlung; `811ae9d` (berichtigte
Zellzaehlung, 2022 -> 1748) senkt auf 21, `dca0bb9` (Zeilenrollen) hebt auf
56. Die 7 Strukturfehler und 10 Goldfelder (56 -> 46) verursacht
`718d291` (Sprint 38), und dort `_reassign_header_bands_by_order` im Parser:
Gegenprobe mit `return False` im Speicher ergibt 56 Goldfelder, 60/60, 0
Fehler. Sprint 37 und Sprint 39 sind auf der eingefrorenen Auswahl
wirkungslos.

**Betroffen:** `PMC3877023:T3/T4` (3 und 1 Goldfeld, je 3 Fehler),
`PMC4987981:T2` (4), `PMC5777419:T2` (je 1 fuer zwei Records),
`PMC3654355:T1` (kein Goldverlust, ein Fehler `header_span_ueberlappt`).

**Naechster Hebel:** Neuordnung nur behalten, wenn sie keine ueberlappenden
Baender erzeugt und keine Felder entfernt - sonst zuruecknehmen. Erwartung:
56 Goldfelder, 0 Fehler, `PMC4319071`-Gewinn (158.67) bleibt. Bericht:
`public_benchmark/extended_benchmark/analysis/table_decomposition_20261118/auswahl_20261118.md`.

## Sprint 43 - Kopfband-Zuordnung abgesichert

**Ursache:** `718d291` ordnete Kopfbaender ordinal zu und wandte das Ergebnis
immer an. Zwei Folgen, je Tabelle belegt: Ueberlappungen, wenn die Labelspanne
und der Wertblock uebereinander lagen (`PMC3877023:T3/T4`,
`PMC3654355:T1`), und verworfene Kopfebenen, wenn sich eine Ebene nicht teilen
liess - damit fielen die Armkoepfe weg (`PMC4987981:T2`, `PMC5777419:T2`).

**Aenderung:** Der Parser berechnet nur noch zwei Kandidaten
(`ordnung_mit_gedruckten_ebenen`, `ordnung_ohne_unteilbare_ebenen`) und laesst
die gedruckte Geometrie stehen. `semantics.consider_header_band_candidate`
rechnet jeden Kandidaten an einer Kopie durch und uebernimmt ihn nur ohne
Ueberlappung, ohne Feldverlust, ohne verschobene Feld-/Armzuordnung, ohne
Feld auf mehr Spalten und nur bei mindestens einem gewonnenen Feld. Sonst
Rueckfall auf das Original; die Entscheidung steht als `Table.band_decision`.
Neu: `column_timepoints` liest Zeitpunkte aus Spaltenkoepfen (Phase 5, noch
nicht in der Auswahlregel verdrahtet). Tests: 17 neu in
`research_agent/tests/test_kopfbaender.py`, gesamt 69 gruen.

**Ergebnis (eingefrorene Auswahl, A-E):** erreichbare Goldfelder 46 -> 56,
strukturell komplett 57/60 -> 60/60, Strukturfehler 7 -> 0, erwartete Zellen
unveraendert 1748, Warnungen 136 -> 137 (`spaltenkopf_fehlt` +1,
`armzuordnung_uebertragen` -1). `PMC4319071:T2/T4` behalten die ordinale
Zuordnung mit 158.67 und 167.61.

**Phase 5 (Befund):** 4 von 60 Tabellen tragen Zeitpunkte im Kopf
(`PMC5777419:T2`, `PMC3278655:T2`), 10 in Gruppenzeilen, keine beides.

**Naechster Hebel:** Spaltenzeitpunkte in `primary_tables` einbinden, nachdem
die vier betroffenen Tabellen einzeln gemessen sind. Bericht:
`public_benchmark/extended_benchmark/analysis/table_decomposition_20261118/sprint43_20261118/bericht_20261118.md`.

## Nachtrag Sprint 43 - Arm aus gedruckter Abkuerzung

**Ursache:** In `PMC3278655:T2` trennen die Kopfteile `TM` und `Cemented` die
Arme. `TM` ist zwei Zeichen lang (Tokenregel verwirft es) und der Namensvergleich
entfernt Klammerzusaetze - die gedruckte Abkuerzung `(TM)` aus der
Interventionsbezeichnung war unsichtbar. Vier `(n=…)`-Baender blieben ohne Arm.

**Aenderung:** `consider_arm_candidate` schlaegt einen Arm nur bei gedruckter
Klammerabkuerzung vor und uebernimmt ihn nur nach derselben Validierung wie bei
den Kopfbändern (nur leere Arme, kein Feldverlust, mindestens ein Feldgewinn).
Kopfangaben erben den Arm der Spalten unter ihrem Band, wenn dort genau einer
steht (`arm_basis="spalte"`). Neu: `Table.arm_decision`.

**Ergebnis:** vier `(n=…)`-Baender erreichbar (30/29/28/27 intervention,
24/23/21/18 comparator); Goldfelder 56 -> 58, Strukturfehler 0, Zellen 1748,
Warnungen 137, A-E gleich. Von 60 Eintraegen uebernehmen 2 einen Kandidaten.

**Tests:** 5 neu in `research_agent/tests/test_armabkuerzung.py`, gesamt 74.
Bericht: `public_benchmark/extended_benchmark/analysis/table_decomposition_20261118/spaltenzeitpunkte_20261118/armzuordnung.md`.

## Nachtrag Sprint 43 - Armvererbung abgesichert, Rolle aus der Zellform

**Absicherung:** Eine Kopfangabe erbt den Arm der Spalten unter ihrem Band nur
noch aus belegten Zuordnungen (`header_treffer`, `abkuerzung`, `uebertrag`,
`dokument`) und nur, wenn dort genau ein Arm gesetzt ist. Ein Arm aus der
Spaltenreihenfolge (`reihenfolge`) ist eine Annahme und traegt keine
Stichprobengroesse mehr.

**Rollenkandidat:** `consider_role_candidate` schlaegt `role="mean"` vor, wenn
die Spalte einen belegten Arm hat und mindestens 60 Prozent ihrer Zellen die
Form `Zahl (Zahl)` zeigen (normalisiert gegen Dezimalkomma, Unicode-Minus,
Fussnotenzeichen); Kopf- und Zeilenlabels mit `n (%)`, `%`, `events`,
`p-value` schliessen den Kandidaten aus. Uebernahme nur mit Feldgewinn und ohne
Feldverlust, Streuung aus `_detect_combined_columns`. Neu:
`Table.role_decision`.

**Ergebnis:** 3 von 60 Eintraegen uebernehmen einen Rollenkandidaten
(`PMC3278655:T2` fuer zwei Records, `PMC3877023:T3`). Goldfelder bleiben bei
58, Strukturfehler 0, komplett 60/60; Einheiten/Zellen verschieben sich nur in
den Strategien mit Spalteneinheiten (B 1335 -> 1310 Zellen, D/E +17 Einheiten),
Warnungen B 103 -> 101.

**Tests:** 2 neu in `research_agent/tests/test_armabkuerzung.py`, 4 in
`research_agent/tests/test_zellform_rolle.py`, gesamt 80.
Bericht: `public_benchmark/extended_benchmark/analysis/table_decomposition_20261118/zellform_20261118/ergebnis.md`.

## Nachtrag Sprint 43 - Outcome-Zeile aus der Zellform (Vorschlag, keine Uebernahme)

`semantics.consider_outcome_row_candidate` prueft, ob genau eine vollstaendige
Datenzeile (in jeder Messspalte eine Zahl) vorliegt, und fuehrt das Ergebnis in
`Table.outcome_row_decision` (`original:treffer`, `original:mehrdeutig`,
`vorschlag:r<id>`, `original:kein_kandidat`). Gesetzt wird nichts: die
Validierung der Kopfbänder/Arme/Rollen verlangt Feldgewinn, und eine Zeilenwahl
erzeugt kein Feld; ein Gewinn an erwartbaren Zellen waere selbstbestaetigend.

Messung (`outcome_zeile_20261118/`): 16 Treffer, 26 mehrdeutig, 7 Vorschlaege,
11 ohne Kandidat. In `PMC3278655:T2` sind acht Zeilen vollstaendig; die
Goldwerte `-0.38 (0.37)`/`-0.04 (0.11)` stehen in
`Superior/inferior translation (SD)`, nicht in der MTPM-Zeile (`0.79`/`0.9`).
Zwangslauf: jede vollstaendige Zeile macht dieselben sechs Goldfelder
erreichbar, nur die Subsidence-Zeile druckt die vier Goldwerte - Feldebene ist
hier kein Beleg. A-E unveraendert (58 Goldfelder, 0 Fehler, 60/60),
`records` identisch.

**Tests:** 5 neu in `research_agent/tests/test_outcome_zeile.py`, gesamt 85.

## Nachtrag Sprint 43 - p-Wert-Korroboration der Outcome-Zeile

Tote Spalten-Schleife in `diagnose_outcome_zeile.py::_zellen_mit_zeile` entfernt;
die Messung ist davor/danach elementweise identisch (`messung.json` ==
`messung_ohne_tote_schleife.json`).

`semantics.corroborate_outcome_row_from_document` belegt die Outcome-Zeile ueber
den gedruckten p-Wert: p-Wert im selben Satz wie das Outcome (Satzgrenze
inklusive Klammern, mindestens die Haelfte der unterscheidenden Outcome-Woerter),
genau eine Zeile mit diesem p-Wert in einer Spalte ohne Feld, und Wertabgleich
jede Messspalte traegt einen gedruckten Wert (keine Spanne). Gesetzt wird
`focus_rows` und `Table.corroborated_row[outcome]`; `reachable_cells` liest die
Zeile nur fuer dieses Outcome.

Ergebnis: 1 Uebernahme (`PMC3278655:T2`, `yun2024:390`, r3), 8 ohne Treffer,
2 mehrdeutig. A-E: Goldfelder 58 -> **62**, Fehler 0, komplett 60/60; nur
`yun2024:390` aendert sich (Zellen 70 -> 9, Einheiten C 8 -> 1, D/E 15 -> 8,
Warnungen 8 -> 1). Test: 7 neu in `research_agent/tests/test_pwert_korroboration.py`,
gesamt 92.

## Sprint 44 - Kursiv gesetzte Gruppengroessen

`_GROUP_SIZE_DECL_RE` und `_GROUP_SIZE_ANY_RE` akzeptieren jetzt
`*`/`_`-Auszeichnung um das `n` und um den Wert (`*n* = 103`, `( *n* = 71)`,
`***n*** = 298`). Verlangt bleiben ein eigenstaendiges `n`, ein `=` und
hoechstens sechs Ziffern; `season = 5`, `df = 2` und der tiefgestellte Zaehler
`**N**~**c**~**= 12**` bleiben draussen. Die Kopfgeometrie ist fuer alle 60
Tabellen der Auswahl unveraendert (Ebene, Spannen, Texte); Arme, `bind_arm`
und `_BELEGTE_ARM_BASIS` sind unberuehrt.

Ergebnis (`kursiv_n_20261118/`): 35 neue Gruppengroessen in 14 Tabellen,
Goldfelder 62 -> **94** (kein Verlust), wertgleich an der Adresse 32 -> **58**,
Armkonflikte 0, Strukturfehler 0. Von den 32 neuen Feldern sind 21 wertgleich;
11 sind erreichbar, aber nicht wertgleich (Summen oder fremde Tabellen, etwa
`PMC5079604:T1` 17+16=33). Lauf A-E: Einheiten B 159 -> 151, D 442 -> 431,
E 273 -> 262, B-Warnungen 101 -> 103 (reine kursive Angaben sind jetzt
Kopfangaben statt Spaltenkoepfe, `PMC3786549:T3`); Gold und Fehler unveraendert.

Die vier Zieltabellen: `PMC2667135:T4` (103/97), `PMC4987981:T1` (23/21/16),
`PMC3654355:T1` (71/33) und `T2` (`( *n* = 71)`, `( *n* = 33)`) erhalten ihre
Fakten; fuenf Goldzellen werden dadurch wertgleich (103, 103, 71, 71, 23).
Kein Feldgewinn dort, weil die Felder schon ueber die Spalten erreichbar waren.

Armkonflikte `PMC5617873:T2` und `PMC5777419:T2` sind nur diagnostiziert und im
Volltext belegt: `PMC5617873` schreibt dreimal "placebo (n = 45) or aripiprazole
(n = 47)", das Gold fuehrt es umgekehrt - der Konflikt liegt im Goldfeld, der
Parser bindet wie der Text. `PMC5777419` schreibt "probiotic (n=16), antibiotic
(n = 16) or placebo (n = 15)" und bestaetigt damit das Gold; dort legt der
Parser die drei Gruppengroessen der whitespace-aufgeblaehten Kopfzeile auf die
falschen Spalten. Beide Faelle bleiben ohne Aenderung der Armzuordnung.

`diagnose_kursiv_n.py` ist anschliessend auf einen Durchlauf zusammengezogen
worden (274 statt 423 Zeilen, dieselben Zahlen): eine Adressauswertung je
Record, daraus Bilanz, neue/verlorene Felder und neue Fakten.

**Tests:** 24 neu in `research_agent/tests/test_gruppengroesse_kursiv.py`, ein
bestehender Test in `test_kopfbaender.py` an die neuen Felder angepasst;
gesamt **116 gruen**.

## Nachtrag Sprint 43 - Wertabgleich je Goldfeld und Einheiten-Rueckgang

`diagnose_wertbeleg.py` prueft je erreichbarer Goldzelle die Stelle, die das
Feld belegt (Spiegel von `row_fields` und `reachable_fields`, inklusive
`secondary_role` fuer `-0.38 (0.37)`), und vergleicht dort den gedruckten Wert.
Von **62** erreichbaren Goldfeldern steht der Wert bei **32** an einer
belegenden Stelle (26 Kopfangabe, 6 Messzelle), bei **30** nicht: 10 nur
anderswo gedruckt (Kopf/Fussnote/Rumpf), 2 in einer Messzelle der belegten
Zeile, aber falscher Spalte (`yun2024:445`), 18 nirgends in der Tabelle.
Feldarten der 30: 22 `*_group_size`, 5 `*_mean`, 3 `*_standard_deviation`.
Die vier Felder der p-Wert-belegten Zeile (`yun2024:390`) stehen alle
woertlich in der belegenden Messzelle (`r3/c7`, `r3/c8`, `r3/c4`).

Korrektur der Trennung: Kopfangabe, belegende Messzelle und "Messzelle der
belegten Zeile in falscher Spalte" sind jetzt getrennte, disjunkte Kategorien;
"in belegter Zeile" zaehlt keine Kopfangabe mehr mit. In Messzellen der
belegten Zeile steht der Wert bei **8** Feldern, nicht bei 34. Nach Weg:
37 Kopffelder (22 gedruckt, 15 nicht), 25 Zellfelder (6 gedruckt, 19 nicht).

Pruefung der vier Kopfangaben mit Armkonflikt: nur **zwei** sind wirklich an
einen anderen Arm gebunden - `Aripiprazole (n = 47)` in `PMC5617873:T2`
(Gold nennt 47 als comparator, Fakt haengt an intervention) und `(n=15)` in
`PMC5777419:T2` (Gold comparator, Fakt intervention). `Placebo (n = 45)` und
`(n=16)` sind gedruckt, aber ohne Arm; `CoPAT (*n* = 103)` und
`Placebo (*n* = 23)` erzeugen gar keinen `header_fact`, weil `*n*` weder
`group_size_declaration` noch `_GROUP_SIZE_ANY_RE` trifft - ihre Beschriftung
stimmt mit dem Goldarm ueberein. In `PMC5617873:T2` stehen 45/47 unter den
entgegengesetzten Armnamen (Record-Vergleichsarm `Placbeo`, Band `Placebo`);
in `PMC4987981:T1` ist das Goldfeld 37 die Summe der gedruckten 21 und 16.

Einheiten-Rueckgang `yun2024:390` (Plan mit/ohne Korroboration verglichen):
vorher ist `focus_rows` leer, der Plan liest alle 8 Zeilen; nachher `[3]`. Die 7
entfernten Zeileneinheiten tragen **keinen** Goldwert (7/7 unbelegte
Messzeilen, keine ist r3). In D/E fallen zusaetzlich 8 Spalteneinheiten weg:
5 ohne Goldwert, 3 mit Goldwert werden durch schmalere Einheiten ueber nur r3
ersetzt; die Goldabdeckung bleibt 4 -> 4 Felder in jedem Verfahren. A-E neu
gemessen und unveraendert (62 Goldfelder, 0 Fehler, 60/60, Zellen
1687/1261/1687/1687/1674, Einheiten 60/159/329/442/273).

## Sprint 45 - Provenienz und Fehlerklassen der 36 nicht wertgleichen Felder

Neu: `research_agent/table_decomposition/provenienz.py` beschreibt je
Fundstelle Tabelle, Zeile/Kopfband, Spalten, Originaltext, gedruckten Wert,
Arm, Zeitpunkt, Art (`direkt`/`abgeleitet`/`mehrfach`), Regel und Sicherheit.
Es liest nur die angereicherte Tabelle und aendert keine Produktionslogik.
Mehrere Fundstellen ergeben `mehrfach`; damit ist eine Summe aus Untergruppen
nie eine gedruckte Gruppengroesse (17/16 -> mehrfach, nicht 33).
`research_agent/tests/test_provenienz.py` prueft die Summenregel, die einzelne
Kopfangabe, das verschobene Band und zwei Verbundzellen (5 Tests).

`diagnose_provenienz.py` misst offline: **94** erreichbar, **58** wertgleich,
**36** nicht wertgleich (identisch zur Kursiv-Messung). Klassen:
`population_mismatch` 15, `timepoint_mismatch` 6, `subgroup_vs_total` 3,
`sum_of_subgroups` 3, `unexplained` 9, `exact_value` 0. Eine Klasse gilt nur
mit geprueftem Beleg (Zitat im Dokument, Summe der Kopfangaben oder Wert an
anderer Stelle), sonst `unexplained`. Provenienz der 94: 49 direkt, 4
abgeleitet, 41 mehrfach; Sicherheit 73 hoch, 21 mittel; Arm 94 eindeutig.

Volltextpruefung der beiden Armkonflikte: `PMC5617873` nennt dreimal "placebo
(n = 45) or aripiprazole (n = 47)" (Abstract, Ergebnisse, Baseline- und
Nebenwirkungstabelle), 42/45 = 93,3 % stuetzt Placebo 45 - das Goldfeld ist
vertauscht, der Parser bindet wie der Text. `PMC5777419` nennt "probiotic
(n=16), antibiotic (n = 16) or placebo (n = 15)", "16 in the antibiotic group"
und die Baseline-Tabelle mit denselben Zahlen - das Gold ist richtig, die
Kopfbaender liegen verschoben (das `(n=15)` ueber den Antibiotika-Spalten).
Keine Armzuordnung geaendert.

## Sprint 46 - Tabellenwahl aus der Kopfbeschriftung

`research_agent/table_decomposition/tabellenwahl.py` waehlt die Tabelle aus dem
Dokument statt aus der eingefrorenen Auswahl: traegt eine aktuelle Tabelle eine
Outcome-Zeile, bleibt es bei ihr; sonst gewinnt nur dann eine andere Tabelle,
wenn die aktuelle eine Baseline-Tabelle ist (Caption/Kopfband nennt "baseline",
"demographic", "characteristics") und die andere die meisten Outcome-Zeilen
hat. Kein Gold steuert die Wahl, kein Arm wird umgehaengt.

Messung (`diagnose_populationswahl.py`, offline): **94/58 -> 94/62**. Vier
Records wechseln, vier Felder werden wertgleich (`yun2024:645`/`:647`, Bayley-
Gruppengroessen 27/26 statt Baseline 29/30), kein Feld verliert die
Wertgleichheit, **kein Armwechsel**. Von den 15 `population_mismatch`-Feldern
werden 4 erreicht; die uebrigen scheitern an fehlender Population in der
Beschriftung (PMC5360580), an einer Gruppenkopfzeile in einer Datenzeile
(PMC2430617) oder an Zahlen, die nur im Fließtext stehen (PMC4230312,
PMC5122613). Zwei weitere Wechsel (PMC4550271) aendern an den 94 Feldern
nichts.

Nebenbei vereinfacht: die Adressierung liegt jetzt als `pv.feld_stellen` im
Provenienzmodul, und die Belegsuche reichert die Dokumenttabellen je Record an
statt in einem Cache, der den Kontext des ersten Records festhielt.
Tests: `research_agent/tests/test_tabellenwahl.py` (4).

## Sprint 47 - Caption, Gruppenkopf-Zeile und Zielwahl

Drei Luecken geschlossen, alle offline und ohne Gold in der Regel:

1. `parser.py` behaelt die beschreibende Caption: `_skip_over` ueberspringt
   reine Bildzeilen (`PMC2430617:T4`), `_is_label_only`/`_caption_above_label`
   liest bei einer blossen `Table N`-Zeile die Caption darueber
   (`PMC5360580:T6`). 120 Tabellen: 96 beschreibend, 24 ohne (vorher 65/6/49).
2. `semantics._row_group_facts` liest eine Datenzeile als Gruppenkopf, wenn
   jede gefuellte Zelle eine Gruppenangabe mit belegtem Arm ist
   (`PMC2430617:T4`: 79/83/80); `provenienz._kopf` fuehrt sie als
   `gruppengroesse_in_datenzeile` mit Zeilennummer. Datenzeilen erfuellen die
   Bedingung nicht und bleiben Datenzeilen.
3. `tabellenwahl.outcome_tabelle` laesst die gedruckte Caption als Beleg zu,
   aber nur wenn keine Tabelle eine Outcome-Zeile zum Outcome traegt.

Verworfen: Baseline ueber Zeilenlabels (Alter, Geschlecht, MMSE). Mit und ohne
Regel gemessen - identische 9 Wechsel, identische 68 wertgleiche Felder; ohne
Beleg keine Regel. `PMC5360580:T1` traegt seine Caption `Baseline
characteristics.` gedruckt, sie war nur nicht gelesen.

Messung (`diagnose_gruppenkoepfe.py`): **94/58 -> 94/68**, gegen Sprint 46
+6 Felder, 0 verloren, **0 Armwechsel**, 9 Tabellenwechsel. Von den 15
`population_mismatch`-Feldern werden **10** wertgleich: `PMC5360580` 2
(169/167 statt Baseline 145/140), `PMC2430617` 4 (79/83/80 aus der Datenzeile).
`yun2024:265.intervention_group_size` ist wertgleich, aber `mehrfach` (83 und
80 unter demselben Arm) - der Wert ist gedruckt, die Dosis trennt das
Feldmodell nicht. Die Ereigniszahlen 3/4 stehen nur im Fliesstext. Die fuenf
restlichen Felder (`PMC4230312` 4, `PMC5122613` 1) brauchen diese
Fliesstext-Zahlen.
Tests: `research_agent/tests/test_gruppenkoepfe.py` (5), zusammen 130 gruen.

Die Caption-Korrektur ist als **eigene Aenderung** abgetrennt (eigener Commit
mit zwei Caption-Tests): sie verschiebt alle 31 Tabellenprompts und Crops,
unabhaengig von der Tabellenwahl. Nachweis
(`diagnose_caption_leser.py`): 31 Captions neu, 729 Einheiten-Prompts mit
0 Caption-Fehlern vorher und nachher, Crops 31-mal frueher und laenger
(0 kuerzer, `includes_caption` 6 -> 31), 31 Engine-Strukturzeilen. Drei
mehrzeilige Captions sind kein zusammenhaengender Teilstring des
Verbatim-Blocks (Kopfzeile traegt sie trotzdem).

Gegenprobe der Wahl auf unbenutzten Dokumenten
(`pruefe_tabellenwahl_gegenprobe.py` + `diagnose_gruppenkoepfe.py
--selection`, 25 Records / 26 Tabellen / 9 Dokumente ausserhalb der
Test-Auswahl): **42/27 -> 42/29**, 2 Wechsel (`PMC5686687:T1` -> `:T2`),
0 verloren, 0 Armwechsel. dev-Split mit 4 Tabellen: 8/5 -> 8/5, 0 Wechsel.
Die Gegenprobe ist bestanden, aber schwach belegt (26 Tabellen).

## Sprint 48 - Zahlen aus dem Fliesstext als Fundstelle

Neu: `research_agent/table_decomposition/fliesstext.py`. Drei gedruckte Formen,
jede mit belegter Bindung:

1. `Label, n = X` - der Arm steht an der Zahl (`placebo, n = 28` in
   `PMC5122613`); zusaetzlich muss der Satz das Outcome nennen.
2. Zahlenliste + Armliste + `respectively`, nur mit genannter Population
   (`283, 289, and 204 patients received quetiapine 300 mg/day, ...,
   respectively` = ITT; dieselbe Form fuer die Safety-Population 298/307/214).
   Die Population steht in der Regel (`:itt`, `:sicherheit`).
3. Bruchliste + Armliste + `respectively`: `5.1% (4/79), 3.6% (3/83), and 5.0%
   (4/80) in the placebo, 30 µg YIC and 60 µg YIC groups respectively`
   (`PMC2430617`). Zaehler = Ereignisse, Nenner = Gruppengroesse.

Ohne belegten Arm entsteht kein Fakt; Tabellenzonen (`char_start..char_end`)
bleiben aussen vor; Listen nur bei gleicher Laenge. Der Satz wird ueber das
gedruckte `respectively` gesucht, nicht ueber ein Satzzeichenmuster - der
Dezimalpunkt in `5.1%` brach `[^.!?]`.

Ein Fehler, der die Messung kippte: das Akronym des Outcomes entstand aus einem
`set`, das Kuerzel hing damit an der Hash-Reihenfolge (`CTT` in einem Lauf,
`TTC` im naechsten) und der CTT-Satz fiel zufaellig durch. Jetzt folgt es der
gedruckten Wortstellung; zwei Laeufe liefern identische Zahlen.

Messung (`diagnose_fliesstext.py`, 59 Records der Auswahl, Tabellenstand
Sprint 47): **94/68 -> 101/83**. Neu wertgleich **15** - davon **5 eindeutig**
(`:202`/`:205` 40, `:265`/`:266` comparator 4, `:682` comparator 15) und **10
mehrdeutig**. 7 Felder werden erst durch den Text erreichbar (Ereigniszahlen und
drei Gruppengroessen), 0 verloren, 0 Armwechsel. `population_mismatch` **15 von
15** (vorher 10), `subgroup_vs_total` 2 von 3, `unexplained` 1 von 9.
67 Text-Fundstellen in 22 Records.

Die fuenf Zielfelder sind wertgleich, aber **nicht eindeutig**: in allen steht
die zweite Population gedruckt (ITT 283/289/204 gegen Safety 298/307/214;
Baseline 33 gegen CTT 28). Die Fundstelle nennt die Population in der Regel,
das Feldmodell kennt sie nicht. Eine Regel "ITT gilt" waere fuer dieses Outcome
nicht gedruckt belegt und steht deshalb nicht drin. 18 Felder tragen jetzt eine
zweite, abweichende Zahl (`:645`/`:647` Tabelle 27/26 gegen Text 29/30,
`:196` 169/167 gegen 145/140); alle in `messung.json` aufgelistet.

Bericht: `public_benchmark/extended_benchmark/analysis/table_decomposition_20261118/fliesstext_20261118/`
(`messung.json`, `ergebnis.md`). Tests: `research_agent/tests/test_fliesstext.py`
(6), zusammen 136 gruen. Der Tabellenpfad ist unveraendert.

### Nachtrag Sprint 48 - strikte Kennzahl

Die 101/83 zaehlen ein Feld auch dann als wertgleich, wenn daneben eine zweite,
abweichende Zahl gedruckt steht. Deshalb misst `diagnose_fliesstext.py` jetzt
zusaetzlich **streng**: genau eine gedruckte Zahl im Feld, und sie trifft den
Goldwert.

Ergebnis derselben Auswahl: **49 -> 46 streng** (erreichbar 94 -> 101,
wertgleich 68 -> 83). Neu streng 5 (alle neu erreichbar: `:202`/`:205` 40,
`:265`/`:266` comparator_events 4, `:682` comparator 15), aber **8 vorher
eindeutige Felder werden mehrdeutig**: `:174` 15 -> 11/15, `:445` 70 -> 70/140,
`:639`/`:640` 12 -> 12/13, `:645`/`:647` je 26 -> 26/30 und 27 -> 27/29. Alle
acht bleiben wertgleich - kein Feld wurde falsch, sie verlieren nur die
Eindeutigkeit. `population_mismatch` streng **8 -> 4**; die fuenf Zielfelder
werden wertgleich, aber keines streng.

Verteilung der gedruckten Zahlen je Feld (ohne -> mit): 0 Zahlen 11 -> 11,
eine 59 -> 50, zwei 17 -> 31, drei und mehr 7 -> 9. Unter der strikten Kennzahl
kostet der Text also drei Felder netto.

Grenze der Kennzahl: sie zaehlt nur Zahlen, die der Leser findet - eine
gedruckte Zahl in einer ungelesenen Form bleibt unsichtbar und macht das Feld
im Bericht eindeutiger, als es ist.

### Nachtrag Sprint 48 - Zahl direkt gegen Gold, Korroboration aus dem Ergebnissatz

Zwei Fragen in einem Durchgang:

1. **Strikte Zahl direkt gegen Gold.** `streng_direkt` vergleicht die eine
   gedruckte Zahl mit dem Goldwert, ohne Umweg ueber `wertgleich`. Ergebnis
   unveraendert: **49 -> 46**, dieselben acht Verluste, kein Gewinn. Der Grund
   steht als `definition_abweichungen` (leer) im Bericht: es gibt kein Feld mit
   genau einer gedruckten Zahl, das wertgleich waere, ohne dass diese Zahl der
   Goldwert ist. Bei genau einer Zahl prueft der Textabgleich dieselbe Zahl wie
   der direkte Vergleich - die Fassungen koennen hier nicht auseinanderlaufen.
2. **Korroboration aus dem Ergebnissatz** (`fliesstext.im_ergebnis`, Merkmal
   `belegt` an der Fundstelle): eine Textzahl ist belegt, wenn sie als
   `n = X` in einem Fenster von 260 Zeichen steht und dieses Fenster - ohne
   Tabellenzonen - das Outcome nennt. Markup-tolerant (`*n* = 289`).
   Ergebnis: 9 Felder mit belegter Zahl, **3 mehrdeutige Felder aufgeloest**,
   alle richtig (`:185` 28 statt 33, `:531`/`:532` comparator 204 statt 214).
   `streng_gewaehlt` **49** (46 + 3), `population_mismatch` streng 4 -> **7**
   von 15. Offen bleiben `:531`/`:532` intervention: dort sind 283 **und** 289
   belegt - zwei Dosen im selben Ergebnissatz. Die Korroboration belegt die
   Population, nicht die Dosis.

Ohne Anker war die Korroboration zu breit: `_satz_um` liefert um Tabellenmarkup
herum riesige Bloecke, in denen irgendein Wort das Outcome traf - damit war
zunaechst jede Zahl "belegt". Deshalb `n = X` als Anker und ein bereinigtes
Zeichenfenster statt des ganzen Satzes.

Tests: `research_agent/tests/test_fliesstext.py` 8 (2 neu: Korroboration
markiert ITT und nicht Safety; Korroboration braucht `n = X` im Ergebnissatz),
`test_provenienz.py` 5, zusammen 13 gruen. Messung byte-gleich ueber zwei
Laeufe. Kein Quellcode der Kerndateien beruehrt.

### Nachtrag Sprint 48 - Dosis-Bindung im selben Satz

Aufgeraeumt: die zweite strenge Fassung ueber `wertgleich` und der ungenutzte
Zaehler sind raus. Die verbliebenen Werte sind deckungsgleich mit dem vorigen
Bericht (94/68/49 vor, 101/83/46 nach, acht Verluste, `streng_gewaehlt` 49) -
geprueft durch Vergleich mit der committeten `messung.json` nach Entfernen der
redundanten Schluessel.

Neu: `_arm_basis` bindet die Dosis, wenn das gedruckte Label dieselbe Dosis
traegt wie der Arm des Records (`quetiapine 600 mg/day` neben `n = 289`). Die
Kennzahl `streng_gewaehlt` schneidet Dosis und Ergebnissatz: erst die Dosis,
dann `n = X` im Rest; leerer Schnitt heisst, der Rest bleibt stehen.

Ergebnis: **9 Felder aufgeloest, alle richtig** - `streng_gewaehlt` **46 -> 55**,
`population_mismatch` streng 4 -> **11** von 15. Die fuenf Zielfelder sind
damit streng: `:531` 289 und `:532` 283 (Dosis ∩ ITT), `:531`/`:532` comparator
204 (`n = 204`), `:185` 28. Die Dosis allein haette bei `:531`/`:532` nicht
gereicht - 289 (ITT) und 307 (Safety) tragen beide 600 mg/day, erst der Schnitt
mit `n = X` trennt die Population. Zusaetzlich geloest: `:265`/`:266` je
Gruppengroesse (83/80) und Ereigniszahl (3/4) ueber die Dosis.

Tests: `test_fliesstext.py` 10 (2 neu: Dosis bindet nur die gedruckte Dosis;
ohne gedruckte Dosis keine Bindung), `test_provenienz.py` 5. Messung
byte-gleich ueber zwei Laeufe.

### Nachtrag Sprint 48 - gedruckter Zeitpunkt als Filter

Neu: `research_agent/table_decomposition/zeitpunkt.py`. Eine Fundstelle wird nur
dann an einen Zeitpunkt gebunden, wenn **beides gedruckt** ist: der Zielzeitpunkt
im Outcome (``7 min``, ``week 8``, ``baseline``, ``visit 3B``) und derselbe
Zeitpunkt in der Beschriftungskette der Spalte. Fehlt eine Seite, entsteht keine
Bindung; gebundene Fundstellen tragen `arm_basis = zeitpunkt:<zeitpunkt>`.

Messung (`diagnose_zeitpunkt.py`, 59 Records): 194 Stellen, davon **12 mit
gedrucktem Zeitpunkt im Spaltenkopf** - aber **0 Felder gebunden**. Von den
sechs `timepoint_mismatch`-Feldern drucken **2** einen Zielzeitpunkt
(`:445`), **0** haben einen passenden Kopfzeitpunkt, **0** sind entschieden.

Begruendung je Feld, aus dem Dokument: `PMC4140238:T2` (`:445`) druckt die
Zeitpunkte in den **Zeilenlabels** (`Visit 3B: 16-hour persistence of action`,
darunter `3 min`/`5 min`/`7 min`), die Spaltenkoepfe tragen nur Armnamen. Bei
`:665` druckt das Outcome `FPG` gar keinen Zeitpunkt; der Zeitpunkt des Records
ist eine **Regel** (`quelle: "regel"`, "primary time point ... last reported"),
und der Goldwert 103.4 ± 28.9 ist der Baseline-Wert aus T1, waehrend T2 die
Aenderung druckt. Dort entscheidet kein gedruckter Zeitpunkt, sondern eine
Annahme - offen ausgewiesen, nicht geloest.

Tests: `research_agent/tests/test_zeitpunkt.py` (4). Kein Eingriff in den
Tabellenpfad; die Regel liest nur Fundstellen und Spaltenkoepfe.

### Pruefung Sprint 48 - volle Suite und Nebenwirkungen

Volle Suite (`python -m pytest research_agent/tests public_benchmark/tests -q`,
1941 gesammelt): **1935 passed, 2 skipped**, Exit 0, 10:40. Keine
Fehlschläge, keine Sammelfehler.

Nebenwirkungen der neuen Merkmale geprueft: die `belegt`-Fahne und die
Dosis-Bindung liegen ausschliesslich an `Provenienz`-Fundstellen aus
`fliesstext`; ausserhalb der Tabellenzerlegung liest sie nur die
Diagnoseskripte. `arm_basis` an Spalten und Kopffakten ist ein anderes Feld und
unveraendert. `Provenienz.to_dict()` bekommt einen zusaetzlichen Schluessel
(`belegt`), der nur in Messartefakte fliesst.

### Nachtrag Sprint 48 - Planwerte neu erzeugt und Armpruefung

`offline_struktur_20261118b/structure.json` wurde am 19.11.2026 mit demselben
Code neu erzeugt (`offline_struktur_20261119`, gleiche Auswahl-SHA256):
**46 -> 94** erreichbare Goldfelder, **57/60 -> 60/60** strukturell komplett,
**7 -> 0** Strukturfehler. Die frueheren 46/57/7 sind der Stand vom 18.11.

Arm- und Wertpruefung auf der Plan-Auswahl (`load_tables` je Record, nicht
dokumentweit): 94 Feldtreffer, davon 80 Gruppengroessen (10 ueber Zeilen, 70
ueber Kopfangaben). Von den 70 Kopftreffern tragen 44 Wert **und** Arm, 26
einen abweichenden Wert (Untergruppen statt Gesamtarm, etwa 17+16 gegen 33,
298/307 gegen 289, 145 gegen 169, 15 gegen 16). Wertgedeckt sind damit **68
statt 94**. Bei `yun2024:678` bindet T2 die Kopfangabe `(n=15)` an
`intervention`, waehrend Gold 16/intervention und 15/comparator verlangt; der
Planwert faellt von 1 auf 0, seine Spalte `Gold erreichbar (A-E)` ist
entsprechend nachgezogen. Von den 70 Kopftreffern tragen 44 Wert und Arm, 4
den Wert des anderen Arms (Arm vertauscht: 335, 336, 678, 682) und 22 einen
abweichenden Wert; **68 von 94** Feldtreffern sind damit nicht widerlegt
(Obergrenze, Zeilen- und Messwertzellen ungeprueft). Die Bandpruefung aller
114 Kopfangaben ergibt 110 ok, 0 gemischt, 0 falsch, 4 ohne Arm - die falschen
Spaltenarme (426, 678) sitzen bereits in der Spaltenzuordnung selbst. Der
Abgleich gegen `gold_reachable` (94) laeuft im Skript als Abbruchbedingung.
Aufteilung der 26: 17 Untergruppen bzw. geteilte Arme, 5 andere
Tabelle/Population (185, 194, 196), 4 armfalsch (335, 336, 678, 682); bei 426
ist die P-Wert-Spalte zusaetzlich falsch als comparator zugeordnet, ohne
Goldwirkung.
Ursachen und Skript-Review: `sprint48_planzellen_ursachen_20261119.md`.
Der Record-Kontext bleibt massgebliche Armquelle; **68 von 94** ist damit die
endgueltige Obergrenze. Neu: `validate_arm_context` in `validation.py` meldet
Kopf-Kontext-Widersprueche (15 Faelle in 10 Record-Paaren, davon 7 Warnungen,
u. a. 678/682, 335/336) als Warnung, ohne Arme umzuhaengen; siehe
`sprint48_armkonflikt_20261119.md`. Die kuratierte Alias-Zuordnung
(Control -> PBO fuer `yun2024:30`, Definition -> IPAT fuer `:15`/`:16`) steht
in `semantics.py` und wird ueber `record_id` im Kontext gebunden; `structure.json`
neu erzeugt: **97 Goldfelder, 71 nicht widerlegt**, Warnungen A 137 -> 144,
Errors 0, 60/60 komplett. Details: `sprint48_alias_20261119.md`. Artefakte: `sprint48_planwerte_20261119.md`,
`sprint48_armbindung_20261119.{md,json}`.

### Referenzvergleich 20.11.2026 - GLM-5.3 gegen P5

Untersucht, warum der im Repo zitierte GLM-F1 von etwa 0,80 neben dem P5-Wert
0,493 steht. Der 0,80 ist **kein Gesamtdatensatz-Wert**, sondern F1 0,8088 auf
den **559 von 699** Zeilen, die Zellen geliefert haben; auf allen 699 Zeilen
sind es 0,7336 (Feld+Arm, 1:1) bzw. 0,7519 (Logik `auswerte_yun699.py`). P5
bewertet die **103 Records, die im Referenzlauf samtlich `length_ohne_ergebnis`
waren und dort 0 Zellen haben**; die Schnittmenge der beiden bewerteten Mengen
ist leer. Prompt-Fassung ist in beiden Laeufen `v2_timepoint` (`_cb` nur
Cache-Buster), Modell identisch, Budget 8.000 gegen 24.000.

Nachgerechnet auf identischer Grundgesamtheit (102 bewertbare Records, gleiche
Logik): P5 170 TP / 97 FP / 253 FN -> Precision 0,6367, Recall 0,4019, F1
0,4928. Fehlmenge: 132 der 253 FN sind die 33 Records ohne Antwort, 49
fehlende Zellen, 68 falsche Werte, 4 Armverwechslungen (Spiegelpruefung; ohne
sie waeren 113/178/291 als falscher Wert durchgegangen). Falsch positiv: 80
Mehrfach-/Falschwert-Zellen, 17 Fremdschluessel. Hybrid (Referenz auf 596
Rest-Records + P5 auf 102) ergibt F1 0,7609 statt 0,7336, Recall +0,061,
Precision -0,019. Dublettenfilter als reine Nachbearbeitung: Precision 0,6589,
F1 0,4993.

Budgetabbrueche: die 13 Faelle ohne Strukturhypothese haben den kleinsten
Prompt (Median 7.811 Zeichen), die wenigsten Datenzellen (20) und die hoechste
Reasoning-Dichte (13,2 Zeichen Reasoning je Zeichen Text). 13/13 ohne Tabelle
mit Zielfeld, 6/13 ohne Tabellentext. Fuenf der 13 hatten bei 24.000 Tokens
schon einmal Zellen - der Abbruch ist Grenzvarianz, keine harte Grenze.
Prompt-Aufschlag in allen Gruppen 1.013 Zeichen, Redundanz damit ausgeschlossen.

Artefakte: `analysis/glm53_p5_vergleich_20261120/` mit vier Berichten, zwei
Skripten und zwei JSON. Rein lesend, kein Netzaufruf, keine Prediction oder
Goldzelle veraendert.

### Ankerprompt 20.11.2026 - zwei Fassungen, an zwei Records ohne Gewinn (n = 2)

Massnahme 1 der Empfehlungen (Tabellenanker) ist gebaut und gemessen: je ein
Aufruf pro Fassung auf `yun2024:559` und `yun2024:615`, Modell und Budget wie im
P5-Lauf (24.000 Completion-Tokens), Abbruch bei `content_chars == 0` oder
`finish_reason = length`.

- Fassung 1 (884 Zeichen): 559 antwortet (16.632 Tokens, `stop`), nennt aber
  "Summary of data analysis with a separation test" und liefert -1,92/-5,12
  statt -4,0/-8,0 -> 0 TP, 2 FP; `chosen_timepoint` und `discarded_timepoints`
  fehlen. 615 bricht ab (24.000 Tokens, 98.472 Reasoning-Zeichen).
- Fassung 2 (1.393 Zeichen; die Quelle muss Zielzeitpunkt und Feld tragen, beide
  Schemafelder bleiben verlangt): **beide** brechen ab - 559 mit 98.896, 615 mit
  96.344 Reasoning-Zeichen, je 24.000 Tokens und 0 Zeichen Inhalt.

Kosten der Ankerspur: 88.632 Completion-Tokens, Gewinn: 0 TP. Die zusaetzliche
Pflicht hat den Suchraum nicht verkleinert; auf 559 stieg das Reasoning von
67.322 auf 98.896 Zeichen. Das gilt fuer **n = 2** von 13 Budgetfaellen; die
uebrigen 11 sind mit keiner Ankerfassung gelaufen und damit unbelegt, nicht
widerlegt. Fuer diese beiden Records ist der Tabellenanker als naechster Hebel
erledigt.

Zusatzbefund bei der Vorbereitung des zweistufigen Tests: bei `yun2024:559`
stehen 4 von 6 Goldwerten (Mittelwerte -4,0/-8,0, SD 12,35/65,41) in **keinem**
Fall im Markdown; die Tabelle existiert dort nur als Caption mit
Bildplatzhalter. Ein Aufruf kann auf diesem Record hoechstens die beiden
Gruppengroessen finden - unabhaengig vom Prompt.

Trocken gebaut (kein Aufruf): Stufe 1 fuer 559 mit 6.000 von 13.122 Zeichen
(Fenster 1500..7500, 45 Outcome-Treffer, 0 Tabellenzeilen), Prompt 7.154 Zeichen
rund 1.788 Tokens, Budget 2.000 statt 24.000. Die Fensterwahl ist eine
Stichwort-Heuristik ohne Modell und ohne Goldwissen.

Nebenbei geprueft: der Trennzeichen-Fehler des alten Zahlvergleichs (`7.69`
wurde 769) tritt in keinem anderen Skript der Auswertungskette auf; die
verbreitete Schwaeche ist die Gegenrichtung (englische Tausender als
Dezimalzahl), und die Parser der Bewertung liefern dabei `None` statt eines
falschen Werts.

Artefakte: `analysis/glm53_p5_vergleich_20261120/anker_lauf_20261120/` (zwei
Predictions-Dateien, zwei Berichte), `zweistufig_trocken_20261120.{py,json,md}`,
`trennzeichen_audit_20261120.{py,json,md}`, `falschwert_20261120.{py,json,md}`.
Rein lesend bzw. zwei freigegebene Aufrufe; Gold und bestehende Predictions
unveraendert. Naechster Hebel ist Massnahme 4 (Zweistufigkeit) auf einem Record
mit vorhandenem Tabellentext, nicht der Anker.

## Harness v3 (22.11.2026): Phase 0, Offline-Pfad und gemessene Variante B

Auftrag "Harness v3" (Punkt 22-24): zuerst Audit, dann schrittweise Umsetzung.
v2, Goldstandard und Matchingregeln bleiben unveraendert; v3 ist rein additiv
unter `research_agent/harness_v3/`. Keine geschuetzte Datei wurde angefasst,
daher kein Eintrag in `patches/`.

### Phase 0 (Audit, `docs/harness_v3/PHASE0_AUDIT.md`)
Datenfluss des 699er-Laufs, verbindliche Bewertungsdefinition
(`metriken_20261121`), wiederverwendbare Bausteine und die Luecken je
Auftragsparagraph dokumentiert. Kernbefund: 120 Dokumente, 0
Identitaetskonflikte, aber keine einzige Zelle mit Evidence-ID.

### Umgesetzt (Stufen §4-§15, je ein Modul)
`ingestion`, `parsing` (Markdown + JATS, mehrzeilige Koepfe, row_group,
Fortsetzungstabellen, Fussnoten), `evidence_index` (IDs, Positionen, Hashes,
lexikalisch + strukturell), `retrieval` (goldfrei), `candidates`
(Zellformate, Arme, Groessen, Zustaende), `verification` (Woertlichkeit, Arm,
Statistik, Zeitpunkt, Baseline-Zeile, Widerspruch), `semantic`, `rules`
(10 Regeln mit ID/Schweregrad/Begruendung), `conflicts`, `graph`, `budgets`,
`errors`, `checkpoint`, `pipeline`, `evaluation`, `goldgaps`, `cli`.

### Tests
66/66 gruen (`pytest research_agent/tests/test_harness_v3_*.py`), darunter die
Reproduktion der v2-Bilanz auf den 699 Records und ein Pipeline-Lauf auf drei
echten Records.

### Messung (identische Records, identisches Gold)
- Selbsttest A: TP 2027 / FP 511 / FN 746, E2E-F1 0,763321; conditional FN 630,
  F1 0,780366 - bitgenau die veroeffentlichte v2-Bilanz.
- Variante B (goldfreie Regeln H3-EVT-001 + H3-SD-002): TP 2027 / FP 496 /
  FN 746, E2E 0,765483; conditional 0,782625. Filter trifft 15 FP, 0 TP.
- Regel-Sweep: jede Regel einzeln gemessen. H3-NEG-003 traf in der ersten
  Fassung **45 korrekte Goldzellen** (Change-Werte) und gilt jetzt nur fuer
  Gruppe/Ereignisse/Streuung. H3-PRV-004 entfernt offline alles (keine
  Evidence-IDs in v2) und bleibt ausserhalb von B.
- FP-Profil ohne Evidenzpruefung: wert_im_dokument 303, schluessel_ohne_gold
  190, wert_anderer_schluessel 25, falscher_arm 12, skalierung 12, unbekannt 9,
  dublette 3.
- Goldluecken (746): 632 woertlich im Volltext, 92 indirekt, 22 unklar, 0
  Dokumente fehlen. Gold unveraendert. Einschraenkung: Obergrenze der
  Verfuegbarkeit, kein Lagebeweis.
- Splits (Hash je Dokument): dev 67 Dokumente/379 Records, validation 30/195,
  holdout 23/125; Holdout nicht benutzt.
- Kosten v2: 2 167 249 Antwort-Tokens, 3 100,5 je Record, 21,78 s je Record.

### Nicht gemacht (transparent)
Varianten C/D/E und Ablationen brauchen einen Modellaufruf und sind **nicht**
geschaetzt. PDF-Layout-Parsing fehlt (Korpus ist Markdown/JATS). Ein voller
Suite-Lauf des Repos steht aus.

Artefakte: `docs/harness_v3/{PHASE0_AUDIT,IMPLEMENTIERUNGSPLAN,BENCHMARK}.md`,
`data/harness_v3/{benchmark_20261122b,rule_sweep_20261122,audit_20261122}`.

## Harness v3 (22.11.2026): Endpunktpruefung und erster Modelllauf (GLM 5.3)

Freigabe: ein Modelllauf durch den v3-Pfad auf einem Dev-Slice, Holdout
unberuehrt. Vorher sollte die Endpunktpruefung stehen, damit ein woertlich
belegter Wert aus der falschen Tabelle nicht mehr als `FOUND` durchgeht.

### Endpunktpruefung (`research_agent/harness_v3/endpoints.py`)
Deterministisch, goldfrei, je **Belegstelle** statt ueber die Vereinigung:
Fachbegriffe der Frage gegen Caption, Zeilenschild und Spaltenkopf,
Richtungskonflikt (Zunahme/Abnahme, systolisch/diastolisch), Akronymregel
(`Total nasal resistance` = `TNR`). Zustaende `match`/`mismatch`/`silent`;
Schweigen verwirft nichts, Gruppengroessen sind ausgenommen. Eingebunden in
`verification.verify()`; abschaltbar fuer die Messung. Beleg am dokumentierten
Fall `yun2024:3`: ohne Pruefung `comparator_standard_deviation = 27.4` aus der
Diarrhoe-Tabelle als `FOUND`, mit Pruefung `REJECTED`.

Zwei Befunde aus dem Lauf wurden dabei behoben: die Pruefung urteilte zuerst
ueber die Vereinigung mehrerer Belegstellen (eine passende Tabelle wurde von
einer unpassenden ueberschrieben), und der Armnachweis las bei Prosa-Belegen
nur Kopf/Zeile statt den Satz. Ebenfalls korrigiert: `Weight gain` galt durch
die Baseline-Erkennung als Baseline-Eigenschaft.

### Modellpfad (`research_agent/harness_v3/model_run.py`)
Eine Anfrage je Record, Antwort replaybar in `answers.jsonl` (Prompt-Hash,
Beleg-IDs, Tokens, Laufzeit), danach deterministische Pipeline. Modell
`gwdg/glm-5.3`. GLM 5.3 ist ein Reasoning-Modell: mit `reasoning_effort: none`
verbrauchte es 1 500 bis 6 000 Tokens im Denken und lieferte leeren `content`;
mit `low` kommen 0 Reasoning-Tokens und die JSON-Antwort. Der v3-Pfad hat
dafuer einen eigenen kleinen Client — die geschuetzte `llm/engine.py` bleibt
unberuehrt.

Zwei Prompt-Fassungen, gleiche 40 Dev-Records:
- R1 (Belegstellen in Retrieval-Reihenfolge): 214 von 360 Stellen waren Prosa,
nur 92 Zellen. TP 48 / FP 19 / FN 84, F1 0,4824.
- R2 (Zellen vor Zeilen vor Prosa): TP 55 / FP 20 / FN 77, F1 0,5314;
conditional 0,6215; Evidenzabdeckung 1,0; 2 422 Tokens und 0,83 s je Record.

Vergleich auf denselben 40 Records: v2 TP 75 / FP 33 / FN 57, F1 0,6250. v3
ist praeziser (0,7333 gegen 0,6944), aber unvollstaendiger (Recall 0,4167
gegen 0,5682): 75 Antwortzellen fuer 132 Goldzellen. Die Endpunktpruefung
verwirft 392 Tabellenkandidaten und keine Modellzelle; ihr F1-Effekt auf
diesem Slice ist null. 12 der 20 FP sind vertauschte Gruppengroessen
(456/459) — der naechste Hebel.

### Tests und Artefakte
88 Tests gruen. Neu: `test_harness_v3_endpoints.py`.
Daten: `data/harness_v3/model_run_dev40{,b}_20261122/answers.jsonl`,
`data/harness_v3/model_eval_dev40{,b}_20261122/{eval.json,eval.md}`.
Doku: `docs/harness_v3/BENCHMARK.md` §9, `IMPLEMENTIERUNGSPLAN.md` (Phase 3/6,
DoD, offene Punkte 1 und 8).

### Grenzen
40 von 379 Dev-Records, alle aus `yun2024`; zwei Messlaeufe auf denselben
Records (strukturelle Prompt-Korrektur, kein Gold-Tuning); Yun-Gold ist nicht
fehlerfrei; Ablationen, andere Datensaetze und der Holdout bleiben offen.

## Harness v3 (22.11.2026): Armplatzpruefung fuer Gruppengroessen

### Befund
Der R2-Lauf verlor 8 der 20 FP an vertauschte Gruppengroessen 456/459
(`yun2024:110` bis `115`). Die Kopfpruefung half nicht: die Zahlen stehen in
einer Prosa-Aufzaehlung ("basic (...; n=456), plus (...; n=459), and control
(...; n=434)"), in der kein Spaltenkopf den Arm nennt. Beim Nachsehen fiel der
eigentliche Grund auf: dieselbe Publikation nennt in Tabelle 1 "Basic n=459"
und "Plus n=456" - Prosa und Tabelle widersprechen sich, und das Yun-Gold
folgt der Tabelle.

### Pruefung (`research_agent/harness_v3/arm_swap.py`)
Deterministisch, goldfrei, ohne Modell. Drei Bindungsquellen, in dieser
Rangfolge:
- Tabellenkopf "Arm n=Zahl" oder Zeile "N" mit Zahlen je Spalte (Standardort
  fuer "n", wie in `endpoints.check_endpoint`),
- Prosa-Klammer "NAME (...; n = 17)",
- Aufzaehlung "50, 49, and 50 patients in groups H0, H1, and H2" (nur bei
  gleicher Anzahl von Zahlen und Schildern).

Der eigene und der andere Arm werden ueber die Beschreibung der Bindung
zugeordnet (Wortueberlappung, dann Gleichheit des Kurzschilds). Befund:
`eigener_arm`, `anderer_arm`, `dritter_arm`, `widerspruch` oder `stumm`.
Widersprechen sich Tabelle und Prosa, gilt die Tabelle; der Konflikt steht als
`conflict` im Befund. Ohne Bindung urteilt die Pruefung nicht.

In `verification.verify()` als `checks["armplatz"]` verdrahtet, per
`arm_check=` abschaltbar (durch `pipeline.process_record`/`run_pipeline`/
`verify_all`/`CombinedVerifier` gereicht). `model-eval` faehrt jetzt drei
Varianten auf denselben Antworten: Arm + Endpunkt, nur Endpunkt, keine.

### Messung (offline, gespeicherte R2-Antworten, kein Netzlauf)
`data/harness_v3/model_eval_dev40c_20261122/`

| Variante | TP | FP | FN | Precision | F1 | Conditional F1 | Arm verworfen |
|---|---:|---:|---:|---:|---:|---:|---:|
| Arm + Endpunkt | 55 | 12 | 77 | 0,8209 | 0,5528 | 0,6509 | 8 |
| nur Endpunkt | 55 | 20 | 77 | 0,7333 | 0,5314 | 0,6215 | 0 |
| keine | 55 | 20 | 77 | 0,7333 | 0,5314 | 0,6215 | 0 |

Alle 8 Verwerfungen sind FP (4 `anderer_arm`, 4 `dritter_arm`), kein TP
verloren; Feld- und Armgenauigkeit 0,931 -> 1,0. Von 52 Gruppengroessen-Zellen
urteilt die Pruefung bei 21 (13 bestaetigt, 8 verworfen), 31 bleiben `stumm`.

### Tests und Artefakte
104 Tests gruen (`research_agent/tests/test_harness_v3_*.py`). Neu:
`test_harness_v3_arm_swap.py` (16 Tests: Bindungen, Armzuordnung, Verwerfen,
Gegenrichtung, Abschaltbarkeit, Pipeline).
Daten: `data/harness_v3/model_eval_dev40c_20261122/{eval.json,eval.md}`.
Doku: `docs/harness_v3/BENCHMARK.md` §9.6/§9.7, `IMPLEMENTIERUNGSPLAN.md`
(DoD, offene Punkte 1 und 9).

### Grenzen
Gemessen auf denselben 40 Dev-Records wie R2 (kein Holdout). Die Pruefung
greift nur, wo das Dokument eine Gruppengroesse an einen Arm bindet; die
Wirksamkeit ist damit dokumentabhaengig. Die vier Alterszellen (49,05/10,62)
bleiben offen - sie sind eine Baseline-Eigenschaft, kein Armfehler.

## Harness v3 (22.11.2026): Prozentwert ist kein Mittelwert

### Befund

Von den 12 FP, die nach der Armplatzpruefung blieben, stammen 6 aus
Mittelfeldern, obwohl das Dokument einen **Anteil** nennt: in `PMC4493951`
steht "the total incidence of PONV within 24 h was lower in groups H1 and H2
than in group H0 (29, 24, and 54 % in groups H1, H2, and H0)". Das Modell
macht daraus `intervention_mean`/`comparator_mean`; Gold sind Ereigniszahlen.

### Umsetzung

Neu: `research_agent/harness_v3/percent_mean.py`.

* **Bindung:** der Wert steht im Belegtext unmittelbar vor `%` ("54 %") oder in
  einer Aufzaehlung, die mit `%` endet ("29, 24, and 54 %"). Eine
  Prozentangabe im Spaltenkopf allein bindet keinen Wert.
* **Gegenbeleg:** nennt das Umfeld (Zelle, Spaltenkopf, Zeilenschild, Caption)
  einen Mittelwert ("mean", "average", `±`, "(SD)", "(SE)"), dann ist ein
  Mittelwert von Prozentwerten gemeint und die Pruefung urteilt nicht.
* Eine Zelle "45.2 (12.3) %" bindet nicht, weil die Streuung zwischen Zahl und
  Prozentzeichen steht.

Befund: `prozentwert` (verwerfen), `mittelwert_prozent`, `kein_prozentwert`,
`stumm`. In `verification.verify()` als `checks["prozent"]` verdrahtet, per
`percent_check=` abschaltbar (durch `pipeline.process_record`/`run_pipeline`/
`verify_all`/`CombinedVerifier` gereicht). `model-eval` faehrt jetzt vier
Varianten auf denselben Antworten: alle Pruefungen, ohne Prozentpruefung, nur
Endpunkt, keine.

### Messung (offline, gespeicherte R2-Antworten, kein Netzlauf)
`data/harness_v3/model_eval_dev40d_20261122/`

| Variante | TP | FP | FN | Precision | F1 | Conditional F1 | Arm verworfen | Prozent verworfen |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Arm + Prozent + Endpunkt | 55 | 7 | 77 | 0,8871 | 0,5670 | 0,6707 | 8 | 5 |
| Arm + Endpunkt | 55 | 12 | 77 | 0,8209 | 0,5528 | 0,6509 | 8 | 0 |
| nur Endpunkt | 55 | 20 | 77 | 0,7333 | 0,5314 | 0,6215 | 0 | 0 |
| keine | 55 | 20 | 77 | 0,7333 | 0,5314 | 0,6215 | 0 | 0 |

Alle 5 Verwerfungen sind FP (`yun2024:127` comparator 54 %, `128` intervention
24 % und comparator 54 %, `130` intervention 29 und comparator 24), kein TP
verloren. Das sechste Prozent-Kandidat (`yun2024:127` intervention 29 %) war
schon vorher verworfen. Es bleiben 7 FP: 4 Baseline-Alterszellen
(`yun2024:113`/`115`), 2 Events 503/524 (`139`), 1 Mean 480 (`169`).

### Tests und Artefakte
116 Tests gruen (`research_agent/tests/test_harness_v3_*.py`). Neu:
`test_harness_v3_percent_mean.py` (12 Tests: Bindung einzeln und als
Aufzaehlung, Mittelwertkennzeichnung, Streuung in Klammern, andere
Groessenart, Verwerfen, echter Mittelwert, Abschaltbarkeit, Pipeline).
Daten: `data/harness_v3/model_eval_dev40d_20261122/{eval.json,eval.md}`.
Doku: `docs/harness_v3/BENCHMARK.md` §9.6/§9.8, `IMPLEMENTIERUNGSPLAN.md`
(DoD, offene Punkte 1 und 10).

### Grenzen
Gemessen auf denselben 40 Dev-Records wie R2 (kein Holdout). Die Pruefung
greift nur, wo der Wert im Beleg an ein Prozentzeichen gebunden ist; steht die
Prozentangabe nur im Spaltenkopf, bleibt sie stumm. Ein Mittelwert von
Prozentwerten (ausdruecklich als Mittelwert ausgewiesen) wird nicht verworfen.

## 22.11.2026 - Prozentpruefung vereinfacht, Baselinepruefung ergaenzt

### Prozentpruefung mit frischem Blick vereinfacht (ohne Wirkungsaenderung)
Vier Dinge fielen weg, ohne dass sich ein Urteil aendert:
`check_percent_mean` nahm einen `statistic`-Parameter, den der Rumpf nie las;
`PercentMean.snippet` wurde gesetzt, aber nie ausgewertet (auch nicht in
`to_dict`); der `_window`-Helfer hatte genau einen Aufrufer und ist jetzt
inline; die Zahlenform stand dreimal in der Regex und ein viertes Mal im
`findall`, jetzt einmal als `NUMBER`. Der doppelt geparste Zahlenwert faellt
ebenfalls weg (`float` statt `_number` plus `None`-Pruefung, weil die Regex die
Form garantiert).

Nachweis: dieselben 5 Prozentverwerfungen vor und nach der Aenderung
(`model_eval_dev40e`, Variante E3/E), 12 Tests unveraendert gruen.

### Baselinepruefung fuer die vier Alterszellen
`baseline_row.py` beantwortet: steht der Wert in einer Zeile, die eine
Baseline-Eigenschaft beschreibt, obwohl ein anderer Endpunkt gefragt ist?

Der Korpusfall: `yun2024:113`/`115` (PMC4319071) fragen "Vegetable intake",
das Modell liest `49.05 (10.62)` aus Tabelle 1 "Participant characteristics at
baseline". Die Zelle traegt als `row_label` nur das Gruppenschild
"Background characteristics"; das echte Schild "Age (years), mean (SD)" steht
in der Tabellenzeile. Die bestehende Endpunktpruefung springt Baseline-Zeilen
zwar aus, erkannte diese aber nicht.

Zwei Schutzregeln: ist die Baseline-Eigenschaft selbst der Endpunkt ("Age"),
urteilt die Pruefung nicht; fehlt der Endpunkt in der Frage, ebenfalls nicht.
Je Belegstelle geprueft, verworfen nur wenn **alle** Belege eine
Baseline-Zeile sind. Die fruehere Sonderbehandlung am Ende von
`verification.verify` (nur `source_type == "table"`, nur `unit.row_label`)
faellt weg - die neue Pruefung deckt sie mit dem echten Zeilenschild ab.
Verdrahtet als `checks["baseline"]`, per `baseline_check=` abschaltbar durch
`pipeline`/`verify_all`/`CombinedVerifier`; `model-eval` faehrt jetzt fuenf
Varianten (alle, ohne Baseline, ohne Prozent, nur Endpunkt, keine).

### Messung (offline, gespeicherte R2-Antworten, kein Netzlauf)
`data/harness_v3/model_eval_dev40e_20261122/`

| Variante | TP | FP | FN | Precision | F1 | Conditional F1 | Baseline verworfen |
|---|---:|---:|---:|---:|---:|---:|---:|
| Arm + Prozent + Baseline + Endpunkt | 55 | 3 | 77 | 0,9483 | 0,5789 | 0,7432 | 22 |
| ohne Baselinepruefung | 55 | 7 | 77 | 0,8871 | 0,5670 | 0,6707 | 0 |
| ohne Prozentpruefung | 55 | 8 | 77 | 0,8730 | 0,5641 | 0,7190 | 22 |
| nur Endpunkt | 55 | 20 | 77 | 0,7333 | 0,5314 | 0,6215 | 0 |

Die 4 entfernten FP sind genau die Alterszellen: `yun2024:113`/`115`,
`comparator_mean` 49,05 und `comparator_standard_deviation` 10,62 aus
`PMC4319071_table_01_cell_02_02`. Kein TP verloren.

Von den 22 Verwerfungen sind 18 Tabellenkandidaten, die ohnehin keinen
`FOUND`-Platz gewonnen haetten: Geschlechtszeilen "Men"/"Women" aus
PMC4996097 (`yun2024:149`-`151`, dort stand `18 (60)` als Mean/SD) und
Dubletten aus PMC4319071. Es bleiben 3 FP: 2 Events 503/524
(`yun2024:139`), 1 Mean 480 (`yun2024:169`).

### Tests und Artefakte
126 Tests gruen (`research_agent/tests/test_harness_v3_*.py`). Neu:
`test_harness_v3_baseline.py` (10 Tests: Baseline-Zeile mit Gruppenschild,
Endpunktzeile derselben Tabelle, Baseline-Eigenschaft als Endpunkt, fehlender
Endpunkt/Zeilenschild, Verwerfen, abschaltbar, Pipeline). Angepasst:
`test_harness_v3_extraction.py` erwartet fuer die Alterszeile jetzt `REJECTED`
statt `INSUFFICIENT_EVIDENCE`; `test_harness_v3_percent_mean.py` ohne den
entfernten `statistic`-Parameter. Daten:
`data/harness_v3/model_eval_dev40e_20261122/{eval.json,eval.md}`.
Doku: `BENCHMARK.md` §9.6/§9.8/§9.9, `IMPLEMENTIERUNGSPLAN.md` (DoD,
offene Punkte 1 und 11, 9 Testmodule).

### Grenzen
Gemessen auf denselben 40 Dev-Records (kein Holdout). Die Pruefung braucht das
Zeilenschild aus der Tabelle; im Fliessstext bleibt sie stumm. Ob eine
Baseline-Zeile den Endpunkt traegt, entscheidet die Wortueberlappung mit dem
gefragten Endpunkt - bei synonymen Formulierungen ("body mass" statt "BMI")
kann sie stumm bleiben.

## 22.11.2026 - Baseline-Synonyme abgesichert, Holdout einmalig gemessen

### Baseline-Pruefung gegen Synonyme
`baseline_row.py` verglich nur gemeinsame Fachwoerter. "BMI" und "Body mass
index" teilen keines, eine richtige BMI-Zeile galt damit als fremde
Baseline-Eigenschaft und der Wert waere verworfen worden. `EQUIVALENT` bringt
drei Schreibweisen auf einen Nenner: "Body mass index" -> `bmi`, "BMI" -> `bmi`,
"Gender" -> `sex`. Die Verwerfung bleibt scharf: eine BMI-Zeile bei gefragtem
"Vegetable intake" wird weiter verworfen (Test).

Drei neue Tests (BMI in beide Richtungen, Sex/Gender, Verwerfung bleibt). Dev
mit der Aenderung unveraendert: TP 55, FP 3, F1 0,5789
(`model_eval_dev40f_20261122`). Im Korpus kam die Synonymlage in den 40
Dev-Records nicht vor; der Schutz ist trotzdem noetig, weil ein falsch
verworfener richtiger Wert teurer ist als eine unterbliebene Verwerfung.

### Holdout-Lauf (einmalig, freigegeben durch den Auftrag)
`data/harness_v3/model_run_holdout125_20261122/`, 125 Records aus dem
dokumentbasierten Split (kein Dokument aus Dev/Validation), GLM 5.3,
`reasoning_effort low`.

- Erster Versuch: HTTP 503 "No instance available for service 'glm-5.3'" beim
  ersten Record. Lauf gestoppt (sonst haetten 125 leere Antworten als erledigt
  im Resume-Log gestanden), Fehlzeile archiviert
  (`versuche/fehlversuch_2118_503.jsonl`).
- Nach 150 s Wartezeit: Proberecord `ok` (2 248 Prompt-Tokens). Restlauf
  uebernommen.
- Ergebnis: 125/125 `ok`, 295 767 Prompt- + 21 527 Antwort-Tokens,
  154 s, 2 538 Tokens und 1,23 s je Record.

### Messung (`data/harness_v3/model_eval_holdout125_20261122/`)

| Variante | TP | FP | FN | Precision | Recall | F1 | Conditional F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| E Arm + Prozent + Baseline + Endpunkt | 191 | 99 | 273 | 0,6586 | 0,4116 | 0,5066 | 0,5457 |
| ohne Baselinepruefung | 190 | 104 | 274 | 0,6463 | 0,4095 | 0,5013 | 0,5352 |
| ohne Prozentpruefung | 191 | 102 | 273 | 0,6519 | 0,4116 | 0,5046 | 0,5434 |
| nur Endpunkt | 197 | 107 | 267 | 0,6480 | 0,4246 | 0,5130 | 0,5472 |
| keine | 197 | 107 | 267 | 0,6480 | 0,4246 | 0,5130 | 0,5503 |

Isoliert je Pruefung (nur Endpunkt plus diese eine):
Armplatz 190/107 (F1 0,4993, −7 TP, ±0 FP), Prozent 197/104 (F1 0,5150,
±0 TP, −3 FP), Baseline 198/102 (F1 0,5183, **+1 TP, −5 FP**).

Befunde:
- Die Baselinepruefung ist die einzige Pruefung, die auf dem Holdout TP gewinnt
  und FP spart. Zellmengen-Vergleich E gegen E3: kein Goldwert verloren
  (E3-TP ist Teilmenge von E-TP).
- Die Armplatzpruefung kostet 7 TP (6 Records mit `comparator_group_size`
  459/425/25: `yun2024:158`-`163`, `366`) und spart keinen FP. Das sind
  Goldtreffer, die sie verwirft - der naechste Untersuchungspunkt.
- Insgesamt sinkt F1 gegenueber "nur Endpunkt" leicht (0,5130 -> 0,5066):
  +8 FP weniger, aber −6 TP.

### Grenzen
Ein Lauf, 125 Records; bei 191 TP und 99 FP ist eine Differenz von wenigen
Zellen nicht belastbar. Der Holdout wurde nach der Messung nicht nachjustiert.
Aufgefallen, aber nicht behoben: 407 doppelte `candidate_id`s auf den 125
Records (Modell- und Tabellenkandidat mit gleichem Zaehler). `FOUND` bleibt
davon korrekt, Kandidaten- und Verwerfungszaehlungen sind aber mehrdeutig.

## Holdout-Guard und Armplatz-Reparatur (Nachtrag)

### Guard
`model-run` und `model-eval` verlangen fuer `--split holdout` (und `all`, das
Holdout-Records enthaelt) jetzt `--holdout-freigabe`. Ohne Freigabe bricht der
Lauf vor jedem Datei- und Netzzugriff mit `Holdout-Sperre: ...` und Exitcode 2
ab (`evaluation.assert_holdout_clearance`, in `cli.main` gefangen). Mit
Freigabe steht `holdout_freigabe` in `run_meta.json` bzw. `eval.json`, und der
Lauf meldet auf stderr, dass er eine Messung ist. `dev`/`validation` bleiben
frei. Tests: `test_holdout_lauf_verlangt_freigabe`,
`test_cli_verweigert_holdout_ohne_freigabe`.

### Untersuchung der 7 Gold-Verwerfungen
Offline auf denselben 125 Holdout-Antworten, kein Netzlauf. Zwei Ursachen:

1. `PMC5056957` (`yun2024:158`-`163`, 459/425): der Vergleichsarm "Usual PE
   and sport programmes" wurde ueber das zweistellige Wort "PE" an ein
   Methodenfragment gebunden (`... group PE teachers (n=35)`); die echten
   Gruppengroessen galten dann als Widerspruch zur "Prosa".
2. `PMC5976949` (`yun2024:366`, 25): Vergleichsarm "normal glucose tolerance"
   traf ueber "glucose" dieselbe GDM1-Bindung wie die Intervention; 25
   (`Control (N = 25)`) galt als dritter Arm.

Reparatur konservativ, im Zweifel `stumm`: `MIN_LABEL_TOKEN = 4` fuer die
Wortueberlappung (exakter Kurzschild-Vergleich bleibt), und kein Urteil, wenn
beide Arme auf dasselbe Schild aufloesen.

### Nachmessung (`data/harness_v3/model_eval_holdout125b_20261122/`)
| Stand | Arm-Verwerfungen | davon Gold | TP | FP | F1 |
|---|---:|---:|---:|---:|---:|
| vorher | 19 | 7 | 191 | 99 | 0,5066 |
| nachher | 12 | 0 | 198 | 99 | 0,5204 |

Armplatz kostet jetzt 0 TP und spart 8 FP. Die 12 verbleibenden Verwerfungen
sind FP aus `PMC3648394` (`yun2024:550`, `553`, `554`, Zellwerte 6/5/2/0) und
beruhen auf echten Bindungen. Dev unveraendert (TP 55 / FP 3 / F1 0,5789,
`data/harness_v3/model_eval_dev40g_20261122/`), 133 Tests gruen.

Grenze: die Reparatur entstand nach der Holdout-Messung aus der
Dokumentstruktur, nicht aus Goldwerten; der Holdout ist fuer diese Regel
trotzdem verbraucht. Rohdaten:
`data/harness_v3/arm_holdout_analyse_20261122/`.

## Eindeutige candidate_ids und PMC3648394 (Nachtrag)

### Doppelte Kandidaten-IDs behoben
`table_candidates` begann je Tabelle bei 001; auf dem Holdout trugen dadurch
407 IDs einen Doppelgaenger (646 ueberzaehlige Eintraege, 17 Records,
`yun2024:474`-`482`). Weil `pipeline` und `conflicts` Dicts ueber die ID
fuehren, ueberschrieb eine Verifikation die andere. Jetzt zaehlt
`extract_candidates` ueber alle Tabellen eines Records durch
(`table_candidates(counter_start=...)`): 3 002 Kandidaten, 0 doppelte IDs,
Test `test_candidate_ids_sind_je_record_eindeutig`, 134 Tests gruen.

### Korrigierte Ablationen (`model_eval_holdout125c_20261122`, `model_eval_dev40h_20261122`)
| Pfad | Holdout TP/FP/F1 | Dev TP/FP/F1 |
|---|---|---|
| nur Endpunkt | 197/107/0,5130 | 55/28/0,5116 |
| Endpunkt + Armplatz | 197/107/0,5130 | 55/20/0,5314 |
| Endpunkt + Baseline | 199/104/0,5189 | 55/16/0,5419 |
| alle Pruefungen | 199/101/0,5209 | 55/3/0,5789 |

Isoliert: Armplatz 0 TP / 0 FP (Holdout), −8 FP (Dev); Baseline +2 TP / −3 FP,
Prozent 0 TP / −3 FP (Holdout). Die frueheren Ablationszahlen waren durch die
ID-Kollisionen verzerrt (Dev E3 55/7 statt 55/15, E1 55/20 statt 55/28).

### PMC3648394 (12 Verwerfungen 6/5/2/0)
Die Tabelle ist eine zusammengefasste Baseline-Tabelle; der Kopfstring
`Control group (n = 19) / 39 ± 13 / ...` traegt das `n =`, die Koerperzeilen
sind Berufsgruppen (`• Administrative staff` usw.). Die Tabellenheuristik
macht daraus Gruppengroessen. Die Armplatzpruefung verwirft 6/2/0 als
`widerspruch` und 5 als `dritter_arm` — sachlich richtig, aber ohne
Metrikwirkung (197/107 mit und ohne Armplatzpruefung), weil das Feld ohne
gueltigen 19er-Kandidaten mehrdeutig bleibt. Der eigentliche Fehler liegt in
`classify_column_kind` (nicht umgesetzt). Rohdaten:
`data/harness_v3/arm_pmc3648394_analyse_20261122/`.

## Validierungs-Endzahl und Vergleich mit v2 (Nachtrag)
Der einmalige Lauf ueber 195 nie gemessene Validation-Records ist abgeschlossen
(195/195 `ok`, 475 269 Prompt- und 32 045 Antwort-Tokens, 2 437 je Record).

| System | TP | FP | FN | P | R | F1 |
|---|---:|---:|---:|---|---|---|
| Baseline (v1) | 527 | 101 | 311 | 0,8392 | 0,6289 | 0,7190 |
| v2 (699-Nachzug) | 587 | 154 | 251 | 0,7922 | 0,7005 | 0,7435 |
| v3 (E) | 238 | 145 | 600 | 0,6214 | 0,2840 | **0,3898** |

Die Pruefungen kosten auf diesem Split netto F1 (E0 257/170 F1 0,4063):
Baseline −6 FP, Prozent −8 TP/−15 FP, Armplatz −2 TP, Endpunkt −9 TP/−4 FP.
Das Modell liefert in 35 von 195 Antworten null Zellen und im Schnitt 2,92 —
die Abstinenz ist der Hauptgrund fuer den Recall-Einbruch (Holdout 0,429, hier
0,284). Ab jetzt eingefroren, kein Nachjustieren. Details und der
Zell-fuer-Zell-Vergleich mit v2: `data/harness_v3/model_eval_validation195_20261122/ERGEBNIS.md`
und `docs/harness_v3/ANALYSE_V3_VS_V2.md`.
