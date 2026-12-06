# Arm B + Ziel-Felder — Lauf und Vergleich

57 von 57 Records bewertet (Modus `vollstaendig`), Zellen roh 244 (Arm B) / 208 (neuer Lauf).

| Stand | TP | FP | FN | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Arm B roh | 194 | 50 | 22 | 0.7951 | 0.8981 | 0.8435 |
| Arm B + Ziel-Filter (Trockenlauf) | 194 | 8 | 22 | 0.9604 | 0.8981 | 0.9282 |
| Lauf: Ziel-Felder im Prompt | 200 | 8 | 16 | 0.9615 | 0.9259 | 0.9434 |

Differenz zum Trockenlauf: **+0.0152** F1, McNemar p = 0.0312 (b=0, c=6), Bootstrap +0.0155 [+0.0000; +0.0352], Anteil positiver Ziehungen 0.961.

## Was fehlt zu F1 > 0,95

Bei 8 FP und 13 FN fehlen **3 zusaetzliche Treffer** (dann TP 203, F1 0.9508).

## Verbleibende False Positives

| Record | Feld | Arm | Wert | Klasse |
| --- | --- | --- | ---: | --- |
| `081df6a7` | intervention_group_size | intervention | 41 | `falsche_zeile` |
| `081df6a7` | intervention_events | intervention | 5 | `falsche_zeile` |
| `841e8089` | intervention_group_size | intervention | 42 | `falsche_zeile` |
| `6f0bff0a` | intervention_group_size | intervention | 41 | `falsche_zeile` |
| `6f0bff0a` | intervention_events | intervention | 7 | `falsche_zeile` |
| `af549414` | intervention_group_size | intervention | 42 | `falsche_zeile` |
| `de9c5218` | intervention_group_size | intervention | 209 | `wert_im_text` |
| `de9c5218` | comparator_group_size | comparator | 200 | `wert_im_text` |

## Verbleibende False Negatives

| Record | Feld | Arm | Gold | Klasse |
| --- | --- | --- | ---: | --- |
| `61bfffb0` | intervention_group_size | intervention | 75 | `keine_zellen` |
| `61bfffb0` | intervention_events | intervention | 59 | `keine_zellen` |
| `61bfffb0` | comparator_group_size | comparator | 39 | `keine_zellen` |
| `61bfffb0` | comparator_events | comparator | 33 | `keine_zellen` |
| `081df6a7` | intervention_group_size | intervention | 38 | `falsche_zeile` |
| `081df6a7` | intervention_events | intervention | 3 | `falsche_zeile` |
| `841e8089` | intervention_group_size | intervention | 37 | `falsche_zeile` |
| `6f0bff0a` | intervention_group_size | intervention | 38 | `falsche_zeile` |
| `6f0bff0a` | intervention_events | intervention | 4 | `falsche_zeile` |
| `284ddecb` | intervention_group_size | intervention | 42 | `keine_zellen` |
| `284ddecb` | intervention_events | intervention | 5 | `keine_zellen` |
| `284ddecb` | comparator_group_size | comparator | 40 | `keine_zellen` |
| `284ddecb` | comparator_events | comparator | 4 | `keine_zellen` |
| `af549414` | intervention_group_size | intervention | 37 | `falsche_zeile` |
| `de9c5218` | intervention_group_size | intervention | 230 | `wert_im_text` |
| `de9c5218` | comparator_group_size | comparator | 226 | `wert_im_text` |

## Grenzen

- Der Ziel-Feldsatz stammt aus den Feldnamen des Auftrags (`gold.cells[].field`), nie aus Werten; ohne ihn haette der Lauf 50 FP wie Arm B.
- Der Gatekeeper prueft nur die Herkunft, nicht die fachliche Richtigkeit.
- Ein Record ohne Antwort wird nicht mitgezaehlt; fehlende Records sind als Teilmenge ausgewiesen.

