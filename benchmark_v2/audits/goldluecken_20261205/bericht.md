# Goldluecken-Audit: Zeilen ohne Outcome-Wert

Lauf: `bm_v2_20261205_glm`. Grundlage sind ausschliesslich Gold-Rohdaten und
Volltexte; Modellvorhersagen wurden nicht gelesen.

Zeilen mit ausschliesslich Gruppengroessen: **40** von 209.

## Kategorien

| Kategorie | Zeilen |
| --- | ---: |
| `D_typkonflikt` | 40 |

## Werttypen der Registry

| value_type | Zeilen |
| --- | ---: |
| `least_squares_mean` | 39 |
| `median` | 1 |

Registry-Wert im n-Fenster nachweisbar: **28 von 40** (Fenster enthaelt beide Gruppengroessen und den Registry-Wert).

Registry-Wert in einer Zahlenzeile nachweisbar (unabhaengig von den n): **40 von 40**.

## Verteilung ueber die Splits

| Split | D_typkonflikt |
| --- | ---: |
| test | 2 |
| train | 38 |

## Verteilung ueber die Studien

| Studie | D_typkonflikt |
| --- | ---: |
| NCT00811395 | 2 |
| NCT00941798 | 5 |
| NCT01648582 | 10 |
| NCT01855919 | 23 |

## Einzelbewertungen

### NCT00811395 — bmv2:f19d15db63ddf4b6

- Kategorie: `D_typkonflikt`
- Registry-Werttypen: least_squares_mean; Wert im n-Fenster: nein; in Zahlenzeile: ja
- Split: test (challenge_set), Outcome-Typ: continuous
- Outcome: Cerebral Magnetic Resonance Imaging [MRI] Assessment: Change From Baseline in Total Lesion Volume (Burden of Disease)
- Ziel-Zeitpunkt: baseline (before randomization in PDY6045 or PDY6046) and 48 weeks
- Gold: intervention_group_size=40, comparator_group_size=41
- Registry: intervention n=40 value=-0.063 (least_squares_mean); comparator n=41 value=0.016 (least_squares_mean)
- Weitere Zahlen im Fenster: [42.0, 24.0, 30.0, 24.0, 24.0, 37.0, 24.0, 123.0]
- Quelle: «y (n = 42) 24-week extension (n = 30)Initial 24-week study (n = 40) 24-week extension (n = 37)Initial 24-week study (n = 123) 24-week extension (n = 96)Baseline demographicsAge, y, mean (SD)40.3 (7.4)40.3 (8.4)42.1 (7.8)42.6 (7.6)41.8 (8.6)41.9 (8.7)41.4 (7.9)41.6 (8.3)Women, n (%)33 (80.5)23 (79.3)»

### NCT00811395 — bmv2:9a3778d42cbd14ff

- Kategorie: `D_typkonflikt`
- Registry-Werttypen: least_squares_mean; Wert im n-Fenster: nein; in Zahlenzeile: ja
- Split: test (challenge_set), Outcome-Typ: continuous
- Outcome: Cerebral Magnetic Resonance Imaging [MRI] Assessment: Change From Baseline in Total Lesion Volume (Burden of Disease)
- Ziel-Zeitpunkt: baseline (before randomization in PDY6045 or PDY6046) and 48 weeks
- Gold: intervention_group_size=42, comparator_group_size=41
- Registry: intervention n=42 value=-0.01 (least_squares_mean); comparator n=41 value=0.016 (least_squares_mean)
- Weitere Zahlen im Fenster: [24.0, 30.0, 24.0, 40.0, 24.0, 37.0, 24.0, 123.0]
- Quelle: « 24-week extension (n = 30)Initial 24-week study (n = 40) 24-week extension (n = 37)Initial 24-week study (n = 123) 24-week extension (n = 96)Baseline demographicsAge, y, mean (SD)40.3 (7.4)40.3 (8.4)42.1 (7.8)42.6 (7.6)41.8 (8.6)41.9 (8.7)41.4 (7.9)41.6 (8.3)Women, n (%)33 (80.5)23 (79.3)33 (78.6)2»

### NCT00941798 — bmv2:10531c24f730f552

- Kategorie: `D_typkonflikt`
- Registry-Werttypen: median; Wert im n-Fenster: ja; in Zahlenzeile: ja
- Split: train (challenge_set), Outcome-Typ: continuous
- Outcome: Time to First Serious Asthma Exacerbation
- Ziel-Zeitpunkt: Up to 21 months
- Gold: intervention_group_size=749, comparator_group_size=759
- Registry: intervention n=749 value=13.3 (median); comparator n=759 value=13.4 (median)
- Weitere Zahlen im Fenster: [21.6, 13.46, 21.8, 13.61, 21.7, 13.53, -7.0, 1.7]
- Quelle: « | 21.6 (13.46) | 21.8 (13.61) | 21.7 (13.53) Mean ACQ-7 score at baseline | 1.7 | 1.7 | 1.7 [Table 2] Time to first serious exacerbation — summary statistical and Cox regression analysis | QMF149(n=749) | MF(n=759) Patients with serious asthma exacerbation | 2 (0.3%) | 6 (0.8%) Difference in cumula»

### NCT00941798 — bmv2:36cd40e65c199243

- Kategorie: `D_typkonflikt`
- Registry-Werttypen: least_squares_mean; Wert im n-Fenster: ja; in Zahlenzeile: ja
- Split: train (challenge_set), Outcome-Typ: continuous
- Outcome: Change From Baseline in Trough Forced Expiration Volume in 1 Second (FEV1) at Final Visit
- Ziel-Zeitpunkt: Baseline to the end of treatment (varying durations, up to 21 months)
- Gold: intervention_group_size=674, comparator_group_size=699
- Registry: intervention n=674 value=0.06 (least_squares_mean); comparator n=699 value=-0.07 (least_squares_mean)
- Weitere Zahlen im Fenster: [59.3, 0.07, 0.025, 443.0, 59.4, -0.07, 0.025, 0.14]
- Quelle: «(59.3) | 0.07 | 0.025 | 443 (59.4) | -0.07 | 0.025 | 0.14*** | 0.018 | (0.11 to 0.18) Week 68 | 176 (24.2) | 0.06 | 0.028 | 171 (22.9) | -0.05 | 0.028 | 0.10*** | 0.026 | (0.05 to 0.15) Final visit | 674 (92.7) | 0.06 | 0.025 | 699 (93.7) | -0.07 | 0.024 | 0.12*** | 0.018 | (0.09 to 0.16) Change fro»

### NCT00941798 — bmv2:846a886537986d36

- Kategorie: `D_typkonflikt`
- Registry-Werttypen: least_squares_mean; Wert im n-Fenster: ja; in Zahlenzeile: ja
- Split: train (challenge_set), Outcome-Typ: continuous
- Outcome: Change From Baseline in Percentage of Days With no Asthma Symptoms During the Morning, Daytime and Nighttime
- Ziel-Zeitpunkt: Baseline to the end of treatment (varying durations, up to 21 months) | Morning (n = 730, 746)
- Gold: intervention_group_size=731, comparator_group_size=749
- Registry: intervention n=731 value=22.3 (least_squares_mean); comparator n=749 value=18.4 (least_squares_mean)
- Weitere Zahlen im Fenster: [92.2, -0.32, 0.052, -0.22, 0.04, -0.3, -0.14, 730.0]
- Quelle: «(92.2) | -0.32 | 0.052 | -0.22*** | 0.040 | (-0.30 to -0.14) Percentage of days with no asthma symptoms during Morning | 730 | 22.3 | 2.17 | 746 | 18.4 | 2.17 | 3.9*** | 1.20 | (1.5 to 6.3) Daytime | 731 | 27.1 | 2.96 | 749 | 19.5 | 2.95 | 7.7*** | 1.63 | (4.5 to 10.9) Night-time | 730 | 23.6 | 2.69»

### NCT00941798 — bmv2:b6a87f96cb7e06e5

- Kategorie: `D_typkonflikt`
- Registry-Werttypen: least_squares_mean; Wert im n-Fenster: ja; in Zahlenzeile: ja
- Split: train (challenge_set), Outcome-Typ: continuous
- Outcome: Change From Baseline in Percentage of Days With no Asthma Symptoms During the Morning, Daytime and Nighttime
- Ziel-Zeitpunkt: Baseline to the end of treatment (varying durations, up to 21 months) | Daytime (n = 731, 749)
- Gold: intervention_group_size=731, comparator_group_size=749
- Registry: intervention n=731 value=27.1 (least_squares_mean); comparator n=749 value=19.5 (least_squares_mean)
- Weitere Zahlen im Fenster: [92.2, -0.32, 0.052, -0.22, 0.04, -0.3, -0.14, 730.0]
- Quelle: «(92.2) | -0.32 | 0.052 | -0.22*** | 0.040 | (-0.30 to -0.14) Percentage of days with no asthma symptoms during Morning | 730 | 22.3 | 2.17 | 746 | 18.4 | 2.17 | 3.9*** | 1.20 | (1.5 to 6.3) Daytime | 731 | 27.1 | 2.96 | 749 | 19.5 | 2.95 | 7.7*** | 1.63 | (4.5 to 10.9) Night-time | 730 | 23.6 | 2.69»

### NCT00941798 — bmv2:ed1c18d8891f1a2d

- Kategorie: `D_typkonflikt`
- Registry-Werttypen: least_squares_mean; Wert im n-Fenster: ja; in Zahlenzeile: ja
- Split: train (challenge_set), Outcome-Typ: continuous
- Outcome: Change From Baseline in Asthma Control Questionnaire (ACQ) at Final Visit
- Ziel-Zeitpunkt: Baseline to the end of treatment (varying durations, up to 21 months)
- Gold: intervention_group_size=675, comparator_group_size=687
- Registry: intervention n=675 value=-0.55 (least_squares_mean); comparator n=687 value=-0.32 (least_squares_mean)
- Weitere Zahlen im Fenster: [-0.52, 0.052, 447.0, 60.0, -0.35, 0.052, -0.17, 0.038]
- Quelle: « -0.52 | 0.052 | 447 (60.0) | -0.35 | 0.052 | -0.17*** | 0.038 | (-0.24 to -0.10) Week 68 | 178 (24.5) | -0.55 | 0.056 | 173 (23.2) | -0.32 | 0.057 | -0.23*** | 0.050 | (-0.33 to -0.13) Final visit | 675 (92.7) | -0.55 | 0.052 | 687 (92.2) | -0.32 | 0.052 | -0.22*** | 0.040 | (-0.30 to -0.14) Percen»

### NCT01648582 — bmv2:e1203dba3eb468bc

- Kategorie: `D_typkonflikt`
- Registry-Werttypen: least_squares_mean; Wert im n-Fenster: nein; in Zahlenzeile: ja
- Split: train (challenge_set), Outcome-Typ: continuous
- Outcome: Change From Baseline to 26 Weeks and 52 Weeks on Blood Pressure (BP)
- Ziel-Zeitpunkt: Baseline, 26 Weeks, 52 Weeks | SBP 26 Weeks
- Gold: intervention_group_size=257, comparator_group_size=253
- Registry: intervention n=257 value=-2.77 (least_squares_mean); comparator n=253 value=-2.22 (least_squares_mean)
- Weitere Zahlen im Fenster: [46.6, 47.6, 48.6, 47.6, 2.0, 26.0, 52.0, 1.5]
- Quelle: «onylureas | 46.6 | 47.6 | 48.6 | 47.6 [Table 2] Safety assessments Variable | Week 26 | Week 52 Dulaglutide | Glargine | Dulaglutide | Glargine 1.5 mg | 0.75 mg | | 1.5 mg | 0.75 mg | n = 258 | n = 257 | n = 253 | n = 258 | n = 257 | n = 253 Death, n (%) | 1 (0.4) | 0 (0.0) | 0 (0.0) | 1 (0.4) | 0 (»

### NCT01648582 — bmv2:718b4a9599593322

- Kategorie: `D_typkonflikt`
- Registry-Werttypen: least_squares_mean; Wert im n-Fenster: nein; in Zahlenzeile: ja
- Split: train (challenge_set), Outcome-Typ: continuous
- Outcome: Change From Baseline to 26 Weeks and 52 Weeks on Blood Pressure (BP)
- Ziel-Zeitpunkt: Baseline, 26 Weeks, 52 Weeks | SBP 26 Weeks
- Gold: intervention_group_size=258, comparator_group_size=253
- Registry: intervention n=258 value=-5.53 (least_squares_mean); comparator n=253 value=-2.22 (least_squares_mean)
- Weitere Zahlen im Fenster: [46.6, 47.6, 48.6, 47.6, 2.0, 26.0, 52.0, 1.5]
- Quelle: « and sulphonylureas | 46.6 | 47.6 | 48.6 | 47.6 [Table 2] Safety assessments Variable | Week 26 | Week 52 Dulaglutide | Glargine | Dulaglutide | Glargine 1.5 mg | 0.75 mg | | 1.5 mg | 0.75 mg | n = 258 | n = 257 | n = 253 | n = 258 | n = 257 | n = 253 Death, n (%) | 1 (0.4) | 0 (0.0) | 0 (0.0) | 1 (»

### NCT01648582 — bmv2:69ca6197c0099cf3

- Kategorie: `D_typkonflikt`
- Registry-Werttypen: least_squares_mean; Wert im n-Fenster: nein; in Zahlenzeile: ja
- Split: train (challenge_set), Outcome-Typ: continuous
- Outcome: Change From Baseline to 26 Weeks and 52 Weeks on Blood Pressure (BP)
- Ziel-Zeitpunkt: Baseline, 26 Weeks, 52 Weeks | DBP 26 Weeks
- Gold: intervention_group_size=257, comparator_group_size=253
- Registry: intervention n=257 value=-0.92 (least_squares_mean); comparator n=253 value=-1.61 (least_squares_mean)
- Weitere Zahlen im Fenster: [46.6, 47.6, 48.6, 47.6, 2.0, 26.0, 52.0, 1.5]
- Quelle: «onylureas | 46.6 | 47.6 | 48.6 | 47.6 [Table 2] Safety assessments Variable | Week 26 | Week 52 Dulaglutide | Glargine | Dulaglutide | Glargine 1.5 mg | 0.75 mg | | 1.5 mg | 0.75 mg | n = 258 | n = 257 | n = 253 | n = 258 | n = 257 | n = 253 Death, n (%) | 1 (0.4) | 0 (0.0) | 0 (0.0) | 1 (0.4) | 0 (»

### NCT01648582 — bmv2:9134e16d438f6dac

- Kategorie: `D_typkonflikt`
- Registry-Werttypen: least_squares_mean; Wert im n-Fenster: nein; in Zahlenzeile: ja
- Split: train (challenge_set), Outcome-Typ: continuous
- Outcome: Change From Baseline to 26 Weeks and 52 Weeks on Blood Pressure (BP)
- Ziel-Zeitpunkt: Baseline, 26 Weeks, 52 Weeks | DBP 26 Weeks
- Gold: intervention_group_size=258, comparator_group_size=253
- Registry: intervention n=258 value=-1.58 (least_squares_mean); comparator n=253 value=-1.61 (least_squares_mean)
- Weitere Zahlen im Fenster: [46.6, 47.6, 48.6, 47.6, 2.0, 26.0, 52.0, 1.5]
- Quelle: « and sulphonylureas | 46.6 | 47.6 | 48.6 | 47.6 [Table 2] Safety assessments Variable | Week 26 | Week 52 Dulaglutide | Glargine | Dulaglutide | Glargine 1.5 mg | 0.75 mg | | 1.5 mg | 0.75 mg | n = 258 | n = 257 | n = 253 | n = 258 | n = 257 | n = 253 Death, n (%) | 1 (0.4) | 0 (0.0) | 0 (0.0) | 1 (»

### NCT01648582 — bmv2:08d962d404b2a772

- Kategorie: `D_typkonflikt`
- Registry-Werttypen: least_squares_mean; Wert im n-Fenster: nein; in Zahlenzeile: ja
- Split: train (challenge_set), Outcome-Typ: continuous
- Outcome: Change From Baseline to 26 Weeks and 52 Weeks on Blood Pressure (BP)
- Ziel-Zeitpunkt: Baseline, 26 Weeks, 52 Weeks | SBP 52 Weeks
- Gold: intervention_group_size=257, comparator_group_size=253
- Registry: intervention n=257 value=-0.61 (least_squares_mean); comparator n=253 value=-0.25 (least_squares_mean)
- Weitere Zahlen im Fenster: [46.6, 47.6, 48.6, 47.6, 2.0, 26.0, 52.0, 1.5]
- Quelle: «onylureas | 46.6 | 47.6 | 48.6 | 47.6 [Table 2] Safety assessments Variable | Week 26 | Week 52 Dulaglutide | Glargine | Dulaglutide | Glargine 1.5 mg | 0.75 mg | | 1.5 mg | 0.75 mg | n = 258 | n = 257 | n = 253 | n = 258 | n = 257 | n = 253 Death, n (%) | 1 (0.4) | 0 (0.0) | 0 (0.0) | 1 (0.4) | 0 (»

### NCT01648582 — bmv2:0e0be4ea9cabdb79

- Kategorie: `D_typkonflikt`
- Registry-Werttypen: least_squares_mean; Wert im n-Fenster: nein; in Zahlenzeile: ja
- Split: train (challenge_set), Outcome-Typ: continuous
- Outcome: Change From Baseline to 26 Weeks and 52 Weeks on Blood Pressure (BP)
- Ziel-Zeitpunkt: Baseline, 26 Weeks, 52 Weeks | SBP 52 Weeks
- Gold: intervention_group_size=258, comparator_group_size=253
- Registry: intervention n=258 value=-2.18 (least_squares_mean); comparator n=253 value=-0.25 (least_squares_mean)
- Weitere Zahlen im Fenster: [46.6, 47.6, 48.6, 47.6, 2.0, 26.0, 52.0, 1.5]
- Quelle: « and sulphonylureas | 46.6 | 47.6 | 48.6 | 47.6 [Table 2] Safety assessments Variable | Week 26 | Week 52 Dulaglutide | Glargine | Dulaglutide | Glargine 1.5 mg | 0.75 mg | | 1.5 mg | 0.75 mg | n = 258 | n = 257 | n = 253 | n = 258 | n = 257 | n = 253 Death, n (%) | 1 (0.4) | 0 (0.0) | 0 (0.0) | 1 (»

### NCT01648582 — bmv2:f5f69359e27fde69

- Kategorie: `D_typkonflikt`
- Registry-Werttypen: least_squares_mean; Wert im n-Fenster: nein; in Zahlenzeile: ja
- Split: train (challenge_set), Outcome-Typ: continuous
- Outcome: Change From Baseline to 26 Weeks and 52 Weeks on Blood Pressure (BP)
- Ziel-Zeitpunkt: Baseline, 26 Weeks, 52 Weeks | DBP 52 Weeks
- Gold: intervention_group_size=257, comparator_group_size=253
- Registry: intervention n=257 value=0.44 (least_squares_mean); comparator n=253 value=-1.13 (least_squares_mean)
- Weitere Zahlen im Fenster: [46.6, 47.6, 48.6, 47.6, 2.0, 26.0, 52.0, 1.5]
- Quelle: «onylureas | 46.6 | 47.6 | 48.6 | 47.6 [Table 2] Safety assessments Variable | Week 26 | Week 52 Dulaglutide | Glargine | Dulaglutide | Glargine 1.5 mg | 0.75 mg | | 1.5 mg | 0.75 mg | n = 258 | n = 257 | n = 253 | n = 258 | n = 257 | n = 253 Death, n (%) | 1 (0.4) | 0 (0.0) | 0 (0.0) | 1 (0.4) | 0 (»

### NCT01648582 — bmv2:334e1977ac7d1136

- Kategorie: `D_typkonflikt`
- Registry-Werttypen: least_squares_mean; Wert im n-Fenster: nein; in Zahlenzeile: ja
- Split: train (challenge_set), Outcome-Typ: continuous
- Outcome: Change From Baseline to 26 Weeks and 52 Weeks on Blood Pressure (BP)
- Ziel-Zeitpunkt: Baseline, 26 Weeks, 52 Weeks | DBP 52 Weeks
- Gold: intervention_group_size=258, comparator_group_size=253
- Registry: intervention n=258 value=-0.19 (least_squares_mean); comparator n=253 value=-1.13 (least_squares_mean)
- Weitere Zahlen im Fenster: [46.6, 47.6, 48.6, 47.6, 2.0, 26.0, 52.0, 1.5]
- Quelle: « and sulphonylureas | 46.6 | 47.6 | 48.6 | 47.6 [Table 2] Safety assessments Variable | Week 26 | Week 52 Dulaglutide | Glargine | Dulaglutide | Glargine 1.5 mg | 0.75 mg | | 1.5 mg | 0.75 mg | n = 258 | n = 257 | n = 253 | n = 258 | n = 257 | n = 253 Death, n (%) | 1 (0.4) | 0 (0.0) | 0 (0.0) | 1 (»

### NCT01648582 — bmv2:a02dc00860c85cc4

- Kategorie: `D_typkonflikt`
- Registry-Werttypen: least_squares_mean; Wert im n-Fenster: nein; in Zahlenzeile: ja
- Split: train (challenge_set), Outcome-Typ: continuous
- Outcome: Change From Baseline at 26 Weeks and 52 Weeks on Pulse Rate
- Ziel-Zeitpunkt: Baseline, 26 Weeks, 52 Weeks | Change From Baseline on Pulse rate at Week 52
- Gold: intervention_group_size=257, comparator_group_size=253
- Registry: intervention n=257 value=3.18 (least_squares_mean); comparator n=253 value=0.07 (least_squares_mean)
- Weitere Zahlen im Fenster: [46.6, 47.6, 48.6, 47.6, 2.0, 26.0, 52.0, 1.5]
- Quelle: «onylureas | 46.6 | 47.6 | 48.6 | 47.6 [Table 2] Safety assessments Variable | Week 26 | Week 52 Dulaglutide | Glargine | Dulaglutide | Glargine 1.5 mg | 0.75 mg | | 1.5 mg | 0.75 mg | n = 258 | n = 257 | n = 253 | n = 258 | n = 257 | n = 253 Death, n (%) | 1 (0.4) | 0 (0.0) | 0 (0.0) | 1 (0.4) | 0 (»

### NCT01648582 — bmv2:bb871190a30ab8e2

- Kategorie: `D_typkonflikt`
- Registry-Werttypen: least_squares_mean; Wert im n-Fenster: nein; in Zahlenzeile: ja
- Split: train (challenge_set), Outcome-Typ: continuous
- Outcome: Change From Baseline at 26 Weeks and 52 Weeks on Pulse Rate
- Ziel-Zeitpunkt: Baseline, 26 Weeks, 52 Weeks | Change From Baseline on Pulse rate at Week 52
- Gold: intervention_group_size=258, comparator_group_size=253
- Registry: intervention n=258 value=4.18 (least_squares_mean); comparator n=253 value=0.07 (least_squares_mean)
- Weitere Zahlen im Fenster: [46.6, 47.6, 48.6, 47.6, 2.0, 26.0, 52.0, 1.5]
- Quelle: « and sulphonylureas | 46.6 | 47.6 | 48.6 | 47.6 [Table 2] Safety assessments Variable | Week 26 | Week 52 Dulaglutide | Glargine | Dulaglutide | Glargine 1.5 mg | 0.75 mg | | 1.5 mg | 0.75 mg | n = 258 | n = 257 | n = 253 | n = 258 | n = 257 | n = 253 Death, n (%) | 1 (0.4) | 0 (0.0) | 0 (0.0) | 1 (»

### NCT01855919 — bmv2:836f892be73e6513

- Kategorie: `D_typkonflikt`
- Registry-Werttypen: least_squares_mean; Wert im n-Fenster: ja; in Zahlenzeile: ja
- Split: train (challenge_set), Outcome-Typ: continuous
- Outcome: Change From Baseline to Week 14 in Brief Pain Inventory (BPI) 24-Hour Average Pain Severity Item
- Ziel-Zeitpunkt: Baseline, Week 14
- Gold: intervention_group_size=230, comparator_group_size=226
- Registry: intervention n=230 value=-2.43 (least_squares_mean); comparator n=226 value=-1.96 (least_squares_mean)
- Weitere Zahlen im Fenster: [1.11, -2.43, 0.11, 209.0, 0.0026, 5.09, 1.04, -1.83]
- Quelle: «1.11 (230) | -2.43 ± 0.11 (209) | 0.0026‡ LOCF | 5.09 ± 1.04 (226) | -1.83 ± 0.11 (226) | 5.14 ± 1.11 (230) | -2.29 ± 0.11 (230) | 0.0024‡ BOCF | 5.09 ± 1.04 (226) | -1.74 ± 0.11 (226) | 5.14 ± 1.11 (230) | -2.19 ± 0.11 (230) | 0.0034‡ m-BOCF | 5.09 ± 1.04 (226) | -1.78 ± 0.11 (226) | 5.14 ± 1.11 (2»

### NCT01855919 — bmv2:5aa94f6ede9c5218

- Kategorie: `D_typkonflikt`
- Registry-Werttypen: least_squares_mean; Wert im n-Fenster: ja; in Zahlenzeile: ja
- Split: train (challenge_set), Outcome-Typ: continuous
- Outcome: Patient Global Impression of Improvement (PGI-I) at Week 14
- Ziel-Zeitpunkt: Week 14
- Gold: intervention_group_size=230, comparator_group_size=226
- Registry: intervention n=230 value=2.46 (least_squares_mean); comparator n=226 value=2.76 (least_squares_mean)
- Weitere Zahlen im Fenster: [37.0, -2.17, 0.12, 209.0, 0.991, 2.1, 2.22, -0.98]
- Quelle: «.37 (230) | -2.17 ± 0.12 (209) | 0.9910 Relate | 2.10 ± 2.22 (226) | -0.98 ± 0.10 (200) | 1.91 ± 2.12 (230) | -1.02 ± 0.10 (209) | 0.7848 Sleep | 2.65 ± 2.42 (226) | -1.40 ± 0.11 (200) | 2.63 ± 2.33 (230) | -1.41 ± 0.11 (209) | 0.9424 Enjoy | 2.86 ± 2.41 (226) | -1.48 ± 0.11 (200) | 2.77 ± 2.30 (230»

### NCT01855919 — bmv2:eefb37b2c23ad1dc

- Kategorie: `D_typkonflikt`
- Registry-Werttypen: least_squares_mean; Wert im n-Fenster: ja; in Zahlenzeile: ja
- Split: train (challenge_set), Outcome-Typ: continuous
- Outcome: Change From Baseline in BPI Pain Severity Items (BPI-S) and Interference Items (BPI-I) Scores to Week 14
- Ziel-Zeitpunkt: Baseline, Week 14 | Worst Pain
- Gold: intervention_group_size=230, comparator_group_size=226
- Registry: intervention n=230 value=-2.63 (least_squares_mean); comparator n=226 value=-2.33 (least_squares_mean)
- Weitere Zahlen im Fenster: [1.11, -2.43, 0.11, 209.0, 0.0026, 5.09, 1.04, -1.83]
- Quelle: «1.11 (230) | -2.43 ± 0.11 (209) | 0.0026‡ LOCF | 5.09 ± 1.04 (226) | -1.83 ± 0.11 (226) | 5.14 ± 1.11 (230) | -2.29 ± 0.11 (230) | 0.0024‡ BOCF | 5.09 ± 1.04 (226) | -1.74 ± 0.11 (226) | 5.14 ± 1.11 (230) | -2.19 ± 0.11 (230) | 0.0034‡ m-BOCF | 5.09 ± 1.04 (226) | -1.78 ± 0.11 (226) | 5.14 ± 1.11 (2»

### NCT01855919 — bmv2:7ebeb160caa1c976

- Kategorie: `D_typkonflikt`
- Registry-Werttypen: least_squares_mean; Wert im n-Fenster: ja; in Zahlenzeile: ja
- Split: train (challenge_set), Outcome-Typ: continuous
- Outcome: Change From Baseline in BPI Pain Severity Items (BPI-S) and Interference Items (BPI-I) Scores to Week 14
- Ziel-Zeitpunkt: Baseline, Week 14 | Least Pain
- Gold: intervention_group_size=230, comparator_group_size=226
- Registry: intervention n=230 value=-1.69 (least_squares_mean); comparator n=226 value=-1.19 (least_squares_mean)
- Weitere Zahlen im Fenster: [1.11, -2.43, 0.11, 209.0, 0.0026, 5.09, 1.04, -1.83]
- Quelle: «1.11 (230) | -2.43 ± 0.11 (209) | 0.0026‡ LOCF | 5.09 ± 1.04 (226) | -1.83 ± 0.11 (226) | 5.14 ± 1.11 (230) | -2.29 ± 0.11 (230) | 0.0024‡ BOCF | 5.09 ± 1.04 (226) | -1.74 ± 0.11 (226) | 5.14 ± 1.11 (230) | -2.19 ± 0.11 (230) | 0.0034‡ m-BOCF | 5.09 ± 1.04 (226) | -1.78 ± 0.11 (226) | 5.14 ± 1.11 (2»

### NCT01855919 — bmv2:ccbdbc59a1453963

- Kategorie: `D_typkonflikt`
- Registry-Werttypen: least_squares_mean; Wert im n-Fenster: ja; in Zahlenzeile: ja
- Split: train (challenge_set), Outcome-Typ: continuous
- Outcome: Change From Baseline in BPI Pain Severity Items (BPI-S) and Interference Items (BPI-I) Scores to Week 14
- Ziel-Zeitpunkt: Baseline, Week 14 | Current Pain
- Gold: intervention_group_size=230, comparator_group_size=226
- Registry: intervention n=230 value=-2.42 (least_squares_mean); comparator n=226 value=-2.03 (least_squares_mean)
- Weitere Zahlen im Fenster: [4.87, 1.45, -2.03, 0.12, 200.0, 4.76, 1.61, -2.42]
- Quelle: «ight now pain, MMRM | 4.87 ± 1.45 (226) | -2.03 ± 0.12 (200) | 4.76 ± 1.61 (230) | -2.42 ± 0.12 (209) | 0.0230‡ Diary (24-h average pain), MMRM | 4.88 ± 1.07 (226) | -1.73 ± 0.11 (202) | 4.94 ± 1.15 (230) | -2.15 ± 0.10 (210) | 0.0049‡ Diary (worst pain), MMRM | 6.30 ± 1.20 (226) | -1.91 ± 0.12 (202»

### NCT01855919 — bmv2:e833f51c1abdba9a

- Kategorie: `D_typkonflikt`
- Registry-Werttypen: least_squares_mean; Wert im n-Fenster: ja; in Zahlenzeile: ja
- Split: train (challenge_set), Outcome-Typ: continuous
- Outcome: Change From Baseline in BPI Pain Severity Items (BPI-S) and Interference Items (BPI-I) Scores to Week 14
- Ziel-Zeitpunkt: Baseline, Week 14 | General Activity
- Gold: intervention_group_size=230, comparator_group_size=226
- Registry: intervention n=230 value=-2.46 (least_squares_mean); comparator n=226 value=-2.16 (least_squares_mean)
- Weitere Zahlen im Fenster: [2.17, -2.46, 0.13, 209.0, 0.0874, 3.31, 2.27, -1.83]
- Quelle: « 2.17 (230) | -2.46 ± 0.13 (209) | 0.0874 Mood | 3.31 ± 2.27 (226) | -1.83 ± 0.11 (200) | 3.43 ± 2.39 (230) | -2.15 ± 0.11 (209) | 0.0436‡ Walk | 3.53 ± 2.36 (226) | -1.92 ± 0.11 (200) | 3.40 ± 2.37 (230) | -2.05 ± 0.11 (209) | 0.3902 Work | 3.91 ± 2.30 (226) | -2.17 ± 0.12 (200) | 3.93 ± 2.37 (230)»

### NCT01855919 — bmv2:e19b4d00dbec8add

- Kategorie: `D_typkonflikt`
- Registry-Werttypen: least_squares_mean; Wert im n-Fenster: ja; in Zahlenzeile: ja
- Split: train (challenge_set), Outcome-Typ: continuous
- Outcome: Change From Baseline in BPI Pain Severity Items (BPI-S) and Interference Items (BPI-I) Scores to Week 14
- Ziel-Zeitpunkt: Baseline, Week 14 | Mood
- Gold: intervention_group_size=230, comparator_group_size=226
- Registry: intervention n=230 value=-2.15 (least_squares_mean); comparator n=226 value=-1.83 (least_squares_mean)
- Weitere Zahlen im Fenster: [2.17, -2.46, 0.13, 209.0, 0.0874, 3.31, 2.27, -1.83]
- Quelle: « 2.17 (230) | -2.46 ± 0.13 (209) | 0.0874 Mood | 3.31 ± 2.27 (226) | -1.83 ± 0.11 (200) | 3.43 ± 2.39 (230) | -2.15 ± 0.11 (209) | 0.0436‡ Walk | 3.53 ± 2.36 (226) | -1.92 ± 0.11 (200) | 3.40 ± 2.37 (230) | -2.05 ± 0.11 (209) | 0.3902 Work | 3.91 ± 2.30 (226) | -2.17 ± 0.12 (200) | 3.93 ± 2.37 (230)»

### NCT01855919 — bmv2:0e3875453af159ff

- Kategorie: `D_typkonflikt`
- Registry-Werttypen: least_squares_mean; Wert im n-Fenster: ja; in Zahlenzeile: ja
- Split: train (challenge_set), Outcome-Typ: continuous
- Outcome: Change From Baseline in BPI Pain Severity Items (BPI-S) and Interference Items (BPI-I) Scores to Week 14
- Ziel-Zeitpunkt: Baseline, Week 14 | Sleep
- Gold: intervention_group_size=230, comparator_group_size=226
- Registry: intervention n=230 value=-1.41 (least_squares_mean); comparator n=226 value=-1.4 (least_squares_mean)
- Weitere Zahlen im Fenster: [2.17, -2.46, 0.13, 209.0, 0.0874, 3.31, 2.27, -1.83]
- Quelle: « 2.17 (230) | -2.46 ± 0.13 (209) | 0.0874 Mood | 3.31 ± 2.27 (226) | -1.83 ± 0.11 (200) | 3.43 ± 2.39 (230) | -2.15 ± 0.11 (209) | 0.0436‡ Walk | 3.53 ± 2.36 (226) | -1.92 ± 0.11 (200) | 3.40 ± 2.37 (230) | -2.05 ± 0.11 (209) | 0.3902 Work | 3.91 ± 2.30 (226) | -2.17 ± 0.12 (200) | 3.93 ± 2.37 (230)»

### NCT01855919 — bmv2:3c7bbcb5a031db27

- Kategorie: `D_typkonflikt`
- Registry-Werttypen: least_squares_mean; Wert im n-Fenster: ja; in Zahlenzeile: ja
- Split: train (challenge_set), Outcome-Typ: continuous
- Outcome: Change From Baseline in Weekly Mean of 24 Hour Average Pain and Worst Daily Pain Severity Scores to Week 14
- Ziel-Zeitpunkt: Baseline, Week 14 | Average Pain
- Gold: intervention_group_size=230, comparator_group_size=226
- Registry: intervention n=230 value=-2.15 (least_squares_mean); comparator n=226 value=-1.73 (least_squares_mean)
- Weitere Zahlen im Fenster: [2.17, -2.46, 0.13, 209.0, 0.0874, 3.31, 2.27, -1.83]
- Quelle: « 2.17 (230) | -2.46 ± 0.13 (209) | 0.0874 Mood | 3.31 ± 2.27 (226) | -1.83 ± 0.11 (200) | 3.43 ± 2.39 (230) | -2.15 ± 0.11 (209) | 0.0436‡ Walk | 3.53 ± 2.36 (226) | -1.92 ± 0.11 (200) | 3.40 ± 2.37 (230) | -2.05 ± 0.11 (209) | 0.3902 Work | 3.91 ± 2.30 (226) | -2.17 ± 0.12 (200) | 3.93 ± 2.37 (230)»

### NCT01855919 — bmv2:5770c34bd8c3e745

- Kategorie: `D_typkonflikt`
- Registry-Werttypen: least_squares_mean; Wert im n-Fenster: ja; in Zahlenzeile: ja
- Split: train (challenge_set), Outcome-Typ: continuous
- Outcome: Change From Baseline in Weekly Mean of 24 Hour Average Pain and Worst Daily Pain Severity Scores to Week 14
- Ziel-Zeitpunkt: Baseline, Week 14 | Worst Pain
- Gold: intervention_group_size=230, comparator_group_size=226
- Registry: intervention n=230 value=-2.25 (least_squares_mean); comparator n=226 value=-1.91 (least_squares_mean)
- Weitere Zahlen im Fenster: [24.0, 4.88, 1.07, -1.73, 0.11, 202.0, 4.94, 1.15]
- Quelle: « (24-h average pain), MMRM | 4.88 ± 1.07 (226) | -1.73 ± 0.11 (202) | 4.94 ± 1.15 (230) | -2.15 ± 0.10 (210) | 0.0049‡ Diary (worst pain), MMRM | 6.30 ± 1.20 (226) | -1.91 ± 0.12 (202) | 6.32 ± 1.22 (230) | -2.25 ± 0.12 (210) | 0.0442‡ BPI interference, MMRM Activity | 4.05 ± 2.11 (226) | -2.16 ± 0.»

### NCT01855919 — bmv2:c7d5f013c2cc0e1f

- Kategorie: `D_typkonflikt`
- Registry-Werttypen: least_squares_mean; Wert im n-Fenster: ja; in Zahlenzeile: ja
- Split: train (challenge_set), Outcome-Typ: continuous
- Outcome: Change From Baseline in Clinical Global Impression of Severity (CGI-Severity) to Week 14
- Ziel-Zeitpunkt: Baseline, Week 14
- Gold: intervention_group_size=230, comparator_group_size=226
- Registry: intervention n=230 value=-1.46 (least_squares_mean); comparator n=226 value=-1.17 (least_squares_mean)
- Weitere Zahlen im Fenster: [2.37, -2.05, 0.11, 209.0, 0.3902, 3.91, 2.3, -2.17]
- Quelle: «2.37 (230) | -2.05 ± 0.11 (209) | 0.3902 Work | 3.91 ± 2.30 (226) | -2.17 ± 0.12 (200) | 3.93 ± 2.37 (230) | -2.17 ± 0.12 (209) | 0.9910 Relate | 2.10 ± 2.22 (226) | -0.98 ± 0.10 (200) | 1.91 ± 2.12 (230) | -1.02 ± 0.10 (209) | 0.7848 Sleep | 2.65 ± 2.42 (226) | -1.40 ± 0.11 (200) | 2.63 ± 2.33 (230»

### NCT01855919 — bmv2:a7fa54f63c9cc436

- Kategorie: `D_typkonflikt`
- Registry-Werttypen: least_squares_mean; Wert im n-Fenster: ja; in Zahlenzeile: ja
- Split: train (challenge_set), Outcome-Typ: continuous
- Outcome: Change From Baseline in 36-Item Short-Form Health Survey (SF-36) to Week 14
- Ziel-Zeitpunkt: Baseline, Week 14 | Physical Functioning
- Gold: intervention_group_size=230, comparator_group_size=226
- Registry: intervention n=230 value=8.47 (least_squares_mean); comparator n=226 value=7.2 (least_squares_mean)
- Weitere Zahlen im Fenster: [0.7932, 7.0, 3.2, 1.92, -1.7, 0.1, 200.0, 3.2]
- Quelle: «) | 0.7932 Average of 7 questions | 3.20 ± 1.92 (226) | -1.70 ± 0.10 (200) | 3.20 ± 1.90 (230) | -1.83 ± 0.10 (209) | 0.3761 CGI severity, MMRM | 4.22 ± 0.71 (226) | -1.17 ± 0.06 (200) | 4.23 ± 0.66 (230) | -1.46 ± 0.06 (209) | 0.0019‡ PGI improvement, MMRM | - | 2.76 ± 0.07 (200)* | - | 2.46 ± 0.07»

### NCT01855919 — bmv2:b1c9a7fe776bab55

- Kategorie: `D_typkonflikt`
- Registry-Werttypen: least_squares_mean; Wert im n-Fenster: ja; in Zahlenzeile: ja
- Split: train (challenge_set), Outcome-Typ: continuous
- Outcome: Change From Baseline in 36-Item Short-Form Health Survey (SF-36) to Week 14
- Ziel-Zeitpunkt: Baseline, Week 14 | Role (Physical)
- Gold: intervention_group_size=230, comparator_group_size=226
- Registry: intervention n=230 value=10.58 (least_squares_mean); comparator n=226 value=10.0 (least_squares_mean)
- Weitere Zahlen im Fenster: [46.0, 0.07, 209.0, 0.0026, -24.0, 7.77, 4.77, -3.23]
- Quelle: «.46 ± 0.07 (209)* | 0.0026‡ RDQ-24, LOCF | 7.77 ± 4.77 (226) | -3.23 ± 0.22 (226) | 7.59 ± 4.38 (230) | -3.86 ± 0.22 (230) | 0.0439‡ EQ-5D, LOCF | 0.69 ± 0.10 (226) | 0.08 ± 0.01 (226) | 0.69 ± 0.11 (230) | 0.09 ± 0.01 (230) | 0.5237 SF-36, LOCF Physical functioning | 72.52 ± 19.53 (226) | 7.20 ± 0.»

### NCT01855919 — bmv2:e79fd3f6e32b5ac6

- Kategorie: `D_typkonflikt`
- Registry-Werttypen: least_squares_mean; Wert im n-Fenster: ja; in Zahlenzeile: ja
- Split: train (challenge_set), Outcome-Typ: continuous
- Outcome: Change From Baseline in 36-Item Short-Form Health Survey (SF-36) to Week 14
- Ziel-Zeitpunkt: Baseline, Week 14 | Bodily Pain
- Gold: intervention_group_size=230, comparator_group_size=226
- Registry: intervention n=230 value=12.56 (least_squares_mean); comparator n=226 value=11.01 (least_squares_mean)
- Weitere Zahlen im Fenster: [46.0, 0.07, 209.0, 0.0026, -24.0, 7.77, 4.77, -3.23]
- Quelle: «.46 ± 0.07 (209)* | 0.0026‡ RDQ-24, LOCF | 7.77 ± 4.77 (226) | -3.23 ± 0.22 (226) | 7.59 ± 4.38 (230) | -3.86 ± 0.22 (230) | 0.0439‡ EQ-5D, LOCF | 0.69 ± 0.10 (226) | 0.08 ± 0.01 (226) | 0.69 ± 0.11 (230) | 0.09 ± 0.01 (230) | 0.5237 SF-36, LOCF Physical functioning | 72.52 ± 19.53 (226) | 7.20 ± 0.»

### NCT01855919 — bmv2:430d5fa7f9568ad3

- Kategorie: `D_typkonflikt`
- Registry-Werttypen: least_squares_mean; Wert im n-Fenster: ja; in Zahlenzeile: ja
- Split: train (challenge_set), Outcome-Typ: continuous
- Outcome: Change From Baseline in 36-Item Short-Form Health Survey (SF-36) to Week 14
- Ziel-Zeitpunkt: Baseline, Week 14 | General Health
- Gold: intervention_group_size=230, comparator_group_size=226
- Registry: intervention n=230 value=6.72 (least_squares_mean); comparator n=226 value=3.78 (least_squares_mean)
- Weitere Zahlen im Fenster: [46.0, 0.07, 209.0, 0.0026, -24.0, 7.77, 4.77, -3.23]
- Quelle: «.46 ± 0.07 (209)* | 0.0026‡ RDQ-24, LOCF | 7.77 ± 4.77 (226) | -3.23 ± 0.22 (226) | 7.59 ± 4.38 (230) | -3.86 ± 0.22 (230) | 0.0439‡ EQ-5D, LOCF | 0.69 ± 0.10 (226) | 0.08 ± 0.01 (226) | 0.69 ± 0.11 (230) | 0.09 ± 0.01 (230) | 0.5237 SF-36, LOCF Physical functioning | 72.52 ± 19.53 (226) | 7.20 ± 0.»

### NCT01855919 — bmv2:2a7880cca65eb681

- Kategorie: `D_typkonflikt`
- Registry-Werttypen: least_squares_mean; Wert im n-Fenster: ja; in Zahlenzeile: ja
- Split: train (challenge_set), Outcome-Typ: continuous
- Outcome: Change From Baseline in 36-Item Short-Form Health Survey (SF-36) to Week 14
- Ziel-Zeitpunkt: Baseline, Week 14 | Vitality
- Gold: intervention_group_size=230, comparator_group_size=226
- Registry: intervention n=230 value=5.56 (least_squares_mean); comparator n=226 value=4.41 (least_squares_mean)
- Weitere Zahlen im Fenster: [0.94, 0.2487, 58.35, 16.78, 3.78, 0.86, 58.54, 16.53]
- Quelle: « ± 0.94 (230) | 0.2487 General health | 58.35 ± 16.78 (226) | 3.78 ± 0.86 (226) | 58.54 ± 16.53 (230) | 6.72 ± 0.85 (230) | 0.0151‡ Vitality | 57.44 ± 17.35 (226) | 4.41 ± 0.97 (226) | 59.78 ± 17.61 (230) | 5.56 ± 0.97 (230) | 0.4000 Social functioning | 82.25 ± 20.83 (226) | 4.77 ± 1.01 (226) | 81.»

### NCT01855919 — bmv2:740f0e90010a2851

- Kategorie: `D_typkonflikt`
- Registry-Werttypen: least_squares_mean; Wert im n-Fenster: ja; in Zahlenzeile: ja
- Split: train (challenge_set), Outcome-Typ: continuous
- Outcome: Change From Baseline in 36-Item Short-Form Health Survey (SF-36) to Week 14
- Ziel-Zeitpunkt: Baseline, Week 14 | Social Functioning
- Gold: intervention_group_size=230, comparator_group_size=226
- Registry: intervention n=230 value=6.4 (least_squares_mean); comparator n=226 value=4.77 (least_squares_mean)
- Weitere Zahlen im Fenster: [37.0, -2.17, 0.12, 209.0, 0.991, 2.1, 2.22, -0.98]
- Quelle: «.37 (230) | -2.17 ± 0.12 (209) | 0.9910 Relate | 2.10 ± 2.22 (226) | -0.98 ± 0.10 (200) | 1.91 ± 2.12 (230) | -1.02 ± 0.10 (209) | 0.7848 Sleep | 2.65 ± 2.42 (226) | -1.40 ± 0.11 (200) | 2.63 ± 2.33 (230) | -1.41 ± 0.11 (209) | 0.9424 Enjoy | 2.86 ± 2.41 (226) | -1.48 ± 0.11 (200) | 2.77 ± 2.30 (230»

### NCT01855919 — bmv2:3f7ea88798422fe8

- Kategorie: `D_typkonflikt`
- Registry-Werttypen: least_squares_mean; Wert im n-Fenster: ja; in Zahlenzeile: ja
- Split: train (challenge_set), Outcome-Typ: continuous
- Outcome: Change From Baseline in 36-Item Short-Form Health Survey (SF-36) to Week 14
- Ziel-Zeitpunkt: Baseline, Week 14 | Role (Emotional)
- Gold: intervention_group_size=230, comparator_group_size=226
- Registry: intervention n=230 value=5.78 (least_squares_mean); comparator n=226 value=6.18 (least_squares_mean)
- Weitere Zahlen im Fenster: [0.94, 0.2487, 58.35, 16.78, 3.78, 0.86, 58.54, 16.53]
- Quelle: « ± 0.94 (230) | 0.2487 General health | 58.35 ± 16.78 (226) | 3.78 ± 0.86 (226) | 58.54 ± 16.53 (230) | 6.72 ± 0.85 (230) | 0.0151‡ Vitality | 57.44 ± 17.35 (226) | 4.41 ± 0.97 (226) | 59.78 ± 17.61 (230) | 5.56 ± 0.97 (230) | 0.4000 Social functioning | 82.25 ± 20.83 (226) | 4.77 ± 1.01 (226) | 81.»

### NCT01855919 — bmv2:199b4a50d1c5b4ad

- Kategorie: `D_typkonflikt`
- Registry-Werttypen: least_squares_mean; Wert im n-Fenster: ja; in Zahlenzeile: ja
- Split: train (challenge_set), Outcome-Typ: continuous
- Outcome: Change From Baseline in 36-Item Short-Form Health Survey (SF-36) to Week 14
- Ziel-Zeitpunkt: Baseline, Week 14 | Mental Health
- Gold: intervention_group_size=230, comparator_group_size=226
- Registry: intervention n=230 value=5.63 (least_squares_mean); comparator n=226 value=2.42 (least_squares_mean)
- Weitere Zahlen im Fenster: [2.17, -2.46, 0.13, 209.0, 0.0874, 3.31, 2.27, -1.83]
- Quelle: « 2.17 (230) | -2.46 ± 0.13 (209) | 0.0874 Mood | 3.31 ± 2.27 (226) | -1.83 ± 0.11 (200) | 3.43 ± 2.39 (230) | -2.15 ± 0.11 (209) | 0.0436‡ Walk | 3.53 ± 2.36 (226) | -1.92 ± 0.11 (200) | 3.40 ± 2.37 (230) | -2.05 ± 0.11 (209) | 0.3902 Work | 3.91 ± 2.30 (226) | -2.17 ± 0.12 (200) | 3.93 ± 2.37 (230)»

### NCT01855919 — bmv2:cfaa4b16beb7896b

- Kategorie: `D_typkonflikt`
- Registry-Werttypen: least_squares_mean; Wert im n-Fenster: ja; in Zahlenzeile: ja
- Split: train (challenge_set), Outcome-Typ: continuous
- Outcome: Change From Baseline in Work Productivity and Activity Impairment (WPAI) Instrument to Week 14
- Ziel-Zeitpunkt: Baseline, Week 14 | Work time missed (n=135, 140)
- Gold: intervention_group_size=230, comparator_group_size=226
- Registry: intervention n=230 value=-0.01 (least_squares_mean); comparator n=226 value=0.02 (least_squares_mean)
- Weitere Zahlen im Fenster: [0.94, 0.2487, 58.35, 16.78, 3.78, 0.86, 58.54, 16.53]
- Quelle: « ± 0.94 (230) | 0.2487 General health | 58.35 ± 16.78 (226) | 3.78 ± 0.86 (226) | 58.54 ± 16.53 (230) | 6.72 ± 0.85 (230) | 0.0151‡ Vitality | 57.44 ± 17.35 (226) | 4.41 ± 0.97 (226) | 59.78 ± 17.61 (230) | 5.56 ± 0.97 (230) | 0.4000 Social functioning | 82.25 ± 20.83 (226) | 4.77 ± 1.01 (226) | 81.»

### NCT01855919 — bmv2:5c541f799d9a448d

- Kategorie: `D_typkonflikt`
- Registry-Werttypen: least_squares_mean; Wert im n-Fenster: ja; in Zahlenzeile: ja
- Split: train (challenge_set), Outcome-Typ: continuous
- Outcome: Change From Baseline in Work Productivity and Activity Impairment (WPAI) Instrument to Week 14
- Ziel-Zeitpunkt: Baseline, Week 14 | Impairment at work (n=136, 140)
- Gold: intervention_group_size=230, comparator_group_size=226
- Registry: intervention n=230 value=-0.13 (least_squares_mean); comparator n=226 value=-0.09 (least_squares_mean)
- Weitere Zahlen im Fenster: [753.0, 0.31, 0.25, 140.0, -0.09, 0.02, 143.0, 0.3]
- Quelle: «0753 Work productivity loss | 0.31 ± 0.25 (140) | -0.09 ± 0.02 (143) | 0.30 ± 0.24 (135) | -0.13 ± 0.02 (140) | 0.0795 Work activity impairment | 0.35 ± 0.22 (226) | -0.12 ± 0.01 (226) | 0.34 ± 0.23 (230) | -0.14 ± 0.01 (230) | 0.1466 [TABLE 3] Categorical Distribution of Patient's Global Impression»

### NCT01855919 — bmv2:d5d974512a42bd6f

- Kategorie: `D_typkonflikt`
- Registry-Werttypen: least_squares_mean; Wert im n-Fenster: ja; in Zahlenzeile: ja
- Split: train (challenge_set), Outcome-Typ: continuous
- Outcome: Change From Baseline in Work Productivity and Activity Impairment (WPAI) Instrument to Week 14
- Ziel-Zeitpunkt: Baseline, Week 14 | Work productivity loss (n=135, 140)
- Gold: intervention_group_size=230, comparator_group_size=226
- Registry: intervention n=230 value=-0.13 (least_squares_mean); comparator n=226 value=-0.09 (least_squares_mean)
- Weitere Zahlen im Fenster: [753.0, 0.31, 0.25, 140.0, -0.09, 0.02, 143.0, 0.3]
- Quelle: «0753 Work productivity loss | 0.31 ± 0.25 (140) | -0.09 ± 0.02 (143) | 0.30 ± 0.24 (135) | -0.13 ± 0.02 (140) | 0.0795 Work activity impairment | 0.35 ± 0.22 (226) | -0.12 ± 0.01 (226) | 0.34 ± 0.23 (230) | -0.14 ± 0.01 (230) | 0.1466 [TABLE 3] Categorical Distribution of Patient's Global Impression»

### NCT01855919 — bmv2:83c6f356dc628902

- Kategorie: `D_typkonflikt`
- Registry-Werttypen: least_squares_mean; Wert im n-Fenster: ja; in Zahlenzeile: ja
- Split: train (challenge_set), Outcome-Typ: continuous
- Outcome: Change From Baseline in Work Productivity and Activity Impairment (WPAI) Instrument to Week 14
- Ziel-Zeitpunkt: Baseline, Week 14 | Work activity impairment (n=230, 226)
- Gold: intervention_group_size=230, comparator_group_size=226
- Registry: intervention n=230 value=-0.14 (least_squares_mean); comparator n=226 value=-0.12 (least_squares_mean)
- Weitere Zahlen im Fenster: [753.0, 0.31, 0.25, 140.0, -0.09, 0.02, 143.0, 0.3]
- Quelle: «0753 Work productivity loss | 0.31 ± 0.25 (140) | -0.09 ± 0.02 (143) | 0.30 ± 0.24 (135) | -0.13 ± 0.02 (140) | 0.0795 Work activity impairment | 0.35 ± 0.22 (226) | -0.12 ± 0.01 (226) | 0.34 ± 0.23 (230) | -0.14 ± 0.01 (230) | 0.1466 [TABLE 3] Categorical Distribution of Patient's Global Impression»


## Folgen fuer die Kennzahlen (nur beantwortete Zeilen)

| Sicht | Zeilen | Goldzellen | Zell-P | Zell-R | Zell-F1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| alle beantworteten | 111 | 428 | 0.784 | 0.935 | 0.853 |
| ohne die 40 Zeilen mit Typkonflikt | 85 | 376 | 0.942 | 0.942 | 0.942 |

Der zweite Wert ist eine Diagnose, keine neue Metrik: er zeigt, wie viel
des Precision-Abfalls aus der Goldregel folgt und nicht aus dem Modell.

## Regel, die zu diesen Zeilen fuehrt

`10_benchmark_records.py` erzeugt `*_mean` nur, wenn das Feld `mean` gesetzt
ist; `04_build_gold.py` setzt es ausschliesslich bei `value_type == "mean"`.
Werte vom Typ `least_squares_mean` und `median` werden damit stillschweigend
nicht zu Goldzellen, obwohl die Registry einen Wert fuehrt.
