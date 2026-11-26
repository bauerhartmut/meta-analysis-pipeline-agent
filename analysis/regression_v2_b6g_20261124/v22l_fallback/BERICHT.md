# V2.2-L: length-Fallback live wiederholen

Stand: 2026-11-26. Lauf 2 der 14 Length-Zeilen, Merge, Auswertung. Kein Diff an
Pipeline-Defaults, keine Empfehlung.

## 1) Lauf 2

Dry-Run vor dem Start: `FALLBACK-LENGTH-LOW: 14 Zeilen, reasoning_effort=low`,
genau die bekannten IDs (63, 65, 66, 130, 159, 209, 213, 304, 525, 556, 557,
558, 582, 624). Lauf mit glm, T 0,0, `max_tokens 32000`, `--prompt-limit 70000`,
`--no-target-fallback`, `--session-tag v22l20261126` (neu gegenueber Lauf 1),
`--workers 2`, `--abbruch-nach-fehler 3`, `--speichere-reasoning`,
`--quelle v22l_fallback`, eigenes Verzeichnis `runs/v22l_fallback/`.

Ergebnis: **14 Zeilen, 0 Wiederaufnahmen, kein Abbruch**; alle 14 `stop`,
davon `yun2024:582` mit leerer Zellenliste (13 Zeichen, wie in Lauf 1); kein
`length`. Provenienz steht in jeder Zeile: `provenienz.quelle = v22l_fallback`,
`provenienz.reasoning_effort = low`, `provenienz.auswahl` gesetzt,
`gateway_params.reasoning_effort = low`, `quelle = v22l_fallback`.
`reasoning_text` ist geschrieben, bei `yun2024:65` und `yun2024:66` mit 0
Zeichen (kein Denktext in der Antwort).

## 2) Merge

`merge_v22l.py`, Ziel `predictions_hybrid_v22l.jsonl`:

| Pruefung | Ergebnis |
|---|---|
| Basiszeilen / Ausgabezeilen | 699 / 699 |
| doppelte IDs | 0 |
| Zielzeilen (`length_ohne_ergebnis`) | 14 |
| ersetzt | 14 |
| Ziel-IDs ohne neue Zeile | keine |
| neue IDs ohne Basiszeile | keine |
| nicht ersetzte Zeilen unveraendert | 685 von 685 |
| Provenienz | 685 `v2_nachzug_20261122`, 14 `v22l_fallback` |

Exit 0, `merge_check.json` liegt daneben.

## 3) Varianten (Scorer Feld+Arm, TOL 1e-6)

| Variante | Split | TP | FP | FN | Precision | Recall | F1 | ΔF1 vs V2.0 |
|---|---|---|---|---|---|---|---|---|
| V2.0 | Dev379 | 1086 | 261 | 385 | 0,806236 | 0,738273 | 0,770759 | – |
| V2.0 | disjunkt320 | 941 | 250 | 361 | 0,790092 | 0,722734 | 0,754914 | – |
| V2.1 | Dev379 | 1086 | 253 | 385 | 0,811053 | 0,738273 | 0,772954 | +0,002195 |
| V2.1 | disjunkt320 | 941 | 224 | 361 | 0,807725 | 0,722734 | 0,762870 | +0,007956 |
| V2.0 + Fallback Lauf 2 | Dev379 | 1118 | 273 | 353 | 0,803738 | 0,760027 | 0,781272 | +0,010513 |
| V2.0 + Fallback Lauf 2 | disjunkt320 | 945 | 252 | 357 | 0,789474 | 0,725806 | 0,756303 | +0,001389 |
| V2.1 + Fallback Lauf 2 | Dev379 | 1118 | 265 | 353 | 0,808388 | 0,760027 | 0,783462 | +0,012703 |
| V2.1 + Fallback Lauf 2 | disjunkt320 | 945 | 226 | 357 | 0,807003 | 0,725806 | 0,764254 | +0,009340 |
| V2.0 + Fallback Lauf 1 | Dev379 | 1120 | 269 | 351 | 0,806335 | 0,761387 | 0,783217 | +0,012458 |
| V2.0 + Fallback Lauf 1 | disjunkt320 | 945 | 254 | 357 | 0,788157 | 0,725806 | 0,755698 | +0,000784 |
| V2.1 + Fallback Lauf 1 | Dev379 | 1120 | 261 | 351 | 0,811007 | 0,761387 | 0,785414 | +0,014655 |
| V2.1 + Fallback Lauf 1 | disjunkt320 | 945 | 226 | 357 | 0,807003 | 0,725806 | 0,764254 | +0,009340 |

Kontrolle: V2.0 und V2.1 treffen die bekannten Zahlen exakt (Dev 1086/261/385
und 1086/253/385, disjunkt 941/250/361 und 941/224/361; F1 wie in
`outcome_filter_phase2/12_minimal_evaluation.json`), Abweichung `false` in allen
vier Faellen.

Lauf 2 gegen Lauf 1: Dev V2.0+FB 1118/273/353 gegen 1120/269/351 (−2 TP, +4 FP,
F1 −0,001945); Dev V2.1+FB 1118/265/353 gegen 1120/261/351 (−2 TP, +4 FP,
F1 −0,001952); disjunkt V2.0+FB 945/252 gegen 945/254 (−2 FP, F1 +0,000605);
disjunkt V2.1+FB in beiden Laeufen identisch (945/226/357, F1 0,764254).

## 4) Streuung je Record (14)

| Record | Split | Gold | Lauf 1 TP/FP/FN | Lauf 2 TP/FP/FN | Zellmenge | Werte | Zellen L1→L2 |
|---|---|---|---|---|---|---|---|
| 63 | Dev | 4 | 4/0/0 | 2/0/2 | verschieden | verschieden | 4→2 |
| 65 | Dev | 4 | 2/0/2 | 4/0/0 | verschieden | verschieden | 2→4 |
| 66 | Dev | 4 | 2/0/2 | 4/0/0 | verschieden | verschieden | 2→4 |
| 130 | Dev | 4 | 2/0/2 | 2/0/2 | gleich | gleich | 2→2 |
| 209 | Dev | 6 | 6/0/0 | 2/4/4 | gleich | **verschieden** | 6→6 |
| 213 | Dev | 6 | 2/4/4 | 2/4/4 | gleich | gleich | 6→6 |
| 304 | Dev | 4 | 2/2/2 | 2/2/2 | gleich | gleich | 4→4 |
| 525 | Dev | 6 | 6/0/0 | 6/0/0 | gleich | gleich | 6→6 |
| 556 | Dev | 6 | 2/0/4 | 2/0/4 | gleich | gleich | 2→2 |
| 557 | Dev | 6 | 4/0/2 | 4/0/2 | gleich | gleich | 4→4 |
| 558 | Dev | 6 | 2/2/4 | 2/2/4 | verschieden | verschieden | 4→4 |
| 159 | disjunkt | 6 | 4/0/2 | 4/0/2 | gleich | gleich | 4→4 |
| 582 | disjunkt | 2 | 0/0/2 | 0/0/2 | gleich | gleich | 0→0 |
| 624 | disjunkt | 2 | 0/4/2 | 0/2/2 | verschieden | verschieden | 4→2 |

Summe ueber die 14 (Gold 66): Lauf 1 **38 TP / 12 FP / 28 FN**, Lauf 2
**36 TP / 14 FP / 30 FN**. Zellmenge gleich in **9 von 14**, auch die Werte
gleich in **8 von 14** (209 hat dieselben Felder, aber andere Werte).
Leere Zeilen: Lauf 1 `582`, Lauf 2 `582` (je 1). Length-Abbrueche: Lauf 1 keine,
Lauf 2 keine.

## 5) FP-Vergleich

| Kennzahl | Wert |
|---|---|
| FP Lauf 1 | 12 |
| FP Lauf 2 | 14 |
| davon gleicher Schluessel (Record, Feld, Arm) in Lauf 2 | 10 |
| davon zusaetzlich wertgleich | 10 |
| nur in Lauf 1 | 2 (`yun2024:624` intervention_mean, comparator_mean) |
| neu in Lauf 2 | 4 (`yun2024:209`: intervention_mean, intervention_standard_deviation, comparator_mean, comparator_standard_deviation) |

Die 10 gemeinsamen FP stehen in `yun2024:213` (4), `yun2024:304` (2),
`yun2024:558` (2), `yun2024:624` (2, die group_size-Zellen). Neu sind nur die
vier Zellen aus `yun2024:209`: derselbe Record lieferte in Lauf 1 sechs TP
(mean/SD beider Arme richtig), in Lauf 2 nur zwei TP und vier FP.

## Nicht geprueft

- Zwei Laeufe, kein dritter; die Streuung ist nur als Differenz Lauf 1 gegen
  Lauf 2 bekannt (9/14 gleiche Zellmenge), nicht als Verteilung.
- Der Session-Tag unterscheidet sich von Lauf 1 (`v22l20261126` gegen den
  Zufallstag der Pilotlaeufe); ob ein Teil der Unterschiede daher kommt, ist
  **nicht geprueft**.
- Prompt-Tokens sind nicht ausgewertet (die Zeile fuehrt sie nicht).
- Die 12/14 FP sind nicht in Klassen zerlegt (Feld nicht gefragt / anderer Wert);
  nur Schluessel und Wertgleichheit sind verglichen.
- Aussagen gelten nur fuer die 14 Records; die uebrigen 685 Zeilen stammen
  unveraendert aus V2.

Keine Empfehlung, gemaess Auftrag.
