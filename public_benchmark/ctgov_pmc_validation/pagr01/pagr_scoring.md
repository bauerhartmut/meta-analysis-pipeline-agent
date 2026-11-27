# PAGR-01: Scoring-Varianten

Kein Modellaufruf. Alle Zahlen entstehen aus Paper-Gold (44 Zellen) und zwei
simulierten Antwortgebern. Die historische Variante ist mit dem unveraenderten
Produktionsscorer gegengerechnet.

## Orakel (antwortet exakt mit dem Paper-Gold)

| Variante | TP | FP | FN | Precision | Recall | F1 |
|---|---|---|---|---|---|---|
| publikation | 44 | 0 | 0 | 1.00 | 1.00 | 1.00 |
| toleranz | 44 | 0 | 0 | 1.00 | 1.00 | 1.00 |
| historisch | 44 | 0 | 0 | 1.00 | 1.00 | 1.00 |

## Antwortgeber "Registerwert" (kein Modell, Konstruktionspruefung)

| Variante | TP | FP | FN | Precision | Recall | F1 | akzeptierte Zellen |
|---|---|---|---|---|---|---|---|
| publikation | 41 | 3 | 3 | 0.93 | 0.93 | 0.93 | 41/44 |
| toleranz | 37 | 7 | 7 | 0.84 | 0.84 | 0.84 | 37/44 |
| historisch | 36 | 8 | 8 | 0.82 | 0.82 | 0.82 | 36/44 |

Zellen mit unterschiedlichem Ergebnis zwischen den Varianten: 5.

## Zellmatrix (Registerwert gegen Paper-Gold)

| Zelle | Register | Paper | Dezimalstellen | publiziert | Toleranz | historisch |
|---|---|---|---|---|---|---|
| NCT00139997:intervention_group_size | 15.0 | 15 | 0 | ja | ja | ja |
| NCT00139997:comparator_group_size | 11.0 | 11 | 0 | ja | ja | ja |
| NCT00139997:intervention_mean | 34.5 | 34.5 | 1 | ja | ja | ja |
| NCT00139997:intervention_standard_deviation | 30.47 | 30.47 | 2 | ja | ja | ja |
| NCT00139997:comparator_mean | 60.4 | 60.4 | 1 | ja | ja | ja |
| NCT00139997:comparator_standard_deviation | 23.61 | 23.61 | 2 | ja | ja | ja |
| NCT00982228:intervention_group_size | 472.0 | 472 | 0 | ja | ja | ja |
| NCT00982228:comparator_group_size | 157.0 | 157 | 0 | ja | ja | ja |
| NCT01617434:intervention_mean | -1.3 | -1.3 | 1 | ja | ja | ja |
| NCT01617434:comparator_mean | -0.11 | -0.1 | 1 | ja | nein | nein |
| NCT02145949:intervention_group_size | 19.0 | 19 | 0 | ja | ja | ja |
| NCT02145949:comparator_group_size | 20.0 | 20 | 0 | ja | ja | ja |
| NCT02145949:intervention_mean | 43.87 | 43.87 | 2 | ja | ja | ja |
| NCT02145949:intervention_standard_deviation | 12.08 | 2.93 | 2 | nein | nein | nein |
| NCT02145949:comparator_mean | 38.31 | 38.31 | 2 | ja | ja | ja |
| NCT02145949:comparator_standard_deviation | 10.69 | 2.39 | 2 | nein | nein | nein |
| NCT02963935:intervention_group_size | 142.0 | 142 | 0 | ja | ja | ja |
| NCT02963935:comparator_group_size | 140.0 | 140 | 0 | ja | ja | ja |
| NCT03028896:intervention_group_size | 66.0 | 66 | 0 | ja | ja | ja |
| NCT03028896:comparator_group_size | 63.0 | 63 | 0 | ja | ja | ja |
| NCT03028896:intervention_events | 65.0 | 65 | 0 | ja | ja | ja |
| NCT03028896:comparator_events | 59.0 | 59 | 0 | ja | ja | ja |
| NCT03569202:intervention_group_size | 26.0 | 26 | 0 | ja | ja | ja |
| NCT03569202:comparator_group_size | 26.0 | 26 | 0 | ja | ja | ja |
| NCT03569202:intervention_mean | -24.64 | -24.6 | 1 | ja | nein | nein |
| NCT03569202:intervention_standard_deviation | 16.186 | 16.2 | 1 | ja | ja | nein |
| NCT03569202:comparator_mean | -26.53 | -26.5 | 1 | ja | nein | nein |
| NCT03569202:comparator_standard_deviation | 14.62 | 14.6 | 1 | ja | nein | nein |
| NCT03646487:intervention_group_size | 11.0 | 11 | 0 | ja | ja | ja |
| NCT03646487:comparator_group_size | 8.0 | 8 | 0 | ja | ja | ja |
| NCT03646487:intervention_mean | 67.0 | 67 | 0 | ja | ja | ja |
| NCT03646487:intervention_standard_deviation | 29.1 | 29.1 | 1 | ja | ja | ja |
| NCT03646487:comparator_mean | 80.0 | 80 | 0 | ja | ja | ja |
| NCT03646487:comparator_standard_deviation | 25.3 | 25.3 | 1 | ja | ja | ja |
| NCT03689374:intervention_mean | -1.5 | -1.5 | 1 | ja | ja | ja |
| NCT03689374:comparator_mean | -1.2 | -1.2 | 1 | ja | ja | ja |
| NCT04817176:intervention_mean | 3.65 | 3.65 | 2 | ja | ja | ja |
| NCT04817176:intervention_standard_deviation | 0.57 | 0.57 | 2 | ja | ja | ja |
| NCT04817176:comparator_mean | 3.6 | 3.6 | 1 | ja | ja | ja |
| NCT04817176:comparator_standard_deviation | 0.5 | 0.5 | 2 | ja | ja | ja |
| NCT05780424:intervention_group_size | 173.0 | 173 | 0 | ja | ja | ja |
| NCT05780424:comparator_group_size | 177.0 | 178 | 0 | nein | nein | nein |
| NCT05780424:intervention_events | 44.0 | 44 | 0 | ja | ja | ja |
| NCT05780424:comparator_events | 40.0 | 40 | 0 | ja | ja | ja |
