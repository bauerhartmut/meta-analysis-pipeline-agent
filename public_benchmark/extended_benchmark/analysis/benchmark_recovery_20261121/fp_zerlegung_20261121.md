# Zusaetzliche FP des v2-Laufs: Zerlegung nach Feld, Arm und Ursache

Stand: 2026-11-22T11:35:58 · v2-Lauf glm_volltext699_v2_20261121 gegen Baseline glm_auswertung_20261117, Gold unveraendert, kein Netzaufruf

Quelle: `fp_zerlegung_20261121.json`; dieses Skript erzeugt beide Dateien.

## 1. Wo die FP-Differenz entsteht

| Groesse | Wert |
|---|---:|
| FP v2 (alle 699) | 490 |
| FP Baseline (alle 699) | 374 |
| Differenz | **+116** |
| davon auf gemeinsam beantworteten Records | 62 |
| davon auf Records, die nur v2 beantwortet hat | 113 |

**Die Praemisse stimmt so nicht.** Die FP-Differenz von +116 Zellen entsteht nicht auf den gemeinsam beantworteten Records, sondern ueberwiegend auf den Records, die die Baseline gar nicht bearbeitet hat: dort hat die Baseline null FP, jede v2-Zelle ist automatisch zusaetzlich. Auf den gemeinsam beantworteten Records stehen 62 v2-Zellen ohne Gegenstueck in der Baseline und 364 Baseline-Zellen ohne Gegenstueck in v2; netto also +13 FP.

| Gruppe | Records | TP v2 | TP Baseline | FP v2 | FP Baseline |
|---|---:|---:|---:|---:|---:|
| beide antworten | 539 | 1805 | 1800 | 377 | 364 |
| nur v2 antwortet | 90 | 184 | 0 | 113 | 0 |
| nur Baseline antwortet | 20 | 0 | 44 | 0 | 10 |

Baseline-TP auf gemeinsam beantworteten Records, fuer die v2 am selben Schluessel keinen TP hat: **28**.

## 2. Zusaetzliche FP auf gemeinsam beantworteten Records

Grundgesamtheit: 539 Records, 62 Zellen ohne Gegenstueck in der Baseline.

### 2.1 Nach Feld

| Feld | Zellen |
|---|---:|
| `comparator_group_size` | 14 |
| `intervention_group_size` | 13 |
| `comparator_mean` | 11 |
| `intervention_mean` | 11 |
| `comparator_events` | 4 |
| `intervention_standard_deviation` | 4 |
| `comparator_standard_deviation` | 3 |
| `intervention_events` | 2 |

### 2.2 Nach Arm

| Arm | Zellen |
|---|---:|
| comparator | 32 |
| intervention | 30 |

### 2.3 Nach Ursache

| Ursache | Zellen | Anteil |
|---|---:|---:|
| `schluessel_ohne_gold` | 38 | 61.3% |
| `wert_im_dokument` | 17 | 27.4% |
| `skalierung` | 4 | 6.5% |
| `wert_nicht_im_dokument` | 2 | 3.2% |
| `wert_anderer_record` | 1 | 1.6% |

### 2.4 Feld mal Ursache

| Feld | Ursache | Zellen |
|---|---|---:|
| `comparator_group_size` | `schluessel_ohne_gold` | 10 |
| `intervention_group_size` | `schluessel_ohne_gold` | 9 |
| `comparator_mean` | `schluessel_ohne_gold` | 8 |
| `intervention_mean` | `schluessel_ohne_gold` | 7 |
| `comparator_group_size` | `wert_im_dokument` | 4 |
| `intervention_group_size` | `wert_im_dokument` | 4 |
| `comparator_events` | `wert_im_dokument` | 2 |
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
| `intervention_events` | `wert_im_dokument` | 1 |
| `comparator_events` | `wert_anderer_record` | 1 |
| `intervention_mean` | `wert_nicht_im_dokument` | 1 |
| `intervention_standard_deviation` | `schluessel_ohne_gold` | 1 |
| `comparator_standard_deviation` | `schluessel_ohne_gold` | 1 |

### 2.5 Feld mal Arm

| Feld | Arm | Zellen |
|---|---|---:|
| `comparator_group_size` | comparator | 14 |
| `intervention_group_size` | intervention | 13 |
| `comparator_mean` | comparator | 11 |
| `intervention_mean` | intervention | 11 |
| `comparator_events` | comparator | 4 |
| `intervention_standard_deviation` | intervention | 4 |
| `comparator_standard_deviation` | comparator | 3 |
| `intervention_events` | intervention | 2 |

## 3. Zusaetzliche FP auf Records, die nur v2 beantwortet hat

90 Records, 113 Zellen. Die Baseline hat an diesen Records nichts ausgegeben, jede FP ist deshalb zusaetzlich — hier zahlt v2 den Preis fuer die zusaetzliche Abdeckung.

| Feld | Zellen |
|---|---:|
| `intervention_group_size` | 30 |
| `comparator_group_size` | 20 |
| `intervention_mean` | 17 |
| `comparator_mean` | 16 |
| `intervention_standard_deviation` | 10 |
| `comparator_standard_deviation` | 9 |
| `comparator_events` | 6 |
| `intervention_events` | 5 |

| Arm | Zellen |
|---|---:|
| intervention | 62 |
| comparator | 51 |

| Ursache | Zellen | Anteil |
|---|---:|---:|
| `wert_im_dokument` | 54 | 47.8% |
| `schluessel_ohne_gold` | 39 | 34.5% |
| `wert_anderer_record` | 10 | 8.8% |
| `wert_anderer_schluessel` | 6 | 5.3% |
| `dublette` | 3 | 2.7% |
| `wert_nicht_im_dokument` | 1 | 0.9% |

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
