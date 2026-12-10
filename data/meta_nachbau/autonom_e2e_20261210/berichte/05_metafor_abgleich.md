# Schritt 5b: unabhaengige Gegenrechnung in R `metafor`

R 5.2.1 (`rma`, `method="REML"`, `test="knha"`). Eingabe ist `metafor_eingabe.csv`: genau die yi/vi-Werte, die der Harness gepoolt hat, plus die gedruckten 2x2-Zellen.

| Kennzahl | R `metafor` | Harness | Abweichung |
|---|---|---|---|
| k | 3 | 3 | - |
| g (REML) | -1.1629737663 | -1.1629740593 | 2.93e-07 |
| 95 %-KI unten (HKSJ) | -1.7412888489 | -1.7412897345 | 8.86e-07 |
| 95 %-KI oben (HKSJ) | -0.5846586836 | -0.5846583841 | 3.00e-07 |
| tau^2 | 0.0000000000 | 0.0000036761 | 3.68e-06 |
| I^2 (%) (Fixed-Effect-Gewichte) | 0.00000000 | 0.00000000 | 0.00e+00 |
| Q (Lehrbuch, Fixed-Effect-Gewichte) | 0.5950804944 | 0.5950804944 | 4.89e-13 |
| I^2 (%) nach `metafor` (RE-Gewichte) | 0.00000000 | nicht verglichen (andere Definition) | - |
| ln(OR) (REML) | -2.1401494689 | -2.1401496276 | 1.59e-07 |
| ln(OR) KI unten (HKSJ) | -3.2124819577 | -3.2124824442 | 4.87e-07 |
| ln(OR) KI oben (HKSJ) | -1.0678169802 | -1.0678168110 | 1.69e-07 |

**Groesste Abweichung: 3.68e-06** (Ziel: < 1e-5).
