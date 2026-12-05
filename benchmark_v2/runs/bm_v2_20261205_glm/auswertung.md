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
| gesamt | 209 | 810 | 0.807 | 0.418 | 0.551 | 0.702 | 0.316 | 0.436 | 0.442 | 66/209 |

### Je Split

| Gruppe | Zeilen | Gold-Zellen | Zell-P | Zell-R | Zell-F1 | Zeilen-P | Zeilen-R | Zeilen-F1 | Coverage (Zellen) | Exakt |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| train | 90 | 330 | 0.590 | 0.297 | 0.395 | 0.375 | 0.133 | 0.197 | 0.327 | 12/90 |
| dev | 63 | 256 | 1.000 | 0.359 | 0.529 | 1.000 | 0.349 | 0.518 | 0.359 | 22/63 |
| test | 56 | 224 | 0.920 | 0.665 | 0.772 | 0.800 | 0.571 | 0.667 | 0.705 | 32/56 |

### Je Datensatz

| Gruppe | Zeilen | Gold-Zellen | Zell-P | Zell-R | Zell-F1 | Zeilen-P | Zeilen-R | Zeilen-F1 | Coverage (Zellen) | Exakt |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| clean_gold | 33 | 138 | 0.985 | 0.927 | 0.955 | 0.968 | 0.909 | 0.938 | 0.942 | 30/33 |
| challenge_set | 176 | 672 | 0.728 | 0.314 | 0.439 | 0.571 | 0.204 | 0.301 | 0.339 | 36/176 |

### Abdeckung des Laufs

- Verwertbare Antworten: 94
- Gateway-Fehlzeilen (kein HTTP 200): 35
- Goldzeilen ohne Aufruf: 57

**Achtung: Der Lauf ist unvollstaendig.** Fehlende Zeilen zaehlen als Fehlzeile; Recall und Zeilen-Recall sind dadurch nach unten verzerrt.

### Fehlerklassen

- `ok`: 94
- `kein_json`: 48
- `keine_verwertbaren_zellen`: 9
- `json_fehler: Expecting ',' delimiter: line 1 column 840 (char 839)`: 1
