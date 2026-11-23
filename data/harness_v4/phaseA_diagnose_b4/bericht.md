# Phase A — Zeilenbindung diagnostizieren (v4)

Stand: 23.11.2026 · Split: dev · Records: 379 · Dokumente: 67 · Goldzellen: 1471 · Kandidaten: 206984

Gold nur lesend verwendet. Keine Aenderung an Gold, Matching, Metrikdefinitionen, Splits, v3 oder Holdout/Validation. Kein Modellaufruf, kein Netzzugang.

## 1. Reproduzierte Ausgangswerte

| Groesse | Wert |
|---|---:|
| Key-Recall (entschieden) | 0,3467 (510/1471) |
| Key-Recall inkl. mehrdeutig | 0,5262 |
| Kandidaten-Precision | 0,4623 |
| Zell-Recall | 0,0986 (145/1471) |
| Zell-Precision | 0,5273 (145/275) |
| entschieden | 275 |
| offen | 1261 |
| nicht gefunden | 1496 |

## 2. Luecke zwischen Key-Recall und Zell-Recall

| Anteil | Zellen |
|---|---:|
| korrekt ausgegeben | 145 |
| Goldkandidat vorhanden, Feld blieb offen | 336 |
| Goldkandidat vorhanden, anderer Wert ausgegeben | 29 |
| kein entschiedener Goldkandidat | 961 |

Die dritte Zeile ist die eigentliche Zeilen-/Semantikfrage: Der richtige Kandidat existiert und ist entschieden, aber die Aufloesung waehlt einen anderen Wert. Die vierte Zeile ist die Bindungsfrage.

## 3. Fehlerklassen

| Klasse | Zellen | Bedeutung |
|---|---:|---|
| `unzureichende_bindung` | 525 | Wert vorhanden, aber kein Kandidat mit Goldfeld |
| `konflikt` | 336 | Goldkandidat vorhanden, Feld blieb offen (conflicting) |
| `falsche_statistik` | 184 | Statistikart verwechselt (Mean/SD/SE/CI/p/N) |
| `fehlender_kandidat` | 135 | Goldwert in keinem Kandidaten enthalten |
| `falscher_arm` | 117 | Wert dem falschen Arm zugeordnet |
| `falscher_zeitpunkt` | 18 | Wert dem falschen Zeitpunkt zugeordnet |
| `falscher_wert` | 11 | anderer Zahlenwert gewaehlt |

Davon beim fehlenden Kandidaten: **38** Goldwerte stehen im Text und wurden nicht extrahiert, **97** stehen gar nicht im Dokumenttext (Gold-/Konvertierungsgrenze, kein Kandidatenfehler).

## 4. Zeilenbindung

- messbare Faelle: 174
- richtige Tabelle und Zeile: 104
- Anteil: 0,5977
- Definition: Anteil der Faelle mit entschiedenem Goldkandidaten, in denen die ausgegebene Zelle dieselbe Tabelle und Zeile bindet

## 5. Fehler je Feld

| Feld | Gold | korrekt | haeufigste Klassen |
|---|---:|---:|---|
| `comparator_events` | 71 | 0 | unzureichende_bindung 31, falsche_statistik 26, fehlender_kandidat 9, konflikt 4 |
| `comparator_group_size` | 364 | 74 | konflikt 150, unzureichende_bindung 91, falscher_arm 30, falscher_zeitpunkt 10 |
| `comparator_mean` | 164 | 4 | unzureichende_bindung 55, falsche_statistik 53, fehlender_kandidat 30, falscher_arm 13 |
| `comparator_standard_deviation` | 137 | 3 | unzureichende_bindung 80, falscher_arm 17, fehlender_kandidat 16, falsche_statistik 11 |
| `intervention_events` | 71 | 0 | falsche_statistik 34, unzureichende_bindung 29, fehlender_kandidat 8 |
| `intervention_group_size` | 364 | 58 | konflikt 132, unzureichende_bindung 104, falscher_arm 35, fehlender_kandidat 11 |
| `intervention_mean` | 163 | 3 | unzureichende_bindung 55, falsche_statistik 42, fehlender_kandidat 33, falscher_arm 16 |
| `intervention_standard_deviation` | 137 | 3 | unzureichende_bindung 80, fehlender_kandidat 23, konflikt 17, falsche_statistik 8 |

## 6. Fallbeispiele (32)

Jeder Fall nennt Record, Feld, Goldwert, Fehlerklasse, gewaehlte Zelle, Goldkandidaten mit Source-IDs, Tabelle/Zeile/Segment, Kopfpfad und Begruendung. Vollstaendige Maschinenfassung: `fehlermatrix.jsonl`.

### Fall 1: `yun2024:116` · `comparator_group_size`

- **Gold:** 10.0 (roh `10`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `falscher_arm` — Wert dem falschen Arm zugeordnet
- **Begruendung:** Statistik 'group_size' erkannt, aber kein Kandidat mit dem Goldarm 'comparator'
- **Gewaehlt:** Status `conflicting`, Wert None, Evidenz E3, Grund `gleichstand_gleicher_evidenz`
- **Gewaehlte Quellen:** PMC4323894#section:group_comparison/023
- **Tabelle:** `—` · Caption: —
- **Kopf:** —
- **Kopfpfad:** —
- **Zeile:** — (`—`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** kein entschiedener Kandidat mit Goldfeld und Goldwert
- **Weitere Kandidaten mit Goldwert:**
  - `PMC4323894|prose|00089` = 10.0 · prose · Kopf `` · Zeile `` · Feld `intervention_group_size` (resolved)
- **Fliesstext:** tanding, induced hypothermia had also been reported in the management of stroke, hypoxic encephalopathy and seizures.[891011]  The therapeutic basis of inducing hypothermia is supported by a neuroprotective effect on the brain following trauma or ischemic insults. Several mechani

### Fall 2: `yun2024:113` · `comparator_group_size`

- **Gold:** 459.0 (roh `459`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `falscher_zeitpunkt` — Wert dem falschen Zeitpunkt zugeordnet
- **Begruendung:** gewaehlt 'baseline', Goldkandidat ''
- **Gewaehlt:** Status `resolved`, Wert 434.0, Evidenz E1, Grund `evidenz_E1_kopf_1_zeile_0_zeitpunkt_baseline_endpunkt_0_tabelle_1_unterstuetzung_3`
- **Gewaehlte Quellen:** PMC4319071#table:01/header:r01c03, PMC4319071#table:01
- **Tabelle:** `—` · Caption: —
- **Kopf:** —
- **Kopfpfad:** —
- **Zeile:** — (`—`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** `PMC4319071|prose|00002` · Wert 459.0 · Pfade prose · Arm comparator · Quellen PMC4319071#section:methods/005
- **Weitere Kandidaten mit Goldwert:**
  - `PMC4319071|table|00285` = 459.0 · table · Kopf `Basic n=459` · Zeile `` · Feld `` (unresolved)
  - `PMC4319071|prose|00002` = 459.0 · prose · Kopf `` · Zeile `` · Feld `comparator_group_size` (resolved)
  - `PMC4319071|prose|00098` = 459.0 · prose · Kopf `` · Zeile `` · Feld `comparator_group_size` (resolved)
  - `PMC4319071|prose|00319` = 459.0 · prose · Kopf `` · Zeile `` · Feld `` (unresolved)
- **Fliesstext:** n and self-regulation processes; n=456), plus (basic intervention additionally targeting environmental-level factors; n=459), and control (generic nutrition information; n=434) group. Participants were recruited from the general population and randomly assigned to a study group.

### Fall 3: `yun2024:114` · `comparator_standard_deviation`

- **Gold:** 1.67 (roh `1.67`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `falsche_statistik` — Statistikart verwechselt (Mean/SD/SE/CI/p/N)
- **Begruendung:** Arm 'comparator' erkannt, aber keine Hypothese mit der Goldstatistik 'standard_deviation'
- **Gewaehlt:** Status `conflicting`, Wert None, Evidenz E1, Grund `gleichstand_gleicher_evidenz`
- **Gewaehlte Quellen:** PMC4319071#table:01/row:19/col:05, PMC4319071#table:01/header, PMC4319071#table:01/row:19
- **Tabelle:** `PMC4319071#table:04` · Caption: Estimated marginal means at baseline and at 1- and 4-month follow-ups and changes over time for the risk groups.a
- **Kopf:** Time point / Fruit (pieces) (n=803) / Vegetables (grams) (n=1014) / High-energy snacks (pieces) (n=808) / Saturated fat (fat points) (n=627) /  /  /  /  / 
- **Kopfpfad:** Vegetables (grams) (n=1014) / Mean change (95% CI)b
- **Zeile:** Basic / 1.67 (0.08) / 0.64 (0.49, 0.78) / 157.78 (3.84) / 28.79 (21.65, 35.94) / 3.26 (0.18) / –1.51 (–1.87, –1.15) / 19.35 (0.42) / –3.30 (–4.03, –2.56) (`PMC4319071#table:04/row:06`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** kein entschiedener Kandidat mit Goldfeld und Goldwert
- **Weitere Kandidaten mit Goldwert:**
  - `PMC4319071|table|00602` = 1.67 · table · Kopf `Vegetables (grams) (n=1014) / Mean change (95% CI)b` · Zeile `1-month follow-up / Basic` · Feld `` (unresolved)
  - `PMC4319071|endpoint|00045` = 1.67 · endpoint · Kopf `Vegetables (grams) (n=1014) / Mean change (95% CI)b` · Zeile `1-month follow-up / Basic` · Feld `` (ambiguous)
  - `PMC4319071|endpoint|00167` = 1.67 · endpoint · Kopf `Vegetables (grams) (n=1014) / Mean change (95% CI)b` · Zeile `1-month follow-up / Basic` · Feld `` (ambiguous)
  - `PMC4319071|endpoint|00270` = 1.67 · endpoint · Kopf `Vegetables (grams) (n=1014) / Mean change (95% CI)b` · Zeile `1-month follow-up / Basic` · Feld `` (ambiguous)
  - `PMC4319071|endpoint|00392` = 1.67 · endpoint · Kopf `Vegetables (grams) (n=1014) / Mean change (95% CI)b` · Zeile `1-month follow-up / Basic` · Feld `` (ambiguous)
- **Fliesstext:** (3.66) | 16.08 (9.34, 22.82) | 4.10 (0.18) | –0.65 (–1.01, –0.28) | 21.13 (0.42) | –1.85 (–2.57, –1.13) | |  | Basic | 1.67 (0.08) | 0.64 (0.49, 0.78) | 157.78 (3.84) | 28.79 (21.65, 35.94) | 3.26 (0.18) | –1.51 (–1.87, –1.15) | 19.35 (0.42) | –3.30 (–4.03, –2.56) | |  | Plus |

### Fall 4: `yun2024:251` · `comparator_group_size`

- **Gold:** 388.0 (roh `388`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `falscher_wert` — anderer Zahlenwert gewaehlt
- **Begruendung:** gewaehlt 393.0, Gold 388.0
- **Gewaehlt:** Status `resolved`, Wert 393.0, Evidenz E1, Grund `evidenz_E1_kopf_1_zeile_1_zeitpunkt_unbekannt_endpunkt_1_tabelle_1_unterstuetzung_3`
- **Gewaehlte Quellen:** PMC5614421#table:02/header:r01c03, PMC5614421#table:02
- **Tabelle:** `PMC5614421#table:02` · Caption: Primary and secondary neonatal outcomes by study group.
- **Kopf:** Outcome / Progesterone n = 406 / Placebo n = 393 / Unadjusted Treatment Effect for Progesterone versus Placebo (95% CI) / Unadjusted p-Value / Adjusted Treatment Effect for Progesterone versus Placebo (95% CI) / Adjusted p-Value#
- **Kopfpfad:** Placebo n = 393
- **Zeile:** Neonatal RDS / 42/402 (10.5) / 41/388 (10.6) / 0.99 (0.65–1.51) / 0.958 / 0.98 (0.64–1.49) / 0.912 (`PMC5614421#table:02/row:01`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** `PMC5614421|table|00116` · Wert 388.0 · Pfade table · Arm comparator · Quellen PMC5614421#table:02/row:01/col:02, PMC5614421#table:02/header, PMC5614421#table:02/row:01
- **Weitere Kandidaten mit Goldwert:**
  - `PMC5614421|table|00116` = 388.0 · table · Kopf `Placebo n = 393` · Zeile `Neonatal RDS` · Feld `comparator_group_size` (resolved)
  - `PMC5614421|table|00138` = 388.0 · table · Kopf `Placebo n = 393` · Zeile `Nil` · Feld `comparator_group_size` (resolved)
  - `PMC5614421|table|00144` = 388.0 · table · Kopf `Placebo n = 393` · Zeile `Mild` · Feld `comparator_group_size` (resolved)
  - `PMC5614421|table|00150` = 388.0 · table · Kopf `Placebo n = 393` · Zeile `Moderate` · Feld `comparator_group_size` (resolved)
  - `PMC5614421|table|00156` = 388.0 · table · Kopf `Placebo n = 393` · Zeile `Severe` · Feld `comparator_group_size` (resolved)
  - `PMC5614421|table|00162` = 388.0 · table · Kopf `Placebo n = 393` · Zeile `Oxygen therapy` · Feld `comparator_group_size` (resolved)
- **Fliesstext:** f respiratory distress syndrome was similar in both study groups—10.5% (42/402) in the progesterone group and 10.6% (41/388) in the placebo group (adjusted relative risk [RR] 0.98, 95% confidence interval [CI] 0.64–1.49, p = 0.912)—as was the severity of any neonatal respiratory

### Fall 5: `yun2024:110` · `comparator_mean`

- **Gold:** 2.84 (roh `2.84`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `konflikt` — Goldkandidat vorhanden, Feld blieb offen (conflicting)
- **Begruendung:** Feld blieb offen: gleichstand_gleicher_evidenz
- **Gewaehlt:** Status `conflicting`, Wert None, Evidenz E1, Grund `gleichstand_gleicher_evidenz`
- **Gewaehlte Quellen:** PMC4319071#table:02/row:05/col:03, PMC4319071#table:02/header, PMC4319071#table:02/row:05
- **Tabelle:** `PMC4319071#table:02` · Caption: Estimated marginal means at baseline and 1- and 4-month follow-ups and changes over time for the total sample (N=1349).a
- **Kopf:** Time point / Fruit (pieces) / Vegetables (grams) / High-energy snacks (pieces) / Saturated fat (fat points) /  /  /  /  / 
- **Kopfpfad:** Saturated fat (fat points) / Mean (SE)
- **Zeile:** Control / 2.00 (0.08) / 0.19 (0.04, 0.33) / 158.67 (3.76) / –0.27 (–6.94, 6.41) / 2.84 (0.13) / –0.37 (–0.62, –0.12) / 17.13 (0.30) / –0.83 (–1.33, –0.33) (`PMC4319071#table:02/row:09`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** `PMC4319071|table|00383` · Wert 2.84 · Pfade table · Arm comparator · Quellen PMC4319071#table:02/row:09/col:06, PMC4319071#table:02/header, PMC4319071#table:02/row:09
- **Weitere Kandidaten mit Goldwert:**
  - `PMC4319071|table|00383` = 2.84 · table · Kopf `Saturated fat (fat points) / Mean (SE)` · Zeile `4-month follow-up / Control` · Feld `comparator_mean` (resolved)
  - `PMC4319071|endpoint|00139` = 2.84 · endpoint · Kopf `Saturated fat (fat points) / Mean (SE)` · Zeile `4-month follow-up / Control` · Feld `comparator_mean` (resolved)
  - `PMC4319071|endpoint|00364` = 2.84 · endpoint · Kopf `Saturated fat (fat points) / Mean (SE)` · Zeile `4-month follow-up / Control` · Feld `comparator_mean` (resolved)
- **Fliesstext:** -up |  |  |  |  |  |  |  |  |  | |  | Control | 2.00 (0.08) | 0.19 (0.04, 0.33) | 158.67 (3.76) | –0.27 (–6.94, 6.41) | 2.84 (0.13) | –0.37 (–0.62, –0.12) | 17.13 (0.30) | –0.83 (–1.33, –0.33) | |  | Basic | 2.14 (0.08) | 0.20 (0.05, 0.34) | 173.28 (3.81) | 10.03 (3.18, 16.89) |

### Fall 6: `yun2024:110` · `intervention_group_size`

- **Gold:** 459.0 (roh `459`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `unzureichende_bindung` — Wert vorhanden, aber kein Kandidat mit Goldfeld
- **Begruendung:** Wert, Arm und Statistik erkannt, Feld aber nicht entschieden gebunden
- **Gewaehlt:** Status `conflicting`, Wert None, Evidenz E3, Grund `gleichstand_gleicher_evidenz`
- **Gewaehlte Quellen:** PMC4319071#section:methods/005
- **Tabelle:** `PMC4319071#table:01` · Caption: Participant characteristics at baseline.
- **Kopf:** Characteristic / Total n=1349 / Control n=434 / Basic n=459 / Plus n=456 / Group comparison, OR (95% CI)a /  /  /  / 
- **Kopfpfad:** Basic n=459
- **Zeile:** — (`—`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** kein entschiedener Kandidat mit Goldfeld und Goldwert
- **Weitere Kandidaten mit Goldwert:**
  - `PMC4319071|table|00285` = 459.0 · table · Kopf `Basic n=459` · Zeile `` · Feld `` (unresolved)
  - `PMC4319071|prose|00002` = 459.0 · prose · Kopf `` · Zeile `` · Feld `comparator_group_size` (resolved)
  - `PMC4319071|prose|00098` = 459.0 · prose · Kopf `` · Zeile `` · Feld `comparator_group_size` (resolved)
  - `PMC4319071|prose|00319` = 459.0 · prose · Kopf `` · Zeile `` · Feld `` (unresolved)
- **Fliesstext:** n and self-regulation processes; n=456), plus (basic intervention additionally targeting environmental-level factors; n=459), and control (generic nutrition information; n=434) group. Participants were recruited from the general population and randomly assigned to a study group.

### Fall 7: `yun2024:110` · `comparator_standard_deviation`

- **Gold:** 2.71 (roh `2.71`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `fehlender_kandidat` — Goldwert in keinem Kandidaten enthalten
- **Begruendung:** Goldwert kommt im Dokumenttext nicht vor (Gold-/Konvertierungsgrenze, kein Kandidatenfehler)
- **Gewaehlt:** Status `conflicting`, Wert None, Evidenz E1, Grund `gleichstand_gleicher_evidenz`
- **Gewaehlte Quellen:** PMC4319071#table:01/row:19/col:05, PMC4319071#table:01/header, PMC4319071#table:01/row:19
- **Tabelle:** `—` · Caption: —
- **Kopf:** —
- **Kopfpfad:** —
- **Zeile:** — (`—`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** kein entschiedener Kandidat mit Goldfeld und Goldwert

### Fall 8: `yun2024:122` · `comparator_group_size`

- **Gold:** 93.0 (roh `93`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `falscher_arm` — Wert dem falschen Arm zugeordnet
- **Begruendung:** Statistik 'group_size' erkannt, aber kein Kandidat mit dem Goldarm 'comparator'
- **Gewaehlt:** Status `not_found`, Wert None, Evidenz , Grund `keine_entschiedene_zuordnung`
- **Gewaehlte Quellen:** —
- **Tabelle:** `PMC4486927#table:01` · Caption: Baseline Patient Characteristics*.
- **Kopf:** Characteristics / SD48W, N = 94 / SD24W, N = 93
- **Kopfpfad:** SD24W, N = 93
- **Zeile:** — (`—`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** kein entschiedener Kandidat mit Goldfeld und Goldwert
- **Weitere Kandidaten mit Goldwert:**
  - `PMC4486927|table|00137` = 93.0 · table · Kopf `SD24W, N = 93` · Zeile `` · Feld `` (unresolved)
  - `PMC4486927|table|00142` = 93.0 · table · Kopf `SD24W, n/N (%)` · Zeile `EVR` · Feld `` (unresolved)
  - `PMC4486927|table|00152` = 93.0 · table · Kopf `SD24W, n/N (%)` · Zeile `ETVR` · Feld `` (unresolved)
  - `PMC4486927|table|00162` = 93.0 · table · Kopf `SD24W, n/N (%)` · Zeile `SVR†` · Feld `` (unresolved)
  - `PMC4486927|table|00172` = 93.0 · table · Kopf `SD24W, n/N (%)` · Zeile `Non-SVR` · Feld `` (unresolved)
  - `PMC4486927|table|00178` = 93.0 · table · Kopf `SD24W, n/N (%)` · Zeile `Relapse` · Feld `` (unresolved)
- **Fliesstext:** 1,200 mg/day, cutoff body weight of 75 kg) were randomly assigned to receive a total duration of 48 (n = 94) or 24 (n = 93) weeks of therapy. The primary endpoint was sustained virologic response (SVR). Baseline patient characteristics to predict SVR were analyzed. Patients recei

### Fall 9: `yun2024:115` · `comparator_group_size`

- **Gold:** 459.0 (roh `459`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `falscher_zeitpunkt` — Wert dem falschen Zeitpunkt zugeordnet
- **Begruendung:** gewaehlt 'baseline', Goldkandidat ''
- **Gewaehlt:** Status `resolved`, Wert 434.0, Evidenz E1, Grund `evidenz_E1_kopf_1_zeile_0_zeitpunkt_baseline_endpunkt_0_tabelle_1_unterstuetzung_3`
- **Gewaehlte Quellen:** PMC4319071#table:01/header:r01c03, PMC4319071#table:01
- **Tabelle:** `—` · Caption: —
- **Kopf:** —
- **Kopfpfad:** —
- **Zeile:** — (`—`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** `PMC4319071|prose|00002` · Wert 459.0 · Pfade prose · Arm comparator · Quellen PMC4319071#section:methods/005
- **Weitere Kandidaten mit Goldwert:**
  - `PMC4319071|table|00285` = 459.0 · table · Kopf `Basic n=459` · Zeile `` · Feld `` (unresolved)
  - `PMC4319071|prose|00002` = 459.0 · prose · Kopf `` · Zeile `` · Feld `comparator_group_size` (resolved)
  - `PMC4319071|prose|00098` = 459.0 · prose · Kopf `` · Zeile `` · Feld `comparator_group_size` (resolved)
  - `PMC4319071|prose|00319` = 459.0 · prose · Kopf `` · Zeile `` · Feld `` (unresolved)
- **Fliesstext:** n and self-regulation processes; n=456), plus (basic intervention additionally targeting environmental-level factors; n=459), and control (generic nutrition information; n=434) group. Participants were recruited from the general population and randomly assigned to a study group.

### Fall 10: `yun2024:117` · `comparator_mean`

- **Gold:** 15.4 (roh `15.4`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `falsche_statistik` — Statistikart verwechselt (Mean/SD/SE/CI/p/N)
- **Begruendung:** Arm 'comparator' erkannt, aber keine Hypothese mit der Goldstatistik 'mean'
- **Gewaehlt:** Status `conflicting`, Wert None, Evidenz E3, Grund `zu_schwach_belegt`
- **Gewaehlte Quellen:** PMC4323894#section:demographic_and_clinical_characteristics/015
- **Tabelle:** `—` · Caption: —
- **Kopf:** —
- **Kopfpfad:** —
- **Zeile:** — (`—`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** kein entschiedener Kandidat mit Goldfeld und Goldwert
- **Weitere Kandidaten mit Goldwert:**
  - `PMC4323894|prose|00011` = 15.4 · prose · Kopf `` · Zeile `` · Feld `intervention_group_size` (resolved)
  - `PMC4323894|prose|00119` = 15.4 · prose · Kopf `` · Zeile `` · Feld `intervention_group_size` (resolved)
  - `PMC4323894|prose|00128` = 15.4 · prose · Kopf `` · Zeile `` · Feld `intervention_group_size` (resolved)
- **Fliesstext:** id better than no cooling. There were 63.2% of patients in cooling group attained good GOS at 6 months compared to only 15.4% in noncooling group (P = 0.007). Interestingly, the analysis at 6 months post-trauma disclosed mild-cooling-treated patients did better than no cooling (7

### Fall 11: `yun2024:251` · `intervention_group_size`

- **Gold:** 402.0 (roh `402`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `falscher_wert` — anderer Zahlenwert gewaehlt
- **Begruendung:** gewaehlt 406.0, Gold 402.0
- **Gewaehlt:** Status `resolved`, Wert 406.0, Evidenz E1, Grund `evidenz_E1_kopf_1_zeile_1_zeitpunkt_unbekannt_endpunkt_1_tabelle_1_unterstuetzung_3`
- **Gewaehlte Quellen:** PMC5614421#table:02/header:r01c02, PMC5614421#table:02
- **Tabelle:** `PMC5614421#table:02` · Caption: Primary and secondary neonatal outcomes by study group.
- **Kopf:** Outcome / Progesterone n = 406 / Placebo n = 393 / Unadjusted Treatment Effect for Progesterone versus Placebo (95% CI) / Unadjusted p-Value / Adjusted Treatment Effect for Progesterone versus Placebo (95% CI) / Adjusted p-Value#
- **Kopfpfad:** Progesterone n = 406
- **Zeile:** Neonatal RDS / 42/402 (10.5) / 41/388 (10.6) / 0.99 (0.65–1.51) / 0.958 / 0.98 (0.64–1.49) / 0.912 (`PMC5614421#table:02/row:01`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** `PMC5614421|table|00113` · Wert 402.0 · Pfade table · Arm intervention · Quellen PMC5614421#table:02/row:01/col:01, PMC5614421#table:02/header, PMC5614421#table:02/row:01
- **Weitere Kandidaten mit Goldwert:**
  - `PMC5614421|table|00113` = 402.0 · table · Kopf `Progesterone n = 406` · Zeile `Neonatal RDS` · Feld `intervention_group_size` (resolved)
  - `PMC5614421|table|00135` = 402.0 · table · Kopf `Progesterone n = 406` · Zeile `Nil` · Feld `intervention_group_size` (resolved)
  - `PMC5614421|table|00141` = 402.0 · table · Kopf `Progesterone n = 406` · Zeile `Mild` · Feld `intervention_group_size` (resolved)
  - `PMC5614421|table|00147` = 402.0 · table · Kopf `Progesterone n = 406` · Zeile `Moderate` · Feld `intervention_group_size` (resolved)
  - `PMC5614421|table|00153` = 402.0 · table · Kopf `Progesterone n = 406` · Zeile `Severe` · Feld `intervention_group_size` (resolved)
  - `PMC5614421|table|00159` = 402.0 · table · Kopf `Progesterone n = 406` · Zeile `Oxygen therapy` · Feld `intervention_group_size` (resolved)
- **Fliesstext:** –76.0, in the placebo group). The incidence of respiratory distress syndrome was similar in both study groups—10.5% (42/402) in the progesterone group and 10.6% (41/388) in the placebo group (adjusted relative risk [RR] 0.98, 95% confidence interval [CI] 0.64–1.49, p = 0.912)—as

### Fall 12: `yun2024:111` · `comparator_mean`

- **Gold:** 2.84 (roh `2.84`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `konflikt` — Goldkandidat vorhanden, Feld blieb offen (conflicting)
- **Begruendung:** Feld blieb offen: gleichstand_gleicher_evidenz
- **Gewaehlt:** Status `conflicting`, Wert None, Evidenz E1, Grund `gleichstand_gleicher_evidenz`
- **Gewaehlte Quellen:** PMC4319071#table:02/row:05/col:03, PMC4319071#table:02/header, PMC4319071#table:02/row:05
- **Tabelle:** `PMC4319071#table:02` · Caption: Estimated marginal means at baseline and 1- and 4-month follow-ups and changes over time for the total sample (N=1349).a
- **Kopf:** Time point / Fruit (pieces) / Vegetables (grams) / High-energy snacks (pieces) / Saturated fat (fat points) /  /  /  /  / 
- **Kopfpfad:** Saturated fat (fat points) / Mean (SE)
- **Zeile:** Control / 2.00 (0.08) / 0.19 (0.04, 0.33) / 158.67 (3.76) / –0.27 (–6.94, 6.41) / 2.84 (0.13) / –0.37 (–0.62, –0.12) / 17.13 (0.30) / –0.83 (–1.33, –0.33) (`PMC4319071#table:02/row:09`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** `PMC4319071|table|00383` · Wert 2.84 · Pfade table · Arm comparator · Quellen PMC4319071#table:02/row:09/col:06, PMC4319071#table:02/header, PMC4319071#table:02/row:09
- **Weitere Kandidaten mit Goldwert:**
  - `PMC4319071|table|00383` = 2.84 · table · Kopf `Saturated fat (fat points) / Mean (SE)` · Zeile `4-month follow-up / Control` · Feld `comparator_mean` (resolved)
  - `PMC4319071|endpoint|00139` = 2.84 · endpoint · Kopf `Saturated fat (fat points) / Mean (SE)` · Zeile `4-month follow-up / Control` · Feld `comparator_mean` (resolved)
  - `PMC4319071|endpoint|00364` = 2.84 · endpoint · Kopf `Saturated fat (fat points) / Mean (SE)` · Zeile `4-month follow-up / Control` · Feld `comparator_mean` (resolved)
- **Fliesstext:** -up |  |  |  |  |  |  |  |  |  | |  | Control | 2.00 (0.08) | 0.19 (0.04, 0.33) | 158.67 (3.76) | –0.27 (–6.94, 6.41) | 2.84 (0.13) | –0.37 (–0.62, –0.12) | 17.13 (0.30) | –0.83 (–1.33, –0.33) | |  | Basic | 2.14 (0.08) | 0.20 (0.05, 0.34) | 173.28 (3.81) | 10.03 (3.18, 16.89) |

### Fall 13: `yun2024:110` · `intervention_mean`

- **Gold:** 2.5 (roh `2.5`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `unzureichende_bindung` — Wert vorhanden, aber kein Kandidat mit Goldfeld
- **Begruendung:** Wert, Arm und Statistik erkannt, Feld aber nicht entschieden gebunden
- **Gewaehlt:** Status `not_found`, Wert None, Evidenz , Grund `keine_entschiedene_zuordnung`
- **Gewaehlte Quellen:** —
- **Tabelle:** `PMC4319071#table:02` · Caption: Estimated marginal means at baseline and 1- and 4-month follow-ups and changes over time for the total sample (N=1349).a
- **Kopf:** Time point / Fruit (pieces) / Vegetables (grams) / High-energy snacks (pieces) / Saturated fat (fat points) /  /  /  /  / 
- **Kopfpfad:** Saturated fat (fat points) / Mean (SE)
- **Zeile:** Basic / 2.14 (0.08) / 0.20 (0.05, 0.34) / 173.28 (3.81) / 10.03 (3.18, 16.89) / 2.50 (0.13) / –0.79 (–1.04, –0.53) / 15.84 (0.31) / –1.77 (–2.82, –1.25) (`PMC4319071#table:02/row:10`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** kein entschiedener Kandidat mit Goldfeld und Goldwert
- **Weitere Kandidaten mit Goldwert:**
  - `PMC4319071|table|00403` = 2.5 · table · Kopf `Saturated fat (fat points) / Mean (SE)` · Zeile `4-month follow-up / Basic` · Feld `` (unresolved)
  - `PMC4319071|table|00423` = 2.5 · table · Kopf `Saturated fat (fat points) / Mean (SE)` · Zeile `4-month follow-up / Plus` · Feld `` (unresolved)
  - `PMC4319071|endpoint|00140` = 2.5 · endpoint · Kopf `Saturated fat (fat points) / Mean (SE)` · Zeile `4-month follow-up / Basic` · Feld `` (ambiguous)
  - `PMC4319071|endpoint|00141` = 2.5 · endpoint · Kopf `Saturated fat (fat points) / Mean (SE)` · Zeile `4-month follow-up / Plus` · Feld `` (ambiguous)
  - `PMC4319071|endpoint|00365` = 2.5 · endpoint · Kopf `Saturated fat (fat points) / Mean (SE)` · Zeile `4-month follow-up / Basic` · Feld `` (ambiguous)
  - `PMC4319071|endpoint|00366` = 2.5 · endpoint · Kopf `Saturated fat (fat points) / Mean (SE)` · Zeile `4-month follow-up / Plus` · Feld `` (ambiguous)
- **Fliesstext:** | 77 (17.7) | 82 (18.0) | 92 (20.0) | 1.01 (0.67, 1.54) | 1.19 (0.79, 1.79) | 1.17 (0.79, 1.75) | |  |  | Venlo | 304 (22.54) | 104 (24.0) | 93 (20.4) | 107 (23.3) | 0.82 (0.56, 1.22) | 1.01 (0.69, 1.49) | 1.23 (0.83, 1.81) | |  |  | Venray | 254 (18.83) | 81 (18.7) | 90 (19.7) |

### Fall 14: `yun2024:110` · `intervention_standard_deviation`

- **Gold:** 2.79 (roh `2.79`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `fehlender_kandidat` — Goldwert in keinem Kandidaten enthalten
- **Begruendung:** Goldwert kommt im Dokumenttext nicht vor (Gold-/Konvertierungsgrenze, kein Kandidatenfehler)
- **Gewaehlt:** Status `not_found`, Wert None, Evidenz , Grund `keine_entschiedene_zuordnung`
- **Gewaehlte Quellen:** —
- **Tabelle:** `—` · Caption: —
- **Kopf:** —
- **Kopfpfad:** —
- **Zeile:** — (`—`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** kein entschiedener Kandidat mit Goldfeld und Goldwert

### Fall 15: `yun2024:123` · `comparator_group_size`

- **Gold:** 93.0 (roh `93`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `falscher_arm` — Wert dem falschen Arm zugeordnet
- **Begruendung:** Statistik 'group_size' erkannt, aber kein Kandidat mit dem Goldarm 'comparator'
- **Gewaehlt:** Status `not_found`, Wert None, Evidenz , Grund `keine_entschiedene_zuordnung`
- **Gewaehlte Quellen:** —
- **Tabelle:** `PMC4486927#table:01` · Caption: Baseline Patient Characteristics*.
- **Kopf:** Characteristics / SD48W, N = 94 / SD24W, N = 93
- **Kopfpfad:** SD24W, N = 93
- **Zeile:** — (`—`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** kein entschiedener Kandidat mit Goldfeld und Goldwert
- **Weitere Kandidaten mit Goldwert:**
  - `PMC4486927|table|00137` = 93.0 · table · Kopf `SD24W, N = 93` · Zeile `` · Feld `` (unresolved)
  - `PMC4486927|table|00142` = 93.0 · table · Kopf `SD24W, n/N (%)` · Zeile `EVR` · Feld `` (unresolved)
  - `PMC4486927|table|00152` = 93.0 · table · Kopf `SD24W, n/N (%)` · Zeile `ETVR` · Feld `` (unresolved)
  - `PMC4486927|table|00162` = 93.0 · table · Kopf `SD24W, n/N (%)` · Zeile `SVR†` · Feld `` (unresolved)
  - `PMC4486927|table|00172` = 93.0 · table · Kopf `SD24W, n/N (%)` · Zeile `Non-SVR` · Feld `` (unresolved)
  - `PMC4486927|table|00178` = 93.0 · table · Kopf `SD24W, n/N (%)` · Zeile `Relapse` · Feld `` (unresolved)
- **Fliesstext:** 1,200 mg/day, cutoff body weight of 75 kg) were randomly assigned to receive a total duration of 48 (n = 94) or 24 (n = 93) weeks of therapy. The primary endpoint was sustained virologic response (SVR). Baseline patient characteristics to predict SVR were analyzed. Patients recei

### Fall 16: `yun2024:511` · `comparator_group_size`

- **Gold:** 117.0 (roh `117`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `falscher_zeitpunkt` — Wert dem falschen Zeitpunkt zugeordnet
- **Begruendung:** gewaehlt 'baseline', Goldkandidat ''
- **Gewaehlt:** Status `resolved`, Wert 121.0, Evidenz E1, Grund `evidenz_E1_kopf_1_zeile_0_zeitpunkt_baseline_endpunkt_0_tabelle_1_unterstuetzung_3`
- **Gewaehlte Quellen:** PMC4033571#table:01/header:r01c02, PMC4033571#table:01
- **Tabelle:** `—` · Caption: —
- **Kopf:** —
- **Kopfpfad:** —
- **Zeile:** — (`—`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** `PMC4033571|prose|00417` · Wert 117.0 · Pfade prose · Arm comparator · Quellen PMC4033571#section:pharmacokinetics_and_pharmacodynamics/025
- **Weitere Kandidaten mit Goldwert:**
  - `PMC4033571|prose|00199` = 117.0 · prose · Kopf `` · Zeile `` · Feld `` (unresolved)
  - `PMC4033571|prose|00417` = 117.0 · prose · Kopf `` · Zeile `` · Feld `comparator_group_size` (resolved)
- **Fliesstext:** and SPN-804 2400 mg (n = 123). Analyzable seizure data for the primary efficacy analysis were available for 96.7% (n = 117), 89.3% (n = 109), and 90.3% (n = 111), respectively (Fig. 1). Of the 111 patients in the 2400-mg group with analyzable seizure data, 26 were patients in wh

### Fall 17: `yun2024:119` · `comparator_mean`

- **Gold:** 15.4 (roh `15.4`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `falsche_statistik` — Statistikart verwechselt (Mean/SD/SE/CI/p/N)
- **Begruendung:** Arm 'comparator' erkannt, aber keine Hypothese mit der Goldstatistik 'mean'
- **Gewaehlt:** Status `conflicting`, Wert None, Evidenz E3, Grund `zu_schwach_belegt`
- **Gewaehlte Quellen:** PMC4323894#section:demographic_and_clinical_characteristics/015
- **Tabelle:** `—` · Caption: —
- **Kopf:** —
- **Kopfpfad:** —
- **Zeile:** — (`—`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** kein entschiedener Kandidat mit Goldfeld und Goldwert
- **Weitere Kandidaten mit Goldwert:**
  - `PMC4323894|prose|00011` = 15.4 · prose · Kopf `` · Zeile `` · Feld `intervention_group_size` (resolved)
  - `PMC4323894|prose|00119` = 15.4 · prose · Kopf `` · Zeile `` · Feld `intervention_group_size` (resolved)
  - `PMC4323894|prose|00128` = 15.4 · prose · Kopf `` · Zeile `` · Feld `intervention_group_size` (resolved)
- **Fliesstext:** id better than no cooling. There were 63.2% of patients in cooling group attained good GOS at 6 months compared to only 15.4% in noncooling group (P = 0.007). Interestingly, the analysis at 6 months post-trauma disclosed mild-cooling-treated patients did better than no cooling (7

### Fall 18: `yun2024:253` · `comparator_group_size`

- **Gold:** 393.0 (roh `393`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `falscher_wert` — anderer Zahlenwert gewaehlt
- **Begruendung:** gewaehlt 389.0, Gold 393.0
- **Gewaehlt:** Status `resolved`, Wert 389.0, Evidenz E1, Grund `evidenz_E1_kopf_1_zeile_2_zeitpunkt_unbekannt_endpunkt_1_tabelle_1_unterstuetzung_3`
- **Gewaehlte Quellen:** PMC5614421#table:03/header:r01c03, PMC5614421#table:03
- **Tabelle:** `PMC5614421#table:02` · Caption: Primary and secondary neonatal outcomes by study group.
- **Kopf:** Outcome / Progesterone n = 406 / Placebo n = 393 / Unadjusted Treatment Effect for Progesterone versus Placebo (95% CI) / Unadjusted p-Value / Adjusted Treatment Effect for Progesterone versus Placebo (95% CI) / Adjusted p-Value#
- **Kopfpfad:** Placebo n = 393
- **Zeile:** Serious infant outcome (composite) / 155/406 (38.2) / 152/393 (38.7) / 0.99 (0.82–1.18) / 0.887 / 0.98 (0.82–1.17) / 0.798 (`PMC5614421#table:02/row:19`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** `PMC5614421|table|00266` · Wert 393.0 · Pfade table · Arm comparator · Quellen PMC5614421#table:02/row:19/col:02, PMC5614421#table:02/header, PMC5614421#table:02/row:19
- **Weitere Kandidaten mit Goldwert:**
  - `PMC5614421|table|00266` = 393.0 · table · Kopf `Placebo n = 393` · Zeile `Serious infant outcome (composite)` · Feld `comparator_group_size` (resolved)
  - `PMC5614421|table|00281` = 393.0 · table · Kopf `Placebo n = 393` · Zeile `Preterm birth at <37 weeks’ gestation` · Feld `comparator_group_size` (resolved)
  - `PMC5614421|table|00295` = 393.0 · table · Kopf `Placebo n = 393` · Zeile `Perinatal mortality` · Feld `comparator_group_size` (resolved)
  - `PMC5614421|table|00305` = 393.0 · table · Kopf `Placebo n = 393` · Zeile `Stillbirth` · Feld `comparator_group_size` (resolved)
  - `PMC5614421|table|00312` = 393.0 · table · Kopf `Placebo n = 393` · Zeile `Infant death` · Feld `comparator_events` (resolved)
  - `PMC5614421|table|00319` = 393.0 · table · Kopf `Placebo n = 393` · Zeile `Born by caesarean section` · Feld `comparator_group_size` (resolved)
- **Fliesstext:** adverse infant outcomes, including serious infant composite outcome (155/406 [38.2%] in the progesterone group and 152/393 [38.7%] in the placebo group, adjusted RR 0.98, 95% CI 0.82–1.17, p = 0.798). The proportion of infants born before 37 weeks’ gestation was similar in both

### Fall 19: `yun2024:111` · `intervention_group_size`

- **Gold:** 456.0 (roh `456`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `konflikt` — Goldkandidat vorhanden, Feld blieb offen (conflicting)
- **Begruendung:** Feld blieb offen: gleichstand_gleicher_evidenz
- **Gewaehlt:** Status `conflicting`, Wert None, Evidenz E3, Grund `gleichstand_gleicher_evidenz`
- **Gewaehlte Quellen:** PMC4319071#section:methods/005
- **Tabelle:** `—` · Caption: —
- **Kopf:** —
- **Kopfpfad:** —
- **Zeile:** — (`—`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** `PMC4319071|prose|00001` · Wert 456.0 · Pfade prose · Arm intervention · Quellen PMC4319071#section:methods/005
- **Weitere Kandidaten mit Goldwert:**
  - `PMC4319071|table|00286` = 456.0 · table · Kopf `Plus n=456` · Zeile `` · Feld `` (unresolved)
  - `PMC4319071|prose|00001` = 456.0 · prose · Kopf `` · Zeile `` · Feld `intervention_group_size` (resolved)
  - `PMC4319071|prose|00097` = 456.0 · prose · Kopf `` · Zeile `` · Feld `intervention_group_size` (resolved)
  - `PMC4319071|prose|00311` = 456.0 · prose · Kopf `` · Zeile `` · Feld `` (unresolved)
- **Fliesstext:** trial was conducted with a basic (tailored intervention targeting individual cognition and self-regulation processes; n=456), plus (basic intervention additionally targeting environmental-level factors; n=459), and control (generic nutrition information; n=434) group. Participant

### Fall 20: `yun2024:111` · `intervention_mean`

- **Gold:** 2.5 (roh `2.5`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `unzureichende_bindung` — Wert vorhanden, aber kein Kandidat mit Goldfeld
- **Begruendung:** Wert, Arm und Statistik erkannt, Feld aber nicht entschieden gebunden
- **Gewaehlt:** Status `not_found`, Wert None, Evidenz , Grund `keine_entschiedene_zuordnung`
- **Gewaehlte Quellen:** —
- **Tabelle:** `PMC4319071#table:02` · Caption: Estimated marginal means at baseline and 1- and 4-month follow-ups and changes over time for the total sample (N=1349).a
- **Kopf:** Time point / Fruit (pieces) / Vegetables (grams) / High-energy snacks (pieces) / Saturated fat (fat points) /  /  /  /  / 
- **Kopfpfad:** Saturated fat (fat points) / Mean (SE)
- **Zeile:** Basic / 2.14 (0.08) / 0.20 (0.05, 0.34) / 173.28 (3.81) / 10.03 (3.18, 16.89) / 2.50 (0.13) / –0.79 (–1.04, –0.53) / 15.84 (0.31) / –1.77 (–2.82, –1.25) (`PMC4319071#table:02/row:10`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** kein entschiedener Kandidat mit Goldfeld und Goldwert
- **Weitere Kandidaten mit Goldwert:**
  - `PMC4319071|table|00403` = 2.5 · table · Kopf `Saturated fat (fat points) / Mean (SE)` · Zeile `4-month follow-up / Basic` · Feld `` (unresolved)
  - `PMC4319071|table|00423` = 2.5 · table · Kopf `Saturated fat (fat points) / Mean (SE)` · Zeile `4-month follow-up / Plus` · Feld `` (unresolved)
  - `PMC4319071|endpoint|00140` = 2.5 · endpoint · Kopf `Saturated fat (fat points) / Mean (SE)` · Zeile `4-month follow-up / Basic` · Feld `` (ambiguous)
  - `PMC4319071|endpoint|00141` = 2.5 · endpoint · Kopf `Saturated fat (fat points) / Mean (SE)` · Zeile `4-month follow-up / Plus` · Feld `` (ambiguous)
  - `PMC4319071|endpoint|00365` = 2.5 · endpoint · Kopf `Saturated fat (fat points) / Mean (SE)` · Zeile `4-month follow-up / Basic` · Feld `` (ambiguous)
  - `PMC4319071|endpoint|00366` = 2.5 · endpoint · Kopf `Saturated fat (fat points) / Mean (SE)` · Zeile `4-month follow-up / Plus` · Feld `` (ambiguous)
- **Fliesstext:** | 77 (17.7) | 82 (18.0) | 92 (20.0) | 1.01 (0.67, 1.54) | 1.19 (0.79, 1.79) | 1.17 (0.79, 1.75) | |  |  | Venlo | 304 (22.54) | 104 (24.0) | 93 (20.4) | 107 (23.3) | 0.82 (0.56, 1.22) | 1.01 (0.69, 1.49) | 1.23 (0.83, 1.81) | |  |  | Venray | 254 (18.83) | 81 (18.7) | 90 (19.7) |

### Fall 21: `yun2024:111` · `comparator_standard_deviation`

- **Gold:** 2.71 (roh `2.71`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `fehlender_kandidat` — Goldwert in keinem Kandidaten enthalten
- **Begruendung:** Goldwert kommt im Dokumenttext nicht vor (Gold-/Konvertierungsgrenze, kein Kandidatenfehler)
- **Gewaehlt:** Status `conflicting`, Wert None, Evidenz E1, Grund `gleichstand_gleicher_evidenz`
- **Gewaehlte Quellen:** PMC4319071#table:01/row:19/col:05, PMC4319071#table:01/header, PMC4319071#table:01/row:19
- **Tabelle:** `—` · Caption: —
- **Kopf:** —
- **Kopfpfad:** —
- **Zeile:** — (`—`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** kein entschiedener Kandidat mit Goldfeld und Goldwert

### Fall 22: `yun2024:126` · `comparator_group_size`

- **Gold:** 49.0 (roh `49`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `falscher_arm` — Wert dem falschen Arm zugeordnet
- **Begruendung:** Statistik 'group_size' erkannt, aber kein Kandidat mit dem Goldarm 'comparator'
- **Gewaehlt:** Status `conflicting`, Wert None, Evidenz E3, Grund `gleichstand_gleicher_evidenz`
- **Gewaehlte Quellen:** PMC4493951#section:methods/009
- **Tabelle:** `—` · Caption: —
- **Kopf:** —
- **Kopfpfad:** —
- **Zeile:** — (`—`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** kein entschiedener Kandidat mit Goldfeld und Goldwert
- **Weitere Kandidaten mit Goldwert:**
  - `PMC4493951|prose|00130` = 49.0 · prose · Kopf `` · Zeile `` · Feld `intervention_group_size` (resolved)
  - `PMC4493951|prose|00142` = 49.0 · prose · Kopf `` · Zeile `` · Feld `intervention_group_size` (resolved)
  - `PMC4493951|prose|00271` = 49.0 · prose · Kopf `` · Zeile `` · Feld `` (unresolved)
- **Fliesstext:** registered for the study, one was excluded due to an intra-operative conversion to laparotomy (Fig. 1). The remaining 149 patients, consisting of 50, 49, and 50 patients in groups H0, H1, and H2, respectively, completed the study. The patient characteristics, PONV risk factors,

### Fall 23: `yun2024:513` · `comparator_group_size`

- **Gold:** 117.0 (roh `117`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `falscher_zeitpunkt` — Wert dem falschen Zeitpunkt zugeordnet
- **Begruendung:** gewaehlt 'baseline', Goldkandidat ''
- **Gewaehlt:** Status `resolved`, Wert 121.0, Evidenz E1, Grund `evidenz_E1_kopf_1_zeile_0_zeitpunkt_baseline_endpunkt_0_tabelle_1_unterstuetzung_3`
- **Gewaehlte Quellen:** PMC4033571#table:01/header:r01c02, PMC4033571#table:01
- **Tabelle:** `—` · Caption: —
- **Kopf:** —
- **Kopfpfad:** —
- **Zeile:** — (`—`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** `PMC4033571|prose|00417` · Wert 117.0 · Pfade prose · Arm comparator · Quellen PMC4033571#section:pharmacokinetics_and_pharmacodynamics/025
- **Weitere Kandidaten mit Goldwert:**
  - `PMC4033571|prose|00199` = 117.0 · prose · Kopf `` · Zeile `` · Feld `` (unresolved)
  - `PMC4033571|prose|00417` = 117.0 · prose · Kopf `` · Zeile `` · Feld `comparator_group_size` (resolved)
- **Fliesstext:** and SPN-804 2400 mg (n = 123). Analyzable seizure data for the primary efficacy analysis were available for 96.7% (n = 117), 89.3% (n = 109), and 90.3% (n = 111), respectively (Fig. 1). Of the 111 patients in the 2400-mg group with analyzable seizure data, 26 were patients in wh

### Fall 24: `yun2024:127` · `comparator_events`

- **Gold:** 21.0 (roh `21`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `falsche_statistik` — Statistikart verwechselt (Mean/SD/SE/CI/p/N)
- **Begruendung:** Arm 'comparator' erkannt, aber keine Hypothese mit der Goldstatistik 'events'
- **Gewaehlt:** Status `not_found`, Wert None, Evidenz , Grund `keine_entschiedene_zuordnung`
- **Gewaehlte Quellen:** —
- **Tabelle:** `—` · Caption: —
- **Kopf:** —
- **Kopfpfad:** —
- **Zeile:** — (`—`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** kein entschiedener Kandidat mit Goldfeld und Goldwert
- **Weitere Kandidaten mit Goldwert:**
  - `PMC4493951|prose|00152` = 21.0 · prose · Kopf `` · Zeile `` · Feld `intervention_group_size` (resolved)
  - `PMC4493951|prose|00319` = 21.0 · prose · Kopf `` · Zeile `` · Feld `comparator_group_size` (resolved)
  - `PMC4493951|prose|00467` = 21.0 · prose · Kopf `` · Zeile `` · Feld `` (unresolved)
- **Fliesstext:** and variables associated with PONVGroup H0 (n = 50)Group H1 (n = 49)Group H2 (n = 50)Age (year)40 (20–60)39 (20–60)41 (21–58)Weight (kg)56.9 (5.7)55.0 (7.9)54.4 (5.3)Height (cm)158.7 (4.9)159.1 (5.5)157.3 (5.5)ASA I/II40/1041/839/11PONV or motion sickness history26 (52 %)28 (57

### Fall 25: `yun2024:253` · `intervention_group_size`

- **Gold:** 406.0 (roh `406`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `falscher_wert` — anderer Zahlenwert gewaehlt
- **Begruendung:** gewaehlt 398.0, Gold 406.0
- **Gewaehlt:** Status `resolved`, Wert 398.0, Evidenz E1, Grund `evidenz_E1_kopf_1_zeile_2_zeitpunkt_unbekannt_endpunkt_1_tabelle_1_unterstuetzung_3`
- **Gewaehlte Quellen:** PMC5614421#table:03/header:r01c02, PMC5614421#table:03
- **Tabelle:** `PMC5614421#table:02` · Caption: Primary and secondary neonatal outcomes by study group.
- **Kopf:** Outcome / Progesterone n = 406 / Placebo n = 393 / Unadjusted Treatment Effect for Progesterone versus Placebo (95% CI) / Unadjusted p-Value / Adjusted Treatment Effect for Progesterone versus Placebo (95% CI) / Adjusted p-Value#
- **Kopfpfad:** Progesterone n = 406
- **Zeile:** Serious infant outcome (composite) / 155/406 (38.2) / 152/393 (38.7) / 0.99 (0.82–1.18) / 0.887 / 0.98 (0.82–1.17) / 0.798 (`PMC5614421#table:02/row:19`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** `PMC5614421|table|00263` · Wert 406.0 · Pfade table · Arm intervention · Quellen PMC5614421#table:02/row:19/col:01, PMC5614421#table:02/header, PMC5614421#table:02/row:19
- **Weitere Kandidaten mit Goldwert:**
  - `PMC5614421|table|00263` = 406.0 · table · Kopf `Progesterone n = 406` · Zeile `Serious infant outcome (composite)` · Feld `intervention_group_size` (resolved)
  - `PMC5614421|table|00278` = 406.0 · table · Kopf `Progesterone n = 406` · Zeile `Preterm birth at <37 weeks’ gestation` · Feld `intervention_group_size` (resolved)
  - `PMC5614421|table|00292` = 406.0 · table · Kopf `Progesterone n = 406` · Zeile `Perinatal mortality` · Feld `intervention_group_size` (resolved)
  - `PMC5614421|table|00302` = 406.0 · table · Kopf `Progesterone n = 406` · Zeile `Stillbirth` · Feld `intervention_group_size` (resolved)
  - `PMC5614421|table|00309` = 406.0 · table · Kopf `Progesterone n = 406` · Zeile `Infant death` · Feld `intervention_events` (resolved)
  - `PMC5614421|table|00316` = 406.0 · table · Kopf `Progesterone n = 406` · Zeile `Born by caesarean section` · Feld `intervention_group_size` (resolved)
- **Fliesstext:** y groups for other respiratory morbidities and adverse infant outcomes, including serious infant composite outcome (155/406 [38.2%] in the progesterone group and 152/393 [38.7%] in the placebo group, adjusted RR 0.98, 95% CI 0.82–1.17, p = 0.798). The proportion of infants born b

### Fall 26: `yun2024:112` · `comparator_mean`

- **Gold:** 158.67 (roh `158.67`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `konflikt` — Goldkandidat vorhanden, Feld blieb offen (conflicting)
- **Begruendung:** Feld blieb offen: gleichstand_gleicher_evidenz
- **Gewaehlt:** Status `conflicting`, Wert None, Evidenz E1, Grund `gleichstand_gleicher_evidenz`
- **Gewaehlte Quellen:** PMC4319071#table:01/row:19/col:05, PMC4319071#table:01/header, PMC4319071#table:01/row:19
- **Tabelle:** `PMC4319071#table:02` · Caption: Estimated marginal means at baseline and 1- and 4-month follow-ups and changes over time for the total sample (N=1349).a
- **Kopf:** Time point / Fruit (pieces) / Vegetables (grams) / High-energy snacks (pieces) / Saturated fat (fat points) /  /  /  /  / 
- **Kopfpfad:** Saturated fat (fat points) / Mean (SE)
- **Zeile:** Control / 2.00 (0.08) / 0.19 (0.04, 0.33) / 158.67 (3.76) / –0.27 (–6.94, 6.41) / 2.84 (0.13) / –0.37 (–0.62, –0.12) / 17.13 (0.30) / –0.83 (–1.33, –0.33) (`PMC4319071#table:02/row:09`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** `PMC4319071|table|00378` · Wert 158.67 · Pfade table · Arm comparator · Quellen PMC4319071#table:02/row:09/col:04, PMC4319071#table:02/header, PMC4319071#table:02/row:09
- **Weitere Kandidaten mit Goldwert:**
  - `PMC4319071|table|00378` = 158.67 · table · Kopf `Saturated fat (fat points) / Mean (SE)` · Zeile `4-month follow-up / Control` · Feld `comparator_mean` (resolved)
  - `PMC4319071|endpoint|00124` = 158.67 · endpoint · Kopf `Saturated fat (fat points) / Mean (SE)` · Zeile `4-month follow-up / Control` · Feld `comparator_mean` (resolved)
  - `PMC4319071|endpoint|00349` = 158.67 · endpoint · Kopf `Saturated fat (fat points) / Mean (SE)` · Zeile `4-month follow-up / Control` · Feld `comparator_mean` (resolved)
- **Fliesstext:** 0.73 (–1.21, –0.25) | | 4-month follow-up |  |  |  |  |  |  |  |  |  | |  | Control | 2.00 (0.08) | 0.19 (0.04, 0.33) | 158.67 (3.76) | –0.27 (–6.94, 6.41) | 2.84 (0.13) | –0.37 (–0.62, –0.12) | 17.13 (0.30) | –0.83 (–1.33, –0.33) | |  | Basic | 2.14 (0.08) | 0.20 (0.05, 0.34) |

### Fall 27: `yun2024:112` · `intervention_mean`

- **Gold:** 167.61 (roh `167.61`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `unzureichende_bindung` — Wert vorhanden, aber kein Kandidat mit Goldfeld
- **Begruendung:** Wert, Arm und Statistik erkannt, Feld aber nicht entschieden gebunden
- **Gewaehlt:** Status `not_found`, Wert None, Evidenz , Grund `keine_entschiedene_zuordnung`
- **Gewaehlte Quellen:** —
- **Tabelle:** `PMC4319071#table:02` · Caption: Estimated marginal means at baseline and 1- and 4-month follow-ups and changes over time for the total sample (N=1349).a
- **Kopf:** Time point / Fruit (pieces) / Vegetables (grams) / High-energy snacks (pieces) / Saturated fat (fat points) /  /  /  /  / 
- **Kopfpfad:** Saturated fat (fat points) / Mean (SE)
- **Zeile:** Plus / 2.17 (0.08) / 0.35 (0.20, 0.50) / 167.61 (3.92) / 8.66 (1.60, 15.72) / 2.50 (0.13) / –1.00 (–1.26, –0.74) / 16.67 (0.31) / –1.42 (–1.95, –0.89) (`PMC4319071#table:02/row:11`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** kein entschiedener Kandidat mit Goldfeld und Goldwert
- **Weitere Kandidaten mit Goldwert:**
  - `PMC4319071|table|00418` = 167.61 · table · Kopf `Saturated fat (fat points) / Mean (SE)` · Zeile `4-month follow-up / Plus` · Feld `` (unresolved)
  - `PMC4319071|endpoint|00126` = 167.61 · endpoint · Kopf `Saturated fat (fat points) / Mean (SE)` · Zeile `4-month follow-up / Plus` · Feld `` (ambiguous)
  - `PMC4319071|endpoint|00351` = 167.61 · endpoint · Kopf `Saturated fat (fat points) / Mean (SE)` · Zeile `4-month follow-up / Plus` · Feld `` (ambiguous)
- **Fliesstext:** .50 (0.13) | –0.79 (–1.04, –0.53) | 15.84 (0.31) | –1.77 (–2.82, –1.25) | |  | Plus | 2.17 (0.08) | 0.35 (0.20, 0.50) | 167.61 (3.92) | 8.66 (1.60, 15.72) | 2.50 (0.13) | –1.00 (–1.26, –0.74) | 16.67 (0.31) | –1.42 (–1.95, –0.89) |  **Table 3** Results of linear mixed model analy

### Fall 28: `yun2024:111` · `intervention_standard_deviation`

- **Gold:** 2.76 (roh `2.76`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `fehlender_kandidat` — Goldwert in keinem Kandidaten enthalten
- **Begruendung:** Goldwert steht im Dokumenttext, wurde aber von keinem der vier Pfade als Kandidat erzeugt
- **Gewaehlt:** Status `not_found`, Wert None, Evidenz , Grund `keine_entschiedene_zuordnung`
- **Gewaehlte Quellen:** —
- **Tabelle:** `—` · Caption: —
- **Kopf:** —
- **Kopfpfad:** —
- **Zeile:** — (`—`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** kein entschiedener Kandidat mit Goldfeld und Goldwert
- **Fliesstext:** |  | Vegetable intake (grams) |  |  |  |  |  |  |  |  | |  |  | Mean (SD) | 159.12 (69.24) | 157.73 (64.54) | 162.68 (72.76) | 156.91 (69.94) | 1.00 (0.99, 1.00) | 1.00 (0.99, 1.00) | 1.00 (0.99, 1.00) | |  |  | Not complying, n (%) | 1014 (75.17) | 330 (76.0) | 338 (74.1) | 346

### Fall 29: `yun2024:127` · `intervention_group_size`

- **Gold:** 49.0 (roh `49`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `falscher_arm` — Wert dem falschen Arm zugeordnet
- **Begruendung:** Statistik 'group_size' erkannt, aber kein Kandidat mit dem Goldarm 'intervention'
- **Gewaehlt:** Status `conflicting`, Wert None, Evidenz E3, Grund `gleichstand_gleicher_evidenz`
- **Gewaehlte Quellen:** PMC4493951#section:methods/009
- **Tabelle:** `—` · Caption: —
- **Kopf:** —
- **Kopfpfad:** —
- **Zeile:** — (`—`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** kein entschiedener Kandidat mit Goldfeld und Goldwert
- **Weitere Kandidaten mit Goldwert:**
  - `PMC4493951|prose|00130` = 49.0 · prose · Kopf `` · Zeile `` · Feld `comparator_group_size` (resolved)
  - `PMC4493951|prose|00142` = 49.0 · prose · Kopf `` · Zeile `` · Feld `comparator_group_size` (resolved)
- **Fliesstext:** registered for the study, one was excluded due to an intra-operative conversion to laparotomy (Fig. 1). The remaining 149 patients, consisting of 50, 49, and 50 patients in groups H0, H1, and H2, respectively, completed the study. The patient characteristics, PONV risk factors,

### Fall 30: `yun2024:581` · `intervention_group_size`

- **Gold:** 353.0 (roh `353`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `falscher_zeitpunkt` — Wert dem falschen Zeitpunkt zugeordnet
- **Begruendung:** gewaehlt '', Goldkandidat 'weeks'
- **Gewaehlt:** Status `resolved`, Wert 0.0, Evidenz E1, Grund `evidenz_E1_kopf_0_zeile_1_zeitpunkt_unbekannt_endpunkt_1_tabelle_1_unterstuetzung_3`
- **Gewaehlte Quellen:** PMC115849#table:04/row:11/col:02, PMC115849#table:04/header, PMC115849#table:04/row:11
- **Tabelle:** `—` · Caption: —
- **Kopf:** —
- **Kopfpfad:** —
- **Zeile:** — (`—`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** `PMC115849|prose|00015` · Wert 353.0 · Pfade prose · Arm intervention · Quellen PMC115849#section:results/005
- **Weitere Kandidaten mit Goldwert:**
  - `PMC115849|table|00067` = 353.0 · table · Kopf `(N = 353)` · Zeile `` · Feld `` (unresolved)
  - `PMC115849|table|00178` = 353.0 · table · Kopf `(N = 353)` · Zeile `` · Feld `` (unresolved)
  - `PMC115849|table|00247` = 353.0 · table · Kopf `(N = 353)` · Zeile `` · Feld `` (unresolved)
  - `PMC115849|prose|00015` = 353.0 · prose · Kopf `` · Zeile `` · Feld `intervention_group_size` (resolved)
- **Fliesstext:** #### Results  1171 patients were screened, 891 patients were randomized (N = 357 for placebo, N = 353 for etoricoxib, and N = 181 for naproxen), and 687 completed 12 weeks of treatment (N = 242 for placebo, N = 294 for etoricoxib, and N = 151 for naproxen).

### Fall 31: `yun2024:128` · `comparator_events`

- **Gold:** 21.0 (roh `21`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `falsche_statistik` — Statistikart verwechselt (Mean/SD/SE/CI/p/N)
- **Begruendung:** Arm 'comparator' erkannt, aber keine Hypothese mit der Goldstatistik 'events'
- **Gewaehlt:** Status `not_found`, Wert None, Evidenz , Grund `keine_entschiedene_zuordnung`
- **Gewaehlte Quellen:** —
- **Tabelle:** `—` · Caption: —
- **Kopf:** —
- **Kopfpfad:** —
- **Zeile:** — (`—`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** kein entschiedener Kandidat mit Goldfeld und Goldwert
- **Weitere Kandidaten mit Goldwert:**
  - `PMC4493951|prose|00152` = 21.0 · prose · Kopf `` · Zeile `` · Feld `intervention_group_size` (resolved)
  - `PMC4493951|prose|00319` = 21.0 · prose · Kopf `` · Zeile `` · Feld `` (ambiguous)
  - `PMC4493951|prose|00467` = 21.0 · prose · Kopf `` · Zeile `` · Feld `` (unresolved)
- **Fliesstext:** and variables associated with PONVGroup H0 (n = 50)Group H1 (n = 49)Group H2 (n = 50)Age (year)40 (20–60)39 (20–60)41 (21–58)Weight (kg)56.9 (5.7)55.0 (7.9)54.4 (5.3)Height (cm)158.7 (4.9)159.1 (5.5)157.3 (5.5)ASA I/II40/1041/839/11PONV or motion sickness history26 (52 %)28 (57

### Fall 32: `yun2024:254` · `comparator_group_size`

- **Gold:** 382.0 (roh `382`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `falscher_wert` — anderer Zahlenwert gewaehlt
- **Begruendung:** gewaehlt 389.0, Gold 382.0
- **Gewaehlt:** Status `resolved`, Wert 389.0, Evidenz E1, Grund `evidenz_E1_kopf_1_zeile_2_zeitpunkt_unbekannt_endpunkt_1_tabelle_1_unterstuetzung_3`
- **Gewaehlte Quellen:** PMC5614421#table:03/header:r01c03, PMC5614421#table:03
- **Tabelle:** `PMC5614421#table:03` · Caption: Secondary maternal outcomes by study group, including those related to preterm birth, psychological health, side effects of study treatment, and compliance.
- **Kopf:** Outcome / Progesterone (n = 398) / Placebo (n = 389) / Unadjusted Treatment Effect for Progesterone versus Placebo (95% CI) / Unadjusted p-Value / Adjusted Treatment Effect for Progesterone versus Placebo (95% CI) / Adjusted p-Value#
- **Kopfpfad:** Placebo (n = 389)
- **Zeile:** Women reporting side effects / 134/394 (34.0) / 118/382 (30.9) / 1.10 (0.90–1.35) / 0.354 / 1.11 (0.90–1.36) / 0.322 (`PMC5614421#table:03/row:29`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** `PMC5614421|table|00792` · Wert 382.0 · Pfade table · Arm comparator · Quellen PMC5614421#table:03/row:29/col:02, PMC5614421#table:03/header, PMC5614421#table:03/row:29
- **Weitere Kandidaten mit Goldwert:**
  - `PMC5614421|table|00792` = 382.0 · table · Kopf `Placebo (n = 389)` · Zeile `Women reporting side effects` · Feld `comparator_group_size` (resolved)
  - `PMC5614421|table|00806` = 382.0 · table · Kopf `Placebo (n = 389)` · Zeile `Headache` · Feld `comparator_group_size` (resolved)
  - `PMC5614421|table|00820` = 382.0 · table · Kopf `Placebo (n = 389)` · Zeile `Nausea` · Feld `comparator_group_size` (resolved)
  - `PMC5614421|table|00834` = 382.0 · table · Kopf `Placebo (n = 389)` · Zeile `Pain or discomfort` · Feld `comparator_group_size` (resolved)
  - `PMC5614421|table|00848` = 382.0 · table · Kopf `Placebo (n = 389)` · Zeile `Breast tenderness` · Feld `comparator_group_size` (resolved)
  - `PMC5614421|table|00862` = 382.0 · table · Kopf `Placebo (n = 389)` · Zeile `Coughing` · Feld `comparator_group_size` (resolved)
- **Fliesstext:** m birth, or experienced side effects of treatment. In 9.9% (39/394) of the women in the progesterone group and 7.3% (28/382) of the women in the placebo group, treatment was stopped because of side effects (adjusted RR 1.35, 95% CI 0.85–2.15, p = 0.204). The main limitation of th

## 7. Reproduktion

```bash
PYTHONIOENCODING=utf-8 .venv/bin/python scripts/v4_phaseA_fehlerdiagnose.py \
  --records public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl \
  --split dev --limit 0 --out data/harness_v4/phaseA_diagnose
```

Artefakte: `fehlermatrix.jsonl` (eine Zeile je Goldzelle), `zusammenfassung.json` (Aggregate), `bericht.md` (dieser Bericht).
