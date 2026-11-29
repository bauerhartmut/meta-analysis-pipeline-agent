# Phase 5: Rohwertabgleich der Pipeline-Zeilen

Gepaart wird ueber den **gedruckten Rohwert** (0,5 % relativ), nicht ueber die Naehe zweier g-Werte. Armwerte sind mit dem Zeilenschema der Pipeline nicht vergleichbar und zaehlen nicht als Treffer.

| Kennzahl | Wert |
|---|---:|
| Goldeffekte | 12 |
| ueber Rohwert pruefbar | 7 |
| davon Rohwert gelesen | **4** |
| nur als Armwerte berichtet (nicht pruefbar) | 5 |

## Einzelpruefung

| Effekt | Art | Gold-Rohwert | Status | Pipeline-Wert |
|---|---|---:|---|---:|
| S001/R001 | arme | - | nicht pruefbar | - |
| S002/R001 | md | 0.0140 | Rohwert nicht gelesen | - |
| S002/R002 | md | -0.0590 | Rohwert nicht gelesen | - |
| S003/R001 | or | 1.8120 | Rohwert gelesen | 1.8120, 1.8120, 1.8120 |
| S003/R002 | or | 1.2190 | Rohwert gelesen | 1.2190, 1.2190, 1.2190 |
| S004/R001 | arme | - | nicht pruefbar | - |
| S004/R002 | arme | - | nicht pruefbar | - |
| S005/R001 | arme | - | nicht pruefbar | - |
| S006/R001 | f | 4.4300 | Rohwert nicht gelesen | - |
| S006/R002 | arme | - | nicht pruefbar | - |
| S007/R001 | md | 0.2600 | Rohwert gelesen | 0.2600, 0.2600 |
| S007/R002 | md | -0.5200 | Rohwert gelesen | -0.5200, -0.5200 |

## Grenze

Ein gelesener Rohwert ist noch kein reproduzierter Effekt: die Konversion braucht die richtige Skala und Fallzahl. Er belegt nur, dass die Zahl im Output steht - die Voraussetzung dafuer.

Erzeugt von `scripts/phase5_rohwert_abgleich.py`, offline.
