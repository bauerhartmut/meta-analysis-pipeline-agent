# Stufe 2 — Dekomposition gegen Arm B

Bewertet: 50 von 57 Kern-Records (Modus `teilmenge`), 132 Zellen roh, 114 nach Dedupe, Ziel-Feldern und Gatekeeper (16 Dubletten, 0 ausserhalb des Auftrags).

**Achtung:** 7 Records sind unvollstaendig (9 Bloecke ohne Antwort) und deshalb nicht in dieser Messung. Die Zahlen gelten fuer die vollstaendige Teilmenge.


| Stand | TP | FP | FN | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Arm B roh | 166 | 46 | 20 | 0.7830 | 0.8925 | 0.8342 |
| Arm B + Ziel-Felder | 166 | 6 | 20 | 0.9651 | 0.8925 | 0.9274 |
| Stufe 2 (Dekomposition) | 107 | 7 | 79 | 0.9386 | 0.5753 | 0.7133 |

F1-Differenz Stufe 2 minus Arm B mit Ziel-Feldern: **-0.2141**

## Paarweise je Goldzelle (Arm B + Ziel-Felder gegen Stufe 2)

| Treffer | Zellen |
| --- | ---: |
| beide | 107 |
| nur Arm B | 59 |
| nur Stufe 2 | 0 |
| keiner | 20 |

Exakter McNemar (b=59, c=0): **p = 0.0000**

Bootstrap der F1-Differenz (2000 Runden, Records resampelt, Seed 20261206): -0.2164, 95 %-CI [-0.3191; -0.1298], Anteil positiver Ziehungen 0.000.

## Verbleibende Fehler

| FP-Klasse | Zellen |
| --- | ---: |
| `falsche_zeile` | 5 |
| `wert_im_text` | 2 |

| FN-Herkunft | Zellen |
| --- | ---: |
| `tabelle` | 79 |

## Grenzen

- Die Dekomposition liefert je Block Zellen zurueck; gleichlautende Zellen aus Tabelle und Fliesstext werden dedupliziert, sonst zaehlte die Kopie als FP.
- Der Gatekeeper prueft nur die Herkunft, nicht die fachliche Richtigkeit.
- Fehlt ein Block, bricht die Auswertung ab (ausser mit `--auch-unvollstaendig`): ein halber Lauf ist keine Messung.

