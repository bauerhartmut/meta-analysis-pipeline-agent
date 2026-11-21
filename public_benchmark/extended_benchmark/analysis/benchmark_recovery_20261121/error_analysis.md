# Fehleranalyse (21.11.2026)

Offline, rein lesend. Klassen sind an pruefbare Merkmale gebunden; wo zwei
Kategorien nicht trennbar sind, steht das so im Text. Kein Gold wurde
veraendert, keine Zahl geschaetzt.

## yun20



- Records: 20
- Goldzellen: 78
- FN: 19, FP: 8

| Klasse | FN |
|---|---:|
| 8 Ausfall/leere Ausgabe (Zeile ohne Zelle) | 8 |
| 1 Wert im Text, falsche Zelle gelesen | 4 |
| 1 Wert im Text, Schluessel nicht gefunden (Zeile/Spalte) | 3 |
| 10 Wert im Text nicht vorhanden | 2 |
| 9 nur gerundet im Text | 2 |

| Klasse | FP |
|---|---:|
| 2/3 falsche Zeile oder Spalte (nicht trennbar) | 4 |
| 7 Schluessel nicht im Gold (Feldzuordnung oder Goldluecke) | 4 |

Beispiele `8 Ausfall/leere Ausgabe (Zeile ohne Zelle)`:

| Seite | Record | Document | Feld | Gold | Modell | Zeile |
|---|---|---|---|---:|---:|---:|
| FN | `yun2024:8` | PMC2363753 | intervention_group_size | 20.0 | - | - |
| FN | `yun2024:8` | PMC2363753 | comparator_group_size | 20.0 | - | - |
| FN | `yun2024:160` | PMC5056957 | intervention_group_size | 592.0 | - | 8 |

Beispiele `10 Wert im Text nicht vorhanden`:

| Seite | Record | Document | Feld | Gold | Modell | Zeile |
|---|---|---|---|---:|---:|---:|
| FN | `yun2024:10` | PMC2363753 | intervention_group_size | 20.0 | - | - |
| FN | `yun2024:10` | PMC2363753 | comparator_group_size | 20.0 | - | - |

Beispiele `1 Wert im Text, Schluessel nicht gefunden (Zeile/Spalte)`:

| Seite | Record | Document | Feld | Gold | Modell | Zeile |
|---|---|---|---|---:|---:|---:|
| FN | `yun2024:10` | PMC2363753 | comparator_events | 5.0 | - | 1 |
| FN | `yun2024:220` | PMC5459456 | intervention_group_size | 8.0 | - | 1 |
| FN | `yun2024:220` | PMC5459456 | comparator_group_size | 8.0 | - | 1 |

Beispiele `9 nur gerundet im Text`:

| Seite | Record | Document | Feld | Gold | Modell | Zeile |
|---|---|---|---|---:|---:|---:|
| FN | `yun2024:447` | PMC4879328 | intervention_standard_deviation | 2.29 | - | - |
| FN | `yun2024:447` | PMC4879328 | comparator_standard_deviation | 3.84 | - | - |

Beispiele `1 Wert im Text, falsche Zelle gelesen`:

| Seite | Record | Document | Feld | Gold | Modell | Zeile |
|---|---|---|---|---:|---:|---:|
| FN | `yun2024:30` | PMC3003523 | intervention_mean | 38.1 | - | 40 |
| FN | `yun2024:30` | PMC3003523 | intervention_standard_deviation | 9.5 | - | 70 |
| FN | `yun2024:30` | PMC3003523 | comparator_mean | 31.5 | - | 70 |

Beispiele `2/3 falsche Zeile oder Spalte (nicht trennbar)`:

| Seite | Record | Document | Feld | Gold | Modell | Zeile |
|---|---|---|---|---:|---:|---:|
| FP | `yun2024:30` | PMC3003523 | intervention_mean | - | 7.8 | 72 |
| FP | `yun2024:30` | PMC3003523 | intervention_standard_deviation | - | 0.4 | 72 |
| FP | `yun2024:30` | PMC3003523 | comparator_mean | - | 1.7 | 16 |

Beispiele `7 Schluessel nicht im Gold (Feldzuordnung oder Goldluecke)`:

| Seite | Record | Document | Feld | Gold | Modell | Zeile |
|---|---|---|---|---:|---:|---:|
| FP | `yun2024:678` | PMC5777419 | intervention_mean | - | 1.1 | 37 |
| FP | `yun2024:678` | PMC5777419 | intervention_standard_deviation | - | 3.0 | 1 |
| FP | `yun2024:678` | PMC5777419 | comparator_mean | - | 2.9 | 13 |

## p5_103



- Records: 103
- Goldzellen: 423
- FN: 253, FP: 101

| Klasse | FN |
|---|---:|
| 8 Ausfall/leere Ausgabe (Zeile ohne Zelle) | 138 |
| 1 Wert im Text, falsche Zelle gelesen | 48 |
| 9 nur gerundet im Text | 26 |
| 10 Wert im Text nicht vorhanden | 22 |
| 1 Wert im Text, Schluessel nicht gefunden (Zeile/Spalte) | 19 |

| Klasse | FP |
|---|---:|
| 2/3 falsche Zeile oder Spalte (nicht trennbar) | 68 |
| 7 Schluessel nicht im Gold (Feldzuordnung oder Goldluecke) | 21 |
| 4/6/7 Wert gehoert zu anderem Arm/Population/Outcome derselben Publikation | 9 |
| 8 Zahl im Dokument nicht gefunden | 3 |

Beispiele `9 nur gerundet im Text`:

| Seite | Record | Document | Feld | Gold | Modell | Zeile |
|---|---|---|---|---:|---:|---:|
| FN | `yun2024:6` | PMC1574360 | intervention_standard_deviation | 1.37 | - | - |
| FN | `yun2024:6` | PMC1574360 | comparator_standard_deviation | 0.32 | - | - |
| FN | `yun2024:113` | PMC4319071 | comparator_standard_deviation | 81.63 | - | - |

Beispiele `8 Ausfall/leere Ausgabe (Zeile ohne Zelle)`:

| Seite | Record | Document | Feld | Gold | Modell | Zeile |
|---|---|---|---|---:|---:|---:|
| FN | `yun2024:30` | PMC3003523 | intervention_group_size | 393.0 | - | 1 |
| FN | `yun2024:30` | PMC3003523 | intervention_mean | 38.1 | - | 40 |
| FN | `yun2024:30` | PMC3003523 | intervention_standard_deviation | 9.5 | - | 70 |

Beispiele `1 Wert im Text, Schluessel nicht gefunden (Zeile/Spalte)`:

| Seite | Record | Document | Feld | Gold | Modell | Zeile |
|---|---|---|---|---:|---:|---:|
| FN | `yun2024:54` | PMC3195393 | intervention_group_size | 562.0 | - | 111 |
| FN | `yun2024:54` | PMC3195393 | comparator_group_size | 463.0 | - | 111 |
| FN | `yun2024:114` | PMC4319071 | comparator_standard_deviation | 1.67 | - | 268 |

Beispiele `10 Wert im Text nicht vorhanden`:

| Seite | Record | Document | Feld | Gold | Modell | Zeile |
|---|---|---|---|---:|---:|---:|
| FN | `yun2024:85` | PMC3687098 | intervention_events | 6953.0 | - | - |
| FN | `yun2024:85` | PMC3687098 | comparator_events | 6403.0 | - | - |
| FN | `yun2024:84` | PMC3687098 | intervention_events | 178.0 | - | - |

Beispiele `7 Schluessel nicht im Gold (Feldzuordnung oder Goldluecke)`:

| Seite | Record | Document | Feld | Gold | Modell | Zeile |
|---|---|---|---|---:|---:|---:|
| FP | `yun2024:85` | PMC3687098 | intervention_mean | - | 0.9 | 67 |
| FP | `yun2024:85` | PMC3687098 | comparator_mean | - | 0.93 | 67 |
| FP | `yun2024:117` | PMC4323894 | comparator_events | - | 2.0 | 1 |

Beispiele `2/3 falsche Zeile oder Spalte (nicht trennbar)`:

| Seite | Record | Document | Feld | Gold | Modell | Zeile |
|---|---|---|---|---:|---:|---:|
| FP | `yun2024:84` | PMC3687098 | intervention_events | - | 2.3 | 81 |
| FP | `yun2024:84` | PMC3687098 | comparator_events | - | 1.8 | 91 |
| FP | `yun2024:86` | PMC3687098 | intervention_events | - | 0.1 | 40 |

Beispiele `1 Wert im Text, falsche Zelle gelesen`:

| Seite | Record | Document | Feld | Gold | Modell | Zeile |
|---|---|---|---|---:|---:|---:|
| FN | `yun2024:113` | PMC4319071 | intervention_group_size | 456.0 | - | 1 |
| FN | `yun2024:113` | PMC4319071 | intervention_mean | 167.61 | - | 114 |
| FN | `yun2024:113` | PMC4319071 | comparator_group_size | 459.0 | - | 1 |

Beispiele `4/6/7 Wert gehoert zu anderem Arm/Population/Outcome derselben Publikation`:

| Seite | Record | Document | Feld | Gold | Modell | Zeile |
|---|---|---|---|---:|---:|---:|
| FP | `yun2024:113` | PMC4319071 | intervention_group_size | - | 459.0 | 1 |
| FP | `yun2024:110` | PMC4319071 | intervention_group_size | - | 456.0 | 1 |
| FP | `yun2024:114` | PMC4319071 | intervention_group_size | - | 459.0 | 1 |

Beispiele `8 Zahl im Dokument nicht gefunden`:

| Seite | Record | Document | Feld | Gold | Modell | Zeile |
|---|---|---|---|---:|---:|---:|
| FP | `yun2024:151` | PMC4996097 | intervention_mean | - | 11609.0 | - |
| FP | `yun2024:151` | PMC4996097 | intervention_mean | - | 17310.0 | - |
| FP | `yun2024:151` | PMC4996097 | comparator_mean | - | 18177.0 | - |

## hybrid_699

GLM auf 596 Records plus P5 auf 102; gemessene Klassifikation uebernommen



- FN: 759, FP: 507

| Klasse | FN |
|---|---:|
| 10 Information im Dokument nicht vorhanden | 164 |
| 1 Wert im Prompt, nicht ausgegeben | 118 |
| 1 Wert im Text, falsch gebunden (Zeile/Spalte/Arm/Zeitpunkt nicht trennbar) | 295 |
| 0 leere Modellausgabe (kein Lesen, kein Ausfall) | 182 |

| Klasse | FP |
|---|---:|
| 9 Einheit/Skalierung (Faktor oder Rate als Anzahl) | 40 |
| 1 falscher Wert an vorhandenem Schluessel (Bindung) | 270 |
| 7 abweichendes Outcome (Wert eines anderen Records derselben Publikation) | 160 |
| 8 Zahl steht nirgends im Dokument | 10 |
| 8 doppelte Zelle | 4 |
| 5 falscher Zeitpunkt (Baseline- oder Aenderungswert) | 22 |
| 7 falsches Feld | 1 |

