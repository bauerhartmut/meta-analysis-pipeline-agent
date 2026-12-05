# Konsistenztest der Kennzahlen

Lauf `bm_v2_20261205_glm`, Modell `glm`.

> **Zwischenstand:** 95 von 209 Records mit
> Vorhersage. Keine Hochrechnung auf den vollstaendigen Benchmark.

| Datei | Stand | Vorhersagen |
| --- | --- | ---: |
| `metrics.json` | 2026-12-05 21:34 | 95 Records |
| `predictions.jsonl` | 2026-12-05 23:27 | 163 Records |

Ergebnis: **45/55 Invarianten bestanden** (Arithmetik 45/45, Buchhaltung 0/1, Snapshot 0/9).

Zwei Pruefgruppen, weil sie verschiedene Dinge messen:

- **Arithmetik**: TP+FP, TP+FN, Formeln, Summen, Dubletten. Muss PASS sein;
  ein FAIL waere ein Rechen- oder Definitionsfehler.
- **Record-Buchhaltung**: geht `rows_with_prediction + records_ohne_vorhersage`
  in `gold_rows` auf. Ein FAIL betrifft die Record-Abdeckung, nicht P/R/F1:
  die Zellkennzahlen nutzen Goldzellen als Nenner, nicht Records.
- **Snapshot**: stimmt `metrics.json` noch mit `predictions.jsonl` ueberein.
  Ein FAIL heisst hier nur, dass der Lauf seit der Auswertung weiterlief; die
  veroeffentlichten Kennzahlen gelten dann fuer den aelteren Stand.

## Rohzaehler (unabhaengig aus `records.jsonl` und `predictions.jsonl`)

| Feld | Gold | Vorhersage | Goldzellen mit Vorhersage | TP |
| --- | ---: | ---: | ---: | ---: |
| `comparator_events` | 126 | 78 | 77 | 76 |
| `comparator_group_size` | 209 | 125 | 125 | 118 |
| `comparator_mean` | 43 | 46 | 20 | 18 |
| `comparator_standard_deviation` | 27 | 36 | 19 | 17 |
| `intervention_events` | 126 | 78 | 77 | 73 |
| `intervention_group_size` | 209 | 125 | 125 | 113 |
| `intervention_mean` | 43 | 46 | 20 | 18 |
| `intervention_standard_deviation` | 27 | 36 | 19 | 17 |
| **gesamt** | 810 | 570 | 482 | 450 |

## Arithmetische Invarianten

| Invariante | Status | Detail |
| --- | --- | --- |
| gesamt: TP+FP=Vorhersagen | PASS | 341+85=426 |
| gesamt: TP+FN=Goldzellen | PASS | 341+469=810 |
| gesamt: Precision=TP/(TP+FP) | PASS | 0.8005 vs 0.8005 |
| gesamt: Recall=TP/(TP+FN) | PASS | 0.4210 vs 0.421 |
| gesamt: F1 aus ungerundetem P,R | PASS | 0.5518 vs 0.5518 |
| comparator_events: TP+FP=Vorhersagen | PASS | 61+1=62 |
| comparator_events: TP+FN=Goldzellen | PASS | 61+65=126 |
| comparator_events: Precision=TP/(TP+FP) | PASS | 0.9839 vs 0.9839 |
| comparator_events: Recall=TP/(TP+FN) | PASS | 0.4841 vs 0.4841 |
| comparator_group_size: TP+FP=Vorhersagen | PASS | 90+5=95 |
| comparator_group_size: TP+FN=Goldzellen | PASS | 90+119=209 |
| comparator_group_size: Precision=TP/(TP+FP) | PASS | 0.9474 vs 0.9474 |
| comparator_group_size: Recall=TP/(TP+FN) | PASS | 0.4306 vs 0.4306 |
| comparator_mean: TP+FP=Vorhersagen | PASS | 12+20=32 |
| comparator_mean: TP+FN=Goldzellen | PASS | 12+31=43 |
| comparator_mean: Precision=TP/(TP+FP) | PASS | 0.3750 vs 0.375 |
| comparator_mean: Recall=TP/(TP+FN) | PASS | 0.2791 vs 0.2791 |
| comparator_standard_deviation: TP+FP=Vorhersagen | PASS | 11+13=24 |
| comparator_standard_deviation: TP+FN=Goldzellen | PASS | 11+16=27 |
| comparator_standard_deviation: Precision=TP/(TP+FP) | PASS | 0.4583 vs 0.4583 |
| comparator_standard_deviation: Recall=TP/(TP+FN) | PASS | 0.4074 vs 0.4074 |
| intervention_events: TP+FP=Vorhersagen | PASS | 58+4=62 |
| intervention_events: TP+FN=Goldzellen | PASS | 58+68=126 |
| intervention_events: Precision=TP/(TP+FP) | PASS | 0.9355 vs 0.9355 |
| intervention_events: Recall=TP/(TP+FN) | PASS | 0.4603 vs 0.4603 |
| intervention_group_size: TP+FP=Vorhersagen | PASS | 86+9=95 |
| intervention_group_size: TP+FN=Goldzellen | PASS | 86+123=209 |
| intervention_group_size: Precision=TP/(TP+FP) | PASS | 0.9053 vs 0.9053 |
| intervention_group_size: Recall=TP/(TP+FN) | PASS | 0.4115 vs 0.4115 |
| intervention_mean: TP+FP=Vorhersagen | PASS | 12+20=32 |
| intervention_mean: TP+FN=Goldzellen | PASS | 12+31=43 |
| intervention_mean: Precision=TP/(TP+FP) | PASS | 0.3750 vs 0.375 |
| intervention_mean: Recall=TP/(TP+FN) | PASS | 0.2791 vs 0.2791 |
| intervention_standard_deviation: TP+FP=Vorhersagen | PASS | 11+13=24 |
| intervention_standard_deviation: TP+FN=Goldzellen | PASS | 11+16=27 |
| intervention_standard_deviation: Precision=TP/(TP+FP) | PASS | 0.4583 vs 0.4583 |
| intervention_standard_deviation: Recall=TP/(TP+FN) | PASS | 0.4074 vs 0.4074 |
| Summe Feld-Goldzellen = gesamt | PASS | 810=810 |
| Summe Feld-Vorhersagen = gesamt | PASS | 426=426 |
| Summe Feld-Treffer = gesamt | PASS | 341=341 |
| Summe Feld TP/FP/FN = Gesamt | PASS | TP 341, FP 85, FN 469 |
| Keine doppelte Goldzelle je Zeile | PASS | 0 Zeilen |
| Keine doppelte Vorhersagezelle (Feld, Arm) | PASS | 0 Zeilen |
| Toleranz und Matching wie im Scorer | PASS | 1e-6 absolut, Greedy je Zeile, nur gleiches Feld, Zelle nur einmal verwendbar |
| Zwischenstand markiert | PASS | 95/209 Records mit Vorhersage |

## Record-Buchhaltung

| Invariante | Status | Detail |
| --- | --- | --- |
| Record-Buchhaltung: mit Vorhersage + ohne = Goldzeilen | FAIL | 95 + 56 = 151 vs 209 Goldzeilen (58 Records in keiner Kategorie) |

## Snapshot-Abgleich

| Invariante | Status | Detail |
| --- | --- | --- |
| Rohzaehlung comparator_events | FAIL | roh g/p/m/c 126/78/76/77 vs gespeichert 126/62/61/61 |
| Rohzaehlung comparator_group_size | FAIL | roh g/p/m/c 209/125/118/125 vs gespeichert 209/95/90/95 |
| Rohzaehlung comparator_mean | FAIL | roh g/p/m/c 43/46/18/20 vs gespeichert 43/32/12/13 |
| Rohzaehlung comparator_standard_deviation | FAIL | roh g/p/m/c 27/36/17/19 vs gespeichert 27/24/11/12 |
| Rohzaehlung intervention_events | FAIL | roh g/p/m/c 126/78/73/77 vs gespeichert 126/62/58/61 |
| Rohzaehlung intervention_group_size | FAIL | roh g/p/m/c 209/125/113/125 vs gespeichert 209/95/86/95 |
| Rohzaehlung intervention_mean | FAIL | roh g/p/m/c 43/46/18/20 vs gespeichert 43/32/12/13 |
| Rohzaehlung intervention_standard_deviation | FAIL | roh g/p/m/c 27/36/17/19 vs gespeichert 27/24/11/12 |
| Rohzaehlung gesamt | FAIL | roh g/p/m 810/570/450 vs gespeichert 810/426/341 |

## Formeln

```
TP = matched            (vorhergesagte Zelle im Toleranzband 1e-6)
FP = predicted - TP
FN = gold - TP
Precision = TP / (TP + FP)
Recall    = TP / (TP + FN)
F1        = 2PR / (P + R)   aus ungerundeten Werten
```

Matching: je Zeile Greedy ueber die Goldzellen, nur gleiches Feld, jede
Vorhersagezelle hoechstens einmal, Toleranz 1e-6 absolut — identisch zu
`12_evaluate_benchmark.py`.

Maschinenlesbar: `kennzahlen_konsistenz.json` (Rohzaehler, Formeln,
Pruefungen).

