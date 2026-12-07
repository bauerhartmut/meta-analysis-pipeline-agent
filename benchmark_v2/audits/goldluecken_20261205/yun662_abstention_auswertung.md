# Option B: 42 Abstention-Records mit dem Original-Harness bei 28k

Lauf `run_yun662_abstention_28k`: 42 Aufrufe, Modell `glm`, `reasoning_effort=low`,
`--workers 1`, Budget 27744 Zeichen, Original-Harness
(`jats_eingabe.baue_eingabe`, keine Kompression). Auswahl aus dem Trockenlauf
`84` (Records mit mindestens einem FN der Klasse `keine_zellen`).

## Die 42 Records

| Groesse | Wert |
| --- | ---: |
| Records | 42 |
| Goldzellen | 172 |
| davon im 28k-Input belegt (Trockenlauf 84) | 136 |
| Antworten **mit** Zellen | **29** |
| Antworten weiterhin ohne Zellen | 13 |
| Zellen vorher / nachher | 0 / 97 |

| Bilanz der 42 | TP | FP | FN |
| --- | ---: | ---: | ---: |
| Variantenlauf (vorher) | 0 | 0 | 172 |
| Original 28k (nachher) | 71 | 26 | 101 |

## Kombinierte 662er-Bilanz (Stufe 1, alle Goldzellen)

| Lauf | TP | FP | FN | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Variante 14k (Lauf 1) | 1944 | 355 | 815 | 0.8456 | 0.7046 | 0.7687 |
| **662 gesamt, 42 ersetzt** | 2015 | 381 | 744 | 0.8410 | 0.7303 | 0.7818 |

Differenz: TP +71, FP +26, FN -71, F1 +0.0131.

## Je Record

| Record | Gold | Zellen vorher | Zellen nachher | TP vorher | TP nachher | FN nachher | FP nachher |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `yun2024:77` | 6 | 0 | 6 | 0 | 6 | 0 | 0 |
| `yun2024:82` | 6 | 0 | 6 | 0 | 6 | 0 | 0 |
| `yun2024:38` | 4 | 0 | 4 | 0 | 4 | 0 | 0 |
| `yun2024:43` | 4 | 0 | 4 | 0 | 4 | 0 | 0 |
| `yun2024:676` | 6 | 0 | 6 | 0 | 4 | 2 | 2 |
| `yun2024:682` | 6 | 0 | 6 | 0 | 4 | 2 | 2 |
| `yun2024:690` | 4 | 0 | 4 | 0 | 4 | 0 | 0 |
| `yun2024:175` | 6 | 0 | 3 | 0 | 3 | 3 | 0 |
| `yun2024:176` | 6 | 0 | 3 | 0 | 3 | 3 | 0 |
| `yun2024:177` | 6 | 0 | 3 | 0 | 3 | 3 | 0 |
| `yun2024:179` | 6 | 0 | 3 | 0 | 3 | 3 | 0 |
| `yun2024:180` | 6 | 0 | 3 | 0 | 3 | 3 | 0 |
| `yun2024:333` | 4 | 0 | 4 | 0 | 3 | 1 | 1 |
| `yun2024:135` | 6 | 0 | 2 | 0 | 2 | 4 | 0 |
| `yun2024:149` | 4 | 0 | 2 | 0 | 2 | 2 | 0 |
| `yun2024:252` | 2 | 0 | 2 | 0 | 2 | 0 | 0 |
| `yun2024:261` | 4 | 0 | 2 | 0 | 2 | 2 | 0 |
| `yun2024:380` | 4 | 0 | 2 | 0 | 2 | 2 | 0 |
| `yun2024:475` | 4 | 0 | 2 | 0 | 2 | 2 | 0 |
| `yun2024:478` | 4 | 0 | 2 | 0 | 2 | 2 | 0 |
| `yun2024:479` | 4 | 0 | 4 | 0 | 2 | 2 | 2 |
| `yun2024:547` | 4 | 0 | 4 | 0 | 2 | 2 | 2 |
| `yun2024:548` | 4 | 0 | 4 | 0 | 2 | 2 | 2 |
| `yun2024:273` | 2 | 0 | 2 | 0 | 1 | 1 | 1 |
| `yun2024:11` | 4 | 0 | 0 | 0 | 0 | 4 | 0 |
| `yun2024:137` | 2 | 0 | 0 | 0 | 0 | 2 | 0 |
| `yun2024:216` | 2 | 0 | 0 | 0 | 0 | 2 | 0 |
| `yun2024:260` | 4 | 0 | 2 | 0 | 0 | 4 | 2 |
| `yun2024:427` | 6 | 0 | 6 | 0 | 0 | 6 | 6 |
| `yun2024:451` | 6 | 0 | 0 | 0 | 0 | 6 | 0 |
| `yun2024:457` | 2 | 0 | 0 | 0 | 0 | 2 | 0 |
| `yun2024:458` | 2 | 0 | 0 | 0 | 0 | 2 | 0 |
| `yun2024:459` | 2 | 0 | 0 | 0 | 0 | 2 | 0 |
| `yun2024:460` | 2 | 0 | 0 | 0 | 0 | 2 | 0 |
| `yun2024:615` | 4 | 0 | 2 | 0 | 0 | 4 | 2 |
| `yun2024:616` | 4 | 0 | 0 | 0 | 0 | 4 | 0 |
| `yun2024:617` | 4 | 0 | 0 | 0 | 0 | 4 | 0 |
| `yun2024:618` | 4 | 0 | 2 | 0 | 0 | 4 | 2 |
| `yun2024:619` | 4 | 0 | 0 | 0 | 0 | 4 | 0 |
| `yun2024:620` | 4 | 0 | 0 | 0 | 0 | 4 | 0 |
| `yun2024:626` | 2 | 0 | 2 | 0 | 0 | 2 | 2 |
| `yun2024:688` | 2 | 0 | 0 | 0 | 0 | 2 | 0 |

## Grenzen

- Die kombinierte Bilanz mischt zwei Harnesses (620 Variante 14k, 42 Original
  28k). Sie ist eine **Simulation** der 662er-Zahl, kein Lauf eines einheitlichen
  Harness auf allen 662 Records.
- Die 42 Records sind kein Zufallssample: sie sind genau die Records, deren
  Antwort im Variantenlauf leer war.
- Ein TP heisst: Wert im Feld und innerhalb der Toleranz getroffen. Die Antwort
  kann zusaetzlich falsche Zellen liefern (FP), das zeigt die FP-Spalte.

