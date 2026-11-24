# Teil 9: Retry-Pilot abgebrochene V2-Records (mit Freigabe, T=0,3)

## Vorab festgelegte Regeln (vor dem Lauf fixiert, danach unverändert)

1. 19 Records aus Teil 7 (Dev 14: 11× length, 3× Timeout; disjunkt 5: 3× length, 2× Timeout); 32 stop-Leerzeilen nicht erneut gelaufen.
2. Prompt v2_timepoint, Modell gwdg/glm-5.3, max_tokens 32000 wie im Nachzug; einziger Unterschied Temperatur 0,3; höchstens 2 Versuche je Record.
3. Merge nur im Analyseskript; Scorer identisch (Feld+Arm, TOL=1e-6).
4. Kosten aus `versuche.jsonl`; keine Keys in Dateien (geprüft: nur Code-Referenzen).

Lauf: `public_benchmark/extended_benchmark/runs/v2_retry_pilot_20261124/` (Skript `pilot_retry.py`, `predictions.jsonl`, `versuche.jsonl`). Auswertung: `analysis/regression_v2_b6g_20261124/teil9/teil9_auswertung.py`.
Hinweis: Ergebnisse liegen auf Dev-Daten und sind kein Generalisierungsnachweis; die 57 völlig ungesehenen Records wurden nicht angefasst.

## Auswertung

1. Von 19 Records liefert keiner verwertbare Zellen (Versuch 1: 17× stop/leer, 2× HTTP 429; Versuch 2: 19× stop/leer). Datei: `pilot_records.csv`.
2. Merge ändert nichts: Dev 1086/268/385 F1 0,7688 und disjunkt 941/286/361 F1 0,7442 vorher wie nachher, Delta 0, je Feld 0 (Datei `merge_felder.csv`).
3. Gesamtkosten: 38 Aufrufe, 15.321 Tokens (10.073 Prompt + 5.248 Completion), 45,5 s reine Modellzeit, 2× HTTP 429 (Datei `pilot_kosten.json`).

## Nicht prüfbar

- Ob T=0,3 je denselben Fehler behebt (kein Record lieferte je Zellen, Vergleich entfällt).
- Warum das Modell genau hier `{"cells": []}` liefert statt abzubrechen (kein Grund im Content).
- Übertrag auf ungesehene Records (Pilot nur auf bekannten Ausfällen).
