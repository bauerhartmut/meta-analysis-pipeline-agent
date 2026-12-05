# Fehleranalyse bm_v2_20261205_glm

- Splits: `train,dev` (Test ausgeschlossen)
- Goldzeilen mit Antwort: 68
- Goldzellen 586, Vorhersagen 332, Treffer 242
- ueberzaehlige Vorhersagen: 90, fehlende Goldzellen: 344

## Ueberzaehlige Vorhersagen nach Ursache

| Ursache | Zellen |
| --- | ---: |
| `feld_ohne_goldwert` | 75 |
| `wert_sonstig` | 12 |
| `wert_aus_anderer_zeile` | 3 |

## Fehlende Goldzellen nach Ursache

| Ursache | Zellen |
| --- | ---: |
| `zeile_ohne_vorhersage` | 332 |
| `wert_falsch` | 12 |

## Nur beantwortete Zeilen (Extraktionsfehler ohne Ausfaelle)

Zeilen 68, Goldzellen 254, Treffer 242, extra 90, fehlend 12

| Ursache | Zellen |
| --- | ---: |
| extra `feld_ohne_goldwert` | 76 |
| extra `wert_sonstig` | 12 |
| extra `wert_aus_anderer_zeile` | 2 |
| fehlt `wert_falsch` | 12 |

## Je Split (nur beantwortete Zeilen)

| Split | Zeilen | Goldzellen | Treffer | extra | fehlend |
| --- | ---: | ---: | ---: | ---: | ---: |
| train | 43 | 150 | 138 | 90 | 12 |
| dev | 25 | 104 | 104 | 0 | 0 |

## Steht der vorhergesagte Wert im Volltext?

Von 90 ueberzaehligen Zellen stehen 90 woertlich im Volltext der Studie (Zahlensuche, 0 bis 3 Nachkommastellen). Das trennt eine Goldluecke von einer erfundenen Zahl; es belegt nicht, dass Arm und Population stimmen.

| Ursache | Zellen | davon im Text |
| --- | ---: | ---: |
| `feld_ohne_goldwert` | 75 | 75 |
| `wert_sonstig` | 12 | 12 |
| `wert_aus_anderer_zeile` | 3 | 3 |

Strengerer Test: in 26 von 26 Records mit ueberzaehligen Zellen stehen mindestens zwei vorhergesagte Werte innerhalb von 200 Zeichen beieinander, also in derselben Tabellenzeile.


## Zusammensetzung des Goldes

| Goldfelder der Zeile | Zeilen |
| --- | ---: |
| `comparator_events,comparator_group_size,intervention_events,intervention_group_size` | 75 |
| `comparator_group_size,intervention_group_size` | 38 |
| `comparator_group_size,comparator_mean,comparator_standard_deviation,intervention_group_size,intervention_mean,intervention_standard_deviation` | 25 |
| `comparator_group_size,comparator_mean,intervention_group_size,intervention_mean` | 15 |

## Je Feld (alle Zeilen)

| Feld | getroffen | fehlt (Feld) | fehlt (Wert) | extra: Wert | extra: Feld | extra: Arm | extra: Zeile | extra: Skala | extra: doppelt |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `comparator_events` | 29 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 |
| `comparator_group_size` | 64 | 0 | 4 | 4 | 0 | 0 | 0 | 0 | 0 | 0 |
| `comparator_mean` | 14 | 0 | 1 | 1 | 22 | 0 | 1 | 0 | 0 | 0 |
| `comparator_standard_deviation` | 14 | 0 | 1 | 1 | 15 | 0 | 0 | 0 | 0 | 0 |
| `intervention_events` | 29 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 |
| `intervention_group_size` | 64 | 0 | 4 | 4 | 0 | 0 | 0 | 0 | 0 | 0 |
| `intervention_mean` | 14 | 0 | 1 | 1 | 23 | 0 | 0 | 0 | 0 | 0 |
| `intervention_standard_deviation` | 14 | 0 | 1 | 1 | 15 | 0 | 0 | 0 | 0 | 0 |

## Je Studie (Top 10 nach Fehlern)

| Studie | extra | doppelt | Arm | Zeile | Skala | Feld |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| NCT01648582 | 36 | 0 | 0 | 0 | 0 | 36 |
| NCT01855919 | 36 | 0 | 0 | 0 | 0 | 32 |
| NCT00941798 | 12 | 0 | 0 | 3 | 0 | 7 |
| NCT01791244 | 4 | 0 | 0 | 0 | 0 | 0 |
| NCT02447991 | 2 | 0 | 0 | 0 | 0 | 0 |
| NCT01952574 | 0 | 0 | 0 | 0 | 0 | 0 |
| NCT02629861 | 0 | 0 | 0 | 0 | 0 | 0 |
| NCT03175029 | 0 | 0 | 0 | 0 | 0 | 0 |
| NCT03290391 | 0 | 0 | 0 | 0 | 0 | 0 |
| NCT03423121 | 0 | 0 | 0 | 0 | 0 | 0 |

## Zeitpunkt

- Vorhersage-Zeitpunkt gleich Ziel: 68
- abweichend: 3

## Beispiele (erste 20)

- `NCT02447991` bmv2:8ed5e4bc61bfffb0: intervention_group_size=151 (wert_sonstig); Gold: intervention_group_size=75, intervention_events=59, comparator_group_size=39, comparator_events=33
- `NCT02447991` bmv2:8ed5e4bc61bfffb0: comparator_group_size=89 (wert_sonstig); Gold: intervention_group_size=75, intervention_events=59, comparator_group_size=39, comparator_events=33
- `NCT00941798` bmv2:10531c24f730f552: intervention_events=2 (wert_aus_anderer_zeile); Gold: intervention_group_size=749, comparator_group_size=759
- `NCT00941798` bmv2:10531c24f730f552: comparator_events=6 (wert_aus_anderer_zeile); Gold: intervention_group_size=749, comparator_group_size=759
- `NCT00941798` bmv2:36cd40e65c199243: intervention_mean=0.06 (feld_ohne_goldwert); Gold: intervention_group_size=674, comparator_group_size=699
- `NCT00941798` bmv2:36cd40e65c199243: comparator_mean=-0.07 (feld_ohne_goldwert); Gold: intervention_group_size=674, comparator_group_size=699
- `NCT00941798` bmv2:846a886537986d36: intervention_group_size=730 (wert_sonstig); Gold: intervention_group_size=731, comparator_group_size=749
- `NCT00941798` bmv2:846a886537986d36: intervention_mean=22.3 (feld_ohne_goldwert); Gold: intervention_group_size=731, comparator_group_size=749
- `NCT00941798` bmv2:846a886537986d36: comparator_group_size=746 (wert_sonstig); Gold: intervention_group_size=731, comparator_group_size=749
- `NCT00941798` bmv2:846a886537986d36: comparator_mean=18.4 (feld_ohne_goldwert); Gold: intervention_group_size=731, comparator_group_size=749
- `NCT00941798` bmv2:b6a87f96cb7e06e5: intervention_mean=27.1 (feld_ohne_goldwert); Gold: intervention_group_size=731, comparator_group_size=749
- `NCT00941798` bmv2:b6a87f96cb7e06e5: comparator_mean=19.5 (feld_ohne_goldwert); Gold: intervention_group_size=731, comparator_group_size=749
- `NCT00941798` bmv2:ed1c18d8891f1a2d: intervention_mean=-0.55 (feld_ohne_goldwert); Gold: intervention_group_size=675, comparator_group_size=687
- `NCT00941798` bmv2:ed1c18d8891f1a2d: comparator_mean=-0.32 (wert_aus_anderer_zeile); Gold: intervention_group_size=675, comparator_group_size=687
- `NCT01648582` bmv2:e1203dba3eb468bc: intervention_mean=-2.77 (feld_ohne_goldwert); Gold: intervention_group_size=257, comparator_group_size=253
- `NCT01648582` bmv2:e1203dba3eb468bc: intervention_standard_deviation=11.92 (feld_ohne_goldwert); Gold: intervention_group_size=257, comparator_group_size=253
- `NCT01648582` bmv2:e1203dba3eb468bc: comparator_mean=-2.22 (feld_ohne_goldwert); Gold: intervention_group_size=257, comparator_group_size=253
- `NCT01648582` bmv2:e1203dba3eb468bc: comparator_standard_deviation=12.743 (feld_ohne_goldwert); Gold: intervention_group_size=257, comparator_group_size=253
- `NCT01648582` bmv2:718b4a9599593322: intervention_mean=-5.53 (feld_ohne_goldwert); Gold: intervention_group_size=258, comparator_group_size=253
- `NCT01648582` bmv2:718b4a9599593322: intervention_standard_deviation=12.037 (feld_ohne_goldwert); Gold: intervention_group_size=258, comparator_group_size=253

Die Paarung entspricht `12_evaluate_benchmark.py`; damit sind die Summen
mit den Kennzahlen der Auswertung vergleichbar. Bei mehrdeutigen Lagen
(mehrere Erklaerungen gleichzeitig) gilt die Reihenfolge der Kategorien
im Modulkopf, also doppelt vor Feld vor Arm vor Zeile vor Skala.
