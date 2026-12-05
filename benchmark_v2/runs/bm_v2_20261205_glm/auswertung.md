# Benchmark-v2-Lauf bm_v2_20261205_glm

- Modell: `gwdg/glm-5.3` (Gateway TUDaGPT)
- Prompt-Version: `v6_target_fallback`
- Datensatz: benchmark_v2 2.1.0
- Commit: `d492833bbccc820c6192d47c267d43f8ce07bc7e`
- Zeichenlimit im Prompt: 60000
- Ausgewertete Zeilen: 209

Zelltreffer verlangen den exakten Wert (Toleranz 1e-6 absolut). Eine Zeile ist
exakt, wenn alle Goldzellen getroffen sind und keine zusaetzliche Zelle
vorhergesagt wurde. Coverage zaehlt Goldzellen mit irgendeiner Vorhersage am
selben Feld und Arm, unabhaengig vom Wert.

### Gesamt

| Gruppe | Zeilen | Gold-Zellen | Zell-P | Zell-R | Zell-F1 | Zeilen-P | Zeilen-R | Zeilen-F1 | Coverage (Zellen) | Exakt |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| gesamt | 209 | 810 | 0.800 | 0.421 | 0.552 | 0.695 | 0.316 | 0.434 | 0.447 | 66/209 |

### Je Split

| Gruppe | Zeilen | Gold-Zellen | Zell-P | Zell-R | Zell-F1 | Zeilen-P | Zeilen-R | Zeilen-F1 | Coverage (Zellen) | Exakt |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| train | 90 | 330 | 0.590 | 0.297 | 0.395 | 0.375 | 0.133 | 0.197 | 0.327 | 12/90 |
| dev | 63 | 256 | 1.000 | 0.359 | 0.529 | 1.000 | 0.349 | 0.518 | 0.359 | 22/63 |
| test | 56 | 224 | 0.899 | 0.674 | 0.770 | 0.780 | 0.571 | 0.660 | 0.723 | 32/56 |

### Je Datensatz

| Gruppe | Zeilen | Gold-Zellen | Zell-P | Zell-R | Zell-F1 | Zeilen-P | Zeilen-R | Zeilen-F1 | Coverage (Zellen) | Exakt |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| clean_gold | 33 | 138 | 0.985 | 0.927 | 0.955 | 0.968 | 0.909 | 0.938 | 0.942 | 30/33 |
| challenge_set | 176 | 672 | 0.720 | 0.317 | 0.440 | 0.562 | 0.204 | 0.300 | 0.345 | 36/176 |

### Je Studie

| Studie | Split | Zeilen | Gold-Zellen | Zell-P | Zell-R | Zell-F1 | Exakt |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| NCT03175029 | dev | 42 | 168 | 1.000 | 0.071 | 0.133 | 3/42 |
| NCT01648582 | train | 28 | 128 | 0.697 | 0.359 | 0.474 | 6/28 |
| NCT00811395 | test | 26 | 100 | 0.790 | 0.490 | 0.605 | 8/26 |
| NCT01855919 | train | 23 | 46 | 0.308 | 0.348 | 0.327 | 0/23 |
| NCT01355159 | test | 21 | 88 | 1.000 | 1.000 | 1.000 | 21/21 |
| NCT01027754 | dev | 15 | 60 | 1.000 | 0.933 | 0.966 | 14/15 |
| NCT03423121 | train | 15 | 60 | 0.000 | 0.000 | 0.000 | 0/15 |
| NCT05399485 | test | 7 | 28 | 1.000 | 0.286 | 0.444 | 2/7 |
| NCT00941798 | train | 6 | 14 | 0.625 | 0.714 | 0.667 | 1/6 |
| NCT01166438 | dev | 3 | 12 | 1.000 | 0.667 | 0.800 | 2/3 |
| NCT02447991 | train | 3 | 12 | 0.500 | 0.167 | 0.250 | 0/3 |
| NCT02629861 | train | 3 | 12 | 0.000 | 0.000 | 0.000 | 0/3 |
| NCT01568528 | dev | 2 | 12 | 1.000 | 1.000 | 1.000 | 2/2 |
| NCT01791244 | train | 2 | 12 | 0.333 | 0.167 | 0.222 | 0/2 |
| NCT04415658 | train | 2 | 8 | 1.000 | 1.000 | 1.000 | 2/2 |
| NCT04737265 | train | 2 | 8 | 0.000 | 0.000 | 0.000 | 0/2 |
| NCT00286182 | test | 1 | 4 | 0.333 | 0.500 | 0.400 | 0/1 |
| NCT01952574 | train | 1 | 4 | 0.000 | 0.000 | 0.000 | 0/1 |
| NCT02148445 | train | 1 | 4 | 1.000 | 1.000 | 1.000 | 1/1 |
| NCT02216214 | train | 1 | 4 | 1.000 | 1.000 | 1.000 | 1/1 |
| NCT02638259 | test | 1 | 4 | 1.000 | 1.000 | 1.000 | 1/1 |
| NCT03290391 | train | 1 | 6 | 0.000 | 0.000 | 0.000 | 0/1 |
| NCT03603496 | dev | 1 | 4 | 1.000 | 1.000 | 1.000 | 1/1 |
| NCT04633460 | train | 1 | 6 | 1.000 | 1.000 | 1.000 | 1/1 |
| NCT04907032 | train | 1 | 6 | 0.000 | 0.000 | 0.000 | 0/1 |

### Abdeckung des Laufs

- Verwertbare Antworten: 95
- Gateway-Fehlzeilen (kein HTTP 200): 34
- Goldzeilen ohne Aufruf: 56

**Achtung: Der Lauf ist unvollstaendig.** Fehlende Zeilen zaehlen als Fehlzeile; Recall und Zeilen-Recall sind dadurch nach unten verzerrt.

### Fehlerklassen

- `ok`: 95
- `kein_json`: 48
- `keine_verwertbaren_zellen`: 9
- `json_fehler: Expecting ',' delimiter: line 1 column 840 (char 839)`: 1
