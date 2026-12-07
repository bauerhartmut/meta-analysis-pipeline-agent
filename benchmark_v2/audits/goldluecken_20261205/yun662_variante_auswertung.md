# 662er-Variantenlauf: zweistufige Auswertung

Grundlage: `run_yun662_volltext_variante` mit 662 Antworten; Scorer aus `71`, Textbasis wie in `75` (Markdown v2 + JATS-Tabellen). Kein neuer Modellaufruf.

## Stufe 1: alle Goldzellen (662 Records, 2.759 Zellen)

| Menge | Records | TP | FP | FN | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Gesamt** | 662 | 1944 | 355 | 815 | 0.8456 | 0.7046 | 0.7687 |
| V2-Baseline (eingefroren) | 662 | 2023 | 360 | 736 | 0.8489 | 0.7332 | 0.7869 |

Modell-Recall ohne nicht belegte Zellen (159) und Ausfälle (0): **0.7477** (1944 von 2600).

## Stufe 2: nur im Material belegte Goldzellen (2.555 Zellen)

| Menge | Records | TP | FP | FN | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Belegt** | 662 | 1899 | 324 | 656 | 0.8543 | 0.7432 | 0.7949 |

Modell-Recall ohne Ausfälle (0): **0.7432** (1899 von 2555).

## Nach Typ

| Stufe | Typ | Records | TP | FP | FN | F1 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| gesamt | binary | 172 | 458 | 54 | 182 | 0.7951 |
| gesamt | continuous | 490 | 1486 | 301 | 633 | 0.7609 |
| material | binary | 172 | 450 | 50 | 151 | 0.8174 |
| material | continuous | 490 | 1449 | 274 | 505 | 0.7881 |

## Arme

| Stufe | Arm | Gold | TP | FP | FN | F1 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| gesamt | intervention | 1380 | 984 | 173 | 396 | 0.7757 |
| gesamt | comparator | 1379 | 960 | 182 | 419 | 0.7616 |
| material | intervention | 1268 | 956 | 155 | 312 | 0.8037 |
| material | comparator | 1287 | 943 | 169 | 344 | 0.7862 |

## Vertauschungen

- **gesamt:** 39 Zellen (15 Paare, 9 einseitig).
- **material:** 35 Zellen (13 Paare, 9 einseitig).

## Fehlerklassen

- **gesamt FN:** {'rundung_oder_format': 20, 'wert_im_text': 291, 'nicht_zelle': 184, 'gold_nicht_belegt': 159, 'keine_zellen': 154, 'feld_vertauscht': 4, 'wert_nicht_im_text': 2, 'vorzeichen_abweichend': 1}
- **gesamt FP:** {'rundung_oder_format': 22, 'wert_im_text': 324, 'feld_vertauscht': 4, 'wert_nicht_im_text': 2, 'vorzeichen_abweichend': 3}
- **material FN:** {'rundung_oder_format': 20, 'wert_im_text': 291, 'nicht_zelle': 184, 'keine_zellen': 154, 'feld_vertauscht': 4, 'wert_nicht_im_text': 2, 'vorzeichen_abweichend': 1}
- **material FP:** {'rundung_oder_format': 20, 'wert_im_text': 297, 'feld_vertauscht': 4, 'wert_nicht_im_text': 2, 'vorzeichen_abweichend': 1}

## Grenzen

- Stufe 1 enthaelt Goldzellen aus Bildtabellen/Supplements, die im JATS-XML nicht als Text stehen; sie sind fuer den Harness nicht erreichbar.
- Stufe 2 zaehlt eine Zelle als belegt, wenn ihr Wert irgendwo im gerouteten Material als Text vorkommt; das ist eine Obergrenze der Belegbarkeit, keine Zell-zu-Zell-Zuordnung.
- Vollstaendige FP/FN-Listen stehen in der JSON.

