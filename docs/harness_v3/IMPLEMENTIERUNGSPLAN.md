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
| `endpoints.py` | Endpunktprüfung je Belegstelle: Fachbegriffe der Frage gegen Caption/Zeile/Kopf, Richtungskonflikt, Akronym (TNR), `match`/`mismatch`/`silent`; Gruppengrößen sind ausgenommen |
| `model_run.py` | Modellpfad: Prompt aus Metadaten und Belegstellen (kein Gold), eine Antwort je Record, replaybare `answers.jsonl`, Kosten je Record, Auswertung gegen Gold |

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

### Phase 6 — Benchmark (Auftrag §16, §18) — A/B und Modellpfad gemessen

`evaluation.py`: Port der Zellmetriken, Selbsttest gegen 2 027/511/746,
Varianten A–E, Regel-Sweep, Pflichtmetriken (TP/FP/FN, Precision/Recall/F1,
Coverage, Evidenzabdeckung, Fehlerklassen, Tokens/Zeit je Record,
Feld-/Armgenauigkeit), dokumentweiser Hash-Split mit Holdout-Wächter.

| Variante | Status |
|---|---|
| A v2 | gemessen, reproduziert exakt |
| B v2 + harter v3-Filter | gemessen: 0,7655 End-to-End, 0,7826 Conditional |
| C/D/E | **E gemessen** auf 40 Dev-Records mit GLM 5.3: 0,5314 End-to-End, 0,6215 Conditional, Evidenzabdeckung 1,0. C und D sind Teilmengen davon und nicht separat ausgewiesen |

### Phase 7 — Abschluss (Auftrag §23) — erledigt

Dokumentation: `PHASE0_AUDIT.md`, `IMPLEMENTIERUNGSPLAN.md`, `BENCHMARK.md`,
Eintrag in `IMPLEMENTATION_LOG.md`. Grenzen und offene Punkte stehen unten.

## 2. Komponenten und Tests

| Testmodul | Inhalt |
|---|---|
| `test_harness_v3_parsing.py` | Ingestion/Hash/Identität, zweizeilige Köpfe, Fußnoten, `row_group`, Fortsetzungstabellen, Prosa-Referenz ≠ Tabelle, JATS, Evidenz-IDs/Positionen/Hashes, lexikalische Determinismus |
| `test_harness_v3_extraction.py` | Mean/SD je Arm, Gruppengröße, binär = Ereigniszahl, `NOT_FOUND` statt `null`, Statistik-Erkennung, Einheitenregel, Goldfreiheit der Anfragen, eindeutige `candidate_id`s über Tabellengrenzen, Verifikation (wörtlich, falscher Arm, Baseline-Zeile, SD/SE-Widerspruch), Crossover, Mehrarm, `NullCandidateExtractor` |
| `test_harness_v3_validation.py` | Regelkatalog, Regelsätze, EVT/NEG/IQR/Dublette/Prozent, Konfliktfälle, Graph, Budgets, Fehlerkette, Vorschläge |
| `test_harness_v3_evaluation.py` | Zellmetriken-Semantik, falscher Arm, Variante A/B mit Filterkosten, Conditional-Grundmenge, C–E als `requires_run`, Selbsttest-Abbruch, Split/Determinismus/Holdout, Evidenz-/Kosten-/Attributmetriken, **v2-Referenzbilanz** |
| `test_harness_v3_pipeline.py` | Ende-zu-Ende ohne Modell, Baseline-Zeile nicht als `FOUND`, Regel entfernt Zelle, Graph gültig, Budget, Checkpoint (idempotent + Fingerabdruck), kein Überschreiben, Goldlücken, echter Korpus (3 Records) |
| `test_harness_v3_endpoints.py` | Endpunktprüfung (falsche Tabelle, passende Tabelle, Richtung, Akronym, Baseline, abschaltbar), Replay-Extraktor, Modellvorrang je Feld, Prosa-Armnachweis, Zellwahl im Prompt, Split-Auswahl |
| `test_harness_v3_arm_swap.py` | Armplatzprüfung: Prosa-Klammer, Aufzählung, Tabellenkopf, zweiter/dritter Arm, Widerspruch Prosa/Tabelle, fehlende Bindung, kurzes Kürzel bindet nicht, gleiches Schild für beide Arme, abschaltbar, Pipeline |
| `test_harness_v3_percent_mean.py` | Prozentprüfung: Einzelwert und Aufzählung gebunden, Mittelwertkennzeichnung als Gegenbeleg, Streuung in Klammern, andere Größenart, Verwerfen, echter Mittelwert, abschaltbar, Pipeline |
| `test_harness_v3_baseline.py` | Baselineprüfung: Alterszeile mit Gruppenschild als `row_label`, Endpunktzeile derselben Tabelle, Baseline-Eigenschaft als Endpunkt, fehlender Endpunkt/Zeilenschild, abschaltbar, Pipeline |

Stand: **134 Tests grün** (`python -m pytest research_agent/tests/test_harness_v3_*.py -q`),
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
| alle Komponenten separat testbar | **erfüllt** (9 Testmodule, je Stufe ein Modul) |
| jede Zelle auf Evidenz zurückführbar oder explizit unzureichend | **erfüllt im v3-Ausgabepfad** (`FOUND` nur mit `evidence_ids`, sonst `INSUFFICIENT_EVIDENCE`/`NOT_FOUND`) |
| Feld-/Arm-/Zeitpunktzuordnung systematisch geprüft | **erfüllt** deterministisch; der Modellprüfer ist als Protokoll vorgesehen, nicht aufgerufen |
| Parserkonflikte nachvollziehbar gespeichert | **erfüllt** (`conflicts.py`, Ursachen dokumentiert) |
| Gold und Matchingregeln unverändert | **erfüllt** (Port + Selbsttest, keine Goldschreibung) |
| Regressionstests bestehen; Benchmarks reproduzierbar | **erfüllt** für die neuen Suiten; ein voller Suite-Lauf steht aus (siehe unten) |
| Kosten und Laufzeiten dokumentiert | **erfüllt** (3 100 Tokens/Record, 21,78 s/Record im v2-Lauf) |
| nicht implementierte Anforderungen transparent | **erfüllt** (§4 unten) |
| **F1 > 0,90** | **nicht erreicht und nicht behauptet.** Gemessen: 0,7655 mit dem harten Filter (699 Records), 0,5789 im Modellpfad mit Armplatz-, Prozent-, Baseline- und Endpunktprüfung (40 Dev-Records, GLM 5.3; ohne Baselineprüfung 0,5670, ohne Prozentprüfung 0,5641, ohne Armplatzprüfung 0,5314). Holdout (125 Records, einmalig): 0,5066 mit allen Prüfungen, 0,5130 ohne Prüfungen. |

## 4. Offene Punkte und Grenzen

1. **Modelllauf ist erfolgt, aber schmal.** 40 Dev-Records, alle aus
   `yun2024`, GLM 5.3: F1 0,5789 mit Armplatz-, Prozent-, Baseline- und
   Endpunktprüfung (ohne Baselineprüfung 0,5670, ohne Prozentprüfung 0,5641,
   ohne Armplatzprüfung 0,5314; v2 auf denselben Records: 0,6250),
   Evidenzabdeckung 1,0, 2 422 Tokens und 0,83 s je Record. v3 ist präziser
   (0,9483 gegen 0,6944), aber unvollständiger (Recall 0,4167 gegen 0,5682).
   Der Holdout ist inzwischen einmalig gemessen (Punkt 12); offen bleiben
   Ablationen und andere Datensätze.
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
6. **Kein voller Suite-Lauf in dieser Sitzung.** Die neuen Suiten (126 Tests)
   und die betroffenen Nachbarpfade wurden ausgeführt; die gesamte Suite des
   Repos (rund 1 900 Tests, ca. 10 Minuten) ist als Regressionslauf vor dem
   nächsten Netzlauf einzuplanen.
7. **Zeitpunktgenauigkeit bleibt ungemessen**, weil die v2-Zeilen keinen
   Zeitpunkt je Zelle tragen; v3 erhebt ihn, der Vergleich fehlt.
8. **Endpunktprüfung ist umgesetzt und belegt.** `endpoints.py` prüft je
   Belegstelle gegen Caption, Zeilenschild und Kopf (Fachbegriffe, Richtung,
   Akronym). `yun2024:3` liefert ohne Prüfung `comparator_standard_deviation =
   27.4` aus der Diarrhoe-Tabelle als `FOUND`, mit Prüfung ist der Kandidat
   `REJECTED`. Auf den 40 Dev-Records ist der F1-Effekt null, weil das Modell
   dort keine Zelle aus einer falschen Tabelle nannte; der Tabellenpfad
   verliert 392 Fremdendpunkt-Kandidaten. Offen: Zeitpunktprüfung und
   Ablationsmessung.
9. **Armplatzprüfung ist umgesetzt und gemessen.** `arm_swap.py` bindet jede
   Gruppengröße im Dokument an einen Arm (Tabellenkopf, Prosa-Klammer,
   Aufzählung) und verwirft eine Zahl, die beim anderen oder einem dritten Arm
   steht. Gemessen offline über die gespeicherten R2-Antworten: 8 Verwerfungen,
   alle FP, kein TP verloren, F1 0,5314 → 0,5528. Grenze: bei 31 von 52
   Gruppengrößen-Zellen bindet das Dokument keinen Arm — dort urteilt die
   Prüfung nicht (bewusst stumm statt falsch verwerfen).
10. **Prozentwertprüfung ist umgesetzt und gemessen.** `percent_mean.py`
    verwirft einen Wert in einem Mittelfeld, der im Beleg an ein Prozentzeichen
    gebunden ist ("54 %" oder "29, 24, and 54 %"), solange das Umfeld ihn
    nicht als Mittelwert ausweist. Gemessen offline: 5 Verwerfungen, alle FP,
    kein TP verloren, F1 0,5528 → 0,5670, Precision 0,8209 → 0,8871.
    Grenze: die Prüfung greift nur bei belegter Prozentbindung; ein Prozentwert
    aus einem Spaltenkopf allein bleibt unbeanstandet.
11. **Baselineprüfung ist umgesetzt und gemessen.** `baseline_row.py` verwirft
    einen Mittelwert oder eine Streuung aus einer Zeile, die eine
    Baseline-Eigenschaft beschreibt (Alter, Geschlecht, BMI usw.), wenn ein
    anderer Endpunkt gefragt ist. Sie liest das echte Zeilenschild aus der
    Tabelle — die Zelle selbst trägt oft nur das Gruppenschild. Gemessen
    offline: 22 Verwerfungen, davon 4 FP (die vier Alterszellen 49,05/10,62 aus
    `yun2024:113`/`115`), kein TP verloren, F1 0,5670 → 0,5789, Precision
    0,8871 → 0,9483. Die übrigen 18 Verwerfungen sind Tabellenkandidaten, die
    ohnehin keinen `FOUND`-Platz gewonnen hätten (Geschlechtszeilen „Men"/
    „Women" aus PMC4996097, Dubletten aus PMC4319071). Grenze: ist die
    Baseline-Eigenschaft selbst der gefragte Endpunkt ("Age") oder fehlt der
    Endpunkt in der Frage, urteilt die Prüfung nicht. Synonyme Schreibweisen
    gelten als derselbe Endpunkt ("BMI" ↔ "Body mass index", "Sex" ↔
    "Gender"). Auf dem Holdout: +1 TP, −5 FP, kein Goldwert verloren
    (Zellmengenvergleich E gegen E3).
12. **Holdout ist einmalig gemessen.** 125 Records (dokumentbasierter Split,
    kein Dokument aus Dev/Validation), GLM 5.3, `low`, 125/125 `ok`, 295 767
    Prompt- und 21 527 Antwort-Tokens, 154 s. F1 0,5066 mit allen Prüfungen,
    0,5130 ohne Prüfungen. Der erste Versuch traf HTTP 503 (Modellgruppe nicht
    verfügbar); nach 150 s lief ein Proberecord, der Rest folgte. Die
    Prüfkette spart 8 FP und kostet 6 TP; isoliert kostet die Armplatzprüfung
    7 TP (6 Records, `comparator_group_size` 459/425/25) und spart keinen FP —
    größter Hebel für die nächste Runde. Nach der Messung wurde nichts
    nachjustiert.
13. **Doppelte `candidate_id`s sind ungeklärt.** Auf 125 Holdout-Records
    tragen 407 Kandidaten eine bereits vergebene ID; `FOUND` bleibt korrekt,
    aber Kandidaten- und Verwerfungszählungen sind mehrdeutig. Vor der
    nächsten Messung prüfen.
