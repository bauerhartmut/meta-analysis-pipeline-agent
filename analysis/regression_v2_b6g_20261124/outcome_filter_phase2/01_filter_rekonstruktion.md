# Phase 2 – 01 Filterrekonstruktion (exakte Teil-6-Regel)

HEAD `158a4c8` (enthaelt `665f573` Teil 10 und `9b1e7da` Phase 1), Branch `master`.
Nur `outcome_filter_phase2/` neu. Kein Original veraendert. Offline, deterministisch.

## Exakte Regel (aus `teil6/teil6_auswertung.py`, Zeilen ALLOWED/kind_of/allowed)

- `kind_of(field)` = Teil nach erstem Unterstrich: `intervention_mean` -> `mean`, `comparator_group_size` -> `group_size`.
- `ALLOWED = {binary: {group_size, events}, continuous: {group_size, mean, standard_deviation}}`, Arme symmetrisch.
- Bedingung: Zelle entfernen genau dann, wenn `kind_of(field)` nicht in `ALLOWED[outcome_type]` des Records.
- Unveraendert: alle erlaubten Felder, Werte, Arme, fehlende Felder (kein Auffuellen), Duplikate (kein Merge), Gold, Records.
- Fehlende Info: `outcome_type` in allen 699 Records vorhanden (517 continuous, 182 binary), kein `unknown`-Fall. Waere er leer, waere `ALLOWED.get` leer und wuerde alles streichen — in den Daten nicht aufgetreten, als Risiko dokumentiert.
- Gold-Ausnahmen bekannt: 6 Goldzellen `comparator_events 20.0` in stetigen Records `yun2024:455-460` (ein Dokument), siehe `teil6/gold_regelverletzungen.csv`. Regel betrifft nur Predictions, Gold bleibt.

## Aufrufstellen (Codebefund, keine Aenderung)

- `public_benchmark/extended_benchmark/validate_predictions.py`: prueft nur `events <= group_size` und negative Events, `korrigiert: false`. Kein Outcome-Filter.
- `public_benchmark/extended_benchmark/yun_full/validator.py::pruefe`: enthaelt Warnung `ereignisse_bei_kontinuierlich` (hart) sowie weiche `weich:feld_fehlt`. Keine Streichung, keine Neu-Bewertung, nur Warnliste. `HART` schliesst weiche Hinweise aus.
- Teil-6-Simulation: reine Analyse (`simulation_outcome_filter.csv`), kein Produktivcode.
- Phase-2-Challenger: `run_challenger.py` in diesem Ordner wendet exakt die Teil-6-Regel isoliert an, schreibt `03_challenger_predictions.jsonl` + `04_filter_log.jsonl`.

## Warnung vs Filter

- Warnung (Validator): meldet, aendert nichts, Metriken bleiben auf Rohantworten.
- Filter (Phase 2): streicht 46 Zellen (20 Dev, 26 disjunkt) ohne Ersatz, danach Neu-Matching mit unveraendertem Scorer. Jede Streichung mit Record/Feld/Arm/Wert/Bedingung/Begruendung/Referenz protokolliert.
- STOP-Kriterium nicht ausgeloest: Regel eindeutig rekonstruierbar, keine Ersatzregel erfunden.
