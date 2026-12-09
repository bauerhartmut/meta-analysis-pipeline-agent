# Schritt: unabhaengige Gegenrechnung in R `metafor`

R 5.2.1 (`rma`, `method="REML"`, `test="knha"`). Die Eingabe ist die Exportdatei `metafor_eingabe.csv`: genau die yi/vi-Werte, die der Harness gepoolt hat, plus die gedruckten 2x2-Zellen. R rechnet ohne Python-Code.

| Kennzahl | R `metafor` | Harness | Abweichung |
|---|---|---|---|
| k | 5 | 5 | - |
| g (REML) | -0.7276635275 | -0.7276634102 | 1.17e-07 |
| 95 %-KI unten (REML-HKSJ) | -1.8937667894 | -1.8937664055 | 3.84e-07 |
| 95 %-KI oben (REML-HKSJ) | 0.4384397344 | 0.4384395851 | 1.49e-07 |
| 95 %-KI unten (`rma`, gekappt) | -1.8937667894 | nicht verglichen | - |
| 95 %-KI oben (`rma`, gekappt) | 0.4384397344 | nicht verglichen | - |
| tau^2 | 0.5809081623 | 0.5809064497 | 1.71e-06 |
| I^2 (%) (Fixed-Effect-Gewichte) | 72.40577223 | 72.40577223 | 1.16e-11 |
| I^2 (%) nach `metafor` (RE-Gewichte) | 83.54555429 | nicht verglichen (andere Definition) | - |
| Q (Lehrbuch, Fixed-Effect-Gewichte) | 14.4957852514 | 14.4957852514 | 6.01e-12 |
| QE nach `metafor` (RE-Gewichte) | 14.4957852514 | nicht verglichen (andere Definition) | - |
| ln(OR) (REML) | -1.3303505773 | -1.3303504493 | 1.28e-07 |
| ln(OR) KI unten (HKSJ) | -3.4683759518 | -3.4683755373 | 4.15e-07 |
| ln(OR) KI oben (HKSJ) | 0.8076747971 | 0.8076746387 | 1.58e-07 |
| ln(OR) tau^2 | 1.9555559424 | 1.9555525726 | 3.37e-06 |

**Groesste Abweichung: 3.37e-06** (Ziel: < 1e-5).
