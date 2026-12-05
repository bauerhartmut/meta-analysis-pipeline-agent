# Semantische Verifikation der Registry-Typkonflikte

Lauf `bm_v2_20261205_glm`. Geprueft: **38 Zeilen** aus Train und Dev.
Nicht weiter gepruefet: 2 Test-Zeilen, als `audit_exposed` markiert.
Keine Modellvorhersagen gelesen, kein Gold geaendert.

> **Warnung:** die Zuordnung A/B/C ist ein Maschinenhinweis und **nicht**
> belastbar. Drei Fehler in der Heuristik wurden nacheinander gefunden und
> behoben (Zeichenfenster statt Zeile, Fallzahl am Wert, Suchwerte waren die
> Goldzellen), und die letzte Fassung kann immer noch einen Abstract-Satz
> statt der Tabellenzeile als Beleg nehmen. Belastbar sind: Werttypen,
> Fallzahlen, Streuungstypen und die ausgeschriebenen Belegzeilen. Die
> Kategorie dient nur der Sortierung fuer die manuelle Durchsicht.

## Kategorien (vorlaeufig, manuell zu pruefen)

| Kategorie | Zeilen |
| --- | ---: |
| `A_eindeutig` | 21 |
| `B_mehrdeutig` | 17 |

## Werttypen

| value_type | Zeilen |
| --- | ---: |
| `least_squares_mean` | 37 |
| `median` | 1 |

## Semantische Labels im Belegfenster

Zaehlt Zeilen, in deren Belegfenster das jeweilige Kuerzel steht. Wichtig fuer
die Verwechslungsgefahr: steht neben dem Registry-Wert ein `SE`, ist die
Streuung kein SD.

| Label | Zeilen |
| --- | ---: |
| `lsm` | 23 |
| `se` | 23 |
| `sd` | 23 |

## Audit-exponierte Test-Zeilen

| Studie | record_id | Werttyp | Status |
| --- | --- | --- | --- |
| NCT00811395 | bmv2:f19d15db63ddf4b6 | least_squares_mean | audit_exposed |
| NCT00811395 | bmv2:9a3778d42cbd14ff | least_squares_mean | audit_exposed |

## Einzelbelege

### NCT00941798 — bmv2:36cd40e65c199243

- Kategorie: `A_eindeutig`; Werttyp: least_squares_mean; adjustiert: ja
- Outcome (continuous): Change From Baseline in Trough Forced Expiration Volume in 1 Second (FEV1) at Final Visit
- Ziel-Zeitpunkt: Baseline to the end of treatment (varying durations, up to 21 months)
- Registry: intervention n=674 value=0.06; comparator n=699 value=-0.07
- Streuung: {'spread_type_intervention': 'se', 'spread_type_comparator': 'se', 'spread_intervention': 0.025, 'spread_comparator': 0.024}
- Fallzahl direkt am Wert: keine (passt zu Gold-n: None)
- Belege: Wert in der n-Zeile ja, im weiteren Fenster ja, beide n in einer Zeile ja, Zeitpunkt-Stichwort ja, Armlabel nein
- Tabelle: [Table 3]
- Belegzeile (Wert): «Final visit | 674 (92.7) | 0.06 | 0.025 | 699 (93.7) | -0.07 | 0.024 | 0.12*** | 0.018 | (0.09 to 0.16)»

### NCT00941798 — bmv2:b6a87f96cb7e06e5

- Kategorie: `A_eindeutig`; Werttyp: least_squares_mean; adjustiert: ja
- Outcome (continuous): Change From Baseline in Percentage of Days With no Asthma Symptoms During the Morning, Daytime and Nighttime
- Ziel-Zeitpunkt: Baseline to the end of treatment (varying durations, up to 21 months) | Daytime (n = 731, 749)
- Registry: intervention n=731 value=27.1; comparator n=749 value=19.5
- Streuung: {'spread_type_intervention': 'se', 'spread_type_comparator': 'se', 'spread_intervention': 2.96, 'spread_comparator': 2.95}
- Fallzahl direkt am Wert: keine (passt zu Gold-n: None)
- Belege: Wert in der n-Zeile ja, im weiteren Fenster ja, beide n in einer Zeile ja, Zeitpunkt-Stichwort ja, Armlabel nein
- Tabelle: [Table 3]
- Belegzeile (Wert): «Daytime | 731 | 27.1 | 2.96 | 749 | 19.5 | 2.95 | 7.7*** | 1.63 | (4.5 to 10.9)»

### NCT00941798 — bmv2:ed1c18d8891f1a2d

- Kategorie: `A_eindeutig`; Werttyp: least_squares_mean; adjustiert: ja
- Outcome (continuous): Change From Baseline in Asthma Control Questionnaire (ACQ) at Final Visit
- Ziel-Zeitpunkt: Baseline to the end of treatment (varying durations, up to 21 months)
- Registry: intervention n=675 value=-0.55; comparator n=687 value=-0.32
- Streuung: {'spread_type_intervention': 'se', 'spread_type_comparator': 'se', 'spread_intervention': 0.052, 'spread_comparator': 0.052}
- Fallzahl direkt am Wert: keine (passt zu Gold-n: None)
- Belege: Wert in der n-Zeile ja, im weiteren Fenster ja, beide n in einer Zeile ja, Zeitpunkt-Stichwort nein, Armlabel nein
- Tabelle: [Table 3]
- Belegzeile (Wert): «Final visit | 675 (92.7) | -0.55 | 0.052 | 687 (92.2) | -0.32 | 0.052 | -0.22*** | 0.040 | (-0.30 to -0.14)»

### NCT01855919 — bmv2:0e3875453af159ff

- Kategorie: `A_eindeutig`; Werttyp: least_squares_mean; adjustiert: ja
- Outcome (continuous): Change From Baseline in BPI Pain Severity Items (BPI-S) and Interference Items (BPI-I) Scores to Week 14
- Ziel-Zeitpunkt: Baseline, Week 14 | Sleep
- Registry: intervention n=230 value=-1.41; comparator n=226 value=-1.4
- Streuung: {'spread_type_intervention': 'se', 'spread_type_comparator': 'se', 'spread_intervention': 0.11, 'spread_comparator': 0.11}
- Fallzahl direkt am Wert: keine (passt zu Gold-n: None)
- Belege: Wert in der n-Zeile ja, im weiteren Fenster ja, beide n in einer Zeile ja, Zeitpunkt-Stichwort ja, Armlabel nein
- Tabelle: nicht bestimmt
- Belegzeile (Wert): «ABSTRACT: Study Design.A 14-week, randomized, double-blind, multicenter, placebo-controlled study of Japanese patients with chronic low back pain (CLBP) who were randomized to either duloxetine 60 mg once daily or placebo.Objective.This stu»

### NCT01855919 — bmv2:3c7bbcb5a031db27

- Kategorie: `A_eindeutig`; Werttyp: least_squares_mean; adjustiert: ja
- Outcome (continuous): Change From Baseline in Weekly Mean of 24 Hour Average Pain and Worst Daily Pain Severity Scores to Week 14
- Ziel-Zeitpunkt: Baseline, Week 14 | Average Pain
- Registry: intervention n=230 value=-2.15; comparator n=226 value=-1.73
- Streuung: {'spread_type_intervention': 'se', 'spread_type_comparator': 'se', 'spread_intervention': 0.1, 'spread_comparator': 0.11}
- Fallzahl direkt am Wert: keine (passt zu Gold-n: None)
- Belege: Wert in der n-Zeile ja, im weiteren Fenster ja, beide n in einer Zeile ja, Zeitpunkt-Stichwort ja, Armlabel nein
- Tabelle: nicht bestimmt
- Belegzeile (Wert): «ABSTRACT: Study Design.A 14-week, randomized, double-blind, multicenter, placebo-controlled study of Japanese patients with chronic low back pain (CLBP) who were randomized to either duloxetine 60 mg once daily or placebo.Objective.This stu»

### NCT01855919 — bmv2:5770c34bd8c3e745

- Kategorie: `A_eindeutig`; Werttyp: least_squares_mean; adjustiert: ja
- Outcome (continuous): Change From Baseline in Weekly Mean of 24 Hour Average Pain and Worst Daily Pain Severity Scores to Week 14
- Ziel-Zeitpunkt: Baseline, Week 14 | Worst Pain
- Registry: intervention n=230 value=-2.25; comparator n=226 value=-1.91
- Streuung: {'spread_type_intervention': 'se', 'spread_type_comparator': 'se', 'spread_intervention': 0.12, 'spread_comparator': 0.12}
- Fallzahl direkt am Wert: keine (passt zu Gold-n: None)
- Belege: Wert in der n-Zeile ja, im weiteren Fenster ja, beide n in einer Zeile ja, Zeitpunkt-Stichwort ja, Armlabel nein
- Tabelle: nicht bestimmt
- Belegzeile (Wert): «ABSTRACT: Study Design.A 14-week, randomized, double-blind, multicenter, placebo-controlled study of Japanese patients with chronic low back pain (CLBP) who were randomized to either duloxetine 60 mg once daily or placebo.Objective.This stu»

### NCT01855919 — bmv2:5aa94f6ede9c5218

- Kategorie: `A_eindeutig`; Werttyp: least_squares_mean; adjustiert: ja
- Outcome (continuous): Patient Global Impression of Improvement (PGI-I) at Week 14
- Ziel-Zeitpunkt: Week 14
- Registry: intervention n=230 value=2.46; comparator n=226 value=2.76
- Streuung: {'spread_type_intervention': 'se', 'spread_type_comparator': 'se', 'spread_intervention': 0.07, 'spread_comparator': 0.07}
- Fallzahl direkt am Wert: keine (passt zu Gold-n: None)
- Belege: Wert in der n-Zeile ja, im weiteren Fenster ja, beide n in einer Zeile ja, Zeitpunkt-Stichwort ja, Armlabel nein
- Tabelle: nicht bestimmt
- Belegzeile (Wert): «ABSTRACT: Study Design.A 14-week, randomized, double-blind, multicenter, placebo-controlled study of Japanese patients with chronic low back pain (CLBP) who were randomized to either duloxetine 60 mg once daily or placebo.Objective.This stu»

### NCT01855919 — bmv2:5c541f799d9a448d

- Kategorie: `A_eindeutig`; Werttyp: least_squares_mean; adjustiert: ja
- Outcome (continuous): Change From Baseline in Work Productivity and Activity Impairment (WPAI) Instrument to Week 14
- Ziel-Zeitpunkt: Baseline, Week 14 | Impairment at work (n=136, 140)
- Registry: intervention n=230 value=-0.13; comparator n=226 value=-0.09
- Streuung: {'spread_type_intervention': 'se', 'spread_type_comparator': 'se', 'spread_intervention': 0.02, 'spread_comparator': 0.02}
- Fallzahl direkt am Wert: keine (passt zu Gold-n: None)
- Belege: Wert in der n-Zeile ja, im weiteren Fenster ja, beide n in einer Zeile ja, Zeitpunkt-Stichwort ja, Armlabel nein
- Tabelle: nicht bestimmt
- Belegzeile (Wert): «ABSTRACT: Study Design.A 14-week, randomized, double-blind, multicenter, placebo-controlled study of Japanese patients with chronic low back pain (CLBP) who were randomized to either duloxetine 60 mg once daily or placebo.Objective.This stu»

### NCT01855919 — bmv2:7ebeb160caa1c976

- Kategorie: `A_eindeutig`; Werttyp: least_squares_mean; adjustiert: ja
- Outcome (continuous): Change From Baseline in BPI Pain Severity Items (BPI-S) and Interference Items (BPI-I) Scores to Week 14
- Ziel-Zeitpunkt: Baseline, Week 14 | Least Pain
- Registry: intervention n=230 value=-1.69; comparator n=226 value=-1.19
- Streuung: {'spread_type_intervention': 'se', 'spread_type_comparator': 'se', 'spread_intervention': 0.1, 'spread_comparator': 0.11}
- Fallzahl direkt am Wert: keine (passt zu Gold-n: None)
- Belege: Wert in der n-Zeile ja, im weiteren Fenster ja, beide n in einer Zeile ja, Zeitpunkt-Stichwort ja, Armlabel nein
- Tabelle: nicht bestimmt
- Belegzeile (Wert): «ABSTRACT: Study Design.A 14-week, randomized, double-blind, multicenter, placebo-controlled study of Japanese patients with chronic low back pain (CLBP) who were randomized to either duloxetine 60 mg once daily or placebo.Objective.This stu»

### NCT01855919 — bmv2:836f892be73e6513

- Kategorie: `A_eindeutig`; Werttyp: least_squares_mean; adjustiert: ja
- Outcome (continuous): Change From Baseline to Week 14 in Brief Pain Inventory (BPI) 24-Hour Average Pain Severity Item
- Ziel-Zeitpunkt: Baseline, Week 14
- Registry: intervention n=230 value=-2.43; comparator n=226 value=-1.96
- Streuung: {'spread_type_intervention': 'se', 'spread_type_comparator': 'se', 'spread_intervention': 0.11, 'spread_comparator': 0.11}
- Fallzahl direkt am Wert: keine (passt zu Gold-n: None)
- Belege: Wert in der n-Zeile ja, im weiteren Fenster ja, beide n in einer Zeile ja, Zeitpunkt-Stichwort ja, Armlabel nein
- Tabelle: nicht bestimmt
- Belegzeile (Wert): «ABSTRACT: Study Design.A 14-week, randomized, double-blind, multicenter, placebo-controlled study of Japanese patients with chronic low back pain (CLBP) who were randomized to either duloxetine 60 mg once daily or placebo.Objective.This stu»

### NCT01855919 — bmv2:83c6f356dc628902

- Kategorie: `A_eindeutig`; Werttyp: least_squares_mean; adjustiert: ja
- Outcome (continuous): Change From Baseline in Work Productivity and Activity Impairment (WPAI) Instrument to Week 14
- Ziel-Zeitpunkt: Baseline, Week 14 | Work activity impairment (n=230, 226)
- Registry: intervention n=230 value=-0.14; comparator n=226 value=-0.12
- Streuung: {'spread_type_intervention': 'se', 'spread_type_comparator': 'se', 'spread_intervention': 0.01, 'spread_comparator': 0.01}
- Fallzahl direkt am Wert: keine (passt zu Gold-n: None)
- Belege: Wert in der n-Zeile ja, im weiteren Fenster ja, beide n in einer Zeile ja, Zeitpunkt-Stichwort ja, Armlabel nein
- Tabelle: nicht bestimmt
- Belegzeile (Wert): «ABSTRACT: Study Design.A 14-week, randomized, double-blind, multicenter, placebo-controlled study of Japanese patients with chronic low back pain (CLBP) who were randomized to either duloxetine 60 mg once daily or placebo.Objective.This stu»

### NCT01855919 — bmv2:a7fa54f63c9cc436

- Kategorie: `A_eindeutig`; Werttyp: least_squares_mean; adjustiert: ja
- Outcome (continuous): Change From Baseline in 36-Item Short-Form Health Survey (SF-36) to Week 14
- Ziel-Zeitpunkt: Baseline, Week 14 | Physical Functioning
- Registry: intervention n=230 value=8.47; comparator n=226 value=7.2
- Streuung: {'spread_type_intervention': 'se', 'spread_type_comparator': 'se', 'spread_intervention': 0.79, 'spread_comparator': 0.8}
- Fallzahl direkt am Wert: [226, 226, 230, 230] (passt zu Gold-n: True)
- Belege: Wert in der n-Zeile ja, im weiteren Fenster ja, beide n in einer Zeile ja, Zeitpunkt-Stichwort ja, Armlabel nein
- Tabelle: nicht bestimmt
- Belegzeile (Wert): «Physical functioning | 72.52 ± 19.53 (226) | 7.20 ± 0.80 (226) | 71.87 ± 18.30 (230) | 8.47 ± 0.79 (230) | 0.2581»

### NCT01855919 — bmv2:b1c9a7fe776bab55

- Kategorie: `A_eindeutig`; Werttyp: least_squares_mean; adjustiert: ja
- Outcome (continuous): Change From Baseline in 36-Item Short-Form Health Survey (SF-36) to Week 14
- Ziel-Zeitpunkt: Baseline, Week 14 | Role (Physical)
- Registry: intervention n=230 value=10.58; comparator n=226 value=10.0
- Streuung: {'spread_type_intervention': 'se', 'spread_type_comparator': 'se', 'spread_intervention': 1.15, 'spread_comparator': 1.16}
- Fallzahl direkt am Wert: [226, 226, 230, 230] (passt zu Gold-n: True)
- Belege: Wert in der n-Zeile ja, im weiteren Fenster ja, beide n in einer Zeile ja, Zeitpunkt-Stichwort ja, Armlabel nein
- Tabelle: nicht bestimmt
- Belegzeile (Wert): «Bodily pain | 48.96 ± 11.76 (226) | 11.01 ± 0.95 (226) | 49.11 ± 12.24 (230) | 12.56 ± 0.94 (230) | 0.2487»

### NCT01855919 — bmv2:c7d5f013c2cc0e1f

- Kategorie: `A_eindeutig`; Werttyp: least_squares_mean; adjustiert: ja
- Outcome (continuous): Change From Baseline in Clinical Global Impression of Severity (CGI-Severity) to Week 14
- Ziel-Zeitpunkt: Baseline, Week 14
- Registry: intervention n=230 value=-1.46; comparator n=226 value=-1.17
- Streuung: {'spread_type_intervention': 'se', 'spread_type_comparator': 'se', 'spread_intervention': 0.06, 'spread_comparator': 0.06}
- Fallzahl direkt am Wert: keine (passt zu Gold-n: None)
- Belege: Wert in der n-Zeile ja, im weiteren Fenster ja, beide n in einer Zeile ja, Zeitpunkt-Stichwort ja, Armlabel nein
- Tabelle: nicht bestimmt
- Belegzeile (Wert): «ABSTRACT: Study Design.A 14-week, randomized, double-blind, multicenter, placebo-controlled study of Japanese patients with chronic low back pain (CLBP) who were randomized to either duloxetine 60 mg once daily or placebo.Objective.This stu»

### NCT01855919 — bmv2:ccbdbc59a1453963

- Kategorie: `A_eindeutig`; Werttyp: least_squares_mean; adjustiert: ja
- Outcome (continuous): Change From Baseline in BPI Pain Severity Items (BPI-S) and Interference Items (BPI-I) Scores to Week 14
- Ziel-Zeitpunkt: Baseline, Week 14 | Current Pain
- Registry: intervention n=230 value=-2.42; comparator n=226 value=-2.03
- Streuung: {'spread_type_intervention': 'se', 'spread_type_comparator': 'se', 'spread_intervention': 0.12, 'spread_comparator': 0.12}
- Fallzahl direkt am Wert: keine (passt zu Gold-n: None)
- Belege: Wert in der n-Zeile ja, im weiteren Fenster ja, beide n in einer Zeile ja, Zeitpunkt-Stichwort ja, Armlabel nein
- Tabelle: nicht bestimmt
- Belegzeile (Wert): «ABSTRACT: Study Design.A 14-week, randomized, double-blind, multicenter, placebo-controlled study of Japanese patients with chronic low back pain (CLBP) who were randomized to either duloxetine 60 mg once daily or placebo.Objective.This stu»

### NCT01855919 — bmv2:cfaa4b16beb7896b

- Kategorie: `A_eindeutig`; Werttyp: least_squares_mean; adjustiert: ja
- Outcome (continuous): Change From Baseline in Work Productivity and Activity Impairment (WPAI) Instrument to Week 14
- Ziel-Zeitpunkt: Baseline, Week 14 | Work time missed (n=135, 140)
- Registry: intervention n=230 value=-0.01; comparator n=226 value=0.02
- Streuung: {'spread_type_intervention': 'se', 'spread_type_comparator': 'se', 'spread_intervention': 0.01, 'spread_comparator': 0.01}
- Fallzahl direkt am Wert: keine (passt zu Gold-n: None)
- Belege: Wert in der n-Zeile ja, im weiteren Fenster ja, beide n in einer Zeile ja, Zeitpunkt-Stichwort ja, Armlabel nein
- Tabelle: nicht bestimmt
- Belegzeile (Wert): «ABSTRACT: Study Design.A 14-week, randomized, double-blind, multicenter, placebo-controlled study of Japanese patients with chronic low back pain (CLBP) who were randomized to either duloxetine 60 mg once daily or placebo.Objective.This stu»

### NCT01855919 — bmv2:d5d974512a42bd6f

- Kategorie: `A_eindeutig`; Werttyp: least_squares_mean; adjustiert: ja
- Outcome (continuous): Change From Baseline in Work Productivity and Activity Impairment (WPAI) Instrument to Week 14
- Ziel-Zeitpunkt: Baseline, Week 14 | Work productivity loss (n=135, 140)
- Registry: intervention n=230 value=-0.13; comparator n=226 value=-0.09
- Streuung: {'spread_type_intervention': 'se', 'spread_type_comparator': 'se', 'spread_intervention': 0.02, 'spread_comparator': 0.02}
- Fallzahl direkt am Wert: keine (passt zu Gold-n: None)
- Belege: Wert in der n-Zeile ja, im weiteren Fenster ja, beide n in einer Zeile ja, Zeitpunkt-Stichwort ja, Armlabel nein
- Tabelle: nicht bestimmt
- Belegzeile (Wert): «ABSTRACT: Study Design.A 14-week, randomized, double-blind, multicenter, placebo-controlled study of Japanese patients with chronic low back pain (CLBP) who were randomized to either duloxetine 60 mg once daily or placebo.Objective.This stu»

### NCT01855919 — bmv2:e19b4d00dbec8add

- Kategorie: `A_eindeutig`; Werttyp: least_squares_mean; adjustiert: ja
- Outcome (continuous): Change From Baseline in BPI Pain Severity Items (BPI-S) and Interference Items (BPI-I) Scores to Week 14
- Ziel-Zeitpunkt: Baseline, Week 14 | Mood
- Registry: intervention n=230 value=-2.15; comparator n=226 value=-1.83
- Streuung: {'spread_type_intervention': 'se', 'spread_type_comparator': 'se', 'spread_intervention': 0.11, 'spread_comparator': 0.11}
- Fallzahl direkt am Wert: keine (passt zu Gold-n: None)
- Belege: Wert in der n-Zeile ja, im weiteren Fenster ja, beide n in einer Zeile ja, Zeitpunkt-Stichwort ja, Armlabel nein
- Tabelle: nicht bestimmt
- Belegzeile (Wert): «ABSTRACT: Study Design.A 14-week, randomized, double-blind, multicenter, placebo-controlled study of Japanese patients with chronic low back pain (CLBP) who were randomized to either duloxetine 60 mg once daily or placebo.Objective.This stu»

### NCT01855919 — bmv2:e79fd3f6e32b5ac6

- Kategorie: `A_eindeutig`; Werttyp: least_squares_mean; adjustiert: ja
- Outcome (continuous): Change From Baseline in 36-Item Short-Form Health Survey (SF-36) to Week 14
- Ziel-Zeitpunkt: Baseline, Week 14 | Bodily Pain
- Registry: intervention n=230 value=12.56; comparator n=226 value=11.01
- Streuung: {'spread_type_intervention': 'se', 'spread_type_comparator': 'se', 'spread_intervention': 0.94, 'spread_comparator': 0.95}
- Fallzahl direkt am Wert: [226, 226, 230, 230] (passt zu Gold-n: True)
- Belege: Wert in der n-Zeile ja, im weiteren Fenster ja, beide n in einer Zeile ja, Zeitpunkt-Stichwort ja, Armlabel nein
- Tabelle: nicht bestimmt
- Belegzeile (Wert): «Bodily pain | 48.96 ± 11.76 (226) | 11.01 ± 0.95 (226) | 49.11 ± 12.24 (230) | 12.56 ± 0.94 (230) | 0.2487»

### NCT01855919 — bmv2:e833f51c1abdba9a

- Kategorie: `A_eindeutig`; Werttyp: least_squares_mean; adjustiert: ja
- Outcome (continuous): Change From Baseline in BPI Pain Severity Items (BPI-S) and Interference Items (BPI-I) Scores to Week 14
- Ziel-Zeitpunkt: Baseline, Week 14 | General Activity
- Registry: intervention n=230 value=-2.46; comparator n=226 value=-2.16
- Streuung: {'spread_type_intervention': 'se', 'spread_type_comparator': 'se', 'spread_intervention': 0.13, 'spread_comparator': 0.13}
- Fallzahl direkt am Wert: keine (passt zu Gold-n: None)
- Belege: Wert in der n-Zeile ja, im weiteren Fenster ja, beide n in einer Zeile ja, Zeitpunkt-Stichwort ja, Armlabel nein
- Tabelle: nicht bestimmt
- Belegzeile (Wert): «ABSTRACT: Study Design.A 14-week, randomized, double-blind, multicenter, placebo-controlled study of Japanese patients with chronic low back pain (CLBP) who were randomized to either duloxetine 60 mg once daily or placebo.Objective.This stu»

### NCT01855919 — bmv2:eefb37b2c23ad1dc

- Kategorie: `A_eindeutig`; Werttyp: least_squares_mean; adjustiert: ja
- Outcome (continuous): Change From Baseline in BPI Pain Severity Items (BPI-S) and Interference Items (BPI-I) Scores to Week 14
- Ziel-Zeitpunkt: Baseline, Week 14 | Worst Pain
- Registry: intervention n=230 value=-2.63; comparator n=226 value=-2.33
- Streuung: {'spread_type_intervention': 'se', 'spread_type_comparator': 'se', 'spread_intervention': 0.13, 'spread_comparator': 0.13}
- Fallzahl direkt am Wert: keine (passt zu Gold-n: None)
- Belege: Wert in der n-Zeile ja, im weiteren Fenster ja, beide n in einer Zeile ja, Zeitpunkt-Stichwort ja, Armlabel nein
- Tabelle: nicht bestimmt
- Belegzeile (Wert): «ABSTRACT: Study Design.A 14-week, randomized, double-blind, multicenter, placebo-controlled study of Japanese patients with chronic low back pain (CLBP) who were randomized to either duloxetine 60 mg once daily or placebo.Objective.This stu»

### NCT00941798 — bmv2:10531c24f730f552

- Kategorie: `B_mehrdeutig`; Werttyp: median; adjustiert: nein
- Outcome (continuous): Time to First Serious Asthma Exacerbation
- Ziel-Zeitpunkt: Up to 21 months
- Registry: intervention n=749 value=13.3; comparator n=759 value=13.4
- Streuung: {'spread_type_intervention': 'range', 'spread_type_comparator': 'range', 'spread_intervention': None, 'spread_comparator': None}
- Fallzahl direkt am Wert: keine (passt zu Gold-n: None)
- Belege: Wert in der n-Zeile nein, im weiteren Fenster ja, beide n in einer Zeile ja, Zeitpunkt-Stichwort nein, Armlabel nein
- Tabelle: [Table 1]
- Belegzeile (Wert): «FEV1 reversibility (%) | 21.6 (13.46) | 21.8 (13.61) | 21.7 (13.53)»

### NCT00941798 — bmv2:846a886537986d36

- Kategorie: `B_mehrdeutig`; Werttyp: least_squares_mean; adjustiert: ja
- Outcome (continuous): Change From Baseline in Percentage of Days With no Asthma Symptoms During the Morning, Daytime and Nighttime
- Ziel-Zeitpunkt: Baseline to the end of treatment (varying durations, up to 21 months) | Morning (n = 730, 746)
- Registry: intervention n=731 value=22.3; comparator n=749 value=18.4
- Streuung: {'spread_type_intervention': 'se', 'spread_type_comparator': 'se', 'spread_intervention': 2.17, 'spread_comparator': 2.17}
- Fallzahl direkt am Wert: keine (passt zu Gold-n: None)
- Belege: Wert in der n-Zeile nein, im weiteren Fenster ja, beide n in einer Zeile ja, Zeitpunkt-Stichwort ja, Armlabel nein
- Tabelle: [Table 3]
- Belegzeile (Wert): «Week 68 | 176 (24.2) | 0.06 | 0.028 | 171 (22.9) | -0.05 | 0.028 | 0.10*** | 0.026 | (0.05 to 0.15)»

### NCT01648582 — bmv2:08d962d404b2a772

- Kategorie: `B_mehrdeutig`; Werttyp: least_squares_mean; adjustiert: ja
- Outcome (continuous): Change From Baseline to 26 Weeks and 52 Weeks on Blood Pressure (BP)
- Ziel-Zeitpunkt: Baseline, 26 Weeks, 52 Weeks | SBP 52 Weeks
- Registry: intervention n=257 value=-0.61; comparator n=253 value=-0.25
- Streuung: {'spread_type_intervention': 'se', 'spread_type_comparator': 'se', 'spread_intervention': 12.081, 'spread_comparator': 11.717}
- Fallzahl direkt am Wert: keine (passt zu Gold-n: None)
- Belege: Wert in der n-Zeile nein, im weiteren Fenster ja, beide n in einer Zeile ja, Zeitpunkt-Stichwort nein, Armlabel nein
- Tabelle: [Table 2]
- Belegzeile (Wert): «ABSTRACT: AimTo compare the efficacy and safety of once‐weekly dulaglutide with that of insulin glargine in combination with metformin and/or a sulphonylurea in mainly Asian patients with type 2 diabetes mellitus (T2DM).Materials and Method»

### NCT01648582 — bmv2:0e0be4ea9cabdb79

- Kategorie: `B_mehrdeutig`; Werttyp: least_squares_mean; adjustiert: ja
- Outcome (continuous): Change From Baseline to 26 Weeks and 52 Weeks on Blood Pressure (BP)
- Ziel-Zeitpunkt: Baseline, 26 Weeks, 52 Weeks | SBP 52 Weeks
- Registry: intervention n=258 value=-2.18; comparator n=253 value=-0.25
- Streuung: {'spread_type_intervention': 'se', 'spread_type_comparator': 'se', 'spread_intervention': 11.134, 'spread_comparator': 11.717}
- Fallzahl direkt am Wert: keine (passt zu Gold-n: None)
- Belege: Wert in der n-Zeile nein, im weiteren Fenster ja, beide n in einer Zeile ja, Zeitpunkt-Stichwort nein, Armlabel nein
- Tabelle: [Table 2]
- Belegzeile (Wert): «Lipase Δ | 11.00 (34.134) | 10.67 (39.989) | -2.74 (21.818) | 10.76 (27.360) | 9.64 (33.715) | -3.66 (20.484)»

### NCT01648582 — bmv2:334e1977ac7d1136

- Kategorie: `B_mehrdeutig`; Werttyp: least_squares_mean; adjustiert: ja
- Outcome (continuous): Change From Baseline to 26 Weeks and 52 Weeks on Blood Pressure (BP)
- Ziel-Zeitpunkt: Baseline, 26 Weeks, 52 Weeks | DBP 52 Weeks
- Registry: intervention n=258 value=-0.19; comparator n=253 value=-1.13
- Streuung: {'spread_type_intervention': 'se', 'spread_type_comparator': 'se', 'spread_intervention': 7.542, 'spread_comparator': 8.81}
- Fallzahl direkt am Wert: keine (passt zu Gold-n: None)
- Belege: Wert in der n-Zeile nein, im weiteren Fenster ja, beide n in einer Zeile ja, Zeitpunkt-Stichwort nein, Armlabel nein
- Tabelle: [Table 2]
- Belegzeile (Wert): «Total amylase Δ | 7.50 (18.755) | 7.54 (22.388) | -0.37 (18.196) | 7.82 (16.250) | 6.42 (20.675) | 0.64 (18.696)»

### NCT01648582 — bmv2:69ca6197c0099cf3

- Kategorie: `B_mehrdeutig`; Werttyp: least_squares_mean; adjustiert: ja
- Outcome (continuous): Change From Baseline to 26 Weeks and 52 Weeks on Blood Pressure (BP)
- Ziel-Zeitpunkt: Baseline, 26 Weeks, 52 Weeks | DBP 26 Weeks
- Registry: intervention n=257 value=-0.92; comparator n=253 value=-1.61
- Streuung: {'spread_type_intervention': 'se', 'spread_type_comparator': 'se', 'spread_intervention': 7.898, 'spread_comparator': 8.417}
- Fallzahl direkt am Wert: keine (passt zu Gold-n: None)
- Belege: Wert in der n-Zeile nein, im weiteren Fenster ja, beide n in einer Zeile ja, Zeitpunkt-Stichwort nein, Armlabel nein
- Tabelle: [Table 2]
- Belegzeile (Wert): «ABSTRACT: AimTo compare the efficacy and safety of once‐weekly dulaglutide with that of insulin glargine in combination with metformin and/or a sulphonylurea in mainly Asian patients with type 2 diabetes mellitus (T2DM).Materials and Method»

### NCT01648582 — bmv2:718b4a9599593322

- Kategorie: `B_mehrdeutig`; Werttyp: least_squares_mean; adjustiert: ja
- Outcome (continuous): Change From Baseline to 26 Weeks and 52 Weeks on Blood Pressure (BP)
- Ziel-Zeitpunkt: Baseline, 26 Weeks, 52 Weeks | SBP 26 Weeks
- Registry: intervention n=258 value=-5.53; comparator n=253 value=-2.22
- Streuung: {'spread_type_intervention': 'se', 'spread_type_comparator': 'se', 'spread_intervention': 12.037, 'spread_comparator': 12.743}
- Fallzahl direkt am Wert: keine (passt zu Gold-n: None)
- Belege: Wert in der n-Zeile nein, im weiteren Fenster ja, beide n in einer Zeile ja, Zeitpunkt-Stichwort nein, Armlabel nein
- Tabelle: [Table 2]
- Belegzeile (Wert): «The LS mean (SE) changes from baseline in HbA1c at the 26‐week primary endpoint were -18.9 (0.73) mmol/mol (-1.73 [0.067]%) for dulaglutide 1.5 mg and -14.5 (0.73) mmol/mol (-1.33 [0.067]%) for dulaglutide 0.75 mg, compared with -12.7 (0.73»

### NCT01648582 — bmv2:9134e16d438f6dac

- Kategorie: `B_mehrdeutig`; Werttyp: least_squares_mean; adjustiert: ja
- Outcome (continuous): Change From Baseline to 26 Weeks and 52 Weeks on Blood Pressure (BP)
- Ziel-Zeitpunkt: Baseline, 26 Weeks, 52 Weeks | DBP 26 Weeks
- Registry: intervention n=258 value=-1.58; comparator n=253 value=-1.61
- Streuung: {'spread_type_intervention': 'se', 'spread_type_comparator': 'se', 'spread_intervention': 7.842, 'spread_comparator': 8.417}
- Fallzahl direkt am Wert: keine (passt zu Gold-n: None)
- Belege: Wert in der n-Zeile nein, im weiteren Fenster ja, beide n in einer Zeile ja, Zeitpunkt-Stichwort nein, Armlabel nein
- Tabelle: [Table 2]
- Belegzeile (Wert): «Lipase Δ | 11.00 (34.134) | 10.67 (39.989) | -2.74 (21.818) | 10.76 (27.360) | 9.64 (33.715) | -3.66 (20.484)»

### NCT01648582 — bmv2:a02dc00860c85cc4

- Kategorie: `B_mehrdeutig`; Werttyp: least_squares_mean; adjustiert: ja
- Outcome (continuous): Change From Baseline at 26 Weeks and 52 Weeks on Pulse Rate
- Ziel-Zeitpunkt: Baseline, 26 Weeks, 52 Weeks | Change From Baseline on Pulse rate at Week 52
- Registry: intervention n=257 value=3.18; comparator n=253 value=0.07
- Streuung: {'spread_type_intervention': 'se', 'spread_type_comparator': 'se', 'spread_intervention': 8.917, 'spread_comparator': 8.205}
- Fallzahl direkt am Wert: keine (passt zu Gold-n: None)
- Belege: Wert in der n-Zeile nein, im weiteren Fenster ja, beide n in einer Zeile ja, Zeitpunkt-Stichwort ja, Armlabel nein
- Tabelle: [Table 2]
- Belegzeile (Wert): «Body mass index, kg/m2 | 26.6 (3.7) | 27.0 (3.8) | 26.7 (3.5) | 26.8 (3.7)»

### NCT01648582 — bmv2:bb871190a30ab8e2

- Kategorie: `B_mehrdeutig`; Werttyp: least_squares_mean; adjustiert: ja
- Outcome (continuous): Change From Baseline at 26 Weeks and 52 Weeks on Pulse Rate
- Ziel-Zeitpunkt: Baseline, 26 Weeks, 52 Weeks | Change From Baseline on Pulse rate at Week 52
- Registry: intervention n=258 value=4.18; comparator n=253 value=0.07
- Streuung: {'spread_type_intervention': 'se', 'spread_type_comparator': 'se', 'spread_intervention': 8.336, 'spread_comparator': 8.205}
- Fallzahl direkt am Wert: keine (passt zu Gold-n: None)
- Belege: Wert in der n-Zeile nein, im weiteren Fenster ja, beide n in einer Zeile ja, Zeitpunkt-Stichwort ja, Armlabel nein
- Tabelle: [Table 2]
- Belegzeile (Wert): «Duration of diabetes, years | 7.9 (4.8) | 8.1 (5.3) | 8.4 (5.3) | 8.1 (5.1)»

### NCT01648582 — bmv2:e1203dba3eb468bc

- Kategorie: `B_mehrdeutig`; Werttyp: least_squares_mean; adjustiert: ja
- Outcome (continuous): Change From Baseline to 26 Weeks and 52 Weeks on Blood Pressure (BP)
- Ziel-Zeitpunkt: Baseline, 26 Weeks, 52 Weeks | SBP 26 Weeks
- Registry: intervention n=257 value=-2.77; comparator n=253 value=-2.22
- Streuung: {'spread_type_intervention': 'se', 'spread_type_comparator': 'se', 'spread_intervention': 11.92, 'spread_comparator': 12.743}
- Fallzahl direkt am Wert: keine (passt zu Gold-n: None)
- Belege: Wert in der n-Zeile nein, im weiteren Fenster ja, beide n in einer Zeile ja, Zeitpunkt-Stichwort nein, Armlabel nein
- Tabelle: [Table 2]
- Belegzeile (Wert): «Lipase Δ | 11.00 (34.134) | 10.67 (39.989) | -2.74 (21.818) | 10.76 (27.360) | 9.64 (33.715) | -3.66 (20.484)»

### NCT01648582 — bmv2:f5f69359e27fde69

- Kategorie: `B_mehrdeutig`; Werttyp: least_squares_mean; adjustiert: ja
- Outcome (continuous): Change From Baseline to 26 Weeks and 52 Weeks on Blood Pressure (BP)
- Ziel-Zeitpunkt: Baseline, 26 Weeks, 52 Weeks | DBP 52 Weeks
- Registry: intervention n=257 value=0.44; comparator n=253 value=-1.13
- Streuung: {'spread_type_intervention': 'se', 'spread_type_comparator': 'se', 'spread_intervention': 7.582, 'spread_comparator': 8.81}
- Fallzahl direkt am Wert: keine (passt zu Gold-n: None)
- Belege: Wert in der n-Zeile nein, im weiteren Fenster ja, beide n in einer Zeile ja, Zeitpunkt-Stichwort nein, Armlabel nein
- Tabelle: [Table 2]
- Belegzeile (Wert): «ABSTRACT: AimTo compare the efficacy and safety of once‐weekly dulaglutide with that of insulin glargine in combination with metformin and/or a sulphonylurea in mainly Asian patients with type 2 diabetes mellitus (T2DM).Materials and Method»

### NCT01855919 — bmv2:199b4a50d1c5b4ad

- Kategorie: `B_mehrdeutig`; Werttyp: least_squares_mean; adjustiert: ja
- Outcome (continuous): Change From Baseline in 36-Item Short-Form Health Survey (SF-36) to Week 14
- Ziel-Zeitpunkt: Baseline, Week 14 | Mental Health
- Registry: intervention n=230 value=5.63; comparator n=226 value=2.42
- Streuung: {'spread_type_intervention': 'se', 'spread_type_comparator': 'se', 'spread_intervention': 0.81, 'spread_comparator': 0.82}
- Fallzahl direkt am Wert: [226, 200, 230, 209] (passt zu Gold-n: False)
- Belege: Wert in der n-Zeile ja, im weiteren Fenster ja, beide n in einer Zeile ja, Zeitpunkt-Stichwort ja, Armlabel nein
- Tabelle: nicht bestimmt
- Belegzeile (Wert): «Worst pain, MMRM | 6.60 ± 1.26 (226) | -2.33 ± 0.13 (200) | 6.63 ± 1.30 (230) | -2.63 ± 0.13 (209) | 0.1010»

### NCT01855919 — bmv2:2a7880cca65eb681

- Kategorie: `B_mehrdeutig`; Werttyp: least_squares_mean; adjustiert: ja
- Outcome (continuous): Change From Baseline in 36-Item Short-Form Health Survey (SF-36) to Week 14
- Ziel-Zeitpunkt: Baseline, Week 14 | Vitality
- Registry: intervention n=230 value=5.56; comparator n=226 value=4.41
- Streuung: {'spread_type_intervention': 'se', 'spread_type_comparator': 'se', 'spread_intervention': 0.97, 'spread_comparator': 0.97}
- Fallzahl direkt am Wert: [226, 200, 230, 209] (passt zu Gold-n: False)
- Belege: Wert in der n-Zeile ja, im weiteren Fenster ja, beide n in einer Zeile ja, Zeitpunkt-Stichwort ja, Armlabel nein
- Tabelle: nicht bestimmt
- Belegzeile (Wert): «Worst pain, MMRM | 6.60 ± 1.26 (226) | -2.33 ± 0.13 (200) | 6.63 ± 1.30 (230) | -2.63 ± 0.13 (209) | 0.1010»

### NCT01855919 — bmv2:3f7ea88798422fe8

- Kategorie: `B_mehrdeutig`; Werttyp: least_squares_mean; adjustiert: ja
- Outcome (continuous): Change From Baseline in 36-Item Short-Form Health Survey (SF-36) to Week 14
- Ziel-Zeitpunkt: Baseline, Week 14 | Role (Emotional)
- Registry: intervention n=230 value=5.78; comparator n=226 value=6.18
- Streuung: {'spread_type_intervention': 'se', 'spread_type_comparator': 'se', 'spread_intervention': 1.13, 'spread_comparator': 1.14}
- Fallzahl direkt am Wert: [226, 200, 230, 209] (passt zu Gold-n: False)
- Belege: Wert in der n-Zeile ja, im weiteren Fenster ja, beide n in einer Zeile ja, Zeitpunkt-Stichwort ja, Armlabel nein
- Tabelle: nicht bestimmt
- Belegzeile (Wert): «Worst pain, MMRM | 6.60 ± 1.26 (226) | -2.33 ± 0.13 (200) | 6.63 ± 1.30 (230) | -2.63 ± 0.13 (209) | 0.1010»

### NCT01855919 — bmv2:430d5fa7f9568ad3

- Kategorie: `B_mehrdeutig`; Werttyp: least_squares_mean; adjustiert: ja
- Outcome (continuous): Change From Baseline in 36-Item Short-Form Health Survey (SF-36) to Week 14
- Ziel-Zeitpunkt: Baseline, Week 14 | General Health
- Registry: intervention n=230 value=6.72; comparator n=226 value=3.78
- Streuung: {'spread_type_intervention': 'se', 'spread_type_comparator': 'se', 'spread_intervention': 0.85, 'spread_comparator': 0.86}
- Fallzahl direkt am Wert: [226, 200, 230, 209] (passt zu Gold-n: False)
- Belege: Wert in der n-Zeile ja, im weiteren Fenster ja, beide n in einer Zeile ja, Zeitpunkt-Stichwort ja, Armlabel nein
- Tabelle: nicht bestimmt
- Belegzeile (Wert): «Average of 7 questions | 3.20 ± 1.92 (226) | -1.70 ± 0.10 (200) | 3.20 ± 1.90 (230) | -1.83 ± 0.10 (209) | 0.3761»

### NCT01855919 — bmv2:740f0e90010a2851

- Kategorie: `B_mehrdeutig`; Werttyp: least_squares_mean; adjustiert: ja
- Outcome (continuous): Change From Baseline in 36-Item Short-Form Health Survey (SF-36) to Week 14
- Ziel-Zeitpunkt: Baseline, Week 14 | Social Functioning
- Registry: intervention n=230 value=6.4; comparator n=226 value=4.77
- Streuung: {'spread_type_intervention': 'se', 'spread_type_comparator': 'se', 'spread_intervention': 1.0, 'spread_comparator': 1.01}
- Fallzahl direkt am Wert: [226, 200, 230, 209] (passt zu Gold-n: False)
- Belege: Wert in der n-Zeile ja, im weiteren Fenster ja, beide n in einer Zeile ja, Zeitpunkt-Stichwort ja, Armlabel nein
- Tabelle: nicht bestimmt
- Belegzeile (Wert): «Worst pain, MMRM | 6.60 ± 1.26 (226) | -2.33 ± 0.13 (200) | 6.63 ± 1.30 (230) | -2.63 ± 0.13 (209) | 0.1010»

