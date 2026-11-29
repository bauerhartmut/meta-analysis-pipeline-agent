# Phase 2D, Schritt 1: Layoutadapter auf S004

Kein Modellaufruf. Geprueft wird nur, was der Adapter aus dem PDF
herausholt und ob das Ergebnis die Zitatpflicht erfuellt.

## Messung

| Kennzahl | Wert |
|---|---:|
| Layoutmodus: Seite mit `4.17` | 7 |
| Textlayer | 87876 Zeichen |
| Text-Heuristik: Bloecke / Zellen | 3 / 0 |
| Layoutadapter: Bloecke | 1 |
| davon mit Zellen | 0 |
| Zellen insgesamt | 0 |
| Zellen mit Spaltenzuordnung | 0 |
| Bloecke nach Zitatpruefung (promptfaehig) | 0 |
| Zeilen mit zwei M(SD)-Paaren | 22 |
| davon als Zahlenpaar im Text belegbar | **14** |

## Befund

**Das Raster ist da.** `pypdf` im Layoutmodus gibt je Zeile die
Spaltenpositionen wieder:

```
Transportation                  3.6 (0.64)        3.32 (0.78)         13.42***           0.038         3.52 (0.71)        3.42 (0.74)           1.91  
```

Der Textlayer verliert genau diese Ordnung - dort steht dieselbe
Zeile als `4.21 (0.51)      4.17 (0.62)` ohne Spaltenkopf und ohne
Zeilentitel in derselben Zeile.

**Drei Ursachen, warum der Adapter trotzdem nichts liefert:**

1. *Caption ohne Titel.* Die Regex verlangte nach der Nummer einen
   Titel; die Zeile `Table 2` (Titel auf der Folgezeile) galt nicht
   als Caption, also oeffnete der Scanner keinen Block. Vor der
   Korrektur: 0 Bloecke, danach: 1.
2. *Kein Zellparser fuer M/SD.* `_parse_layout_row` verlangt ein
   `95% CI a to b`, `_parse_effect_line` ein Effektkeyword (OR/HR/beta).
   Eine ANOVA-Tabelle mit `M (SD)` hat beides nicht - 0 Zellen.
3. *Mehrzeiliger Kopf.* `Human`/`AI` stehen ueber `M (SD)`; die
   Spaltenzuordnung uebernimmt nur die letzte Kopfzeile, und zwei
   gleichnamige Schluessel `M (SD)` fallen im Dict zusammen - die
   Armzuordnung geht verloren (deshalb 0 Zellen mit Spalten).

**Was trotzdem traegt:** das Zahlenpaar je Zeile ist im gespeicherten
Text belegbar - 14 von 22 Zeilen, darunter die Goldzeile
`4.21 (0.51)  4.17 (0.62)` (Policy Support). Die vollstaendige
Layoutzeile ist es nicht (0 von 0), weil sie zusaetzlich F, p und
eta fuehrt und der Zeilentitel an anderer x-Position steht.
Ein Zellparser darf sein Zitat also am Zahlenpaar verankern, nicht
an der ganzen Zeile.

## Antwort auf die Leitfrage

Kann der Adapter die Zuordnung Spaltenkopf - Mittelwert -
Standardabweichung wiederherstellen? **Das Raster ja, die Zuordnung
noch nicht.** Es fehlen drei deterministische Teile (Kopfzeilen
zusammenfuehren, M/SD-Zelle parsen, Zitat am Zahlenpaar verankern),
kein Modellaufruf. Die Daten dafuer sind im Layouttext vorhanden.

## Reproduktion

```
.venv/bin/python.exe scripts/phase2d_s004_layout.py
```
