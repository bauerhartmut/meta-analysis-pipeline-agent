# Schema-Filter je Outcome-Typ — Trockenlauf

Schritt 48, ohne Modellaufrufe. Basis: 79 Records, in denen beide
Arme geantwortet haben. Der Filter ist deterministisch und laeuft nur hier;
Gold und Scorer bleiben unveraendert.

| Outcome-Typ | erlaubte Felder |
| --- | --- |
| `binary` | `group_size`, `events` |
| `continuous` | `group_size`, `mean`, `standard_deviation` |
| unbekannt | kein Filter |

Outcome-Typen in den Records: {'binary': 106, 'continuous': 52}.

## Kennzahlen vorher / nachher

| Arm | TP | FP | FN | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| v7 vorher | 290 | 54 | 20 | 0.8430 | 0.9355 | 0.8869 |
| v7 nachher | 290 | 52 | 20 | 0.8480 | 0.9355 | 0.8896 |
| v8 vorher | 288 | 54 | 22 | 0.8421 | 0.9290 | 0.8834 |
| v8 nachher | 288 | 52 | 22 | 0.8471 | 0.9290 | 0.8862 |

## Je Feld (Arm v7)

| Feld | Precision vorher | Precision nachher | Recall vorher | Recall nachher |
| --- | ---: | ---: | ---: | ---: |
| `comparator_events` | 0.98 | 1.00 | 0.96 | 0.96 |
| `comparator_group_size` | 0.96 | 0.96 | 0.94 | 0.94 |
| `comparator_mean` | 0.48 | 0.48 | 1.00 | 1.00 |
| `comparator_standard_deviation` | 0.61 | 0.61 | 1.00 | 1.00 |
| `intervention_events` | 0.94 | 0.96 | 0.92 | 0.92 |
| `intervention_group_size` | 0.91 | 0.91 | 0.89 | 0.89 |
| `intervention_mean` | 0.48 | 0.48 | 1.00 | 1.00 |
| `intervention_standard_deviation` | 0.61 | 0.61 | 1.00 | 1.00 |

## Was der Filter verwirft

| Feld | verworfene Zellen |
| --- | ---: |
| `comparator_events` | 2 |
| `intervention_events` | 2 |

TP-Verluste durch den Filter: **0**.


## Grenzen

- Der Filter wirkt nur auf die Zellauswahl; er aendert keinen Prompt und
  keine Modellantwort. Die Zahlen sind eine Obergrenze fuer den Gewinn,
  weil das Modell mit Schema-Vorgabe anders antworten koennte.
- `outcome_type` stammt aus dem Record-Kontext, nicht aus dem Dokument.
  Falsch etikettierte Records wuerden falsch gefiltert.

