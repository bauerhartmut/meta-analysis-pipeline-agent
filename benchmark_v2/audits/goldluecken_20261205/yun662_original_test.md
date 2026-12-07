# Yun-662: Original-Harness auf der nicht-perfekten Teilmenge (Trockenlauf)

Grundlage: `yun662_volltext_set_v2.json` (662 Records) und die Auswertung `yun662_variante_auswertung.json` (815 FN, 355 FP). Gebaut mit `jats_eingabe.baue_eingabe` (unveraendert, keine Kompression), Prompt wie in `74`/`78`, ohne Netz.

## Teilmenge

| Groesse | Wert |
| --- | ---: |
| Records im Set | 662 |
| davon ohne FP und ohne FN (100 %) | 388 |
| mit mindestens einem FP oder FN | 274 |
| ausgeschlossen: alle Goldzellen nicht im Material | 0 |
| **angefragte Records = API-Aufrufe** | **274** |
| Goldzellen der Teilmenge | 1301 |
| Records ohne jeden Gewinn (nur unbelegte FN, kein FP) | 24 |

## Was der Original-Input zurueckholt

Verlorene Goldzellen der Teilmenge: **815**.

| Lage im gebauten Input | Zellen |
| --- | ---: |
| Original 14k: Wert steht im Input | 541 |
| Original 14k: Wert steht in Tabellenzeile mit Label | 412 |
| Original 14k: nur dort, nicht in der Variante | 0 |
| Original 28k: Wert steht im Input | 613 |
| Original 28k: nur dort, nicht in der Variante | 61 |
| Variante 14k (Lauf 1): Wert steht im Input | 574 |
| Variante 14k: Wert steht in Tabellenzeile mit Label | 424 |
| nur mit Label, in der Variante nicht | 0 |
| nur in der Variante, nicht im Original 14k | 33 |
| zusaetzlich durch 28k statt 14k erreichbar | 72 |

## Die `keine_zellen`-Records

42 Records mit 154 Goldzellen dieser Klasse:

| Lage | Zellen |
| --- | ---: |
| Original 14k: im Input | 99 |
| Original 14k: in Tabellenzeile mit Label | 55 |
| Original 28k: im Input | 136 |
| Variante 14k: im Input | 110 |

## Je Fehlerklasse

| Klasse | Zellen | Original 14k | mit Label | Original 28k | Variante 14k |
| --- | ---: | ---: | ---: | ---: | ---: |
| `wert_im_text` | 291 | 267 | 224 | 281 | 273 |
| `nicht_zelle` | 184 | 152 | 115 | 170 | 166 |
| `gold_nicht_belegt` | 159 | 0 | 0 | 0 | 0 |
| `keine_zellen` | 154 | 99 | 55 | 136 | 110 |
| `rundung_oder_format` | 20 | 19 | 15 | 20 | 20 |
| `feld_vertauscht` | 4 | 2 | 1 | 3 | 3 |
| `wert_nicht_im_text` | 2 | 2 | 2 | 2 | 2 |
| `vorzeichen_abweichend` | 1 | 0 | 0 | 1 | 0 |

## Tabellen und Budget

| Groesse | Original 14k | Variante 14k |
| --- | ---: | ---: |
| Records mit ausgewaehlter Tabelle | 223 | 223 |
| Median Eingabe-Zeichen | 13780 | 13984 |

Bei 28k bleibt jeder Prompt unter dem Limit (0 ueber 60000 Zeichen).

## Grenzen

- Die Messung prueft, ob der Zahlstring im Input steht (und ob er in einer Tabellenzeile mit nicht-leerem Label steht), nicht ob er dort am richtigen Endpunkt haengt.
- Der Vergleich ist ein Trockenlauf: er sagt, was das Modell **sehen** wuerde, nicht was es trifft. Die F1-Zahl kommt erst nach dem Netzlauf.
- Kein HTTP, kein Modellaufruf, keine Aenderung an Gold, Scorer oder Variante.

