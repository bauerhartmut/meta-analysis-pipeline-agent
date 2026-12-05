# Zeilenverwechslungen: Dossier der 11 Faelle

Snapshot `2026-12-05_2134`. Alle 11 FP der Klasse `falsche_zeile`,
einzeln belegt. Keine Reparatur, keine Regel aktiviert.

## Ueberblick

| Studie | Faelle |
| --- | ---: |
| NCT00811395 | 9 |
| NCT00941798 | 2 |

- Der verwertete Wert steht in **11 von 11** Faellen mehrfach im Text.
- In **8 von 11** Faellen hat die konkurrierende Goldzelle
  dasselbe Outcome — nur eine andere Zeile derselben Tabelle.
- In **2 von 11** Faellen hat das Ziel-Record dieses Feld
  **gar nicht** im Gold. Dann ist es keine falsche Zeile, sondern eine Frage an
  das Gold: steht der Wert in der benannten Tabelle und fehlt nur im Datensatz?

## Einzelfaelle

### Fall 1 — NCT00811395 (bmv2:83e6365d06a5575e)

- Feld: `intervention_group_size`, Arm: `intervention`, Wert: 41
- Ziel-Outcome: Overview of Adverse Events [AE]
- Ziel-Zeitpunkt: from first study drug intake in PDY6045/PDY6046 study up to 112 days after last intake in initial study or in the extension study, whichever occured last (64 weeks max) | - serious AE
- Ziel-Record hat dieses Feld im Gold: ja
- Goldwerte des Ziels in diesem Feld: [38.0]
- Zeitpunkt laut Modell: 48 week

Konkurrierende Goldzelle(n) derselben Studie:

| record_id | Outcome | Zeitpunkt | Split |
| --- | --- | --- | --- |
| `bmv2:b225655b663094b6` | Overview of Adverse Events [AE] | from first study drug intake in PDY6045/ | test |
| `bmv2:64331571c636daab` | Overview of Adverse Events [AE] | from first study drug intake in PDY6045/ | test |
| `bmv2:a3d715016e28119d` | Overview of AE With Potential Risk of Occurence | from first study drug intake in PDY6045/ | test |
| `bmv2:4e961ceb6d525e2e` | Overview of AE With Potential Risk of Occurence | from first study drug intake in PDY6045/ | test |

Fundstellen im Text:

  - Zeile 2: ABSTRACT: BackgroundTeriflunomide is a once-daily oral immunomodulator for the treatment of relapsing−remitting MS.ObjectiveTo evaluate the safety and tolerabil
  - Zeile 5: | Initial 24-week study (n = 41) | 24-week extension (n = 29) | Initial 24-week study (n = 42) | 24-week extension (n = 30) | Initial 24-week study (n = 40) | 2
  - Zeile 7: Age, y, mean (SD) | 40.3 (7.4) | 40.3 (8.4) | 42.1 (7.8) | 42.6 (7.6) | 41.8 (8.6) | 41.9 (8.7) | 41.4 (7.9) | 41.6 (8.3)
  - Zeile 9: Caucasian, n (%) | 40 (97.6) | 29 (100.0) | 41 (97.6) | 29 (96.7) | 40 (100.0) | 37 (100.0) | 121 (98.4) | 95 (99.0)
  - Zeile 27: Adverse event | 24 week (n = 40) | 48 week (n = 41) | 24 week (n = 42) | 48 week (n = 42) | 24 week (n = 41) | 48 week (n = 40)
  - Zeile 54: MRI outcome | 24 week (n = 40) | 48 week (n = 40) | 24 week (n = 42) | 48 week (n = 42) | 24 week (n = 41) | 48 week (n = 41)

### Fall 2 — NCT00811395 (bmv2:83e6365d06a5575e)

- Feld: `intervention_events`, Arm: `intervention`, Wert: 2
- Ziel-Outcome: Overview of Adverse Events [AE]
- Ziel-Zeitpunkt: from first study drug intake in PDY6045/PDY6046 study up to 112 days after last intake in initial study or in the extension study, whichever occured last (64 weeks max) | - serious AE
- Ziel-Record hat dieses Feld im Gold: ja
- Goldwerte des Ziels in diesem Feld: [1.0]
- Zeitpunkt laut Modell: 48 week

Konkurrierende Goldzelle(n) derselben Studie:

| record_id | Outcome | Zeitpunkt | Split |
| --- | --- | --- | --- |
| `bmv2:b225655b663094b6` | Overview of Adverse Events [AE] | from first study drug intake in PDY6045/ | test |
| `bmv2:4e961ceb6d525e2e` | Overview of AE With Potential Risk of Occurence | from first study drug intake in PDY6045/ | test |
| `bmv2:b77946a6d889ebb7` | Overview of AE With Potential Risk of Occurence | from first study drug intake in PDY6045/ | test |
| `bmv2:174aca340fd66fa0` | Overview of AE With Potential Risk of Occurence | from first study drug intake in PDY6045/ | test |
| `bmv2:0172dc0d5b5942b0` | Overview of 12-week Sustained Disability Progression | 48 weeks | Disability progression | test |

Fundstellen im Text:

  - Zeile 2: ABSTRACT: BackgroundTeriflunomide is a once-daily oral immunomodulator for the treatment of relapsing−remitting MS.ObjectiveTo evaluate the safety and tolerabil
  - Zeile 13: Secondary progressive | 3 (7.3) | 1 (3.4) | 2 (4.8) | 2 (6.7) | 2 (5.0) | 2 (5.4) | 7 (5.7) | 5 (5.2)
  - Zeile 19: Mean (SD) | 2.6 (1.3) | 2.3 (1.1) | 2.4 (1.2) | 2.5 (1.3) | 2.6 (1.1) | 2.6 (1.1) | 2.5 (1.2) | 2.5 (1.2)
  - Zeile 20: Median (range) | 2.00 (1.0:5.5) | 2.00 (1.0:4.5) | 2.00 (1.0:5.5) | 2.00 (1.0:5.5) | 2.50 (1.0:5.5) | 2.50 (1.0:5.5) | 2.00 (1.0:5.5) | 2.00 (1.0:5.5)
  - Zeile 25: [Table 2.] Overview of treatment-emergent adverse events (safety population).
  - Zeile 30: Any adverse event leading to discontinuation of study drug | 4 (10.0) | 5 (12.2) | 3 (7.1) | 3 (7.1) | 0 | 2 (5.0)

### Fall 3 — NCT00811395 (bmv2:f236cfd3081df6a7)

- Feld: `intervention_group_size`, Arm: `intervention`, Wert: 41
- Ziel-Outcome: Overview of Adverse Events [AE]
- Ziel-Zeitpunkt: from first study drug intake in PDY6045/PDY6046 study up to 112 days after last intake in initial study or in the extension study, whichever occured last (64 weeks max) | - AE leading to study drug discontinuation
- Ziel-Record hat dieses Feld im Gold: ja
- Goldwerte des Ziels in diesem Feld: [38.0]
- Zeitpunkt laut Modell: 48 week

Konkurrierende Goldzelle(n) derselben Studie:

| record_id | Outcome | Zeitpunkt | Split |
| --- | --- | --- | --- |
| `bmv2:b225655b663094b6` | Overview of Adverse Events [AE] | from first study drug intake in PDY6045/ | test |
| `bmv2:64331571c636daab` | Overview of Adverse Events [AE] | from first study drug intake in PDY6045/ | test |
| `bmv2:a3d715016e28119d` | Overview of AE With Potential Risk of Occurence | from first study drug intake in PDY6045/ | test |
| `bmv2:4e961ceb6d525e2e` | Overview of AE With Potential Risk of Occurence | from first study drug intake in PDY6045/ | test |

Fundstellen im Text:

  - Zeile 2: ABSTRACT: BackgroundTeriflunomide is a once-daily oral immunomodulator for the treatment of relapsing−remitting MS.ObjectiveTo evaluate the safety and tolerabil
  - Zeile 5: | Initial 24-week study (n = 41) | 24-week extension (n = 29) | Initial 24-week study (n = 42) | 24-week extension (n = 30) | Initial 24-week study (n = 40) | 2
  - Zeile 7: Age, y, mean (SD) | 40.3 (7.4) | 40.3 (8.4) | 42.1 (7.8) | 42.6 (7.6) | 41.8 (8.6) | 41.9 (8.7) | 41.4 (7.9) | 41.6 (8.3)
  - Zeile 9: Caucasian, n (%) | 40 (97.6) | 29 (100.0) | 41 (97.6) | 29 (96.7) | 40 (100.0) | 37 (100.0) | 121 (98.4) | 95 (99.0)
  - Zeile 27: Adverse event | 24 week (n = 40) | 48 week (n = 41) | 24 week (n = 42) | 48 week (n = 42) | 24 week (n = 41) | 48 week (n = 40)
  - Zeile 54: MRI outcome | 24 week (n = 40) | 48 week (n = 40) | 24 week (n = 42) | 48 week (n = 42) | 24 week (n = 41) | 48 week (n = 41)

### Fall 4 — NCT00811395 (bmv2:f236cfd3081df6a7)

- Feld: `intervention_events`, Arm: `intervention`, Wert: 5
- Ziel-Outcome: Overview of Adverse Events [AE]
- Ziel-Zeitpunkt: from first study drug intake in PDY6045/PDY6046 study up to 112 days after last intake in initial study or in the extension study, whichever occured last (64 weeks max) | - AE leading to study drug discontinuation
- Ziel-Record hat dieses Feld im Gold: ja
- Goldwerte des Ziels in diesem Feld: [3.0]
- Zeitpunkt laut Modell: 48 week

Konkurrierende Goldzelle(n) derselben Studie:

| record_id | Outcome | Zeitpunkt | Split |
| --- | --- | --- | --- |
| `bmv2:78332d3e06f61c24` | Overview of Adverse Events [AE] | from first study drug intake in PDY6045/ | test |
| `bmv2:64331571c636daab` | Overview of Adverse Events [AE] | from first study drug intake in PDY6045/ | test |
| `bmv2:95ffbbca61154630` | Overview of AE With Potential Risk of Occurence | from first study drug intake in PDY6045/ | test |
| `bmv2:a5f9277c237161a8` | Overview of AE With Potential Risk of Occurence | from first study drug intake in PDY6045/ | test |
| `bmv2:af343be1284ddecb` | Overview of AE With Potential Risk of Occurence | from first study drug intake in PDY6045/ | test |

Fundstellen im Text:

  - Zeile 2: ABSTRACT: BackgroundTeriflunomide is a once-daily oral immunomodulator for the treatment of relapsing−remitting MS.ObjectiveTo evaluate the safety and tolerabil
  - Zeile 13: Secondary progressive | 3 (7.3) | 1 (3.4) | 2 (4.8) | 2 (6.7) | 2 (5.0) | 2 (5.4) | 7 (5.7) | 5 (5.2)
  - Zeile 14: Time since first diagnosis of MS, y, mean (SD) | 7.6 (6.0) | 8.2 (6.5) | 8.8 (5.9) | 8.8 (5.8) | 7.6 (6.1) | 7.5 (6.3) | 8.0 (6.0) | 8.1 (6.2)
  - Zeile 20: Median (range) | 2.00 (1.0:5.5) | 2.00 (1.0:4.5) | 2.00 (1.0:5.5) | 2.00 (1.0:5.5) | 2.50 (1.0:5.5) | 2.50 (1.0:5.5) | 2.00 (1.0:5.5) | 2.00 (1.0:5.5)
  - Zeile 30: Any adverse event leading to discontinuation of study drug | 4 (10.0) | 5 (12.2) | 3 (7.1) | 3 (7.1) | 0 | 2 (5.0)
  - Zeile 31: Any serious adverse event | 1 (2.5) | 2 (4.9) | 3 (7.1) | 5 (11.9) | 3 (7.3) | 6 (15.0)

### Fall 5 — NCT00811395 (bmv2:e37c812f841e8089)

- Feld: `intervention_group_size`, Arm: `intervention`, Wert: 42
- Ziel-Outcome: Overview of Adverse Events [AE]
- Ziel-Zeitpunkt: from first study drug intake in PDY6045/PDY6046 study up to 112 days after last intake in initial study or in the extension study, whichever occured last (64 weeks max) | - AE leading to study drug discontinuation
- Ziel-Record hat dieses Feld im Gold: ja
- Goldwerte des Ziels in diesem Feld: [37.0]
- Zeitpunkt laut Modell: 48 week

Konkurrierende Goldzelle(n) derselben Studie:

| record_id | Outcome | Zeitpunkt | Split |
| --- | --- | --- | --- |
| `bmv2:78332d3e06f61c24` | Overview of Adverse Events [AE] | from first study drug intake in PDY6045/ | test |
| `bmv2:05803bb175f87c26` | Overview of Adverse Events [AE] | from first study drug intake in PDY6045/ | test |
| `bmv2:c45378835fa6aa2d` | Overview of AE With Potential Risk of Occurence | from first study drug intake in PDY6045/ | test |
| `bmv2:a5f9277c237161a8` | Overview of AE With Potential Risk of Occurence | from first study drug intake in PDY6045/ | test |
| `bmv2:c5c7396012f79edc` | Overview of AE With Potential Risk of Occurence | from first study drug intake in PDY6045/ | test |
| `bmv2:b77946a6d889ebb7` | Overview of AE With Potential Risk of Occurence | from first study drug intake in PDY6045/ | test |
| `bmv2:af343be1284ddecb` | Overview of AE With Potential Risk of Occurence | from first study drug intake in PDY6045/ | test |
| `bmv2:4148ba7e39c8710c` | Overview of AE With Potential Risk of Occurence | from first study drug intake in PDY6045/ | test |
| `bmv2:9a3778d42cbd14ff` | Cerebral Magnetic Resonance Imaging [MRI] Assessment: Change From Base | baseline (before randomization in PDY604 | test |
| `bmv2:e5d52a4763ee1702` | Liver Function: Number of Participants With Potentially Clinically Sig | from first study drug intake in PDY6045/ | test |
| `bmv2:cae1c1dcaa21b1f9` | Liver Function: Number of Participants With Potentially Clinically Sig | from first study drug intake in PDY6045/ | test |

Fundstellen im Text:

  - Zeile 2: ABSTRACT: BackgroundTeriflunomide is a once-daily oral immunomodulator for the treatment of relapsing−remitting MS.ObjectiveTo evaluate the safety and tolerabil
  - Zeile 5: | Initial 24-week study (n = 41) | 24-week extension (n = 29) | Initial 24-week study (n = 42) | 24-week extension (n = 30) | Initial 24-week study (n = 40) | 2
  - Zeile 7: Age, y, mean (SD) | 40.3 (7.4) | 40.3 (8.4) | 42.1 (7.8) | 42.6 (7.6) | 41.8 (8.6) | 41.9 (8.7) | 41.4 (7.9) | 41.6 (8.3)
  - Zeile 27: Adverse event | 24 week (n = 40) | 48 week (n = 41) | 24 week (n = 42) | 48 week (n = 42) | 24 week (n = 41) | 48 week (n = 40)
  - Zeile 54: MRI outcome | 24 week (n = 40) | 48 week (n = 40) | 24 week (n = 42) | 48 week (n = 42) | 24 week (n = 41) | 48 week (n = 41)
  - Zeile 93: Between April 2007 and December 2008, 148 patients were screened and 123 were randomized (teriflunomide 14 mg, 40; teriflunomide 7 mg, 42; placebo, 41) at 24 ce

### Fall 6 — NCT00811395 (bmv2:7904803d6f0bff0a)

- Feld: `intervention_group_size`, Arm: `intervention`, Wert: 41
- Ziel-Outcome: Overview of AE With Potential Risk of Occurence
- Ziel-Zeitpunkt: from first study drug intake in PDY6045/PDY6046 study up to 112 days after last intake in initial study or in the extension study, whichever occured last (64 weeks max) | - Hair loss / hair thinning AE
- Ziel-Record hat dieses Feld im Gold: ja
- Goldwerte des Ziels in diesem Feld: [38.0]
- Zeitpunkt laut Modell: 48 week

Konkurrierende Goldzelle(n) derselben Studie:

| record_id | Outcome | Zeitpunkt | Split |
| --- | --- | --- | --- |
| `bmv2:b225655b663094b6` | Overview of Adverse Events [AE] | from first study drug intake in PDY6045/ | test |
| `bmv2:64331571c636daab` | Overview of Adverse Events [AE] | from first study drug intake in PDY6045/ | test |
| `bmv2:a3d715016e28119d` | Overview of AE With Potential Risk of Occurence | from first study drug intake in PDY6045/ | test |
| `bmv2:4e961ceb6d525e2e` | Overview of AE With Potential Risk of Occurence | from first study drug intake in PDY6045/ | test |

Fundstellen im Text:

  - Zeile 2: ABSTRACT: BackgroundTeriflunomide is a once-daily oral immunomodulator for the treatment of relapsing−remitting MS.ObjectiveTo evaluate the safety and tolerabil
  - Zeile 5: | Initial 24-week study (n = 41) | 24-week extension (n = 29) | Initial 24-week study (n = 42) | 24-week extension (n = 30) | Initial 24-week study (n = 40) | 2
  - Zeile 7: Age, y, mean (SD) | 40.3 (7.4) | 40.3 (8.4) | 42.1 (7.8) | 42.6 (7.6) | 41.8 (8.6) | 41.9 (8.7) | 41.4 (7.9) | 41.6 (8.3)
  - Zeile 9: Caucasian, n (%) | 40 (97.6) | 29 (100.0) | 41 (97.6) | 29 (96.7) | 40 (100.0) | 37 (100.0) | 121 (98.4) | 95 (99.0)
  - Zeile 27: Adverse event | 24 week (n = 40) | 48 week (n = 41) | 24 week (n = 42) | 48 week (n = 42) | 24 week (n = 41) | 48 week (n = 40)
  - Zeile 54: MRI outcome | 24 week (n = 40) | 48 week (n = 40) | 24 week (n = 42) | 48 week (n = 42) | 24 week (n = 41) | 48 week (n = 41)

### Fall 7 — NCT00811395 (bmv2:7904803d6f0bff0a)

- Feld: `intervention_events`, Arm: `intervention`, Wert: 7
- Ziel-Outcome: Overview of AE With Potential Risk of Occurence
- Ziel-Zeitpunkt: from first study drug intake in PDY6045/PDY6046 study up to 112 days after last intake in initial study or in the extension study, whichever occured last (64 weeks max) | - Hair loss / hair thinning AE
- Ziel-Record hat dieses Feld im Gold: ja
- Goldwerte des Ziels in diesem Feld: [4.0]
- Zeitpunkt laut Modell: 48 week

Konkurrierende Goldzelle(n) derselben Studie:

| record_id | Outcome | Zeitpunkt | Split |
| --- | --- | --- | --- |
| `bmv2:a3d715016e28119d` | Overview of AE With Potential Risk of Occurence | from first study drug intake in PDY6045/ | test |

Fundstellen im Text:

  - Zeile 2: ABSTRACT: BackgroundTeriflunomide is a once-daily oral immunomodulator for the treatment of relapsing−remitting MS.ObjectiveTo evaluate the safety and tolerabil
  - Zeile 4: | Teriflunomide 14 mg + GA | Teriflunomide 7 mg + GA | Placebo + GA | All
  - Zeile 7: Age, y, mean (SD) | 40.3 (7.4) | 40.3 (8.4) | 42.1 (7.8) | 42.6 (7.6) | 41.8 (8.6) | 41.9 (8.7) | 41.4 (7.9) | 41.6 (8.3)
  - Zeile 13: Secondary progressive | 3 (7.3) | 1 (3.4) | 2 (4.8) | 2 (6.7) | 2 (5.0) | 2 (5.4) | 7 (5.7) | 5 (5.2)
  - Zeile 14: Time since first diagnosis of MS, y, mean (SD) | 7.6 (6.0) | 8.2 (6.5) | 8.8 (5.9) | 8.8 (5.8) | 7.6 (6.1) | 7.5 (6.3) | 8.0 (6.0) | 8.1 (6.2)
  - Zeile 26: | Teriflunomide 14 mg + GA | Teriflunomide 7 mg + GA | Placebo + GA

### Fall 8 — NCT00811395 (bmv2:af343be1284ddecb)

- Feld: `comparator_group_size`, Arm: `comparator`, Wert: 41
- Ziel-Outcome: Overview of AE With Potential Risk of Occurence
- Ziel-Zeitpunkt: from first study drug intake in PDY6045/PDY6046 study up to 112 days after last intake in initial study or in the extension study, whichever occured last (64 weeks max) | - Peripheral neuropathy AE
- Ziel-Record hat dieses Feld im Gold: ja
- Goldwerte des Ziels in diesem Feld: [40.0]
- Zeitpunkt laut Modell: —

Konkurrierende Goldzelle(n) derselben Studie:

| record_id | Outcome | Zeitpunkt | Split |
| --- | --- | --- | --- |
| `bmv2:0172dc0d5b5942b0` | Overview of 12-week Sustained Disability Progression | 48 weeks | Disability progression | test |
| `bmv2:14021ed76c058dfc` | Overview of 12-week Sustained Disability Progression | 48 weeks | Disability progression | test |
| `bmv2:f19d15db63ddf4b6` | Cerebral Magnetic Resonance Imaging [MRI] Assessment: Change From Base | baseline (before randomization in PDY604 | test |
| `bmv2:9a3778d42cbd14ff` | Cerebral Magnetic Resonance Imaging [MRI] Assessment: Change From Base | baseline (before randomization in PDY604 | test |

Fundstellen im Text:

  - Zeile 2: ABSTRACT: BackgroundTeriflunomide is a once-daily oral immunomodulator for the treatment of relapsing−remitting MS.ObjectiveTo evaluate the safety and tolerabil
  - Zeile 5: | Initial 24-week study (n = 41) | 24-week extension (n = 29) | Initial 24-week study (n = 42) | 24-week extension (n = 30) | Initial 24-week study (n = 40) | 2
  - Zeile 7: Age, y, mean (SD) | 40.3 (7.4) | 40.3 (8.4) | 42.1 (7.8) | 42.6 (7.6) | 41.8 (8.6) | 41.9 (8.7) | 41.4 (7.9) | 41.6 (8.3)
  - Zeile 9: Caucasian, n (%) | 40 (97.6) | 29 (100.0) | 41 (97.6) | 29 (96.7) | 40 (100.0) | 37 (100.0) | 121 (98.4) | 95 (99.0)
  - Zeile 27: Adverse event | 24 week (n = 40) | 48 week (n = 41) | 24 week (n = 42) | 48 week (n = 42) | 24 week (n = 41) | 48 week (n = 40)
  - Zeile 54: MRI outcome | 24 week (n = 40) | 48 week (n = 40) | 24 week (n = 42) | 48 week (n = 42) | 24 week (n = 41) | 48 week (n = 41)

### Fall 9 — NCT00811395 (bmv2:e7112d51af549414)

- Feld: `intervention_group_size`, Arm: `intervention`, Wert: 42
- Ziel-Outcome: Liver Function: Number of Participants With Potentially Clinically Significant Abnormalities [PCSA]
- Ziel-Zeitpunkt: from first study drug intake in PDY6045/PDY6046 study up to 112 days after last intake in initial study or in the extension study, whichever occured last (64 weeks max) | - ALT >5 ULN
- Ziel-Record hat dieses Feld im Gold: ja
- Goldwerte des Ziels in diesem Feld: [37.0]
- Zeitpunkt laut Modell: 48 week

Konkurrierende Goldzelle(n) derselben Studie:

| record_id | Outcome | Zeitpunkt | Split |
| --- | --- | --- | --- |
| `bmv2:78332d3e06f61c24` | Overview of Adverse Events [AE] | from first study drug intake in PDY6045/ | test |
| `bmv2:05803bb175f87c26` | Overview of Adverse Events [AE] | from first study drug intake in PDY6045/ | test |
| `bmv2:c45378835fa6aa2d` | Overview of AE With Potential Risk of Occurence | from first study drug intake in PDY6045/ | test |
| `bmv2:a5f9277c237161a8` | Overview of AE With Potential Risk of Occurence | from first study drug intake in PDY6045/ | test |
| `bmv2:c5c7396012f79edc` | Overview of AE With Potential Risk of Occurence | from first study drug intake in PDY6045/ | test |
| `bmv2:b77946a6d889ebb7` | Overview of AE With Potential Risk of Occurence | from first study drug intake in PDY6045/ | test |
| `bmv2:af343be1284ddecb` | Overview of AE With Potential Risk of Occurence | from first study drug intake in PDY6045/ | test |
| `bmv2:4148ba7e39c8710c` | Overview of AE With Potential Risk of Occurence | from first study drug intake in PDY6045/ | test |
| `bmv2:9a3778d42cbd14ff` | Cerebral Magnetic Resonance Imaging [MRI] Assessment: Change From Base | baseline (before randomization in PDY604 | test |
| `bmv2:e5d52a4763ee1702` | Liver Function: Number of Participants With Potentially Clinically Sig | from first study drug intake in PDY6045/ | test |
| `bmv2:cae1c1dcaa21b1f9` | Liver Function: Number of Participants With Potentially Clinically Sig | from first study drug intake in PDY6045/ | test |

Fundstellen im Text:

  - Zeile 2: ABSTRACT: BackgroundTeriflunomide is a once-daily oral immunomodulator for the treatment of relapsing−remitting MS.ObjectiveTo evaluate the safety and tolerabil
  - Zeile 5: | Initial 24-week study (n = 41) | 24-week extension (n = 29) | Initial 24-week study (n = 42) | 24-week extension (n = 30) | Initial 24-week study (n = 40) | 2
  - Zeile 7: Age, y, mean (SD) | 40.3 (7.4) | 40.3 (8.4) | 42.1 (7.8) | 42.6 (7.6) | 41.8 (8.6) | 41.9 (8.7) | 41.4 (7.9) | 41.6 (8.3)
  - Zeile 27: Adverse event | 24 week (n = 40) | 48 week (n = 41) | 24 week (n = 42) | 48 week (n = 42) | 24 week (n = 41) | 48 week (n = 40)
  - Zeile 54: MRI outcome | 24 week (n = 40) | 48 week (n = 40) | 24 week (n = 42) | 48 week (n = 42) | 24 week (n = 41) | 48 week (n = 41)
  - Zeile 93: Between April 2007 and December 2008, 148 patients were screened and 123 were randomized (teriflunomide 14 mg, 40; teriflunomide 7 mg, 42; placebo, 41) at 24 ce

### Fall 10 — NCT00941798 (bmv2:10531c24f730f552)

- Feld: `intervention_events`, Arm: `intervention`, Wert: 2
- Ziel-Outcome: Time to First Serious Asthma Exacerbation
- Ziel-Zeitpunkt: Up to 21 months
- Ziel-Record hat dieses Feld im Gold: nein
- Goldwerte des Ziels in diesem Feld: — (Feld fehlt)
- Zeitpunkt laut Modell: Up to 21 months

Konkurrierende Goldzelle(n) derselben Studie:

| record_id | Outcome | Zeitpunkt | Split |
| --- | --- | --- | --- |
| `bmv2:45f838d6ea5821ab` | Cumulative Incidence of the First Serious Asthma Exacerbation Resultin | up to 21 months | train |

Fundstellen im Text:

  - Zeile 2: ABSTRACT: ObjectiveTo investigate the safety and efficacy of QMF149, a once-daily, fixed-dose combination of the long-acting β2-agonist (LABA) indacaterol malea
  - Zeile 18: BMI (kg/m2) | 27.4 (6.33) | 27.5 (6.37) | 27.5 (6.35)
  - Zeile 22: FEV1 before inhalation of SABA (L) | 2.29 (0.773) | 2.30 (0.755) | 2.29 (0.764)
  - Zeile 26: [Table 2] Time to first serious exacerbation — summary statistical and Cox regression analysis
  - Zeile 28: Patients with serious asthma exacerbation | 2 (0.3%) | 6 (0.8%)
  - Zeile 58: Morning | 730 | 22.3 | 2.17 | 746 | 18.4 | 2.17 | 3.9*** | 1.20 | (1.5 to 6.3)

### Fall 11 — NCT00941798 (bmv2:10531c24f730f552)

- Feld: `comparator_events`, Arm: `comparator`, Wert: 6
- Ziel-Outcome: Time to First Serious Asthma Exacerbation
- Ziel-Zeitpunkt: Up to 21 months
- Ziel-Record hat dieses Feld im Gold: nein
- Goldwerte des Ziels in diesem Feld: — (Feld fehlt)
- Zeitpunkt laut Modell: Up to 21 months

Konkurrierende Goldzelle(n) derselben Studie:

| record_id | Outcome | Zeitpunkt | Split |
| --- | --- | --- | --- |
| `bmv2:45f838d6ea5821ab` | Cumulative Incidence of the First Serious Asthma Exacerbation Resultin | up to 21 months | train |

Fundstellen im Text:

  - Zeile 2: ABSTRACT: ObjectiveTo investigate the safety and efficacy of QMF149, a once-daily, fixed-dose combination of the long-acting β2-agonist (LABA) indacaterol malea
  - Zeile 18: BMI (kg/m2) | 27.4 (6.33) | 27.5 (6.37) | 27.5 (6.35)
  - Zeile 28: Patients with serious asthma exacerbation | 2 (0.3%) | 6 (0.8%)
  - Zeile 32: 6 months | 99.7 (98.8 to 99.9) | 99.7 (98.9 to 99.9)
  - Zeile 58: Morning | 730 | 22.3 | 2.17 | 746 | 18.4 | 2.17 | 3.9*** | 1.20 | (1.5 to 6.3)
  - Zeile 60: Night-time | 730 | 23.6 | 2.69 | 746 | 17.3 | 2.68 | 6.3*** | 1.49 | (3.4 to 9.2)

## Was eine deterministische Regel leisten muesste

Die Faelle zeigen drei Anforderungen, und alle drei sind hier nicht erfuellt:

1. **Zeilenzuordnung ueber Label, nicht ueber Zahl.** In den meisten Faellen
   steht derselbe Wert in mehreren Zeilen derselben Tabelle (Gesamtinzidenz vs.
   erstes Ereignis, verschiedene AE-Kategorien). Zahlennaehe kann das nicht
   entscheiden; das Label der Zeile schon.
2. **Outcome-Text als Kriterium.** Die Zielzeile ist durch den Outcome-String
   identifiziert, nicht durch die Tabelle. Wo zwei Zeilen dasselbe Outcome
   tragen, braucht es zusaetzlich den Zeitpunkt.
3. **Zeitpunktvergleich.** Die Zeitpunktangaben der beiden konkurrierenden
   Zeilen sind teils identisch (`from first study drug intake in PDY...`), also
   auch kein Trennmerkmal.

Deshalb gilt weiter: keine Zuordnung anhand von Zahlenaehnlichkeit. Ein Wert
darf nur uebernommen werden, wenn Label und Zeitpunkt die Zeile stuetzen —
sonst bleibt die Zelle offen.

## Grenzen

- Ein Dossier belegt die Verwechslung, nicht ihre Ursache im Modell.
- Ob die Zielzeile im Gold selbst richtig gewaehlt ist, klaert erst die
  Adjudikation; hier wird nur die Abweichung beschrieben.
- Gezaehlt werden Faelle, nicht Studien: 9 der 11 liegen in einer Studie.

