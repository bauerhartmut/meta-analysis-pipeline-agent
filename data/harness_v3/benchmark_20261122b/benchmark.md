# Harness v3 — Benchmark

Erzeugt: 2026-11-22 18:04 · Selbsttest: bestanden

| Variante | Umfang | TP | FP | FN | Precision | Recall | F1 |
|---|---|---:|---:|---:|---:|---:|---:|
| A | end_to_end | 2027 | 511 | 746 | 0.7987 | 0.7310 | 0.7633 |
| A | conditional | 2027 | 511 | 630 | 0.7987 | 0.7629 | 0.7804 |
| B | end_to_end | 2027 | 496 | 746 | 0.8034 | 0.7310 | 0.7655 |
| B | conditional | 2027 | 496 | 630 | 0.8034 | 0.7629 | 0.7826 |

- Filter B: Treffer TP 0 / FP 15 · Regeln H3-EVT-001, H3-SD-002

## Evidenz und Kosten

- Evidenzabdeckung: 0.0 (v2_zeilen_tragen_keine_evidence_ids)
- Antwort-Tokens je Record: 3100.5 · Sekunden je Record: 21.78

## FP nach Fehlerklasse

| Klasse | Anzahl | Anteil |
|---|---:|---:|
| fehlende_evidenz | 554 | 1.0000 |
