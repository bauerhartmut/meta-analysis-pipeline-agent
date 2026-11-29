# Phase 5: deterministische Lesung, Evaluation

Offline, ohne Modellaufruf. Gold, Matching und Metriken der Vorphasen sind unveraendert; die Fallzahl kommt dort aus dem Studiendatensatz, wo die Tabelle sie nicht druckt (je Zeile ausgewiesen).

## Kennzahlen

| Kennzahl | Wert |
|---|---:|
| Goldeffekte | 12 |
| deterministisch abgedeckt | **3** |
| davon ueber Armwerte | 2 |
| davon ueber Rohwert (Regression) | 1 |
| Effektstärke gerechnet | 3 |
| davon innerhalb 1 % des Gold-g | **3** |

## Einzelpruefung

| Effekt | Abdeckung | Rohwert | g deterministisch | g Gold | |diff| | Hinweis |
|---|---|---|---:|---:|---:|---|
| S001/R001 | keine | - | - | 0.005530 | - | keine Armzeile mit diesen Werte (Tabelle ohne M (SD)-Kopf od |
| S002/R001 | keine | - | - | 0.017610 | - |  |
| S002/R002 | Rohwert | -0.059 (SE 0.025) | -0.070267 | -0.070267 | 0.00e+00 | Table A.11: Study 2, Pooling Across Issues |
| S003/R001 | keine | - | - | 0.326902 | - |  |
| S003/R002 | keine | - | - | 0.108905 | - |  |
| S004/R001 | Armwerte | AI 4.17 (0.62) / Human 4.21 (0.51) | -0.070311 | -0.070311 | 0.00e+00 | AI vs. Human (Message Source) | uncertain |
| S004/R002 | Armwerte | AI 3.85 (0.87) / Human 3.88 (0.81) | -0.035622 | -0.035622 | 0.00e+00 | AI vs. Human (Message Source) | uncertain |
| S005/R001 | keine | - | - | -0.131359 | - | keine Armzeile mit diesen Werte (Tabelle ohne M (SD)-Kopf od |
| S006/R001 | keine | - | - | 0.148504 | - |  |
| S006/R002 | keine | - | - | 0.195395 | - | keine Armzeile mit diesen Werte (Tabelle ohne M (SD)-Kopf od |
| S007/R001 | keine | - | - | 0.022318 | - |  |
| S007/R002 | keine | - | - | -0.052794 | - |  |

## Substitutionstest

| Groesse | Basis | nach Substitution | |diff| |
|---|---:|---:|---:|
| Pooled g | 0.022627 | 0.022627 | 0.00e+00 |
| SE | 0.035987 | 0.035987 | 0.00e+00 |
| KI unten | -0.047906 | -0.047906 | 0.00e+00 |
| KI oben | 0.093161 | 0.093161 | 0.00e+00 |
| tau^2 | 0.010117 | 0.010117 | 0.00e+00 |
| I^2 | 75.967717 | 75.967717 | 0.00e+00 |

Erzeugt von `scripts/phase5_deterministisch_eval.py`, offline.
