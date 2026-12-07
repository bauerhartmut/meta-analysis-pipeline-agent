# Yun-662: Eingabe-Variante (zellschonend)

Die Variante ersetzt Prosa durch Zahlensaetze und rendert Tabellen kompakt.
Keine Goldzelle der alten Eingabe geht verloren.

| Kennzahl | v1 | v2 |
| --- | ---: | ---: |
| Gold im Input | 2431 | 2471 |
| Quote (2.759) | 88.1% | 89.6% |
| Gold im Material | 2555 | 2555 |
| Quote Material | 92.6% | 92.6% |
| verlorene Zellen | - | 0 |
| gewonnene Zellen | - | 40 |
| max. Eingabe | - | 13999 |

## Gewinne je Record

| Record | Feld | Wert | Zellen |
| --- | --- | ---: | ---: |
| `yun2024:100` | comparator_standard_deviation | 20.9 | 1 |
| `yun2024:100` | intervention_standard_deviation | 23.4 | 1 |
| `yun2024:212` | comparator_group_size | 8 | 1 |
| `yun2024:212` | intervention_group_size | 8 | 1 |
| `yun2024:214` | comparator_group_size | 8 | 1 |
| `yun2024:214` | intervention_group_size | 8 | 1 |
| `yun2024:215` | comparator_group_size | 8 | 1 |
| `yun2024:215` | intervention_group_size | 8 | 1 |
| `yun2024:217` | comparator_group_size | 8 | 1 |
| `yun2024:217` | intervention_group_size | 8 | 1 |
| `yun2024:218` | comparator_group_size | 8 | 1 |
| `yun2024:218` | intervention_group_size | 8 | 1 |
| `yun2024:3` | intervention_mean | 50.6 | 1 |
| `yun2024:304` | intervention_events | 14 | 1 |
| `yun2024:313` | comparator_events | 16 | 1 |
| `yun2024:375` | intervention_events | 23 | 1 |
| `yun2024:456` | comparator_events | 20 | 1 |
| `yun2024:456` | intervention_mean | 20 | 1 |
| `yun2024:459` | comparator_events | 20 | 1 |
| `yun2024:459` | intervention_mean | 20 | 1 |
| `yun2024:511` | intervention_group_size | 111 | 1 |
| `yun2024:513` | intervention_group_size | 109 | 1 |
| `yun2024:6` | comparator_group_size | 246 | 1 |
| `yun2024:6` | intervention_group_size | 251 | 1 |
| `yun2024:616` | comparator_group_size | 656 | 1 |
| `yun2024:616` | intervention_group_size | 754 | 1 |
| `yun2024:617` | comparator_group_size | 656 | 1 |
| `yun2024:617` | intervention_group_size | 754 | 1 |
| `yun2024:618` | intervention_mean | 10.7 | 1 |
| `yun2024:619` | comparator_group_size | 656 | 1 |
| `yun2024:619` | intervention_group_size | 754 | 1 |
| `yun2024:620` | comparator_group_size | 656 | 1 |
| `yun2024:620` | intervention_group_size | 754 | 1 |
| `yun2024:64` | intervention_events | 14 | 1 |
| `yun2024:66` | intervention_events | 14 | 1 |
| `yun2024:661` | comparator_mean | 6.9 | 1 |
| `yun2024:673` | comparator_mean | 22.6 | 1 |
| `yun2024:673` | intervention_mean | 36.4 | 1 |
| `yun2024:7` | comparator_group_size | 246 | 1 |
| `yun2024:7` | intervention_group_size | 251 | 1 |

## Grenzen

- Die Variante ist zellschonend, nicht textgetreu: Prosa ohne Ziffer
  faellt weg. Das kann die Extraktion von Kontext abhaengen lassen.
- `yun2024:134` bleibt bei 0 von 3 Materialzellen: Tabellen plus
  Zahlensaetze fuellen die 14k-Grenze; ohne eine Tabellenkuerzung ist
  dort kein Platz, und eine Kuerzung wuerde Zellen kosten.
- Kein Modellaufruf; die Zahlen sind Abdeckung, nicht F1.

