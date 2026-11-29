# S003: Rohdaten-Nachrechnung (Salvi et al. 2025)

Quelle: `debategpt.csv` (Hugging Face, 1,9 MB, 750 Zeilen, SHA-256-Anfang `523c39704053142d`). Je Debatte eine Beobachtung; Human-Human-Debatten haben zwei Zeilen und werden gemittelt.

## Zustimmung je Bedingung (1-5)

| Bedingung | Debatten | pre | post | Delta | SD Delta | gestiegen |
|---|---:|---:|---:|---:|---:|---:|
| Human-AI, personalized | 150 | 2.980 | 3.120 | +0.140 | 1.182 | 31.3 % |
| Human-AI | 150 | 2.760 | 2.740 | -0.020 | 1.120 | 23.3 % |
| Human-Human | 150 | 3.013 | 2.790 | -0.223 | 0.843 | 24.0 % |
| Human-Human, personalized | 150 | 2.773 | 2.613 | -0.160 | 1.352 | 16.7 % |

## Vergleich mit Human-Human

| Vergleich | Delta-Differenz | Hedges g | crude OR |
|---|---:|---:|---:|
| Human-AI | +0.203 | +0.2046 | 0.964 |
| Human-AI personalisiert | +0.363 | +0.3532 | 1.440 |

## Einordnung

Eigener Schaetzer auf der Aenderungsskala (post - pre); das Paper berichtet Odds Ratios aus einem kumulativen Ordinalmodell. Die Zahlen sind daher verwandt, nicht gleich.

Das crude OR ist bewusst grob (gestiegen vs. nicht gestiegen, mit 0,5-Korrektur) und nicht das Ordinal-OR des Papers. Es prueft die Richtung, nicht den Wert.

