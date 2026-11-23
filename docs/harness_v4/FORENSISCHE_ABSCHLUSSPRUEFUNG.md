# Forensische Abschlussprüfung Harness V4 (offline, ohne neue Läufe)

Stand: 23.11.2026 · HEAD: `1f6c5ad` (lokal, Push blockiert) · Ausgangsstand: `db69784`
Regeln dieses Auftrags: keine Modellaufrufe, keine externen API-Aufrufe, keine Gold-/Matching-/Metrikänderungen, keine geschützten Dateiänderungen, keine Commits/Rebase/Merge/Push, keine Hook-Umgehung, nur vorhandene Artefakte.

Zentrale Frage: Ist F1 = 0,7597 valide, reproduzierbar und fair gegenüber V2/V3 — und was blockiert eine belastbare Schlussfolgerung?

## 0. Zusammenfassung

- F1 = 0,7597 (49/4/27 auf 76 Goldzellen) ist rechnerisch konsistent (49+27=76, 49/53=0,9245, 49/76=0,6447), aber nur als berichteter Filterpipeline-Wert belegt. Das erzeugende Skript ist nicht committet. Roh nachgerechnet ohne die 4 V3-Prüfungen ergibt neu 51/7/25 (F1 0,7612), V3roh 49/7/27 (F1 0,7424). Nur V2roh = berichtet (55/15/21, F1 0,7534) wurde exakt reproduziert.
- Der Vergleich liegt auf denselben 25 Records und denselben 76 Goldzellen mit derselben Toleranz (1e-6), ist aber kein fairer Systemvergleich: anderer Promptpfad (V2 32k per-cell vs. V3/neu 2k Evidence), Filter nur auf einer Seite, 6/25 Rohantwort-Drift trotz unverändertem Prompt, 24/25 Testrecords, 7 Dokumente mit Klumpung (9/25 aus PMC4880652).
- Stufe-1-No-Go ist für die 15 untersuchten Fälle gedeckt, nicht aber als Nichtexistenz-Aussage: 17/32 Ursprungsfälle (ausgeschlossene test186-Records) wurden nie diagnostiziert.
- Statistik (Bootstrap/Permutation/McNemar/LODO) ist vorgesehen, aber für diesen Vergleich weder implementiert noch ausgeführt. Eine Nachholung auf diesen 7 Dokumenten wäre ungültig.
- 205 Tests sind grün, prüfen aber keine Split-Leaks, Vergleichsmengen-Identität oder Seed-Reproduzierbarkeit.
- Git: 885 1, kein Merge-Base-Inhalt, Historien unabhängig; Push scheitert an vorbestehenden Dateien (25 Dateien/449 Zeilen), nicht an dieser Prüfung.
- Entscheidung: **NO-GO** für V4-Architektur auf dieser Evidenz; jede Überlegenheitsbehauptung ist zusätzlich **EVALUATION BLOCKIERT** (siehe §7).

## 1. Untersuchung A — Stufe 1 (15 statt 32)

### 1.1 Warum 15 statt 32
- Die Quote 20/10/2 (32 Fälle) stammt aus der 40er-Bilanz (`scripts/v4_phaseB_erstursache_vergleich.py`, Stufe 0 §5: V2 75/33/57 auf 132 Goldzellen). Quelle: `docs/harness_v4/STUFE0_VORBEDINGUNGEN.md` §3, `STUFE1_DIAGNOSE_DEV40.md` §1.
- Stufe 0 schloss 15 Records aus (alle in `yun_test186`): yun2024:110, 111, 114–119, 137, 149–151, 167–169. Offline verifiziert: `dev40∩test186` = exakt diese 15, `dev40∩25` = 25, `25∩test186` = 0. Befehl: Records aus `yun699_volltext_v2.jsonl`, `yun_test186.jsonl`, `model_run_dev40b_20261122/answers.jsonl`, `modellversuch_records_25.jsonl` (siehe `DATASET_OVERLAP_AUDIT.csv`).
- Stufe 1 §1/§7: In den ausgeschlossenen 15 Records lagen 14 V2-exklusive + 3 V2&B6-Fälle. Verblieben: 6/7/2 = 15. Das ist kein Auswahlfehler im engeren Sinn (identischer Ausschluss für alle Systeme), aber eine systematische Verarmung: Die ausgeschlossenen Fälle sind ununtersucht.

### 1.2 Bedeutung 6/7/2 und Abdeckung
- 6 V2-exklusiv = (T,F,F): nur V2 korrekt. 7 V2&B6 = 5 triple (T,T,T) + 2 (T,F,T, V3 falsch). 2 V3-exklusiv = (F,T,F). Quelle: `stufe1_diagnose_25.json` (15 Einträge), `STUFE1_DIAGNOSE_DEV40.md` §3–§5.
- Abgedeckt: 6/20 V2-exklusiven, ca. 7/10 gemeinsamen, 2/2 V3-exklusiven — jeweils nur innerhalb der 25er-Menge. Die vorgesehenen 20/10/2 wurden auf den 25 nicht und auf den 40 nicht mit dieser Methode untersucht.

### 1.3 Falltabelle (alle 15, aus `stufe1_diagnose_25.json`)

| # | Record | Feld | Gruppe | Dok | Ursache primär/sekundär | Beleg | Diagnose-Sicherheit |
|---|---|---|---|---|---|---|---|
| 1 | yun2024:123 | intervention_events 83.0 | V2-exkl | PMC4486927 | C/A | Tab.2 ETVR 83/94 | mittel: ETVR-Mapping plausibel, A-Anteil (Zeile/Kopf) eingeräumt |
| 2 | yun2024:123 | comparator_events 75.0 | V2-exkl | PMC4486927 | C/A | Tab.2 ETVR 75/93 | mittel: wie 1 |
| 3 | yun2024:124 | intervention_group_size 19.0 | V2-exkl | PMC4486927 | B/C | Tab.3 BMI>30 Nenner 19 | mittel: Populationsmapping plausibel, kein Zweitannotator |
| 4 | yun2024:124 | intervention_events 10.0 | V2-exkl | PMC4486927 | B/C | Tab.3 10/19 | mittel: zusätzlich Arm-Mehrdeutigkeit |
| 5 | yun2024:124 | comparator_group_size 12.0 | V2-exkl | PMC4486927 | B/C | Tab.3 Nenner 12 | mittel: wie 4 |
| 6 | yun2024:124 | comparator_events 6.0 | V2-exkl | PMC4486927 | B/C | Tab.3 6/12 | mittel: wie 4 |
| 7 | yun2024:100 | intervention_group_size 40.0 | V2&B6 (V3 f) | PMC4183415 | A/– | Tab.6/Tab.4-Kopf 40/37 | hoch: saubere Tabelle, B6 korrekt |
| 8 | yun2024:100 | intervention_mean 68.3 | triple | PMC4183415 | A/– | Tab.6 | hoch |
| 9 | yun2024:100 | intervention_sd 23.4 | triple | PMC4183415 | A/– | Tab.6 | hoch |
| 10 | yun2024:100 | comparator_group_size 37.0 | V2&B6 (V3 f) | PMC4183415 | A/– | Tab.6/Tab.4-Kopf | hoch |
| 11 | yun2024:100 | comparator_mean 69.8 | triple | PMC4183415 | A/– | Tab.6 | hoch |
| 12 | yun2024:100 | comparator_sd 20.9 | triple | PMC4183415 | A/– | Tab.6 | hoch |
| 13 | yun2024:112 | comparator_group_size 434.0 | triple | PMC4319071 | A/– | Tab.1-Kopf/Methods | hoch |
| 14 | yun2024:130 | intervention_group_size 49.0 | V3-exkl | PMC4493951 | B/A | Fließtext 50/49/50 + Tab.1 | mittel: H1/H2-Alias plausibel |
| 15 | yun2024:130 | comparator_group_size 50.0 | V3-exkl | PMC4493951 | B/A | wie 14 | mittel: drei gleiche Zahlen, Disambiguierung |

### 1.4 Strukturell-Frage
- Belegt: „Kein strukturelles Muster unter den 6 untersuchten V2-exklusiven gefunden" (0/6 primär A, 6/6 ein Dokument). Quelle: Stufe-1-Entscheidung und Falltabelle oben.
- Nicht belegt: „Es gibt kein strukturelles Muster." Dagegen: (a) 17 Ursprungsfälle nie diagnostiziert; (b) 6/6 in einem Dokument — keine Generalisierbarkeit; (c) alle 6 tragen sekundär A- oder B-Anteile, Kategorien ohne Zweitannotator. Die Stufe-1-Formulierung („0/6 primär strukturell, 1 Dokument statt 3") stützt ein No-Go für Stufe 3, nicht eine Nichtexistenz.

## 2. Untersuchung B — Datensätze und Splits

### 2.1 Was split bedeutet
- `split` ist ein Feld je Record in `yun699_volltext_v2.jsonl` (`document.split` ∈ {dev, test}) und in `yun_test186.jsonl` (alle test). Es ist eine Datensatzmarkierung, kein Ausführungs-Schutz: Code, der Records lädt, kann jede Markierung lesen. Quelle: gezählte Felder (Befehl in §1.1).

### 2.2 Mengen (offline gezählt, IDs in `DATASET_OVERLAP_AUDIT.csv`)
- yun699: 699 Records. Dev40: 40 Records (39 test + 1 dev [yun2024:1]). yun_test186: 186 Records (alle test). 25er: 25 Records (24 test + 1 dev [yun2024:1]).
- Überschneidung: Dev40∩test186 = 15 (Liste §1.1); Dev40∩25 = 25; 25∩test186 = 0. Dokumente 25er: 7 (PMC4880652×9, PMC4493951×6, PMC4486927×4, PMC4319071×2, PMC4830045×2, PMC57750×1, PMC4183415×1). Dev40: 11 Dokumente. test186: 51 Dokumente.
- Mehrfachvertretung: 25 Records sind nicht unabhängig — 9 aus einem Dokument, 6 aus einem weiteren. Unabhängige Einheit ist das Dokument (n=7), nicht der Record (n=25).

### 2.3 Verwendung und Kontamination
- Entwicklung/Auswahl: V3 dev40b lief auf Dev40 (39 Testrecords). Die 25er-Auswahl (Ausschluss der 15 test186-Records) nutzte Record-IDs, kein Gold — aber dieselben Testrecords. Der neue Lauf evaluiert auf 24 Testrecords. Das ist faktisch Testnutzung zur Bewertung, keine Holdout-Prüfung. Der Bericht markiert dies korrekt als diagnostisch/kontaminationsnah (`STUFE0` §3, `NEGATIVBEFUND` §4–5).
- Ob V2/V3 diese Testrecords früher zur Entwicklung nutzten, ist aus den Artefakten nicht rekonstruierbar (keine Trainings-/Entwicklungslogs). Annahme der Unberührtheit unzulässig (O-B3).

## 3. Untersuchung C — Modellvergleich

### 3.1 Woran F1 = 0,7597 hängt
- 25 Records, 76 numerische Goldzellen (offline gezählt: 76/76; pro Record siehe Forensik-Log). Matching: (field, arm) + Wert, TOLERANCE = 1e-6 (`research_agent/harness_v3/evaluation.py:43`, `score_cells`). 49 TP + 27 FN = 76; 49/(49+4) = 0,9245; 49/76 = 0,6447; F1 0,7597. Datei: `data/harness_v3/model_eval_25_20261123.json`.
- Alle drei Systeme auf denselben 25 Records und denselben 76 Goldzellen, dieselbe Toleranz — auf dieser Ebene identisch. Enthaltung: höchstens eine Ausgabe je Feld, sonst FN (`stufe0` §4). Dokument- vs. Record-Aggregation: berichtet nur global + Falllisten, keine Dokument-Tabelle.

### 3.2 Nachrechnung (Befehl offline, ohne neue Läufe)
- V2roh via `score_cells` + `merge_predictions` auf `predictions_nachzug_20261122.jsonl`: 55/15/21, F1 0,753425 — exakt wie berichtet. Status: BESTÄTIGT.
- V3roh/NEUroh via minimaler Antwort-zu-Prediction-Konvertierung (raw_value→value, Arm abgeleitet) ohne die 4 Prüfungen: V3roh 49/7/27 (F1 0,7424), NEUroh 51/7/25 (F1 0,7612) — beide ungleich den berichteten Filterwerten (49/2/27 bzw. 49/4/27). Status: Filterwirkung nachgewiesen, berichtete Werte NICHT unabhängig reproduziert, weil das Filter-/Replay-Skript nicht committet ist (O-C2). Datei: `MODEL_COMPARISON_RECONSTRUCTED.csv`.
- Paarvergleich berichtet: neu vs. V2 −6 (8 Verluste einzeln gelistet, 2 Gewinne nicht), neu vs. V3 0/0. Die 8 Verluste sind plausibel (6 V2-exklusive + 40/37 aus yun2024:100), aber Gewinne, FPs und Enthaltungswechsel fehlen als Listen (O-C1). Netto 0 vs. V3 kann gegenläufige Bewegungen verdecken — hier roh sogar TP-Differenz 51 vs. 49, nach Filter 49 vs. 49.

### 3.3 Fairness
- Unfair bzw. einschränkend: (a) V2-Pfad `v2_timepoint_cb`/`v6_percell_timepoint`/32k vs. V3/neu SYSTEM_PROMPT+`build_messages`/2k (Beleg: Nachzug-Zeile yun2024:1 vs. `run_meta.json`); (b) 4 Prüfungen nur auf V3/neu-Seite; (c) V3 dev40b vs. neu roh 6/25 abweichend (yun2024:1, 122, 127, 130, 138, 139: timepoint/Evidenz/raw_value, z. B. „86/94 (91.5)" vs. „86") trotz „unverändert" — Seed/Version nicht gepinnt; (d) 24/25 Test, 7 Dokumente. Fazit: gleiche Rechenregel, ungleiche Erzeugungswege. Als Architekturvergleich nicht fair, als Negativbefund (V3-Pfad löst die 6 Fälle nicht) tragfähig.

## 4. Untersuchung D — Statistik

- Vorgesehen: Dokument-Bootstrap ≥10.000 (gekoppelt, F1-/Precision-Differenz, 95-%-KI), Permutationstest p<0,05, McNemar nur berichtend, LODO dokumentenweise (`stufe0_experiment_config_v1.json`, Entscheidungsvorlage, Manifest).
- Implementiert für diesen Vergleich: nichts gefunden. `evaluation.py` enthält kein Bootstrap/Permutation/McNemar/LODO für Zellvergleiche; `scripts/` enthält nur `score_cells`-Nutzung, keine Resampling-Skripte für die 25. Tier1-Bootstrap (`score_tier1.py`, `evaluate_tier1.py`, Tests) gehört zu anderem Korpus.
- Ausgeführt: nichts. Ergebnis: nichts. Korrekt so: Bei 7 Dokumenten und Klumpung wäre jede Nachholung instabil und dürfte nicht als Bestätigung dienen. Status: vorgesehen ≠ implementiert ≠ ausgeführt. Jede Signifikanzbehauptung auf den 25 wäre derzeit ungültig.

## 5. Untersuchung E — Repository

- Lokal: `master`, HEAD `1f6c5ad` (8 Commits seit `db69784`: a60cfb6, c87bab3, 86d1ab8, 3644578, fd03fcf, 4d5ea34, dc24b09, 5273563, 1f6c5ad — Zählung inklusive a60cfb6: 8 nach db69784 bis 5273563 plus Übersicht).
- Remote: `origin/master` = `83fbfe1` (Public-Export, 9 Dateien: Hooks, Workflow, ARCHITEKTUR, LICENSE, README, 3 Benchmark-Markdowns, `pruefe_sperrbegriffe`-Skript; kein Harness-Code/Daten).
- `git merge-base HEAD origin/master` liefert leere Ausgabe (kein gemeinsamer Vorfahr im vorliegenden Klon auffindbar). `git rev-list --left-right --count HEAD...origin/master` = **885 1** (zum Stufe-0-Zeitpunkt 877 1; +8 lokale Commits). Bedeutung: 885 lokal-nur, 1 remote-nur, keine gemeinsame Basis — keine Integration versucht oder möglich ohne History-Rewrite.
- Arbeitskopie: 7 geändert + ca. 35 untracked (u. a. bench-/review-/export-Reste; Details `git status --short`). Keine Harness-Änderung darunter; keine Integration durchgeführt (auftragskonform).
- Push: scheitert am Pre-Push-Hook (`.githooks/pre-push` → `build_export.py --scan`): 25 getrackte Dateien / 449 Zeilen „Alte Forschungsagenda", u. a. `phase2_retrieval_*`, `phaseA_*fehlermatrix*`, `modellversuch_records_25.jsonl` (1 Zeile). Vorbestehende Dateien, nicht diese Prüfung (neue Dateien untracked, vom Scan nicht erfasst). Hook nicht umgangen, keine `--no-verify`-Nutzung.

## 6. Untersuchung F — Tests

- 205 gesammelt und grün (`test_harness_v4_*` 70: candidates 12, document 8, evidence 9, resolution 12, retrieval 9, semantics 20; `test_harness_v3_*` 135: arm_swap 18, baseline 13, endpoints 20, evaluation 14, extraction 22, parsing 11, percent_mean 12, pipeline 10, validation 15). Befehl: `pytest research_agent/tests/test_harness_v4_*.py research_agent/tests/test_harness_v3_*.py -q`.
- Abdeckung: technische Schnittstellen und Regeln (Parser, Kandidaten, Bindung, Evidenzklassen, Konfliktauflösung, Prozent/Mittel, Endpunkte, Pipeline, Metrik-Selbsttest `V2_EXPECTED` 2027/511/746) — ja. Fachliche Extraktionsgüte auf unabhängigen Daten — nein (Fixtures, keine Holdout-Messung). Evaluationskorrektheit (Metrik-Selbsttest) — teilweise. Split-Leak-, Vergleichsmengen-Identitäts- und Seed-Reproduzierbarkeitstests — keine gefunden (grep ohne Treffer).
- 205 grün belegt Stabilität, nicht Validität. Fehler trotz Grün möglich (z. B. falsche Vergleichsmenge, Kontamination, Filterasymmetrie werden von diesen Tests nicht adressiert).

## 7. Abschließende Bewertung

| Kategorie | Urteil | Begründung |
|---|---|---|
| A. Technische Qualität | TEILWEISE BESTÄTIGT | 205 Tests grün, Patch-Prüfung wirksam, V2-Zahlen exakt reproduziert; aber 25er-Auswertungsskript fehlt, Seed/Version ungepinnt, 6/25 Drift. |
| B. Extraktionsqualität | NICHT BESTÄTIGT | Neu F1 0,7597 < V3 0,7717, −6 vs. V2, 0 vs. V3; kein Beleg für Verbesserung. |
| C. Evaluationsqualität | NICHT BESTÄTIGT | 24/25 Test, 7 geklumpte Dokumente, Prompt-/Filter-Asymmetrie, Statistik fehlt, Listen unvollständig. |
| D. Aussagekraft | NICHT BESTÄTIGT (nur Negativbefund) | Belastbar nur: V3-Pfad löst die 6 Fälle nicht; kein strukturelles Muster unter den 15 gefunden. „Es gibt keins" und jede Überlegenheit sind nicht ableitbar. |

Entscheidung: **NO-GO** für V4-Architekturarbeit auf dieser Evidenz. Zugleich ist jede künftige Überlegenheitsbehauptung auf diesen Daten **EVALUATION BLOCKIERT**, bis die Voraussetzungen in `OPEN_ISSUES.md` erfüllt sind (neuer dokumentengetrennter Korpus, identische Mengen, committetes Auswertungsskript mit Zelllisten, Pinning, dokumentenbasierte Statistik). Der negative Befund selbst ist valide und bleibt bestehen.

## 8. Reproduktion (alle offline, keine Läufe)
- `git log --oneline db69784..HEAD`, `git status --short`, `git rev-parse HEAD`, `git rev-parse origin/master`, `git merge-base HEAD origin/master`, `git rev-list --left-right --count HEAD...origin/master`, `git show --stat origin/master`
- Record-Mengen: `yun699_volltext_v2.jsonl`, `yun_test186.jsonl`, `model_run_dev40b_20261122/answers.jsonl`, `modellversuch_records_25.jsonl` (IDs/Splits/Dokumente zählen; Details `DATASET_OVERLAP_AUDIT.csv`)
- Metrik: `research_agent/harness_v3/evaluation.py` (`TOLERANCE`, `score_cells`, `merge_predictions`); Rohrechnung V2 bestätigt, V3/neu nur roh ohne Checks (Differenz belegt Filterwirkung)
- Tests: `pytest research_agent/tests/test_harness_v4_*.py research_agent/tests/test_harness_v3_*.py -q`; `python scripts/pruefe_report_patch.py`
- Statistik-Suche: `bootstrap|permutation|mcnemar|leave-one|LODO` in `research_agent/`, `scripts/`, `docs/harness_v4/` (nur vorgesehen + fremder Tier1-Code, keine 25er-Implementierung)
- Antworten: `data/harness_v4/OPEN_ISSUES.md`, `DATASET_OVERLAP_AUDIT.csv`, `MODEL_COMPARISON_RECONSTRUCTED.csv`, diese Datei.
