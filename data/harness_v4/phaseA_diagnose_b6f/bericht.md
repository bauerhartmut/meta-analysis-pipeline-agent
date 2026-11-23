# Phase A — Zeilenbindung diagnostizieren (v4)

Stand: 23.11.2026 · Split: dev · Records: 379 · Dokumente: 67 · Goldzellen: 1471 · Kandidaten: 205831

Gold nur lesend verwendet. Keine Aenderung an Gold, Matching, Metrikdefinitionen, Splits, v3 oder Holdout/Validation. Kein Modellaufruf, kein Netzzugang.

## 1. Reproduzierte Ausgangswerte

| Groesse | Wert |
|---|---:|
| Key-Recall (entschieden) | 0,2842 (418/1471) |
| Key-Recall inkl. mehrdeutig | 0,5119 |
| Kandidaten-Precision | 0,4085 |
| Zell-Recall | 0,1006 (148/1471) |
| Zell-Precision | 0,5401 (148/274) |
| entschieden | 274 |
| offen | 1154 |
| nicht gefunden | 1604 |

## 2. Luecke zwischen Key-Recall und Zell-Recall

| Anteil | Zellen |
|---|---:|
| korrekt ausgegeben | 148 |
| Goldkandidat vorhanden, Feld blieb offen | 260 |
| Goldkandidat vorhanden, anderer Wert ausgegeben | 10 |
| kein entschiedener Goldkandidat | 1053 |

Die dritte Zeile ist die eigentliche Zeilen-/Semantikfrage: Der richtige Kandidat existiert und ist entschieden, aber die Aufloesung waehlt einen anderen Wert. Die vierte Zeile ist die Bindungsfrage.

## 3. Fehlerklassen

| Klasse | Zellen | Bedeutung |
|---|---:|---|
| `unzureichende_bindung` | 646 | Wert vorhanden, aber kein Kandidat mit Goldfeld |
| `konflikt` | 260 | Goldkandidat vorhanden, Feld blieb offen (conflicting) |
| `falsche_statistik` | 160 | Statistikart verwechselt (Mean/SD/SE/CI/p/N) |
| `fehlender_kandidat` | 136 | Goldwert in keinem Kandidaten enthalten |
| `falscher_arm` | 111 | Wert dem falschen Arm zugeordnet |
| `falscher_wert` | 7 | anderer Zahlenwert gewaehlt |
| `falscher_zeitpunkt` | 2 | Wert dem falschen Zeitpunkt zugeordnet |
| `falscher_endpunkt` | 1 | Wert ohne bzw. mit falschem Endpunktbezug gewaehlt |

Davon beim fehlenden Kandidaten: **39** Goldwerte stehen im Text und wurden nicht extrahiert, **97** stehen gar nicht im Dokumenttext (Gold-/Konvertierungsgrenze, kein Kandidatenfehler).

## 4. Zeilenbindung

- messbare Faelle: 158
- richtige Tabelle und Zeile: 113
- Anteil: 0,7152
- Definition: Anteil der Faelle mit entschiedenem Goldkandidaten, in denen die ausgegebene Zelle dieselbe Tabelle und Zeile bindet

## 5. Fehler je Feld

| Feld | Gold | korrekt | haeufigste Klassen |
|---|---:|---:|---|
| `comparator_events` | 71 | 1 | unzureichende_bindung 36, falsche_statistik 13, konflikt 11, fehlender_kandidat 9 |
| `comparator_group_size` | 364 | 74 | unzureichende_bindung 141, konflikt 114, falscher_arm 26, fehlender_kandidat 5 |
| `comparator_mean` | 164 | 4 | unzureichende_bindung 57, falsche_statistik 51, fehlender_kandidat 30, falscher_arm 13 |
| `comparator_standard_deviation` | 137 | 3 | unzureichende_bindung 80, falscher_arm 17, fehlender_kandidat 16, falsche_statistik 11 |
| `intervention_events` | 71 | 1 | unzureichende_bindung 29, falsche_statistik 25, fehlender_kandidat 8, konflikt 6 |
| `intervention_group_size` | 364 | 59 | unzureichende_bindung 168, konflikt 78, falscher_arm 33, fehlender_kandidat 12 |
| `intervention_mean` | 163 | 3 | unzureichende_bindung 55, falsche_statistik 42, fehlender_kandidat 33, falscher_arm 16 |
| `intervention_standard_deviation` | 137 | 3 | unzureichende_bindung 80, fehlender_kandidat 23, konflikt 18, falsche_statistik 8 |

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

### Fall 2: `yun2024:122` · `intervention_events`

- **Gold:** 86.0 (roh `86`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `falscher_endpunkt` — Wert ohne bzw. mit falschem Endpunktbezug gewaehlt
- **Begruendung:** Goldkandidat nennt den Endpunkt, gewaehlte Zelle nicht
- **Gewaehlt:** Status `resolved`, Wert 0.0, Evidenz E1, Grund `evidenz_E1_kopf_0_zeile_0_zeitpunkt_unbekannt_endpunkt_0_tabelle_1_unterstuetzung_3`
- **Gewaehlte Quellen:** PMC4486927#table:04/row:02/col:01, PMC4486927#table:04/header, PMC4486927#table:04/row:02
- **Tabelle:** `PMC4486927#table:02` · Caption: On-treatment and Off-treatment Virologic Responses.
- **Kopf:** Variable / SD48W, n/N (%) / SD24W, n/N (%) / RD (95% CI) / P value*
- **Kopfpfad:** SD48W, n/N (%)
- **Zeile:** EVR / 86/94 (91.5) / 82/93 (88.2) / 3.3 (−5.3 to 12.0) / 0.45 (`PMC4486927#table:02/row:01`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** `PMC4486927|table|00138` · Wert 86.0 · Pfade table · Arm intervention · Quellen PMC4486927#table:02/row:01/col:01, PMC4486927#table:02/header, PMC4486927#table:02/row:01
- **Weitere Kandidaten mit Goldwert:**
  - `PMC4486927|table|00138` = 86.0 · table · Kopf `SD48W, n/N (%)` · Zeile `EVR` · Feld `intervention_events` (resolved)
  - `PMC4486927|prose|00090` = 86.0 · prose · Kopf `` · Zeile `` · Feld `intervention_group_size` (resolved)
  - `PMC4486927|endpoint|00057` = 86.0 · endpoint · Kopf `SD48W, n/N (%)` · Zeile `EVR` · Feld `intervention_group_size` (resolved)
  - `PMC4486927|endpoint|00183` = 86.0 · endpoint · Kopf `SD48W, n/N (%)` · Zeile `EVR` · Feld `intervention_group_size` (resolved)
  - `PMC4486927|endpoint|00298` = 86.0 · endpoint · Kopf `SD48W, n/N (%)` · Zeile `EVR` · Feld `intervention_group_size` (resolved)
  - `PMC4486927|endpoint|00424` = 86.0 · endpoint · Kopf `SD48W, n/N (%)` · Zeile `EVR` · Feld `intervention_group_size` (resolved)
- **Fliesstext:** eks, the SVR rate in those treated for 48 weeks increased by 10.9% [95% CI: −5.9% to 27.7%] and 65.6% [95% CI: 44.5% to 86.7%] if they had IL-28B rs8099917 TT genotype, and GT/GG genotype, respectively (interaction P = 0.002). In conclusion, 48-week treatment with Peg-IFN plus we

### Fall 3: `yun2024:511` · `comparator_group_size`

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

### Fall 4: `yun2024:114` · `comparator_standard_deviation`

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

### Fall 5: `yun2024:123` · `intervention_events`

- **Gold:** 83.0 (roh `83`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `falscher_wert` — anderer Zahlenwert gewaehlt
- **Begruendung:** gewaehlt 0.0, Gold 83.0
- **Gewaehlt:** Status `resolved`, Wert 0.0, Evidenz E1, Grund `evidenz_E1_kopf_0_zeile_1_zeitpunkt_unbekannt_endpunkt_1_tabelle_1_unterstuetzung_3`
- **Gewaehlte Quellen:** PMC4486927#table:04/row:02/col:01, PMC4486927#table:04/header, PMC4486927#table:04/row:02
- **Tabelle:** `PMC4486927#table:02` · Caption: On-treatment and Off-treatment Virologic Responses.
- **Kopf:** Variable / SD48W, n/N (%) / SD24W, n/N (%) / RD (95% CI) / P value*
- **Kopfpfad:** SD48W, n/N (%)
- **Zeile:** ETVR / 83/94 (88.3) / 75/93 (80.6) / 7.7 (−2.7 to 18.0) / 0.15 (`PMC4486927#table:02/row:02`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** `PMC4486927|table|00146` · Wert 83.0 · Pfade table · Arm intervention · Quellen PMC4486927#table:02/row:02/col:01, PMC4486927#table:02/header, PMC4486927#table:02/row:02
- **Weitere Kandidaten mit Goldwert:**
  - `PMC4486927|table|00146` = 83.0 · table · Kopf `SD48W, n/N (%)` · Zeile `ETVR` · Feld `intervention_events` (resolved)
  - `PMC4486927|endpoint|00058` = 83.0 · endpoint · Kopf `SD48W, n/N (%)` · Zeile `ETVR` · Feld `intervention_group_size` (resolved)
  - `PMC4486927|endpoint|00184` = 83.0 · endpoint · Kopf `SD48W, n/N (%)` · Zeile `ETVR` · Feld `intervention_group_size` (resolved)
  - `PMC4486927|endpoint|00299` = 83.0 · endpoint · Kopf `SD48W, n/N (%)` · Zeile `ETVR` · Feld `intervention_group_size` (resolved)
  - `PMC4486927|endpoint|00425` = 83.0 · endpoint · Kopf `SD48W, n/N (%)` · Zeile `ETVR` · Feld `intervention_group_size` (resolved)
- **Fliesstext:** tion P = 0.73), sex (interaction P = 0.94), body mass index (BMI) (interaction P = 0.26), APRI score (interaction P = 0.83) or RBV cumulative exposure (interaction P = 0.48) (Table 3). Compared to patients with favorable IL-28B rs8099917 genotype (69.2% versus 58.3%, risk differe

### Fall 6: `yun2024:110` · `comparator_mean`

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

### Fall 7: `yun2024:110` · `intervention_mean`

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

### Fall 8: `yun2024:110` · `comparator_standard_deviation`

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

### Fall 9: `yun2024:122` · `comparator_group_size`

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
  - `PMC4486927|table|00519` = 93.0 · table · Kopf `SD24W, N = 93` · Zeile `` · Feld `intervention_group_size` (resolved)
  - `PMC4486927|prose|00017` = 93.0 · prose · Kopf `` · Zeile `` · Feld `intervention_group_size` (resolved)
  - `PMC4486927|prose|00087` = 93.0 · prose · Kopf `` · Zeile `` · Feld `` (unresolved)
- **Fliesstext:** 1,200 mg/day, cutoff body weight of 75 kg) were randomly assigned to receive a total duration of 48 (n = 94) or 24 (n = 93) weeks of therapy. The primary endpoint was sustained virologic response (SVR). Baseline patient characteristics to predict SVR were analyzed. Patients recei

### Fall 10: `yun2024:513` · `comparator_group_size`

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

### Fall 11: `yun2024:138` · `comparator_events`

- **Gold:** 22.0 (roh `22`), Zeitpunkt nicht annotiert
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
  - `PMC4830045|prose|00023` = 22.0 · prose · Kopf `` · Zeile `` · Feld `` (unresolved)
  - `PMC4830045|prose|00196` = 22.0 · prose · Kopf `` · Zeile `` · Feld `` (ambiguous)
- **Fliesstext:** #### Results  The study enrolled 172 patients, from whom 2275 oocytes were retrieved (1139 oocytes for the 3 h group and 1136 oocytes for the 20 h group). A total of 134 patients received embryo transfers (74 patients

### Fall 12: `yun2024:253` · `comparator_group_size`

- **Gold:** 393.0 (roh `393`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `falscher_wert` — anderer Zahlenwert gewaehlt
- **Begruendung:** gewaehlt 389.0, Gold 393.0
- **Gewaehlt:** Status `resolved`, Wert 389.0, Evidenz E1, Grund `evidenz_E1_kopf_1_zeile_2_zeitpunkt_unbekannt_endpunkt_1_tabelle_1_unterstuetzung_3`
- **Gewaehlte Quellen:** PMC5614421#table:03/header:r01c03, PMC5614421#table:03
- **Tabelle:** `PMC5614421#table:02` · Caption: Primary and secondary neonatal outcomes by study group.
- **Kopf:** Outcome / Progesterone n = 406 / Placebo n = 393 / Unadjusted Treatment Effect for Progesterone versus Placebo (95% CI) / Unadjusted p-Value / Adjusted Treatment Effect for Progesterone versus Placebo (95% CI) / Adjusted p-Value#
- **Kopfpfad:** Placebo n = 393
- **Zeile:** — (`—`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** `PMC5614421|table|00408` · Wert 393.0 · Pfade table · Arm comparator · Quellen PMC5614421#table:02/header:r01c03, PMC5614421#table:02
- **Weitere Kandidaten mit Goldwert:**
  - `PMC5614421|table|00408` = 393.0 · table · Kopf `Placebo n = 393` · Zeile `` · Feld `comparator_group_size` (resolved)
  - `PMC5614421|prose|00039` = 393.0 · prose · Kopf `` · Zeile `` · Feld `` (unresolved)
  - `PMC5614421|prose|00219` = 393.0 · prose · Kopf `` · Zeile `` · Feld `` (unresolved)
- **Fliesstext:** adverse infant outcomes, including serious infant composite outcome (155/406 [38.2%] in the progesterone group and 152/393 [38.7%] in the placebo group, adjusted RR 0.98, 95% CI 0.82–1.17, p = 0.798). The proportion of infants born before 37 weeks’ gestation was similar in both

### Fall 13: `yun2024:110` · `intervention_group_size`

- **Gold:** 459.0 (roh `459`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `konflikt` — Goldkandidat vorhanden, Feld blieb offen (conflicting)
- **Begruendung:** Feld blieb offen: gleichstand_gleicher_evidenz
- **Gewaehlt:** Status `conflicting`, Wert None, Evidenz E3, Grund `gleichstand_gleicher_evidenz`
- **Gewaehlte Quellen:** PMC4319071#section:methods/005
- **Tabelle:** `—` · Caption: —
- **Kopf:** —
- **Kopfpfad:** —
- **Zeile:** — (`—`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** `PMC4319071|prose|00098` · Wert 459.0 · Pfade prose · Arm intervention · Quellen PMC4319071#section:study_design/012
- **Weitere Kandidaten mit Goldwert:**
  - `PMC4319071|table|00285` = 459.0 · table · Kopf `Basic n=459` · Zeile `` · Feld `` (unresolved)
  - `PMC4319071|prose|00002` = 459.0 · prose · Kopf `` · Zeile `` · Feld `` (ambiguous)
  - `PMC4319071|prose|00098` = 459.0 · prose · Kopf `` · Zeile `` · Feld `intervention_group_size` (resolved)
  - `PMC4319071|prose|00319` = 459.0 · prose · Kopf `` · Zeile `` · Feld `` (unresolved)
- **Fliesstext:** n and self-regulation processes; n=456), plus (basic intervention additionally targeting environmental-level factors; n=459), and control (generic nutrition information; n=434) group. Participants were recruited from the general population and randomly assigned to a study group.

### Fall 14: `yun2024:111` · `intervention_mean`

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

### Fall 15: `yun2024:110` · `intervention_standard_deviation`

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

### Fall 16: `yun2024:123` · `comparator_group_size`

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
  - `PMC4486927|table|00519` = 93.0 · table · Kopf `SD24W, N = 93` · Zeile `` · Feld `intervention_group_size` (resolved)
  - `PMC4486927|prose|00017` = 93.0 · prose · Kopf `` · Zeile `` · Feld `intervention_group_size` (resolved)
  - `PMC4486927|prose|00087` = 93.0 · prose · Kopf `` · Zeile `` · Feld `` (unresolved)
- **Fliesstext:** 1,200 mg/day, cutoff body weight of 75 kg) were randomly assigned to receive a total duration of 48 (n = 94) or 24 (n = 93) weeks of therapy. The primary endpoint was sustained virologic response (SVR). Baseline patient characteristics to predict SVR were analyzed. Patients recei

### Fall 17: `yun2024:138` · `intervention_events`

- **Gold:** 32.0 (roh `32`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `falsche_statistik` — Statistikart verwechselt (Mean/SD/SE/CI/p/N)
- **Begruendung:** Arm 'intervention' erkannt, aber keine Hypothese mit der Goldstatistik 'events'
- **Gewaehlt:** Status `not_found`, Wert None, Evidenz , Grund `keine_entschiedene_zuordnung`
- **Gewaehlte Quellen:** —
- **Tabelle:** `—` · Caption: —
- **Kopf:** —
- **Kopfpfad:** —
- **Zeile:** — (`—`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** kein entschiedener Kandidat mit Goldfeld und Goldwert
- **Weitere Kandidaten mit Goldwert:**
  - `PMC4830045|prose|00021` = 32.0 · prose · Kopf `` · Zeile `` · Feld `` (unresolved)
  - `PMC4830045|prose|00194` = 32.0 · prose · Kopf `` · Zeile `` · Feld `` (ambiguous)
- **Fliesstext:** eived embryo transfers (74 patients in the 3 h group and 60 patients in the 20 h group), and there were 54 live births (32 in the 3 h group and 22 in the 20 h group). When compared with patients in the 20 h group, patients in the 3 h group produced a larger number of optimal qual

### Fall 18: `yun2024:253` · `intervention_group_size`

- **Gold:** 406.0 (roh `406`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `falscher_wert` — anderer Zahlenwert gewaehlt
- **Begruendung:** gewaehlt 398.0, Gold 406.0
- **Gewaehlt:** Status `resolved`, Wert 398.0, Evidenz E1, Grund `evidenz_E1_kopf_1_zeile_2_zeitpunkt_unbekannt_endpunkt_1_tabelle_1_unterstuetzung_3`
- **Gewaehlte Quellen:** PMC5614421#table:03/header:r01c02, PMC5614421#table:03
- **Tabelle:** `PMC5614421#table:02` · Caption: Primary and secondary neonatal outcomes by study group.
- **Kopf:** Outcome / Progesterone n = 406 / Placebo n = 393 / Unadjusted Treatment Effect for Progesterone versus Placebo (95% CI) / Unadjusted p-Value / Adjusted Treatment Effect for Progesterone versus Placebo (95% CI) / Adjusted p-Value#
- **Kopfpfad:** Progesterone n = 406
- **Zeile:** — (`—`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** `PMC5614421|table|00407` · Wert 406.0 · Pfade table · Arm intervention · Quellen PMC5614421#table:02/header:r01c02, PMC5614421#table:02
- **Weitere Kandidaten mit Goldwert:**
  - `PMC5614421|table|00407` = 406.0 · table · Kopf `Progesterone n = 406` · Zeile `` · Feld `intervention_group_size` (resolved)
  - `PMC5614421|prose|00036` = 406.0 · prose · Kopf `` · Zeile `` · Feld `` (unresolved)
  - `PMC5614421|prose|00216` = 406.0 · prose · Kopf `` · Zeile `` · Feld `` (unresolved)
- **Fliesstext:** y groups for other respiratory morbidities and adverse infant outcomes, including serious infant composite outcome (155/406 [38.2%] in the progesterone group and 152/393 [38.7%] in the placebo group, adjusted RR 0.98, 95% CI 0.82–1.17, p = 0.798). The proportion of infants born b

### Fall 19: `yun2024:111` · `comparator_mean`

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

### Fall 20: `yun2024:112` · `intervention_mean`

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
  - `PMC4493951|prose|00130` = 49.0 · prose · Kopf `` · Zeile `` · Feld `` (unresolved)
  - `PMC4493951|prose|00142` = 49.0 · prose · Kopf `` · Zeile `` · Feld `intervention_group_size` (resolved)
  - `PMC4493951|prose|00271` = 49.0 · prose · Kopf `` · Zeile `` · Feld `` (unresolved)
- **Fliesstext:** registered for the study, one was excluded due to an intra-operative conversion to laparotomy (Fig. 1). The remaining 149 patients, consisting of 50, 49, and 50 patients in groups H0, H1, and H2, respectively, completed the study. The patient characteristics, PONV risk factors,

### Fall 23: `yun2024:149` · `comparator_mean`

- **Gold:** 154.0 (roh `154`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `falsche_statistik` — Statistikart verwechselt (Mean/SD/SE/CI/p/N)
- **Begruendung:** Arm 'comparator' erkannt, aber keine Hypothese mit der Goldstatistik 'mean'
- **Gewaehlt:** Status `not_found`, Wert None, Evidenz , Grund `keine_entschiedene_zuordnung`
- **Gewaehlte Quellen:** —
- **Tabelle:** `PMC4996097#table:03` · Caption: Comparison of /a/ vowel’s voice analysis results of study group in their own and with control group
- **Kopf:** /a/ / Study group (n=33) / Control group (n=30) / P-valuea)
- **Kopfpfad:** Control group (n=30)
- **Zeile:** Preop / 138 (125–225) / 154 (124–207) / 0.720 (`PMC4996097#table:03/row:01`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** kein entschiedener Kandidat mit Goldfeld und Goldwert
- **Weitere Kandidaten mit Goldwert:**
  - `PMC4996097|table|00035` = 154.0 · table · Kopf `Control group (n=30)` · Zeile `Preop` · Feld `comparator_group_size` (resolved)
  - `PMC4996097|endpoint|00074` = 154.0 · endpoint · Kopf `Control group (n=30)` · Zeile `Preop` · Feld `comparator_group_size` (resolved)
- **Fliesstext:** tudy group (n=33) | Control group (n=30) | P-valuea) | |---|---|---|---| | F0 (Hz) |  |  |  | | Preop | 138 (125–225) | 154 (124–207) | 0.720 | | Postop 1st month | 145 (113–220) | - | 0.847 | | Postop 3rd month | 138 (117–220) | - | 0.739 | | P-valueb) for F0 | 0.282 | - |  | |

### Fall 24: `yun2024:382` · `intervention_group_size`

- **Gold:** 108.0 (roh `108`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `falscher_wert` — anderer Zahlenwert gewaehlt
- **Begruendung:** gewaehlt 90.0, Gold 108.0
- **Gewaehlt:** Status `resolved`, Wert 90.0, Evidenz E1, Grund `evidenz_E1_kopf_1_zeile_1_zeitpunkt_unbekannt_endpunkt_1_tabelle_1_unterstuetzung_3`
- **Gewaehlte Quellen:** PMC2974815#table:02/header:r03c01, PMC2974815#table:02
- **Tabelle:** `PMC2974815#table:01` · Caption: Study groups demographics.
- **Kopf:**  / Uncomplicated n = 179 / Complicated n = 175 / Traditional n = 176 / Current n = 178 / No Phone Calls n = 246 / Phone Calls n = 108
- **Kopfpfad:** Phone Calls n = 108
- **Zeile:** — (`—`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** `PMC2974815|table|00079` · Wert 108.0 · Pfade table · Arm intervention · Quellen PMC2974815#table:01/header:r01c07, PMC2974815#table:01
- **Weitere Kandidaten mit Goldwert:**
  - `PMC2974815|table|00079` = 108.0 · table · Kopf `Phone Calls n = 108` · Zeile `` · Feld `intervention_group_size` (resolved)
  - `PMC2974815|table|00151` = 108.0 · table · Kopf `Initial` · Zeile `Fasting Glucose (mg/dL)` · Feld `` (unresolved)
  - `PMC2974815|prose|00098` = 108.0 · prose · Kopf `` · Zeile `` · Feld `` (ambiguous)
- **Fliesstext:** mplicated” (n = 175) and “uncomplicated” (n = 179); “traditional” (n = 176) and “current” (n = 178); “phone calls” (n = 108) and “no phone calls” (n = 246) (Table 1). In addition, no differences were seen in marital status, education or occupation.

### Fall 25: `yun2024:111` · `intervention_group_size`

- **Gold:** 456.0 (roh `456`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `konflikt` — Goldkandidat vorhanden, Feld blieb offen (conflicting)
- **Begruendung:** Feld blieb offen: zu_schwach_belegt
- **Gewaehlt:** Status `conflicting`, Wert None, Evidenz E3, Grund `zu_schwach_belegt`
- **Gewaehlte Quellen:** PMC4319071#section:participants/014
- **Tabelle:** `—` · Caption: —
- **Kopf:** —
- **Kopfpfad:** —
- **Zeile:** — (`—`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** `PMC4319071|prose|00097` · Wert 456.0 · Pfade prose · Arm intervention · Quellen PMC4319071#section:study_design/012
- **Weitere Kandidaten mit Goldwert:**
  - `PMC4319071|table|00286` = 456.0 · table · Kopf `Plus n=456` · Zeile `` · Feld `` (unresolved)
  - `PMC4319071|prose|00001` = 456.0 · prose · Kopf `` · Zeile `` · Feld `` (ambiguous)
  - `PMC4319071|prose|00097` = 456.0 · prose · Kopf `` · Zeile `` · Feld `intervention_group_size` (resolved)
  - `PMC4319071|prose|00311` = 456.0 · prose · Kopf `` · Zeile `` · Feld `` (unresolved)
- **Fliesstext:** trial was conducted with a basic (tailored intervention targeting individual cognition and self-regulation processes; n=456), plus (basic intervention additionally targeting environmental-level factors; n=459), and control (generic nutrition information; n=434) group. Participant

### Fall 26: `yun2024:113` · `comparator_group_size`

- **Gold:** 459.0 (roh `459`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `unzureichende_bindung` — Wert vorhanden, aber kein Kandidat mit Goldfeld
- **Begruendung:** Wert, Arm und Statistik erkannt, Feld aber nicht entschieden gebunden
- **Gewaehlt:** Status `resolved`, Wert 434.0, Evidenz E1, Grund `evidenz_E1_kopf_1_zeile_0_zeitpunkt_baseline_endpunkt_0_tabelle_1_unterstuetzung_3`
- **Gewaehlte Quellen:** PMC4319071#table:01/header:r01c03, PMC4319071#table:01
- **Tabelle:** `PMC4319071#table:01` · Caption: Participant characteristics at baseline.
- **Kopf:** Characteristic / Total n=1349 / Control n=434 / Basic n=459 / Plus n=456 / Group comparison, OR (95% CI)a /  /  /  / 
- **Kopfpfad:** Basic n=459
- **Zeile:** — (`—`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** kein entschiedener Kandidat mit Goldfeld und Goldwert
- **Weitere Kandidaten mit Goldwert:**
  - `PMC4319071|table|00285` = 459.0 · table · Kopf `Basic n=459` · Zeile `` · Feld `` (unresolved)
  - `PMC4319071|prose|00002` = 459.0 · prose · Kopf `` · Zeile `` · Feld `` (ambiguous)
  - `PMC4319071|prose|00098` = 459.0 · prose · Kopf `` · Zeile `` · Feld `intervention_group_size` (resolved)
  - `PMC4319071|prose|00319` = 459.0 · prose · Kopf `` · Zeile `` · Feld `` (unresolved)
- **Fliesstext:** n and self-regulation processes; n=456), plus (basic intervention additionally targeting environmental-level factors; n=459), and control (generic nutrition information; n=434) group. Participants were recruited from the general population and randomly assigned to a study group.

### Fall 27: `yun2024:111` · `intervention_standard_deviation`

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

### Fall 28: `yun2024:127` · `intervention_group_size`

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
  - `PMC4493951|prose|00130` = 49.0 · prose · Kopf `` · Zeile `` · Feld `` (unresolved)
  - `PMC4493951|prose|00142` = 49.0 · prose · Kopf `` · Zeile `` · Feld `comparator_group_size` (resolved)
  - `PMC4493951|prose|00271` = 49.0 · prose · Kopf `` · Zeile `` · Feld `comparator_group_size` (resolved)
- **Fliesstext:** registered for the study, one was excluded due to an intra-operative conversion to laparotomy (Fig. 1). The remaining 149 patients, consisting of 50, 49, and 50 patients in groups H0, H1, and H2, respectively, completed the study. The patient characteristics, PONV risk factors,

### Fall 29: `yun2024:149` · `intervention_mean`

- **Gold:** 138.0 (roh `138`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `falsche_statistik` — Statistikart verwechselt (Mean/SD/SE/CI/p/N)
- **Begruendung:** Arm 'intervention' erkannt, aber keine Hypothese mit der Goldstatistik 'mean'
- **Gewaehlt:** Status `not_found`, Wert None, Evidenz , Grund `keine_entschiedene_zuordnung`
- **Gewaehlte Quellen:** —
- **Tabelle:** `PMC4996097#table:03` · Caption: Comparison of /a/ vowel’s voice analysis results of study group in their own and with control group
- **Kopf:** /a/ / Study group (n=33) / Control group (n=30) / P-valuea)
- **Kopfpfad:** Study group (n=33)
- **Zeile:** Preop / 138 (125–225) / 154 (124–207) / 0.720 (`PMC4996097#table:03/row:01`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** kein entschiedener Kandidat mit Goldfeld und Goldwert
- **Weitere Kandidaten mit Goldwert:**
  - `PMC4996097|table|00032` = 138.0 · table · Kopf `Study group (n=33)` · Zeile `Preop` · Feld `comparator_group_size` (resolved)
  - `PMC4996097|table|00045` = 138.0 · table · Kopf `Study group (n=33)` · Zeile `Postop 3rd month` · Feld `comparator_group_size` (resolved)
  - `PMC4996097|endpoint|00007` = 138.0 · endpoint · Kopf `Study group (n=33)` · Zeile `Preop` · Feld `comparator_group_size` (resolved)
  - `PMC4996097|endpoint|00009` = 138.0 · endpoint · Kopf `Study group (n=33)` · Zeile `Postop 3rd month` · Feld `comparator_group_size` (resolved)
  - `PMC4996097|endpoint|00058` = 138.0 · endpoint · Kopf `Study group (n=33)` · Zeile `Preop` · Feld `comparator_group_size` (resolved)
  - `PMC4996097|endpoint|00060` = 138.0 · endpoint · Kopf `Study group (n=33)` · Zeile `Postop 3rd month` · Feld `comparator_group_size` (resolved)
- **Fliesstext:** group  | /a/ | Study group (n=33) | Control group (n=30) | P-valuea) | |---|---|---|---| | F0 (Hz) |  |  |  | | Preop | 138 (125–225) | 154 (124–207) | 0.720 | | Postop 1st month | 145 (113–220) | - | 0.847 | | Postop 3rd month | 138 (117–220) | - | 0.739 | | P-valueb) for F0 | 0

### Fall 30: `yun2024:384` · `intervention_group_size`

- **Gold:** 108.0 (roh `108`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `falscher_wert` — anderer Zahlenwert gewaehlt
- **Begruendung:** gewaehlt 90.0, Gold 108.0
- **Gewaehlt:** Status `resolved`, Wert 90.0, Evidenz E1, Grund `evidenz_E1_kopf_1_zeile_4_zeitpunkt_unbekannt_endpunkt_1_tabelle_1_unterstuetzung_3`
- **Gewaehlte Quellen:** PMC2974815#table:02/header:r03c01, PMC2974815#table:02
- **Tabelle:** `PMC2974815#table:01` · Caption: Study groups demographics.
- **Kopf:**  / Uncomplicated n = 179 / Complicated n = 175 / Traditional n = 176 / Current n = 178 / No Phone Calls n = 246 / Phone Calls n = 108
- **Kopfpfad:** Phone Calls n = 108
- **Zeile:** — (`—`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** `PMC2974815|table|00079` · Wert 108.0 · Pfade table · Arm intervention · Quellen PMC2974815#table:01/header:r01c07, PMC2974815#table:01
- **Weitere Kandidaten mit Goldwert:**
  - `PMC2974815|table|00079` = 108.0 · table · Kopf `Phone Calls n = 108` · Zeile `` · Feld `intervention_group_size` (resolved)
  - `PMC2974815|table|00151` = 108.0 · table · Kopf `Initial` · Zeile `Fasting Glucose (mg/dL)` · Feld `` (unresolved)
  - `PMC2974815|prose|00098` = 108.0 · prose · Kopf `` · Zeile `` · Feld `` (ambiguous)
- **Fliesstext:** mplicated” (n = 175) and “uncomplicated” (n = 179); “traditional” (n = 176) and “current” (n = 178); “phone calls” (n = 108) and “no phone calls” (n = 246) (Table 1). In addition, no differences were seen in marital status, education or occupation.

### Fall 31: `yun2024:112` · `comparator_mean`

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

### Fall 32: `yun2024:113` · `comparator_mean`

- **Gold:** 173.28 (roh `173.28`), Zeitpunkt nicht annotiert
- **Fehlerklasse:** `unzureichende_bindung` — Wert vorhanden, aber kein Kandidat mit Goldfeld
- **Begruendung:** Wert, Arm und Statistik erkannt, Feld aber nicht entschieden gebunden
- **Gewaehlt:** Status `conflicting`, Wert None, Evidenz E1, Grund `gleichstand_gleicher_evidenz`
- **Gewaehlte Quellen:** PMC4319071#table:01/row:19/col:05, PMC4319071#table:01/header, PMC4319071#table:01/row:19
- **Tabelle:** `PMC4319071#table:02` · Caption: Estimated marginal means at baseline and 1- and 4-month follow-ups and changes over time for the total sample (N=1349).a
- **Kopf:** Time point / Fruit (pieces) / Vegetables (grams) / High-energy snacks (pieces) / Saturated fat (fat points) /  /  /  /  / 
- **Kopfpfad:** Saturated fat (fat points) / Mean (SE)
- **Zeile:** Basic / 2.14 (0.08) / 0.20 (0.05, 0.34) / 173.28 (3.81) / 10.03 (3.18, 16.89) / 2.50 (0.13) / –0.79 (–1.04, –0.53) / 15.84 (0.31) / –1.77 (–2.82, –1.25) (`PMC4319071#table:02/row:10`)
- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)
- **Goldkandidat:** kein entschiedener Kandidat mit Goldfeld und Goldwert
- **Weitere Kandidaten mit Goldwert:**
  - `PMC4319071|table|00398` = 173.28 · table · Kopf `Saturated fat (fat points) / Mean (SE)` · Zeile `4-month follow-up / Basic` · Feld `` (unresolved)
  - `PMC4319071|endpoint|00125` = 173.28 · endpoint · Kopf `Saturated fat (fat points) / Mean (SE)` · Zeile `4-month follow-up / Basic` · Feld `` (ambiguous)
  - `PMC4319071|endpoint|00350` = 173.28 · endpoint · Kopf `Saturated fat (fat points) / Mean (SE)` · Zeile `4-month follow-up / Basic` · Feld `` (ambiguous)
- **Fliesstext:** 84 (0.13) | –0.37 (–0.62, –0.12) | 17.13 (0.30) | –0.83 (–1.33, –0.33) | |  | Basic | 2.14 (0.08) | 0.20 (0.05, 0.34) | 173.28 (3.81) | 10.03 (3.18, 16.89) | 2.50 (0.13) | –0.79 (–1.04, –0.53) | 15.84 (0.31) | –1.77 (–2.82, –1.25) | |  | Plus | 2.17 (0.08) | 0.35 (0.20, 0.50) | 1

## 7. Reproduktion

```bash
PYTHONIOENCODING=utf-8 .venv/bin/python scripts/v4_phaseA_fehlerdiagnose.py \
  --records public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl \
  --split dev --limit 0 --out data/harness_v4/phaseA_diagnose
```

Artefakte: `fehlermatrix.jsonl` (eine Zeile je Goldzelle), `zusammenfassung.json` (Aggregate), `bericht.md` (dieser Bericht).
