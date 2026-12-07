# 662er-Variantenlauf: zweistufige Auswertung

Grundlage: `kombiniert` mit 662 Antworten; Scorer aus `71`, Textbasis wie in `75` (Markdown v2 + JATS-Tabellen). Kein neuer Modellaufruf.

## Stufe 1: alle Goldzellen (662 Records, 2.759 Zellen)

| Menge | Records | TP | FP | FN | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Gesamt** | 662 | 2015 | 381 | 744 | 0.8410 | 0.7303 | 0.7818 |
| V2-Baseline (eingefroren) | 662 | 2023 | 360 | 736 | 0.8489 | 0.7332 | 0.7869 |

Modell-Recall ohne nicht belegte Zellen (159) und Ausfälle (0): **0.7750** (2015 von 2600).

## Stufe 2: nur im Material belegte Goldzellen (2.555 Zellen)

| Menge | Records | TP | FP | FN | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Belegt** | 662 | 1970 | 349 | 585 | 0.8495 | 0.7710 | 0.8084 |

Modell-Recall ohne Ausfälle (0): **0.7710** (1970 von 2555).

## Nach Typ

| Stufe | Typ | Records | TP | FP | FN | F1 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| gesamt | binary | 172 | 489 | 65 | 151 | 0.8191 |
| gesamt | continuous | 490 | 1526 | 316 | 593 | 0.7705 |
| material | binary | 172 | 481 | 60 | 120 | 0.8424 |
| material | continuous | 490 | 1489 | 289 | 465 | 0.7980 |

## Arme

| Stufe | Arm | Gold | TP | FP | FN | F1 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| gesamt | intervention | 1380 | 1027 | 186 | 353 | 0.7921 |
| gesamt | comparator | 1379 | 988 | 195 | 391 | 0.7713 |
| material | intervention | 1268 | 999 | 167 | 269 | 0.8209 |
| material | comparator | 1287 | 971 | 182 | 316 | 0.7959 |

## Vertauschungen

- **gesamt:** 42 Zellen (15 Paare, 12 einseitig).
- **material:** 38 Zellen (13 Paare, 12 einseitig).

## Fehlerklassen

- **gesamt FN:** {'rundung_oder_format': 20, 'wert_im_text': 316, 'nicht_zelle': 213, 'gold_nicht_belegt': 159, 'keine_zellen': 29, 'feld_vertauscht': 4, 'wert_nicht_im_text': 2, 'vorzeichen_abweichend': 1}
- **gesamt FP:** {'rundung_oder_format': 22, 'wert_im_text': 350, 'feld_vertauscht': 4, 'wert_nicht_im_text': 2, 'vorzeichen_abweichend': 3}
- **material FN:** {'rundung_oder_format': 20, 'wert_im_text': 316, 'nicht_zelle': 213, 'keine_zellen': 29, 'feld_vertauscht': 4, 'wert_nicht_im_text': 2, 'vorzeichen_abweichend': 1}
- **material FP:** {'rundung_oder_format': 20, 'wert_im_text': 322, 'feld_vertauscht': 4, 'wert_nicht_im_text': 2, 'vorzeichen_abweichend': 1}

## Grenzen

- Stufe 1 enthaelt Goldzellen aus Bildtabellen/Supplements, die im JATS-XML nicht als Text stehen; sie sind fuer den Harness nicht erreichbar.
- Stufe 2 zaehlt eine Zelle als belegt, wenn ihr Wert irgendwo im gerouteten Material als Text vorkommt; das ist eine Obergrenze der Belegbarkeit, keine Zell-zu-Zell-Zuordnung.
- Vollstaendige FP/FN-Listen stehen in der JSON.

