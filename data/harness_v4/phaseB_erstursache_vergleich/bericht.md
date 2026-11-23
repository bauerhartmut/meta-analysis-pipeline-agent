# Phase B — Erste Fehlerursache der Bindungsverluste und Systemvergleich

Stand: 23.11.2026 · Dev-Split: 379 Records, 67 Dokumente, 1471 Goldzellen · kein Modellaufruf, kein Netzzugang.

Gold, Matching, Metrikdefinitionen und Splits nur lesend verwendet. Quellen: `fehlermatrix.jsonl` des B6g-Laufs, neu berechnete v4-Kette fuer die Kandidaten- und Zuordnungsfelder, V2-Vorhersagen `predictions_nachzug_20261122.jsonl`, V3-Antworten `model_run_dev40b_20261122/answers.jsonl`.

## 1. Bindungsverluste: genau eine erste Ursache je Goldzelle

Grundmenge: 819 Goldzellen mit Goldwert im Text, mindestens einem Wertkandidaten und ohne entschiedenen Kandidaten mit Goldfeld.
Die Ursache wird in Kettenreihenfolge bestimmt; die erste zutreffende Zeile gilt.

| Erste Ursache | Zellen | Anteil | Bedeutung |
|---|---:|---:|---|
| `semantik_ohne_hypothese` | 363 | 44,32 % | Goldwertkandidat traegt keine Arm-/Statistikhypothese |
| `goldarm_nicht_erkannt` | 111 | 13,55 % | Goldstatistik erkannt, Goldarm in keiner Hypothese |
| `goldstatistik_nicht_erkannt` | 158 | 19,29 % | Goldarm erkannt, Goldstatistik in keiner Hypothese |
| `hypothese_ohne_goldbezug` | 30 | 3,66 % | Hypothesen vorhanden, aber weder Goldarm noch Goldstatistik |
| `arm_statistik_getrennt` | 19 | 2,32 % | Goldarm und Goldstatistik erkannt, aber nicht an derselben Hypothese |
| `bindung_mehrdeutig_arm` | 39 | 4,76 % | Goldarm und Goldstatistik vorhanden, Arm mehrdeutig |
| `bindung_mehrdeutig_statistik` | 47 | 5,74 % | Goldarm und Goldstatistik vorhanden, Statistikart mehrdeutig |
| `feld_anders_gebunden` | 52 | 6,35 % | Kandidat mit Goldarm und Goldstatistik auf anderes Feld gebunden |
| **Summe** | **819** | **100,00 %** | |

Kontrollrechnung: die Summe der Ursachen entspricht der Zahl der Bindungsverluste; jede Zelle erhaelt genau einen Eintrag.
3 weitere Zellen ohne entschiedenen Goldkandidaten tragen einen Goldwert, der nicht im Text steht; sie gehoeren zum Quellenverlust und bleiben hier aussen vor.
In 20 Zellen traegt ein Kandidat Goldarm und Goldstatistik zugleich und ist mehrdeutig, waehrend ein anderer auf ein anderes Feld gebunden ist. Dort gilt Mehrdeutigkeit als erste Ursache, weil der Kandidat ohne Entscheidung bleibt.

### 1.1 Ursache und Erzeugungspfad des Goldwerts

| Erste Ursache | Tabelle | Prosa | Endpunkt | gemischt |
|---|---:|---:|---:|---:|
| `semantik_ohne_hypothese` | 135 | 182 | 0 | 46 |
| `goldarm_nicht_erkannt` | 17 | 64 | 0 | 30 |
| `goldstatistik_nicht_erkannt` | 1 | 41 | 0 | 116 |
| `hypothese_ohne_goldbezug` | 0 | 14 | 0 | 16 |
| `arm_statistik_getrennt` | 0 | 0 | 0 | 19 |
| `bindung_mehrdeutig_arm` | 0 | 13 | 0 | 26 |
| `bindung_mehrdeutig_statistik` | 0 | 41 | 0 | 6 |
| `feld_anders_gebunden` | 0 | 19 | 0 | 33 |

### 1.2 Ursache und Feld

| Feld | Zellen | haeufigste erste Ursache |
|---|---:|---|
| `intervention_group_size` | 153 | `semantik_ohne_hypothese` 69, `goldarm_nicht_erkannt` 33 |
| `comparator_group_size` | 129 | `semantik_ohne_hypothese` 67, `goldarm_nicht_erkannt` 26 |
| `comparator_mean` | 120 | `goldstatistik_nicht_erkannt` 50, `semantik_ohne_hypothese` 32 |
| `intervention_mean` | 112 | `goldstatistik_nicht_erkannt` 41, `semantik_ohne_hypothese` 24 |
| `comparator_standard_deviation` | 108 | `semantik_ohne_hypothese` 70, `goldarm_nicht_erkannt` 17 |
| `intervention_standard_deviation` | 93 | `semantik_ohne_hypothese` 67, `goldstatistik_nicht_erkannt` 8 |
| `intervention_events` | 54 | `goldstatistik_nicht_erkannt` 25, `semantik_ohne_hypothese` 17 |
| `comparator_events` | 50 | `semantik_ohne_hypothese` 17, `goldstatistik_nicht_erkannt` 13 |

### 1.3 Beispiele

| Record | Feld | Gold | Ursache | Begruendung |
|---|---|---:|---|---|
| `yun2024:116` | `comparator_mean` | 70.0 | `semantik_ohne_hypothese` | keine_hypothese |
| `yun2024:117` | `comparator_mean` | 15.4 | `semantik_ohne_hypothese` | keine_hypothese |
| `yun2024:116` | `comparator_group_size` | 10.0 | `goldarm_nicht_erkannt` | goldarm_fehlt |
| `yun2024:122` | `comparator_group_size` | 93.0 | `goldarm_nicht_erkannt` | goldarm_fehlt |
| `yun2024:114` | `comparator_standard_deviation` | 1.67 | `goldstatistik_nicht_erkannt` | goldstatistik_fehlt |
| `yun2024:138` | `intervention_events` | 32.0 | `goldstatistik_nicht_erkannt` | goldstatistik_fehlt |
| `yun2024:267` | `comparator_mean` | 14.0 | `hypothese_ohne_goldbezug` | weder_goldarm_noch_goldstatistik |
| `yun2024:275` | `comparator_standard_deviation` | 5.0 | `hypothese_ohne_goldbezug` | weder_goldarm_noch_goldstatistik |
| `yun2024:150` | `intervention_mean` | 0.25 | `arm_statistik_getrennt` | hypothesen_getrennt |
| `yun2024:263` | `comparator_events` | 79.0 | `arm_statistik_getrennt` | hypothesen_getrennt |
| `yun2024:110` | `intervention_mean` | 2.5 | `bindung_mehrdeutig_arm` | mehrere_arme_in_hypothesen |
| `yun2024:111` | `intervention_mean` | 2.5 | `bindung_mehrdeutig_arm` | mehrere_arme_in_hypothesen |
| `yun2024:358` | `intervention_group_size` | 287.0 | `bindung_mehrdeutig_statistik` | mehrere_arten_im_satz |
| `yun2024:359` | `intervention_mean` | 4.1 | `bindung_mehrdeutig_statistik` | mehrere_arten_im_satz |
| `yun2024:110` | `intervention_group_size` | 459.0 | `feld_anders_gebunden` | feld_anders_gebunden |
| `yun2024:117` | `comparator_group_size` | 13.0 | `feld_anders_gebunden` | feld_anders_gebunden |

## 2. Systemvergleich auf identischen Records

Schnittmenge: 40 Records, fuer die V2-Vorhersage, V3-Antwort und B6-Zellen vorliegen; 132 Goldzellen. Alle drei Systeme werden mit derselben Regel gemessen: eine Zelle trifft, wenn Feld (inklusive Arm) und Wert innerhalb 1e-6 uebereinstimmen.

| System | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| V2 (699-Nachzug) | 75 | 33 | 57 | 0,6944 | 0,5682 | 0,6250 |
| V3 (Antwort dev40b, Prüfungen an) | 55 | 3 | 77 | 0,9483 | 0,4167 | 0,5789 |
| B6 (v4, Konfliktauflösung) | 10 | 6 | 122 | 0,6250 | 0,0758 | 0,1351 |

Hinweis: V2 und V3 geben Zellen aus dem Modellpfad aus, B6 nur entschiedene Zellen der v4-Kette. Die Zellregel ist identisch, die Zahl der ausgegebenen Zellen unterscheidet sich stark.

### 2.1 Wo jede Zelle landet

| System | richtig | falsche Zelle | keine Zelle |
|---|---:|---:|---:|
| V2 | 75 | 29 | 28 |
| V3 | 55 | 0 | 77 |
| B6 | 10 | 6 | 116 |

### 2.2 Kreuztabelle je Goldzelle

| V2 | V3 | B6 | Zellen |
|---|---|---|---:|
| falsch | falsch | falsch | 55 |
| richtig | richtig | falsch | 45 |
| richtig | falsch | falsch | 20 |
| richtig | richtig | richtig | 8 |
| falsch | richtig | falsch | 2 |
| richtig | falsch | richtig | 2 |

## 3. Bindungsverluste im Vergleichsset

Im 40-Record-Set liegen 72 Bindungsverluste der v4-Kette. Ihre erste Ursache und das Abschneiden der beiden Modellpfade:

| Erste Ursache | Zellen | V2 richtig | V3 richtig |
|---|---:|---:|---:|
| `semantik_ohne_hypothese` | 29 | 18 | 18 |
| `goldarm_nicht_erkannt` | 10 | 9 | 6 |
| `goldstatistik_nicht_erkannt` | 6 | 3 | 3 |
| `arm_statistik_getrennt` | 1 | 0 | 0 |
| `bindung_mehrdeutig_arm` | 19 | 9 | 6 |
| `feld_anders_gebunden` | 7 | 6 | 2 |

## 4. Grenzen

- Die Ursachenzuordnung nutzt ausschliesslich vorhandene Diagnosefelder. Sie sagt, an welcher Stelle die Kette zuerst scheitert, nicht warum der Parser oder die Regel dort scheitert.
- Der Systemvergleich umfasst nur die 40 Dev-Records mit V3-Antworten; er ist keine Holdout-Messung und nicht repraesentativ fuer die 379 Dev-Records.
- V2 und V3 stammen aus Modelllaeufen, B6 ist eine regelbasierte Kette ohne Modellpfad. Der Vergleich misst Systeme, nicht Regeln.
- Keine Regel, kein Gold, kein Split und keine Metrik wurde geaendert.

## 5. Reproduktion

```bash
PYTHONIOENCODING=utf-8 .venv/bin/python scripts/v4_phaseB_erstursache_vergleich.py
```

Artefakte: `erstursachen.jsonl` (eine Zeile je Goldzelle), `zusammenfassung.json`, `bericht.md`.
