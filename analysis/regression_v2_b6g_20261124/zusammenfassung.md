# Regression V2 gegen B6g – offline, deterministisch (24.11.2026)

Methode: vorhandener Scorer `research_agent/harness_v3/evaluation.py`
(`cell_key` Feld plus Arm, `TOLERANCE = 1e-6`, Greedy-Verbrauch je Record)
auf gespeicherte Vorhersagen angewendet. Gold aus
`public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl`.
V2 aus `predictions_nachzug_20261122.jsonl`, B6g aus
`data/harness_v4/phaseB_b6g_dev379/resolution.json` (nur `resolved`-Zellen
mit Wert). Skript: `analysis/regression_v2_b6g_20261124/auswertung.py`.
Kein Modellaufruf, kein Netz, keine Änderung an bestehenden Dateien.

## 1. Reproduktion 40er-Slice

40 IDs aus `docs/harness_v4/stufe0_experiment_config_v1.json`,
Feld `sets.dev40_voll_40`. Goldzellen: 132.

| Version | TP | FP | FN | Precision | Recall | F1 | ausgegebene Zellen |
|---|---:|---:|---:|---:|---:|---:|---:|
| V2 gemessen | 75 | 33 | 57 | 0,6944 | 0,5682 | 0,6250 | 108 |
| V2 berichtet | 75 | 33 | 57 | 0,6944 | 0,5682 | 0,6250 | nicht geprüft |
| B6g gemessen | 10 | 6 | 122 | 0,6250 | 0,0758 | 0,1351 | 16 |
| B6g berichtet | 10 | 6 | 122 | 0,6250 | 0,0758 | 0,1351 | nicht geprüft |

Abweichung: keine. Gemessene Werte stimmen mit den berichteten exakt überein.
Quelle Messung: `metriken.json` (`score_cells`, End-to-End).

Mengen auf Goldzellenebene (132 Zellen):
nur V2: 65, nur B6: 0, beide: 10, keiner: 57.
Quelle: `tabelle_40_goldzellen.csv`.

Klärung der Diskrepanz: 75 minus 10 gleich 65 gilt hier, weil alle 10 B6-Treffer
auch V2-Treffer sind (Schnittmenge 10). Die Zahl 20 aus dem Statusbericht war
als Erwartung formuliert und ist gemessen falsch; korrekt sind 65 V2-only-Zellen
auf dem 40er-Slice.

## 2. Zellentabelle

`tabelle_40_goldzellen.csv` (132 Zeilen): pro Goldzelle Record, Feld, Arm,
Goldwert, V2-Ausgabe, V2 TP/FN, B6-Status, B6-Wert, B6 TP/FN, Gold in
Alternativen (ja/nein), sortierter Alternativen-Rang, Gold in Kandidaten
laut `faelle.jsonl`, Erstursache, Fehlerklasse.

B6-Statuswerte in der Tabelle sind Resolution-Status (`resolved`,
`conflicting`, `not_found`). `ambiguous`/`unresolved` sind
Binder-Zwischenstatus und erscheinen hier nicht als finaler Zellstatus;
sie sind über Erstursache und Fehlerklasse abgedeckt.

## 3. Verluststufe (65 V2-only-Zellen)

Join-Schlüssel: Record plus Feld gegen
`data/harness_v4/phaseB_erstursache_vergleich/erstursachen.jsonl`
und `data/harness_v4/phaseA_diagnose_b6g/fälle.jsonl`.
Detail: `verluststufen_v2only.csv` (65 Zeilen).

Erstursache: `semantik_ohne_hypothese` 18, `bindung_mehrdeutig_arm` 9,
`goldarm_nicht_erkannt` 9, `feld_anders_gebunden` 6,
`goldstatistik_nicht_erkannt` 4, leer 19.
Fehlerklasse: `falscher_arm` 5, `falsche_statistik` 2, `falscher_endpunkt` 1,
`falscher_wert` 1, leer 56.
Ganz ohne Ursache in beiden Dateien: 17 Zellen.

## 4. Ausgabevolumen und Dev 379

Dev-IDs: 379 Runs aus `resolution.json`. V2-Abdeckung aus dem Nachzug
für dieselben 379 Records.

| Version Dev 379 | TP | FP | FN | Precision | Recall | F1 | ausgegebene Zellen |
|---|---:|---:|---:|---:|---:|---:|---:|
| V2 | 1086 | 261 | 385 | 0,8062 | 0,7383 | 0,7708 | 1347 |
| B6g | 147 | 126 | 1324 | 0,5385 | 0,0999 | 0,1686 | 273 |

Quelle: `metriken.json`. Dies ist der bisher fehlende Vergleich auf voller
Dev-Menge mit demselben Scorer und derselben Gold-Version.

Je Dokument: `je_dokument_dev379.csv` (67 Zeilen) mit Gold, V2-TP, B6-TP,
B6-FP und B6-resolved je Dokument.
51 Dokumente ohne B6-Treffer: bestätigt (Liste wie in der Dokreferenz).
Davon trifft V2 in 46 Dokumenten mindestens eine Zelle, in 5 nicht.
Größte Beispiele ohne B6-Treffer: PMC5459456 (Gold 92, V2 43),
PMC115849 (Gold 62, V2 58), PMC3169777 (Gold 58, V2 57),
PMC2972614 (Gold 54, V2 50).

## 5. Anomalie PMC115849

29 Runs, 62 Goldzellen (nur `group_size` je 29 und `events` je 2),
52 B6-resolved-Zellen, 0 TP. Datei: `pmc115849_b6_gegen_gold.csv` (52 Zeilen).

Beobachtetes Muster (nur aus Daten, keine Ursachenbehauptung):
B6 löst 32 Mean/SD-Zellen auf (`intervention_mean` 9,
`intervention_standard_deviation` 9, `comparator_mean` 7,
`comparator_standard_deviation` 9), für die in diesen Records keine
Goldzellen existieren; das sind zwangsläufig FP.
Bei `group_size` stehen B6-Werte wie 0,0 oder 83,0 gegen Gold 353,0
bzw. 181,0 (Beispiel `yun2024:581`: B6 `intervention_group_size` 0,0,
Gold 353,0, Grund `evidenz_E1_kopf_0_zeile_1_zeitpunkt_unbekannt_endpunkt_1_tabelle_1_unterstuetzung_3`).
Beleg-Spalte `source_refs` und `reason` je Zeile in der CSV.

## 6. Streuung von V2

Nicht ableitbar. Es liegt kein zweiter identischer V2-Lauf vor:
Nachzug nutzt `prompt_version v2_timepoint_cb`, die Dateien
`model_run_dev40_20261122` und `model_run_dev40b_20261122` nutzen andere
`prompt_sha`-Werte und ein anderes Antwortformat. Eine Rauschgrenze ist
daher nicht bestimmbar.

## Nicht prüfbar

- Ausgegebene Zellen je Version in den berichteten Quellen (dort nicht belegt).
- `ambiguous`/`unresolved` als finaler B6-Zellstatus (existiert nur als Binder-Zwischenstatus).
- 17 V2-only-Zellen ohne Ursache in beiden Diagnosedateien.
- V2-Streuung ohne zweiten identischen Lauf.
