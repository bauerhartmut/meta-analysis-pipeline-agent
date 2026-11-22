# Zusaetzliche FP des v2-Laufs: Zerlegung nach Feld, Arm und Ursache

Stand: 2026-11-22T17:25:05 · v2-Lauf glm_volltext699_v2_20261121 auf der zusammengefuehrten Zeilenmenge gegen Baseline glm_auswertung_20261117, Gold unveraendert, kein Netzaufruf

Quelle: `fp_zerlegung_20261121.json`; dieses Skript erzeugt beide Dateien.

## 0. Zeilenmenge und Selbsttest

| Prüfpunkt | Wert |
|---|---|
| Zeilenmenge v2 | 737 roh -> **699 zusammengefuehrt** |
| Regel | je record_id die letzte Zeile mit Zellen, sonst die erste Zeile |
| Selbsttest | **True** — TP 2027, FP 511, deckungsgleich mit `gesamtbilanz_v2_20261121.json` |

Alle Zahlen unten stehen auf der zusammengefuehrten Zeilenmenge. Der alte Stand („erste Zeile je record_id“) ist zum Abgleich mitgefuehrt, weil er die 19 vom Nachzug geretteten Records nicht liest:

| Groesse | Erstlauf (erste Zeile) | zusammengefuehrt | Differenz |
|---|---:|---:|---:|
| FP v2 | 490 | **511** | +21 |
| TP v2 | 1989 | **2027** | +38 |
| Records in `gemeinsam` | 539 | 546 | +7 |
| Records in `nur_v2` | 90 | 102 | +12 |
| Zusaetzliche FP gesamt | 175 | 194 | +19 |

## 1. Wo die FP-Differenz entsteht

| Groesse | Wert |
|---|---:|
| FP v2 (alle 699) | 511 |
| FP Baseline (alle 699) | 374 |
| Differenz | **+137** |
| davon auf gemeinsam beantworteten Records | 68 |
| davon auf Records, die nur v2 beantwortet hat | 126 |

**Die Praemisse stimmt so nicht.** Die FP-Differenz von +137 Zellen entsteht nicht auf den gemeinsam beantworteten Records, sondern ueberwiegend auf den Records, die die Baseline gar nicht bearbeitet hat: dort hat die Baseline null FP, jede v2-Zelle ist automatisch zusaetzlich. Auf den gemeinsam beantworteten Records stehen 68 v2-Zellen ohne Gegenstueck in der Baseline und 368 Baseline-Zellen ohne Gegenstueck in v2; netto also +17 FP.

| Gruppe | Records | TP v2 | TP Baseline | FP v2 | FP Baseline |
|---|---:|---:|---:|---:|---:|
| beide antworten | 546 | 1823 | 1818 | 385 | 368 |
| nur v2 antwortet | 102 | 204 | 0 | 126 | 0 |
| nur Baseline antwortet | 13 | 0 | 26 | 0 | 6 |

Baseline-TP auf gemeinsam beantworteten Records, fuer die v2 am selben Schluessel keinen TP hat: **28**.

## 2. Zusaetzliche FP auf gemeinsam beantworteten Records

Grundgesamtheit: 546 Records, 68 Zellen ohne Gegenstueck in der Baseline.

### 2.1 Nach Feld

| Feld | Zellen |
|---|---:|
| `comparator_group_size` | 15 |
| `intervention_group_size` | 14 |
| `comparator_mean` | 11 |
| `intervention_mean` | 11 |
| `comparator_events` | 6 |
| `intervention_events` | 4 |
| `intervention_standard_deviation` | 4 |
| `comparator_standard_deviation` | 3 |

### 2.2 Nach Arm

| Arm | Zellen |
|---|---:|
| comparator | 35 |
| intervention | 33 |

### 2.3 Nach Ursache

| Ursache | Zellen | Anteil |
|---|---:|---:|
| `schluessel_ohne_gold` | 38 | 55.9% |
| `wert_im_dokument` | 23 | 33.8% |
| `skalierung` | 4 | 5.9% |
| `wert_nicht_im_dokument` | 2 | 2.9% |
| `wert_anderer_record` | 1 | 1.5% |

### 2.4 Feld mal Ursache

| Feld | Ursache | Zellen |
|---|---|---:|
| `comparator_group_size` | `schluessel_ohne_gold` | 10 |
| `intervention_group_size` | `schluessel_ohne_gold` | 9 |
| `comparator_mean` | `schluessel_ohne_gold` | 8 |
| `intervention_mean` | `schluessel_ohne_gold` | 7 |
| `comparator_group_size` | `wert_im_dokument` | 5 |
| `intervention_group_size` | `wert_im_dokument` | 5 |
| `comparator_events` | `wert_im_dokument` | 4 |
| `intervention_events` | `wert_im_dokument` | 3 |
| `intervention_mean` | `wert_im_dokument` | 2 |
| `intervention_standard_deviation` | `wert_im_dokument` | 2 |
| `comparator_mean` | `wert_nicht_im_dokument` | 1 |
| `intervention_mean` | `skalierung` | 1 |
| `intervention_standard_deviation` | `skalierung` | 1 |
| `comparator_mean` | `skalierung` | 1 |
| `comparator_standard_deviation` | `skalierung` | 1 |
| `comparator_mean` | `wert_im_dokument` | 1 |
| `comparator_standard_deviation` | `wert_im_dokument` | 1 |
| `intervention_events` | `schluessel_ohne_gold` | 1 |
| `comparator_events` | `schluessel_ohne_gold` | 1 |
| `comparator_events` | `wert_anderer_record` | 1 |
| `intervention_mean` | `wert_nicht_im_dokument` | 1 |
| `intervention_standard_deviation` | `schluessel_ohne_gold` | 1 |
| `comparator_standard_deviation` | `schluessel_ohne_gold` | 1 |

### 2.5 Feld mal Arm

| Feld | Arm | Zellen |
|---|---|---:|
| `comparator_group_size` | comparator | 15 |
| `intervention_group_size` | intervention | 14 |
| `comparator_mean` | comparator | 11 |
| `intervention_mean` | intervention | 11 |
| `comparator_events` | comparator | 6 |
| `intervention_events` | intervention | 4 |
| `intervention_standard_deviation` | intervention | 4 |
| `comparator_standard_deviation` | comparator | 3 |

## 3. Zusaetzliche FP auf Records, die nur v2 beantwortet hat

102 Records, 126 Zellen. Die Baseline hat an diesen Records nichts ausgegeben, jede FP ist deshalb zusaetzlich — hier zahlt v2 den Preis fuer die zusaetzliche Abdeckung.

| Feld | Zellen |
|---|---:|
| `intervention_group_size` | 33 |
| `comparator_group_size` | 23 |
| `intervention_mean` | 19 |
| `comparator_mean` | 18 |
| `intervention_standard_deviation` | 10 |
| `comparator_standard_deviation` | 9 |
| `comparator_events` | 8 |
| `intervention_events` | 6 |

| Arm | Zellen |
|---|---:|
| intervention | 68 |
| comparator | 58 |

| Ursache | Zellen | Anteil |
|---|---:|---:|
| `wert_im_dokument` | 62 | 49.2% |
| `schluessel_ohne_gold` | 42 | 33.3% |
| `wert_anderer_record` | 12 | 9.5% |
| `wert_anderer_schluessel` | 6 | 4.8% |
| `dublette` | 3 | 2.4% |
| `wert_nicht_im_dokument` | 1 | 0.8% |

## 4. Wie die Ursachen bestimmt werden

Jede Zelle bekommt genau eine Ursache, geprueft in fester Reihenfolge: `schluessel_ohne_gold` → `dublette` → `wert_anderer_schluessel` → `wert_anderer_record` → `skalierung` → `wert_im_dokument` → `wert_nicht_im_dokument`. Eine Zelle kann mehrere Merkmale tragen; gezaehlt wird das erste zutreffende. `wert_im_dokument` und `wert_nicht_im_dokument` beruhen auf einer Textsuche nach der Zahl im Markdown des Dokuments (mehrere Schreibweisen), nicht auf einer Satzanalyse. Das ist eine Heuristik, keine Einzelfallpruefung.

## 5. Beispiele (maximal 30, nach Gruppe und Ursache sortiert)

| Gruppe | Record | PMC | Feld | Arm | Wert | Ursache |
|---|---|---|---|---|---:|---|
| gemeinsam | yun2024:378 | PMC1475568 | `comparator_events` | comparator | 69 | `schluessel_ohne_gold` |
| gemeinsam | yun2024:468 | PMC5515881 | `comparator_group_size` | comparator | 21 | `schluessel_ohne_gold` |
| gemeinsam | yun2024:469 | PMC5515881 | `comparator_group_size` | comparator | 21 | `schluessel_ohne_gold` |
| gemeinsam | yun2024:470 | PMC5515881 | `comparator_group_size` | comparator | 21 | `schluessel_ohne_gold` |
| gemeinsam | yun2024:471 | PMC5515881 | `comparator_group_size` | comparator | 21 | `schluessel_ohne_gold` |
| gemeinsam | yun2024:480 | PMC5515881 | `comparator_group_size` | comparator | 21 | `schluessel_ohne_gold` |
| gemeinsam | yun2024:515 | PMC4033571 | `comparator_group_size` | comparator | 41 | `schluessel_ohne_gold` |
| gemeinsam | yun2024:655 | PMC5773985 | `comparator_group_size` | comparator | 25 | `schluessel_ohne_gold` |
| gemeinsam | yun2024:656 | PMC5773985 | `comparator_group_size` | comparator | 25 | `schluessel_ohne_gold` |
| gemeinsam | yun2024:657 | PMC5773985 | `comparator_group_size` | comparator | 25 | `schluessel_ohne_gold` |
| gemeinsam | yun2024:659 | PMC5773985 | `comparator_group_size` | comparator | 25 | `schluessel_ohne_gold` |
| gemeinsam | yun2024:153 | PMC5055753 | `comparator_mean` | comparator | 17.5 | `schluessel_ohne_gold` |
| gemeinsam | yun2024:370 | PMC1475568 | `comparator_mean` | comparator | 52 | `schluessel_ohne_gold` |
| gemeinsam | yun2024:377 | PMC1475568 | `comparator_mean` | comparator | 19 | `schluessel_ohne_gold` |
| gemeinsam | yun2024:389 | PMC2974815 | `comparator_mean` | comparator | 71 | `schluessel_ohne_gold` |
| gemeinsam | yun2024:403 | PMC5781260 | `comparator_mean` | comparator | 21 | `schluessel_ohne_gold` |
| gemeinsam | yun2024:462 | PMC5726464 | `comparator_mean` | comparator | 14 | `schluessel_ohne_gold` |
| gemeinsam | yun2024:530 | PMC4411165 | `comparator_mean` | comparator | -1.5 | `schluessel_ohne_gold` |
| gemeinsam | yun2024:560 | PMC3496170 | `comparator_mean` | comparator | 0.2 | `schluessel_ohne_gold` |
| gemeinsam | yun2024:630 | PMC3510731 | `comparator_standard_deviation` | comparator | 3.9 | `schluessel_ohne_gold` |
| gemeinsam | yun2024:378 | PMC1475568 | `intervention_events` | intervention | 78 | `schluessel_ohne_gold` |
| gemeinsam | yun2024:468 | PMC5515881 | `intervention_group_size` | intervention | 19 | `schluessel_ohne_gold` |
| gemeinsam | yun2024:469 | PMC5515881 | `intervention_group_size` | intervention | 19 | `schluessel_ohne_gold` |
| gemeinsam | yun2024:470 | PMC5515881 | `intervention_group_size` | intervention | 19 | `schluessel_ohne_gold` |
| gemeinsam | yun2024:471 | PMC5515881 | `intervention_group_size` | intervention | 19 | `schluessel_ohne_gold` |
| gemeinsam | yun2024:480 | PMC5515881 | `intervention_group_size` | intervention | 19 | `schluessel_ohne_gold` |
| gemeinsam | yun2024:655 | PMC5773985 | `intervention_group_size` | intervention | 25 | `schluessel_ohne_gold` |
| gemeinsam | yun2024:656 | PMC5773985 | `intervention_group_size` | intervention | 25 | `schluessel_ohne_gold` |
| gemeinsam | yun2024:657 | PMC5773985 | `intervention_group_size` | intervention | 25 | `schluessel_ohne_gold` |
| gemeinsam | yun2024:659 | PMC5773985 | `intervention_group_size` | intervention | 25 | `schluessel_ohne_gold` |
