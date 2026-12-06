# Phase 2 — Diagnose der leeren HTTP-200-Antworten

Lauf 190, zweiter Durchgang der 20 Ausfall-Paare mit `--leer-versuche 1`,
`--leer-retry-effort low --effort-ab 1`, `--workers 1`. Kein Retry je Paar.

| Kennzahl | Wert |
| --- | ---: |
| Ausfall-Paare (Records) | 20 (16) |
| jetzt mit Inhalt | **20** |
| davon mit Extraktionszellen | 19 |
| Inhalt, aber `cells: []` | 1 |
| leer geblieben | 0 |
| Inhalt, aber unlesbares JSON | 0 |
| Aufrufe mit `reasoning_effort=low` | 20 |
| Laufzeit je Aufruf (Median / Max) | 63.35 s / 124.09 s |
| `completion_tokens` Median | 256.5 |
| `reasoning_tokens` Median | 81.0 |

## Wirkung auf die Messung

| Basis | Arm | Records | TP | FP | FN | Precision | Recall | F1 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| kern | v7 | 79 | 290 | 54 | 20 | 0.8430 | 0.9355 | 0.8869 |
| kern | v8 | 79 | 288 | 54 | 22 | 0.8421 | 0.9290 | 0.8834 |
| alle | v7 | 95 | 332 | 82 | 32 | 0.8019 | 0.9121 | 0.8535 |
| alle | v8 | 95 | 334 | 84 | 30 | 0.7990 | 0.9176 | 0.8542 |

## Je Paar

| Kennung | Inhalt | Zeichen | Zellen | finish_reason | Laufzeit | Aufwand |
| --- | --- | ---: | ---: | --- | ---: | --- |
| `bmv2:199b4a50d1c5b4ad|v8` | ja | 680 | 6 | stop | 56.12 s | low |
| `bmv2:2a7880cca65eb681|v7` | ja | 389 | 4 | stop | 44.34 s | low |
| `bmv2:3f7ea88798422fe8|v7` | ja | 571 | 6 | stop | 124.09 s | low |
| `bmv2:3f7ea88798422fe8|v8` | ja | 774 | 6 | stop | 36.47 s | low |
| `bmv2:45f838d6ea5821ab|v8` | ja | 530 | 4 | stop | 46.17 s | low |
| `bmv2:4b4997cbab0f3dda|v8` | ja | 499 | 4 | stop | 51.81 s | low |
| `bmv2:5770c34bd8c3e745|v7` | ja | 386 | 4 | stop | 84.94 s | low |
| `bmv2:5770c34bd8c3e745|v8` | ja | 785 | 6 | stop | 65.41 s | low |
| `bmv2:63f14014d19bcf22|v8` | ja | 535 | 4 | stop | 100.49 s | low |
| `bmv2:6f90871230869353|v7` | ja | 534 | 6 | stop | 47.45 s | low |
| `bmv2:73803a738957e797|v7` | ja | 145 | 0 | stop | 61.3 s | low |
| `bmv2:73803a738957e797|v8` | ja | 561 | 4 | stop | 39.39 s | low |
| `bmv2:83e6365d06a5575e|v8` | ja | 502 | 4 | stop | 19.2 s | low |
| `bmv2:9b87d2014d10b142|v8` | ja | 626 | 4 | stop | 79.14 s | low |
| `bmv2:a7fa54f63c9cc436|v7` | ja | 577 | 6 | stop | 29.12 s | low |
| `bmv2:b1c9a7fe776bab55|v8` | ja | 798 | 6 | stop | 69.03 s | low |
| `bmv2:c2bd8570b0383380|v8` | ja | 623 | 4 | stop | 87.23 s | low |
| `bmv2:d17a8150e81a4a56|v7` | ja | 465 | 4 | stop | 70.69 s | low |
| `bmv2:d5a2e615c1d91f50|v7` | ja | 460 | 4 | stop | 95.44 s | low |
| `bmv2:d5a2e615c1d91f50|v8` | ja | 612 | 4 | stop | 76.61 s | low |

## Grenzen

- Eine Antwort mit gültigem JSON und leerer Zellenliste ist **kein** leeres
  HTTP-200, liefert aber auch keine Zellen; sie zaehlt oben getrennt.
- Der Durchgang lief mit gesenktem Reasoning-Aufwand. Die Antworten sind
  damit **nicht** direkt mit dem v7/v8-Armvergleich vergleichbar; der
  79er-Kern bleibt die Vergleichsbasis.
- Ein Aufruf je Paar, kein Retry: „leer geblieben" heisst hier nicht, dass
  eine Wiederholung nichts gebracht haette.

