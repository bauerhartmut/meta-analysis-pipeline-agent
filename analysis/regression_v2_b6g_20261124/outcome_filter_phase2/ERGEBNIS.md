# Phase 2 – ERGEBNIS (Outcome-Filter Challenger)

HEAD `158a4c8`, Branch `master`. Nur `outcome_filter_phase2/` neu. Offline, deterministisch, kein Modellauf, kein Netz.

## Antworten auf die 10 Fragen

1. Befund reproduziert: ja.
2. Dev-FP entfernt: 18 (261 auf 243), 20 Zellen gestrichen (2 goldlos).
3. Disjunkt-FP entfernt: 26 (Scorer-Basis 250 auf 224; Teil6-Basis 286 auf 260). TP-Basis 941 bestaetigt auf identischen 320 Records.
4. TP entfernt: 0 beidseitig.
5. F1: Dev 0,770759 auf 0,775714 (+0,004955); disjunkt Scorer 0,754914 auf 0,76287, Teil6 0,7442 auf 0,7519.
6. Zellen: 46 (36 mean-bei-binary, 10 events-bei-continuous), alle ohne Gold im Feld, alle protokolliert in `04_filter_log.jsonl` / `07_removed_cells_analysis.csv`.
7. Problemfaelle: keine unklaren Streichungen in den Daten; Restrisiko 6 Gold-Ausnahmen `455-460`.
8. Deterministisch: ja, zwei identische Laeufe (Hashes in `09_reproducibility.json`).
9. Originale unveraendert: ja (V2/Gold/Scorer-Hashes geprueft).
10. Integration freigegeben: nein. Nur CONDITIONAL GO fuer separaten Implementierungsauftrag mit Ausnahmeregel.

## Artefakte

`01_filter_rekonstruktion.md`, `02_baseline.json`, `03_challenger_predictions.jsonl` (699 Zeilen, 46 gestrichen), `04_filter_log.jsonl` (46), `05_evaluation_dev.json`, `06_evaluation_disjoint.json`, `07_removed_cells_analysis.csv`, `08_regression_analysis.md`, `09_reproducibility.json`, `10_decision.md`, `run_challenger.py`.
