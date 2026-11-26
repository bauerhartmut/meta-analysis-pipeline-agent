# Experiment 14: 18-Zellen-Pilot mit Zellennachweis

Stand: 26.11.2026 · Dev379 · eingefrorener Kandidatensatz
`sha256 be4afb54ec1a3e9d` · 18 Zellen

## Ergebnis

- Ersetzungen: **13**, Beibehaltungen: **5**
- davon fachlich korrekt (Pilotwert = Goldwert): **13**
- davon falsch: **0**

| Stand | TP | FP | FN | F1 |
|---|---:|---:|---:|---:|
| Baseline V2 + Pass 2B | 1127 | 273 | 344 | 0.7851 |
| mit Pilot | 1140 | 260 | 331 | 0.7941 |
| **Differenz** | +13 | -13 | -13 | **+0.0091** |

## Einzelentscheidungen

| Record | Feld | Entscheidung | Wert | Gold | korrekt |
|---|---|---|---:|---:|---|
| `yun2024:110` | `intervention_mean` | ersetzen | 2.5 | 2.5 | ja |
| `yun2024:110` | `comparator_mean` | ersetzen | 2.84 | 2.84 | ja |
| `yun2024:111` | `intervention_mean` | ersetzen | 2.5 | 2.5 | ja |
| `yun2024:111` | `comparator_mean` | ersetzen | 2.84 | 2.84 | ja |
| `yun2024:112` | `intervention_mean` | ersetzen | 167.61 | 167.61 | ja |
| `yun2024:112` | `comparator_mean` | ersetzen | 158.67 | 158.67 | ja |
| `yun2024:113` | `intervention_mean` | ersetzen | 167.61 | 167.61 | ja |
| `yun2024:114` | `intervention_mean` | ersetzen | 2.17 | 2.17 | ja |
| `yun2024:114` | `comparator_mean` | ersetzen | 2 | 2 | ja |
| `yun2024:115` | `intervention_mean` | ersetzen | 2.17 | 2.17 | ja |
| `yun2024:680` | `comparator_mean` | behalten | — | 2.5 | nein |
| `yun2024:680` | `comparator_sd` | behalten | — | 0.6 | nein |
| `yun2024:681` | `comparator_mean` | ersetzen | 27.4 | 27.4 | ja |
| `yun2024:683` | `comparator_mean` | ersetzen | 2.5 | 2.5 | ja |
| `yun2024:683` | `comparator_sd` | behalten | — | 0.6 | nein |
| `yun2024:684` | `comparator_mean` | ersetzen | 27.4 | 27.4 | ja |
| `yun2024:99` | `intervention_group_size` | behalten | — | 40 | nein |
| `yun2024:99` | `comparator_group_size` | behalten | — | 37 | nein |

## Was der Pilot belegt

Bei eindeutiger Zellbindung liest das Modell den Wert zuverlaessig: **13 von 13 Ersetzungen** sind fachlich richtig, **0 falsch**. Es entsteht kein einziges neues Fehlwert-Feld, und weil nur False Negatives angefasst wurden, kann strukturell kein TP verloren gehen: TP 1127 -> 1140, FP 273 -> 260.

Die Hypothese aus Experiment 10 ist damit fuer diesen Zuschnitt bestaetigt: **nicht die Ersetzung selbst schadet, sondern die Ersetzung ohne Quellenbindung.**

## Was der Pilot nicht belegt

- **Die Auswahl der Zellen stammt aus dem Goldvergleich.** Die 18 Zellen wurden gefunden, weil bekannt war, dass V2 dort falsch liegt. Ob ein Produktivsystem diese Konflikte ohne Gold entdeckt, ist mit diesem Pilot nicht beantwortet - und genau das ist die offene Frage.
- Ueber Felder, in denen V2 heute **richtig** liegt, sagt der Pilot nichts. Dort bleibt das Risiko aus Experiment 10 (6 Korrekturen gegen 14 Schaeden) unberuehrt.
- Die gezeigte Tabelle ist auf die Fundstelle beschraenkt; das Modell sieht nicht, ob eine andere Tabelle denselben Endpunkt zu einem anderen Zeitpunkt fuehrt.
- Die Beibehaltungen (5 Zellen) sind nicht kostenlos: sie bleiben False Negatives. Sie zeigen aber, dass das Modell bei unklarer Lage nicht raet.

## Beobachtung zur Reproduzierbarkeit

yun2024:680 und yun2024:683 fragen dieselbe Zelle ab (PPD, Placebo, 9 Monate, 2.5 +/- 0.6). Der eine Lauf ersetzte auf 2.5, der andere behielt 2.4. Bei Temperatur 0 ist das ein Hinweis darauf, dass die Entscheidung nicht deterministisch aus dem Prompt folgt; Wiederholbarkeit ist also nicht garantiert.

## Empfehlung

Der Pilot spricht fuer einen **deterministischen Konfliktmelder ohne Gold**: eine Regel, die eine Tabellenzelle mit belegtem Arm, Endpunkt und Zeitpunkt gegen den bestehenden V2-Wert haelt und bei Abweichung eine Nachfrage ausloest. Ob sich das lohnt, laesst sich ohne Modellaufruf messen: wie viele der 169 nie beauftragten Zellen markiert eine solche Regel, und wie viele davon sind tatsaechlich FN? Erst wenn die Trefferquote dieser Vorauswahl belegt ist, ist eine Uebernahme in die Pipeline sinnvoll.
