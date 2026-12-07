# V2-Ersatzbaseline auf den 662 Volltext-Records

Grundlage: `glm_volltext699_v2_20261121` (V2-Prompt, 32k), bewertet auf dem Set aus `yun662_volltext_set.json`: 662 Records, 2759 Goldzellen, 654 mit JATS-Tabellen, 8 mit der Markdown-Quelle.

**Keine neue Messung:** dieselben V2-Antworten wie in `71`, nur auf der neuen Menge und mit dem Volltext-Material als Textbasis. Der Vergleich zum 657er-Set (2.017/360/732) zeigt den Effekt der 5 wieder aufgenommenen Records.

## Gesamt

| Menge | Records | TP | FP | FN | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **662er-Set** | 662 | 2023 | 360 | 736 | 0.8489 | 0.7332 | 0.7869 |
| 657er-Set (alt) | 657 | 2017 | 360 | 732 | 0.8485 | 0.7337 | 0.7870 |

Modell-Recall ohne nicht belegte Zellen (146) und Ausfälle (78): **0.7980** (2023 von 2535). Ohne Antwort: 18 Records.

## Nach Typ

| Typ | Records | TP | FP | FN | F1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| binary | 172 | 500 | 68 | 140 | 0.8278 |
| continuous | 490 | 1523 | 292 | 596 | 0.7743 |

## Arme

| Arm | Gold | TP | FP | FN | F1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| intervention | 1380 | 1027 | 178 | 353 | 0.7946 |
| comparator | 1379 | 996 | 182 | 383 | 0.7790 |

Zellvertauschungen: 37 (14 Paare, 9 einseitig).

## Fehlerklassen

FN: {'gold_nicht_belegt': 146, 'wert_im_text': 296, 'nicht_zelle': 149, 'kein_aufruf': 78, 'rundung_oder_format': 19, 'keine_zellen': 48}

FP: {'vorzeichen_abweichend': 3, 'wert_im_text': 336, 'rundung_oder_format': 21}

## Grenzen

- V2-Antworten sind vom 21.11.2026; sie messen den alten Prompt, nicht den 662er-JATS-Prompt.
- Die 8 Markdown-Records haben keine Tabellen; die 654 JATS-Records schon, aber nur 329 der 388 `<table-wrap>` enthalten eine parsebare `<table>`. 204 Goldzellen stehen in keinem Material; der Materialdeckel liegt bei 92,6 %, nicht bei 95,1 %.
- Vollständige FP/FN-Listen stehen in der JSON.

