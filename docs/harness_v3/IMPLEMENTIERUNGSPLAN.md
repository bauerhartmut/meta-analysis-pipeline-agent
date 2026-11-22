# Harness v3 — Implementierungsplan und Stand

Stand: 22.11.2026. Grundlage: Auftrag §22 (Phasen 1–7), §23 (Definition of
Done), §24 (Phase 0 zuerst). Phase 0 steht in `PHASE0_AUDIT.md`, die Messungen
in `BENCHMARK.md`.

Leitregel: **v3 ist additiv.** Keine geschützte Datei (`orchestrator.py`,
`report.py`, `meta/pooling.py`, `research/table_extractor.py` …) wurde
verändert; deshalb ist kein Eintrag in `research_agent/patches/` nötig und
`scripts/pruefe_report_patch.py` bleibt unberührt. Gold und Matchingregeln
sind unverändert — `evaluation.py` ist ein Port von `metriken_20261121` und
prüft sich gegen die veröffentlichte v2-Bilanz selbst.

## 1. Phasen und Stand

### Phase 1 — Dokumente, Parsing, Evidenzindex (Auftrag §4–§6) — erledigt

| Modul | Leistung |
|---|---|
| `ingestion.py` | Dokument-ID aus PMC/DOI/PMID/Pfad, Dateihash, Version, Quelle, Record-Verknüpfung, Supplement-Verknüpfung über Pfadhinweis, `IDENTITY_UNRESOLVED` mit Grund, Duplikate nur über Kennung/Hash |
| `parsing.py` | Markdown- und JATS-Parser in **ein** Schema: Abschnitte, Tabellen, mehrzeilige Kopfzeilen (`Eastern Europe / (n = 24)`), zusammengeführte Zellen (`row_group`), mehrseitige Tabellen (`Table 3 (continued)`), Fußnoten an der Tabelle |
| `evidence_index.py` | IDs (`doc_table_03_cell_05_04`), Positionen, Hash je Einheit, Parserquelle, lexikalische Suche, strukturelle Suche |

Messung auf dem echten Korpus: 699 Records → 120 Dokumente, 120 eindeutige
Hashes, 0 Identitätskonflikte, 0 Supplemente.

### Phase 2 — Gold-agnostisches Retrieval (Auftrag §7) — erledigt

`retrieval.py` baut Anfragen **nur** aus `context` und `timepoint.target`
(kein `gold`), priorisiert Tabellen → Zeilen/Zellen → Kopf/Fußnote → Results →
Methods → Supplement → Abstract und gibt alle Fundstellen mit Relevanz und
Begründung zurück. `RetrievalQuery` weist unbekannte Felder und Arme ab.

### Phase 3 — Kandidaten, Verifikation, Semantik (Auftrag §8–§10) — erledigt

| Modul | Leistung |
|---|---|
| `candidates.py` | Zellformate (`8 (33)` binär = Ereigniszahl + Prozent, `35.6 (14.5)` = Mean + SD), Arm aus Kopf/Zeile, Größe aus Kopf/Zeile, Original und normalisiert getrennt, Zustände `FOUND/NOT_FOUND/AMBIGUOUS`, `NullCandidateExtractor` als Offline-Standard |
| `verification.py` | Wörtlichkeit gegen Zelle **und** Dokumentposition, Arm, Statistik, Zeitpunkt (inkl. Caption), Baseline-Zeile, Widerspruch mehrerer Belege; `VERIFIED/REJECTED/DISPUTED/INSUFFICIENT_EVIDENCE` mit Begründung; `CombinedVerifier` verlangt für „unabhängig bestätigt" einen zweiten Prüfpfad |
| `semantic.py` | Statistiktypen, Design (Crossover/Cluster/Mehrarm/Parallel), Population, Zeitpunkt, Einheiten (nur dokumentierte Skalierung `RULE-SCALE-1000`), 8 semantische Verdachtsregeln |

### Phase 4 — Deterministische Prüfung (Auftrag §11) — erledigt und gemessen

`rules.py` mit 10 Regeln, jede mit ID, Beschreibung, Schweregrad, Eingaben,
Entscheidung und Begründung. Aktivierung explizit: `inactive()` (Standard,
produktiv nichts), `hard()`, `all()`, `only(...)`.

Gemessen (siehe `BENCHMARK.md` §3): EVT und SD treffen 15 FP und 0 TP;
NEG traf in der ersten Fassung 45 TP und wurde auf die drei nichtnegativen
Größen eingeschränkt; PRV ist offline nicht anwendbar (v2 trägt keine
Evidence-IDs).

### Phase 5 — Konflikte, Graph, Budgets, Fehlerschleife, Resume (§12–§15, §19) — erledigt

| Modul | Leistung |
|---|---|
| `conflicts.py` | Automatisch nur bei identischen Werten (Belege werden vereinigt); sonst `CONFLICTING_EVIDENCE`/`AMBIGUOUS` mit belegbarer Ursache, sonst `UNKNOWN` |
| `graph.py` | Dokument → Studie → Arm → Kennzahl → Wert → Evidenzzelle, `validate()` gegen Kanten ins Leere |
| `budgets.py` | Schwierigkeit aus messbaren Merkmalen (nicht aus Modell-Confidence), Budgets je Klasse, `HUMAN_REVIEW_REQUIRED`, Verbrauch je Record und je korrekter Zelle |
| `errors.py` | Fehlerklassen des Auftrags, Prioritätskette, Cluster, Vorschläge mit Status `proposed`, Gold unverändert |
| `checkpoint.py` | Journal mit Konfigurations-Fingerabdruck, idempotente Wiederaufnahme, `CheckpointMismatch` statt stiller Mischung, kein Überschreiben von Ergebnissen |

### Phase 6 — Benchmark (Auftrag §16, §18) — A/B gemessen, C–E offen

`evaluation.py`: Port der Zellmetriken, Selbsttest gegen 2 027/511/746,
Varianten A–E, Regel-Sweep, Pflichtmetriken (TP/FP/FN, Precision/Recall/F1,
Coverage, Evidenzabdeckung, Fehlerklassen, Tokens/Zeit je Record,
Feld-/Armgenauigkeit), dokumentweiser Hash-Split mit Holdout-Wächter.

| Variante | Status |
|---|---|
| A v2 | gemessen, reproduziert exakt |
| B v2 + harter v3-Filter | gemessen: 0,7655 End-to-End, 0,7826 Conditional |
| C/D/E | **nicht gemessen** — brauchen einen Modellaufruf; keine Schätzung |

### Phase 7 — Abschluss (Auftrag §23) — erledigt

Dokumentation: `PHASE0_AUDIT.md`, `IMPLEMENTIERUNGSPLAN.md`, `BENCHMARK.md`,
Eintrag in `IMPLEMENTATION_LOG.md`. Grenzen und offene Punkte stehen unten.

## 2. Komponenten und Tests

| Testmodul | Inhalt |
|---|---|
| `test_harness_v3_parsing.py` | Ingestion/Hash/Identität, zweizeilige Köpfe, Fußnoten, `row_group`, Fortsetzungstabellen, Prosa-Referenz ≠ Tabelle, JATS, Evidenz-IDs/Positionen/Hashes, lexikalische Determinismus |
| `test_harness_v3_extraction.py` | Mean/SD je Arm, Gruppengröße, binär = Ereigniszahl, `NOT_FOUND` statt `null`, Statistik-Erkennung, Einheitenregel, Goldfreiheit der Anfragen, Verifikation (wörtlich, falscher Arm, Baseline-Zeile, SD/SE-Widerspruch), Crossover, Mehrarm, `NullCandidateExtractor` |
| `test_harness_v3_validation.py` | Regelkatalog, Regelsätze, EVT/NEG/IQR/Dublette/Prozent, Konfliktfälle, Graph, Budgets, Fehlerkette, Vorschläge |
| `test_harness_v3_evaluation.py` | Zellmetriken-Semantik, falscher Arm, Variante A/B mit Filterkosten, Conditional-Grundmenge, C–E als `requires_run`, Selbsttest-Abbruch, Split/Determinismus/Holdout, Evidenz-/Kosten-/Attributmetriken, **v2-Referenzbilanz** |
| `test_harness_v3_pipeline.py` | Ende-zu-Ende ohne Modell, Baseline-Zeile nicht als `FOUND`, Regel entfernt Zelle, Graph gültig, Budget, Checkpoint (idempotent + Fingerabdruck), kein Überschreiben, Goldlücken, echter Korpus (3 Records) |

Stand: **68 Tests grün** (`python -m pytest research_agent/tests/test_harness_v3_*.py -q`),
darunter die Reproduktion der v2-Bilanz auf den 699 Records.

Zwei Tests kamen aus einem Befund am echten Korpus (`yun2024`): dort hatte ein
regionales Untergruppen-Zeilenschild ("Percutaneous coronary intervention
related") den Interventionsarm gesetzt und eine Zelle `0 (0)` war als
Gruppengröße gelesen worden. Beides ist behoben — Zeilenschilder vergeben
keinen generischen Arm mehr, und ein Paarwert ist nie eine Gruppengröße.

## 3. Definition of Done (Auftrag §23)

| Kriterium | Stand |
|---|---|
| v2 bleibt unverändert reproduzierbar | **erfüllt** (Selbsttest 2 027/511/746, conditional 630) |
| v3 ist vollständig ausführbar | **erfüllt** für den Offline-Pfad (`pipeline`, `benchmark`, `rule-sweep`, `audit`, `splits`) |
| alle Komponenten separat testbar | **erfüllt** (5 Testmodule, je Stufe ein Modul) |
| jede Zelle auf Evidenz zurückführbar oder explizit unzureichend | **erfüllt im v3-Ausgabepfad** (`FOUND` nur mit `evidence_ids`, sonst `INSUFFICIENT_EVIDENCE`/`NOT_FOUND`) |
| Feld-/Arm-/Zeitpunktzuordnung systematisch geprüft | **erfüllt** deterministisch; der Modellprüfer ist als Protokoll vorgesehen, nicht aufgerufen |
| Parserkonflikte nachvollziehbar gespeichert | **erfüllt** (`conflicts.py`, Ursachen dokumentiert) |
| Gold und Matchingregeln unverändert | **erfüllt** (Port + Selbsttest, keine Goldschreibung) |
| Regressionstests bestehen; Benchmarks reproduzierbar | **erfüllt** für die neuen Suiten; ein voller Suite-Lauf steht aus (siehe unten) |
| Kosten und Laufzeiten dokumentiert | **erfüllt** (3 100 Tokens/Record, 21,78 s/Record im v2-Lauf) |
| nicht implementierte Anforderungen transparent | **erfüllt** (§4 unten) |
| **F1 > 0,90** | **nicht erreicht und nicht behauptet.** Gemessen: 0,7655 mit dem harten Filter. Ein besserer Wert ist ohne Lauf der Varianten C–E nicht belegbar. |

## 4. Offene Punkte und Grenzen

1. **Ein Modelllauf mit dem v3-Pfad fehlt.** Damit bleiben C/D/E und die
   Ablationen ungemessen. Der Extraktor ist als Protokoll vorhanden
   (`CandidateExtractor`), der Aufruf ist eine bewusste Freigabeentscheidung
   (Kosten, Rate-Limit). Ohne diesen Lauf kann v3 seine Stärke — Evidenzbindung
   je Zelle — nicht in F1 umsetzen.
2. **PDF-Layout-Parsing fehlt.** Der Korpus liegt als Markdown/JATS vor;
   `pypdf`-Adressierung und Vision-Kontrollpfad sind nicht implementiert
   (keine neuen Abhängigkeiten ohne Freigabe).
3. **`H3-PRV-004` ist scharf.** Sobald der v3-Pfad produktiv schreibt, würde
   die Regel jede Zelle ohne Beleg entfernen. Das ist gewollt, muss aber vor
   dem ersten Lauf mit `RuleSet.hard()` bewusst freigegeben werden.
4. **Der v2-Vergleich ist ein Abdeckungsvergleich.** v2 bewertet 631 Records
   conditional, die Baseline 545 — Conditional-Zahlen sind nur innerhalb
   derselben Grundmenge vergleichbar (im Bericht einzeln ausgewiesen).
5. **`wert_im_volltext` ist eine Obergrenze.** Die Goldlücken-Prüfung sucht die
   Zahlzeichenfolge im Dokument, keine Fundstelle mit Semantik. Kurze
   Ganzzahlen können zufällig treffen.
6. **Kein voller Suite-Lauf in dieser Sitzung.** Die neuen Suiten (66 Tests)
   und die betroffenen Nachbarpfade wurden ausgeführt; die gesamte Suite des
   Repos (rund 1 900 Tests, ca. 10 Minuten) ist als Regressionslauf vor dem
   nächsten Netzlauf einzuplanen.
7. **Zeitpunktgenauigkeit bleibt ungemessen**, weil die v2-Zeilen keinen
   Zeitpunkt je Zelle tragen; v3 erhebt ihn, der Vergleich fehlt.
8. **Die Tabellenextraktion prüft den Endpunkt nicht gegen die Frage.** Ein
   belegter Wert aus einer Tabelle zum falschen Endpunkt kann bestehen, wenn
   Arm, Spaltenkopf und Wörtlichkeit stimmen. Beispiel aus dem Smoke-Test:
   `yun2024:3` (Frage: mittlere Gewichtszunahme) liefert 27,4 als SD aus der
   Tabelle "Dauer der Diarrhoe" — die Zahl ist dort wörtlich belegt und dem
   Arm zugeordnet, gehört aber zu einem anderen Endpunkt. Das ist im
   Fehlerprofil die Klasse `wert_anderer_schluessel` und muss vor einem
   produktiven Lauf über eine Endpunktprüfung im semantischen Pfad gelöst
   werden, nicht über eine Tabellenheuristik.
