# Verbindliche Kennzahlen

Lauf `bm_v2_20261205_glm`, Toleranz 1e-06 absolut (wie im Scorer).
Alle Werte sind aus ganzzahligen Zaehlern gerechnet und gegen die
gespeicherten Werte geprueft.

> **Stand:** `metrics.json` vom 2026-12-05 21:34, 95 von 209 Records mit Vorhersage.
> `predictions.jsonl` kann inzwischen weiter sein; dann gelten diese Zahlen fuer
> den aelteren Stand und nicht fuer den aktuellen Rohdatenbestand
> (`kennzahlen_konsistenz.md` zeigt die Differenz). Keine Hochrechnung.

## Gesamt (Zellebene)

| Kennzahl | Wert | Herleitung |
| --- | ---: | --- |
| TP | 341 | `matched_cells` |
| FP | 85 | `predicted_cells - matched_cells` |
| FN | 469 | `gold_cells - matched_cells` |
| Precision | 0.8005 | TP / (TP + FP) |
| Recall | 0.4210 | TP / (TP + FN) |
| F1 | 0.5518 | 2PR / (P + R) |
| Cell Prediction Coverage | 0.5259 | 426 / 810 |
| Record Coverage | 0.4545 | 95 / 151 |

Abweichung zu den gespeicherten Werten: 0.000031 — reproduzierbar.

## Je Feld (Zellebene)

| Feld | TP | FP | FN | Precision | Recall | F1 | Feldabdeckung | reproduzierbar |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `comparator_events` | 61 | 1 | 65 | 0.9839 | 0.4841 | 0.6489 | 0.4921 | ja |
| `comparator_group_size` | 90 | 5 | 119 | 0.9474 | 0.4306 | 0.5921 | 0.4545 | ja |
| `comparator_mean` | 12 | 20 | 31 | 0.3750 | 0.2791 | 0.3200 | 0.7442 | ja |
| `comparator_standard_deviation` | 11 | 13 | 16 | 0.4583 | 0.4074 | 0.4314 | 0.8889 | ja |
| `intervention_events` | 58 | 4 | 68 | 0.9355 | 0.4603 | 0.6170 | 0.4921 | ja |
| `intervention_group_size` | 86 | 9 | 123 | 0.9053 | 0.4115 | 0.5658 | 0.4545 | ja |
| `intervention_mean` | 12 | 20 | 31 | 0.3750 | 0.2791 | 0.3200 | 0.7442 | ja |
| `intervention_standard_deviation` | 11 | 13 | 16 | 0.4583 | 0.4074 | 0.4314 | 0.8889 | ja |

## Hinweis zur Spalte `covered`

`covered` ist **nicht** TP. Es zaehlt Goldzellen, fuer die irgendeine
Vorhersage existiert; TP ist `matched`. Wer `covered / predicted` als
Precision liest, erhaelt zu hohe Werte (bei `group_size` 1.0 statt 0.947) —
genau dieser Lesefehler ist mir in der Durchsicht unterlaufen und hier
korrigiert.

## Was diese Tabelle nicht enthaelt

Keine auf Feld und Fehlertyp aufgeschluesselten Ursachen: dafuer braucht es
die unabhaengige Zweitpruefung (`fehlerursachen_bogen.csv`). Und keine
Aussage ueber den Test-Split.

