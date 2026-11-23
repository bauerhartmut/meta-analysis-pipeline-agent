# STUFE 0 – Vorbedingungen und Reproduzierbarkeit

Stand: 23.11.2026 · Ausgangscommit Auftrag: `db69784` · geprüfter HEAD: `a60cfb6` · Remote: `origin/master` = `83fbfe1`

Kein Modellaufruf, kein Netzzugang ausser `git fetch origin`. Gold, Matching, Metriken, Splits, V2, V3, Validation und Holdout nur lesend verwendet.

## 0. Ergebnis

- Divergenz verifiziert: lokale Historie 877 voraus / 1 zurück, `merge-base` leer, kein gemeinsamer Vorfahr. Remote-Commit `83fbfe1` ist ein reiner Public-Export (9 Dateien, kein Harness-Code, keine Daten).
- Arbeitsverzeichnis nicht sauber: 7 geänderte, 32 untracked Pfade (Details unten). Deshalb kein Experimentbranch erstellt, keine Codeänderung, keine Integration (kein Merge/Rebase/Reset/Cherry-Pick/Push).
- Kritischer Befund Überlappung: Dev-40 enthält 39 von 40 Records mit `split=test` in `yun699_volltext_v2.jsonl`; 15 von 40 Record-IDs liegen zugleich in `yun_test186.jsonl`. Dev-40 ist faktisch ein Test-Slice, kein Dev-Set.
- Eingefrorenes Protokoll: `docs/harness_v4/stufe0_experiment_config_v1.json`. Jede Parameteränderung erfordert eine neue Experimentversion.
- Entscheidung: Stufe 0 mit Auflagen bestanden. Stufe 1 nur read-only und nur auf der bereinigten Menge (25 Records). Parallel ist zu klären, ob das Primärziel „Dev-40“ haltbar ist oder durch ein echtes Dev-Set ersetzt werden muss.

## 1. Modellaufruf-Policy (1.1)

Eingehalten. Es gab in dieser Stufe:

- keine neuen API-Aufrufe, keine Inferenz, keine Downloads, keinen Providerwechsel,
- nur vorhandene V2-Ausgaben (`predictions_nachzug_20261122.jsonl`), V3-Ausgaben (`model_run_dev40b_20261122/answers.jsonl`), B6-Artefakte (`data/harness_v4/phaseB_b6g_dev379`, `phaseB_erstursache_vergleich`) und lokale Volltexte,
- nur offline lesende Python-Einzeiler und `git`-Befehle.

## 2. Repository-Divergenz (1.2)

Ausgeführte Befehle gemäss Auftrag, Ergebnisse:

- `git rev-parse HEAD` = `a60cfb6...` (Betreff: Projektstand auf Erstursachenanalyse und Systemvergleich bringen). `db69784` ist lokal vorhanden und direkter Vorfahr von `a60cfb6` (ein Commit Abstand).
- `git branch --show-current` = `master`.
- `git fetch origin` = erfolgreich, keine Fehler.
- `git rev-parse origin/master` = `83fbfe1b0da22f432cff19a151f058a98e6b1e14`.
- `git merge-base HEAD origin/master` = leer (keine Ausgabe, kein gemeinsamer Vorfahr im flachen Klon).
- `git rev-list --left-right --count HEAD...origin/master` = `877 1`.
- `git show --stat --summary 83fbfe1` = 9 Dateien: `.githooks/pre-push`, Workflow Sperrbegriff-Scan, `ARCHITEKTUR.md`, `LICENSE`, `README.md`, drei Benchmark-Markdowns, `scripts/pruefe_sperrbegriffe.py`. Kein Harness-Code, keine Records, keine Läufe.
- Zusatz: `origin/sprint48` existiert, wurde nicht angefasst.

Betroffene Bereiche lokal seit Divergenz: Harness v4 (`docs/harness_v4`, `data/harness_v4`, `scripts/v4_*`, `research_agent/harness_v4`), Harness v3 (`data/harness_v3`), Benchmark-Analysen (`public_benchmark/extended_benchmark/analysis`, `iterativ/ergebnisse`). Relevante Harness-Änderungen auf `origin/master`: keine.

Schluss: Historien sind unabhängig divergiert (lokale Entwicklung vs. Public-Export). Keine automatische Integration ausgeführt. Richtlinie bleibt: kein Push als fast-forward möglich, Force-Push ausgeschlossen.

Arbeitsstand (unsauber):

- Geändert (7): `data/bench/sol/search_crossref.json`, `data/bench/sol/search_europepmc.json`, `public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/konsistenzfilter_20261121.json/.md`, `public_benchmark/extended_benchmark/iterativ/ergebnisse/p5_positivkontrolle_20261118.json/.md`, `.../sprint48_bewertungsvalidierung_20261118.md`.
- Untracked (32): u. a. `data/bench/fixt/`, vier `data/reviews/*`-Ordner, `data/test_runs/`, `export_clean_20261117_dateien.txt`, 17 Dateien unter `export_clean_20261117_review/`, `public_benchmark/.../abschluss_status.txt`, Table-Decomposition-Artefakte (`dev_outcome_matching_20261118.*`, `dev_pruefung_20261118.md`, `offline_dev_fokus_20261118/`).

Konsequenz: kein neuer Branch erstellt. Branch-Erstellung erfolgt erst nach Bereinigung des Arbeitsverzeichnisses auf einem sauberen HEAD.

## 3. Überlappung Dev-40 mit `yun_test186` (1.3)

Methode: nur Metadaten (`record_id`, `document.id`, `document.split`), keine Goldwerte oder Evaluationsergebnisse des Testbestands ausgewertet.

- Dev-40-Definition: 40 Record-IDs aus `data/harness_v3/model_run_dev40b_20261122/answers.jsonl` (V3 dev40b, Modell `gwdg/glm-5.3`).
- Vollständige Liste: yun2024:1, 100, 110, 111, 112, 113, 114, 115, 116, 117, 118, 119, 121, 122, 123, 124, 125, 126, 127, 128, 129, 130, 137, 138, 139, 140, 141, 142, 143, 144, 145, 146, 147, 148, 149, 150, 151, 167, 168, 169.
- Split-Lage in `yun699_volltext_v2.jsonl`: 1-mal `dev` (yun2024:1), 39-mal `test`.
- Record-Überlappung mit `yun_test186.jsonl` (186 Records, alle `split=test`): 15 IDs: yun2024:110, 111, 114, 115, 116, 117, 118, 119, 137, 149, 150, 151, 167, 168, 169.
- Dokument-Überlappung (kanonische `document.id`): 5 PMC-IDs in beiden Mengen: PMC4319071, PMC4323894, PMC4709985, PMC4996097, PMC5079604.
- DOI/PMID/Titel/Hashes: In beiden Record-Dateien existieren keine DOI-, PMID-, Titel- oder Hash-Felder (nur `document`: `id`, `kind`, `path`, `split`, `text_chars`; `provenance`: `source_file`, `source_id`, `dataset_version`). Ein Abgleich darüber war mit den vorhandenen Artefakten nicht möglich; dokumentiert als Lücke, nicht als Freibrief.

Regelanwendung:

- Die 15 überlappenden Records werden für alle Systeme identisch aus dem Dev-40-Evaluationsset ausgeschlossen.
- Bereinigte Menge: 25 Records (yun2024:1, 100, 112, 113, 121, 122, 123, 124, 125, 126, 127, 128, 129, 130, 138, 139, 140, 141, 142, 143, 144, 145, 146, 147, 148).
- Neue Dokument- und Zellzahl der bereinigten Menge: wird in Stufe 1 aus derselben Gold- und Matching-Version neu dokumentiert; es wird keine alte 40er-Zahl fortgeschrieben.
- Einschränkung: Auch die bereinigten 25 enthalten 24 Records mit `split=test`. Das bereinigte Set ist daher weiterhin kein echtes Dev-Set. Jede Aussage „Überlegenheit auf Dev-40“ ist bis zur Klärung unzulässig; zulässig ist nur „Beobachtung auf der bereinigten 25er-Teilmenge“.

## 4. Evaluationsprotokoll vorab eingefroren (1.4)

Datei: `docs/harness_v4/stufe0_experiment_config_v1.json` (Version `stufe0-v1`).

- Evaluationsset: bereinigte 25 Records (Liste in der JSON), plus Referenz auf die vollen 40 nur zur Nachvollziehbarkeit.
- Kanonische Dokument-IDs: werden in Stufe 1 aus `yun699_volltext_v2.jsonl` übernommen und in der JSON ergänzt, ohne die Record-Liste zu ändern (Ergänzung = neue Version `stufe0-v2`).
- Goldversion: `annotated_rct_dataset.json`, `dataset_version` `1bc768d4d098c727c9866eeff909297c38a3e84c` (aus `provenance` der Records).
- Matchingversion: Zellregel Feld inklusive Arm plus Wert, Toleranz `1e-6` (`research_agent/harness_v3/evaluation.py`, `TOLERANCE = 1e-6`); B6-/V4-Kette Stand B6g.
- Metrikversion: TP/FP/FN plus Precision/Recall/F1 wie in `phaseB_erstursache_vergleich` (V2 75/33/57, 0,6944/0,5682/0,6250; V3 55/3/77; B6 10/6/122).
- Systemversionen: V2 = `predictions_nachzug_20261122.jsonl`; V3 = `model_run_dev40b_20261122` (`gwdg/glm-5.3`, Temperatur 0,0, max_tokens 2000, reasoning low, alle Prüfungen an); B6 = `phaseB_b6g_dev379`-Kette (B6 mit n/N-Arm aus Caption/Kopfzeile).
- Confidence-/Enthaltungsregel: höchstens eine finale Ausgabe je Zielfeld; ohne ausreichend belegbare Entscheidung keine Ausgabe (FN, kein zusätzlicher FP durch interne Alternativen).
- Resampling: Dokument-Bootstrap, mindestens 10.000 Replikate, Resampling ganzer Dokumente, identische gezogene Dokumente für alle Systeme, gepaarte Differenz von F1 und Precision, 95-%-KI.
- Tests: dokumentbasierter Permutationstest (p < 0,05 erforderlich) plus exakter McNemar auf Zellebene (nur berichtend, nicht allein entscheidungsrelevant wegen Dokumentgruppierung).
- Dokumentgruppierte Kreuzvalidierung: Leave-one-document-out, alle Records eines Dokuments im selben Fold; Kalibrierung nur innerhalb Trainingsdokumente; Kennzahlen nur aus Out-of-fold-Vorhersagen. Deterministische Regeln ohne Gewichte: keine Kalibrierung.

## 5. Statistik und Mindestabnahme (1.5)

Referenz V2 auf Dev-40 (40 Records, 132 Goldzellen): 75 TP, 33 FP, 57 FN, Precision 0,6944, Recall 0,5682, F1 0,6250.

Für jeden neuen Kandidaten werden künftig ausgewiesen: Zellgewinne vs. V2, Zellverluste vs. V2, Netto (`Gewinne - Verluste`), TP/FP/FN, Precision/Recall/F1, Ergebnisse pro Dokument und Feldgruppe. Jeder verlorene V2-Treffer mit Record, Goldzelle, Dokumentbeleg und Fehlerursache; begründete Verluste bleiben Verluste.

Erfolgsschwelle (alle Bedingungen zugleich): mindestens 8 Netto-Zellgewinne vs. V2 und vs. stärkstem Vergleichssystem, mindestens +0,05 F1 vs. stärkstem System, Precision höchstens 0,02 unter V2, 95-%-KI der gepaarten F1-Differenz mit unterer Grenze über 0, Permutationstest p < 0,05. McNemar nur ergänzend. Bei zu wenigen unabhängigen Dokumenten: Ergebnis als statistisch unsicher ausweisen. Nicht signifikant heisst nicht nachgewiesen.

## 6. Reproduktion

```bash
git status --short
git rev-parse HEAD
git branch --show-current
git remote -v
git fetch origin
git rev-parse origin/master
git merge-base HEAD origin/master
git rev-list --left-right --count HEAD...origin/master
git log --left-right --graph --oneline --decorate HEAD...origin/master
git show --stat --summary 83fbfe1
PYTHONIOENCODING=utf-8 .venv/bin/python scripts/v4_phaseB_erstursache_vergleich.py
```

Artefakte: diese Datei, `docs/harness_v4/stufe0_experiment_config_v1.json`, Quellen unter `data/harness_v4/phaseB_erstursache_vergleich/` und `data/harness_v3/model_*dev40b_20261122/`.

## 7. Bekannte Einschränkungen und Go/No-Go

- Arbeitsverzeichnis unsauber: keine Codeänderung, kein Branch, keine Integration bis zur Bereinigung.
- Dev-40-Ziel ungültig in der jetzigen Form: 39/40 sind Test-Records, 15/40 liegen im eingefrorenen `yun_test186`. Die 40er-Kennzahlen (V2-F1 0,6250 etc.) dürfen nicht als Dev-Baseline für Abnahmen verwendet werden.
- DOI/PMID/Titel/Hash-Abgleich nicht möglich (Felder fehlen in den Record-Dateien).
- Kanal `origin/sprint48` ungeprüft.
- Go für Stufe 1 nur als reine read-only Fehlerdiagnose auf der bereinigten 25er-Menge mit identischem Ausschluss für alle Systeme. Go für Architekturarbeit (Stufe 3) erst nach Stufe-1-Go (mindestens 6 von 20 strukturellen V2-exklusiven Fällen, drei Dokumente, wiederholbares Muster) und Stufe-2-Hybrid. Jede Abweichung vom eingefrorenen Protokoll erfordert eine neue Experimentversion.
