# Adjudikationspaket — 38 Auditfaelle

Je Fall: Goldwerte, Druckbeleg aus der Publikation, vier Fragen.
Modellvorhersagen und Registry-Werte stehen bewusst nicht darin.

Faelle: 38. Bogen: `bogen.csv` (gleiche Nummerierung).

## Fall 1 — NCT00941798 (bmv2:10531c24f730f552)

- Split: `train`
- Zielzeitpunkt: Up to 21 months
- Outcome: Time to First Serious Asthma Exacerbation

**Goldwerte**

| Arm | Feld | Wert |
| --- | --- | ---: |
| intervention | Interventionsarm, Fallzahl | 749 |
| comparator | Kontrollarm, Fallzahl | 759 |

**Druckbeleg aus der Publikation**

  - Arm intervention: Tabelle 2, Zeile 30 — gedruckt `13.3 (0-19.6)`
    Zeilenlabel: Follow-up time, median months (range)
    Tabellenkopf:  ·  QMF149(n=749)  ·  MF(n=759)  /  Patients with serious asthma exacerbation  ·  2 (0.3%)  ·  6 (0.8%)  /  Difference in cumulative incidences % (95% CI)  ·  -0.52 (-1.25 to 0.21)  ·  p=0.160
  - Arm comparator: Tabelle 2, Zeile 30 — gedruckt `13.4 (0-20.3)`
    Zeilenlabel: Follow-up time, median months (range)
    Tabellenkopf:  ·  QMF149(n=749)  ·  MF(n=759)  /  Patients with serious asthma exacerbation  ·  2 (0.3%)  ·  6 (0.8%)  /  Difference in cumulative incidences % (95% CI)  ·  -0.52 (-1.25 to 0.21)  ·  p=0.160

Im Tabellenkopf gedruckte Fallzahlen: n=749, n=759

**Fragen an die pruefende Person**

1. Steht der Goldwert so in der Publikation? (ja / nein / anderer Wert: ____)
2. Ist der Goldwert vollstaendig — fehlt ein Arm, ein Zeitpunkt, eine Streuung?
3. Ist der Statistiktyp eindeutig (Mittelwert, LS-Mean, Median, SD, SE, KI)?
4. Gehoert der Wert zur richtigen Analysepopulation (FAS, Safety, PP)?

Bewertung in `bogen.csv`, Zeile 1: `vollstaendig`, `korrekt`, `statistiktyp_eindeutig`, `begruendung`.

## Fall 2 — NCT00941798 (bmv2:36cd40e65c199243)

- Split: `train`
- Zielzeitpunkt: Baseline to the end of treatment (varying durations, up to 21 months)
- Outcome: Change From Baseline in Trough Forced Expiration Volume in 1 Second (FEV1) at Final Visit

**Goldwerte**

| Arm | Feld | Wert |
| --- | --- | ---: |
| intervention | Interventionsarm, Fallzahl | 674 |
| comparator | Kontrollarm, Fallzahl | 699 |

**Druckbeleg aus der Publikation**

  - Arm intervention: Tabelle 2, Zeile 37 — gedruckt `0.31 (0.06 to 1.54)`
    Zeilenlabel: HR QMF149/MF (95% CI)
    Tabellenkopf:  ·  QMF149(n=749)  ·  MF(n=759)  /  Patients with serious asthma exacerbation  ·  2 (0.3%)  ·  6 (0.8%)  /  Difference in cumulative incidences % (95% CI)  ·  -0.52 (-1.25 to 0.21)  ·  p=0.160  /  Follow-up time, median months (range)  ·  13.3 (0-19.6)  ·  13.4 (0-20.3)  /  Event-free rates % (95% C
  - Arm intervention: Tabelle 3, Zeile 47 — gedruckt `0.06`
    Zeilenlabel: Week 68
    Tabellenkopf:  ·  QMF149  ·  MF  ·  Treatment difference: QMF149-MF  /  Variable  ·  n (%)  ·  LS mean  ·  SE  ·  n (%)  ·  LS mean  ·  SE  ·  LS mean  ·  SE  ·  95% CI  /  Overall  ·  727 (100)  ·  0.07  ·  0.023  ·  746 (100)  ·  -0.05  ·  0.023  ·  0.12***  ·  0.014  ·  (0.09 to 0.15)  /  Week 4  ·  709 (97.5)
  - Arm intervention: Tabelle 3, Zeile 48 — gedruckt `0.06`
    Zeilenlabel: Final visit
    Tabellenkopf:  ·  QMF149  ·  MF  ·  Treatment difference: QMF149-MF  /  Variable  ·  n (%)  ·  LS mean  ·  SE  ·  n (%)  ·  LS mean  ·  SE  ·  LS mean  ·  SE  ·  95% CI  /  Overall  ·  727 (100)  ·  0.07  ·  0.023  ·  746 (100)  ·  -0.05  ·  0.023  ·  0.12***  ·  0.014  ·  (0.09 to 0.15)  /  Week 4  ·  709 (97.5)
  - Arm intervention: Tabelle 3, Zeile 53 — gedruckt `(-0.20 to -0.06)`
    Zeilenlabel: Week 26
    Tabellenkopf:  ·  QMF149  ·  MF  ·  Treatment difference: QMF149-MF  /  Variable  ·  n (%)  ·  LS mean  ·  SE  ·  n (%)  ·  LS mean  ·  SE  ·  LS mean  ·  SE  ·  95% CI  /  Overall  ·  727 (100)  ·  0.07  ·  0.023  ·  746 (100)  ·  -0.05  ·  0.023  ·  0.12***  ·  0.014  ·  (0.09 to 0.15)  /  Week 4  ·  709 (97.5)
  - Arm comparator: Tabelle 3, Zeile 46 — gedruckt `-0.07`
    Zeilenlabel: Week 52
    Tabellenkopf:  ·  QMF149  ·  MF  ·  Treatment difference: QMF149-MF  /  Variable  ·  n (%)  ·  LS mean  ·  SE  ·  n (%)  ·  LS mean  ·  SE  ·  LS mean  ·  SE  ·  95% CI  /  Overall  ·  727 (100)  ·  0.07  ·  0.023  ·  746 (100)  ·  -0.05  ·  0.023  ·  0.12***  ·  0.014  ·  (0.09 to 0.15)  /  Week 4  ·  709 (97.5)
  - Arm comparator: Tabelle 3, Zeile 48 — gedruckt `-0.07`
    Zeilenlabel: Final visit
    Tabellenkopf:  ·  QMF149  ·  MF  ·  Treatment difference: QMF149-MF  /  Variable  ·  n (%)  ·  LS mean  ·  SE  ·  n (%)  ·  LS mean  ·  SE  ·  LS mean  ·  SE  ·  95% CI  /  Overall  ·  727 (100)  ·  0.07  ·  0.023  ·  746 (100)  ·  -0.05  ·  0.023  ·  0.12***  ·  0.014  ·  (0.09 to 0.15)  /  Week 4  ·  709 (97.5)

Im Tabellenkopf gedruckte Fallzahlen: n=749, n=759

**Fragen an die pruefende Person**

1. Steht der Goldwert so in der Publikation? (ja / nein / anderer Wert: ____)
2. Ist der Goldwert vollstaendig — fehlt ein Arm, ein Zeitpunkt, eine Streuung?
3. Ist der Statistiktyp eindeutig (Mittelwert, LS-Mean, Median, SD, SE, KI)?
4. Gehoert der Wert zur richtigen Analysepopulation (FAS, Safety, PP)?

Bewertung in `bogen.csv`, Zeile 2: `vollstaendig`, `korrekt`, `statistiktyp_eindeutig`, `begruendung`.

## Fall 3 — NCT00941798 (bmv2:846a886537986d36)

- Split: `train`
- Zielzeitpunkt: Baseline to the end of treatment (varying durations, up to 21 months) | Morning (n = 730, 746)
- Outcome: Change From Baseline in Percentage of Days With no Asthma Symptoms During the Morning, Daytime and Nighttime

**Goldwerte**

| Arm | Feld | Wert |
| --- | --- | ---: |
| intervention | Interventionsarm, Fallzahl | 731 |
| comparator | Kontrollarm, Fallzahl | 749 |

**Druckbeleg aus der Publikation**

  - Arm intervention: Tabelle 3, Zeile 58 — gedruckt `22.3`
    Zeilenlabel: Morning
    Tabellenkopf:  ·  QMF149  ·  MF  ·  Treatment difference: QMF149-MF  /  Variable  ·  n (%)  ·  LS mean  ·  SE  ·  n (%)  ·  LS mean  ·  SE  ·  LS mean  ·  SE  ·  95% CI  /  Overall  ·  727 (100)  ·  0.07  ·  0.023  ·  746 (100)  ·  -0.05  ·  0.023  ·  0.12***  ·  0.014  ·  (0.09 to 0.15)  /  Week 4  ·  709 (97.5)
  - Arm comparator: Tabelle 3, Zeile 58 — gedruckt `18.4`
    Zeilenlabel: Morning
    Tabellenkopf:  ·  QMF149  ·  MF  ·  Treatment difference: QMF149-MF  /  Variable  ·  n (%)  ·  LS mean  ·  SE  ·  n (%)  ·  LS mean  ·  SE  ·  LS mean  ·  SE  ·  95% CI  /  Overall  ·  727 (100)  ·  0.07  ·  0.023  ·  746 (100)  ·  -0.05  ·  0.023  ·  0.12***  ·  0.014  ·  (0.09 to 0.15)  /  Week 4  ·  709 (97.5)

**Fragen an die pruefende Person**

1. Steht der Goldwert so in der Publikation? (ja / nein / anderer Wert: ____)
2. Ist der Goldwert vollstaendig — fehlt ein Arm, ein Zeitpunkt, eine Streuung?
3. Ist der Statistiktyp eindeutig (Mittelwert, LS-Mean, Median, SD, SE, KI)?
4. Gehoert der Wert zur richtigen Analysepopulation (FAS, Safety, PP)?

Bewertung in `bogen.csv`, Zeile 3: `vollstaendig`, `korrekt`, `statistiktyp_eindeutig`, `begruendung`.

## Fall 4 — NCT00941798 (bmv2:b6a87f96cb7e06e5)

- Split: `train`
- Zielzeitpunkt: Baseline to the end of treatment (varying durations, up to 21 months) | Daytime (n = 731, 749)
- Outcome: Change From Baseline in Percentage of Days With no Asthma Symptoms During the Morning, Daytime and Nighttime

**Goldwerte**

| Arm | Feld | Wert |
| --- | --- | ---: |
| intervention | Interventionsarm, Fallzahl | 731 |
| comparator | Kontrollarm, Fallzahl | 749 |

**Druckbeleg aus der Publikation**

  - Arm intervention: Tabelle 3, Zeile 59 — gedruckt `27.1`
    Zeilenlabel: Daytime
    Tabellenkopf:  ·  QMF149  ·  MF  ·  Treatment difference: QMF149-MF  /  Variable  ·  n (%)  ·  LS mean  ·  SE  ·  n (%)  ·  LS mean  ·  SE  ·  LS mean  ·  SE  ·  95% CI  /  Overall  ·  727 (100)  ·  0.07  ·  0.023  ·  746 (100)  ·  -0.05  ·  0.023  ·  0.12***  ·  0.014  ·  (0.09 to 0.15)  /  Week 4  ·  709 (97.5)
  - Arm comparator: Tabelle 3, Zeile 59 — gedruckt `19.5`
    Zeilenlabel: Daytime
    Tabellenkopf:  ·  QMF149  ·  MF  ·  Treatment difference: QMF149-MF  /  Variable  ·  n (%)  ·  LS mean  ·  SE  ·  n (%)  ·  LS mean  ·  SE  ·  LS mean  ·  SE  ·  95% CI  /  Overall  ·  727 (100)  ·  0.07  ·  0.023  ·  746 (100)  ·  -0.05  ·  0.023  ·  0.12***  ·  0.014  ·  (0.09 to 0.15)  /  Week 4  ·  709 (97.5)

**Fragen an die pruefende Person**

1. Steht der Goldwert so in der Publikation? (ja / nein / anderer Wert: ____)
2. Ist der Goldwert vollstaendig — fehlt ein Arm, ein Zeitpunkt, eine Streuung?
3. Ist der Statistiktyp eindeutig (Mittelwert, LS-Mean, Median, SD, SE, KI)?
4. Gehoert der Wert zur richtigen Analysepopulation (FAS, Safety, PP)?

Bewertung in `bogen.csv`, Zeile 4: `vollstaendig`, `korrekt`, `statistiktyp_eindeutig`, `begruendung`.

## Fall 5 — NCT00941798 (bmv2:ed1c18d8891f1a2d)

- Split: `train`
- Zielzeitpunkt: Baseline to the end of treatment (varying durations, up to 21 months)
- Outcome: Change From Baseline in Asthma Control Questionnaire (ACQ) at Final Visit

**Goldwerte**

| Arm | Feld | Wert |
| --- | --- | ---: |
| intervention | Interventionsarm, Fallzahl | 675 |
| comparator | Kontrollarm, Fallzahl | 687 |

**Druckbeleg aus der Publikation**

  - Arm intervention: Tabelle 3, Zeile 55 — gedruckt `-0.55`
    Zeilenlabel: Week 68
    Tabellenkopf:  ·  QMF149  ·  MF  ·  Treatment difference: QMF149-MF  /  Variable  ·  n (%)  ·  LS mean  ·  SE  ·  n (%)  ·  LS mean  ·  SE  ·  LS mean  ·  SE  ·  95% CI  /  Overall  ·  727 (100)  ·  0.07  ·  0.023  ·  746 (100)  ·  -0.05  ·  0.023  ·  0.12***  ·  0.014  ·  (0.09 to 0.15)  /  Week 4  ·  709 (97.5)
  - Arm intervention: Tabelle 3, Zeile 56 — gedruckt `-0.55`
    Zeilenlabel: Final visit
    Tabellenkopf:  ·  QMF149  ·  MF  ·  Treatment difference: QMF149-MF  /  Variable  ·  n (%)  ·  LS mean  ·  SE  ·  n (%)  ·  LS mean  ·  SE  ·  LS mean  ·  SE  ·  95% CI  /  Overall  ·  727 (100)  ·  0.07  ·  0.023  ·  746 (100)  ·  -0.05  ·  0.023  ·  0.12***  ·  0.014  ·  (0.09 to 0.15)  /  Week 4  ·  709 (97.5)
  - Arm comparator: Tabelle 3, Zeile 55 — gedruckt `-0.32`
    Zeilenlabel: Week 68
    Tabellenkopf:  ·  QMF149  ·  MF  ·  Treatment difference: QMF149-MF  /  Variable  ·  n (%)  ·  LS mean  ·  SE  ·  n (%)  ·  LS mean  ·  SE  ·  LS mean  ·  SE  ·  95% CI  /  Overall  ·  727 (100)  ·  0.07  ·  0.023  ·  746 (100)  ·  -0.05  ·  0.023  ·  0.12***  ·  0.014  ·  (0.09 to 0.15)  /  Week 4  ·  709 (97.5)
  - Arm comparator: Tabelle 3, Zeile 56 — gedruckt `-0.32`
    Zeilenlabel: Final visit
    Tabellenkopf:  ·  QMF149  ·  MF  ·  Treatment difference: QMF149-MF  /  Variable  ·  n (%)  ·  LS mean  ·  SE  ·  n (%)  ·  LS mean  ·  SE  ·  LS mean  ·  SE  ·  95% CI  /  Overall  ·  727 (100)  ·  0.07  ·  0.023  ·  746 (100)  ·  -0.05  ·  0.023  ·  0.12***  ·  0.014  ·  (0.09 to 0.15)  /  Week 4  ·  709 (97.5)

**Fragen an die pruefende Person**

1. Steht der Goldwert so in der Publikation? (ja / nein / anderer Wert: ____)
2. Ist der Goldwert vollstaendig — fehlt ein Arm, ein Zeitpunkt, eine Streuung?
3. Ist der Statistiktyp eindeutig (Mittelwert, LS-Mean, Median, SD, SE, KI)?
4. Gehoert der Wert zur richtigen Analysepopulation (FAS, Safety, PP)?

Bewertung in `bogen.csv`, Zeile 5: `vollstaendig`, `korrekt`, `statistiktyp_eindeutig`, `begruendung`.

## Fall 6 — NCT01648582 (bmv2:08d962d404b2a772)

- Split: `train`
- Zielzeitpunkt: Baseline, 26 Weeks, 52 Weeks | SBP 52 Weeks
- Outcome: Change From Baseline to 26 Weeks and 52 Weeks on Blood Pressure (BP)

**Goldwerte**

| Arm | Feld | Wert |
| --- | --- | ---: |
| intervention | Interventionsarm, Fallzahl | 257 |
| comparator | Kontrollarm, Fallzahl | 253 |

**Druckbeleg aus der Publikation**

  - Arm intervention: Tabelle 2, Zeile 63 — gedruckt `-0.61 (12.081)`
    Zeilenlabel: Systolic Δ
    Tabellenkopf: Variable  ·  Week 26  ·  Week 52  /  Dulaglutide  ·  Glargine  ·  Dulaglutide  ·  Glargine  /  1.5 mg  ·  0.75 mg  ·    ·  1.5 mg  ·  0.75 mg  ·   /  n = 258  ·  n = 257  ·  n = 253  ·  n = 258  ·  n = 257  ·  n = 253  /  Death, n (%)  ·  1 (0.4)  ·  0 (0.0)  ·  0 (0.0)  ·  1 (0.4)  ·  0 (0.0)  ·  0
  - Arm comparator: Tabelle 2, Zeile 63 — gedruckt `-0.25 (11.717)`
    Zeilenlabel: Systolic Δ
    Tabellenkopf: Variable  ·  Week 26  ·  Week 52  /  Dulaglutide  ·  Glargine  ·  Dulaglutide  ·  Glargine  /  1.5 mg  ·  0.75 mg  ·    ·  1.5 mg  ·  0.75 mg  ·   /  n = 258  ·  n = 257  ·  n = 253  ·  n = 258  ·  n = 257  ·  n = 253  /  Death, n (%)  ·  1 (0.4)  ·  0 (0.0)  ·  0 (0.0)  ·  1 (0.4)  ·  0 (0.0)  ·  0

Im Tabellenkopf gedruckte Fallzahlen: n=258, n=257, n=253

**Fragen an die pruefende Person**

1. Steht der Goldwert so in der Publikation? (ja / nein / anderer Wert: ____)
2. Ist der Goldwert vollstaendig — fehlt ein Arm, ein Zeitpunkt, eine Streuung?
3. Ist der Statistiktyp eindeutig (Mittelwert, LS-Mean, Median, SD, SE, KI)?
4. Gehoert der Wert zur richtigen Analysepopulation (FAS, Safety, PP)?

Bewertung in `bogen.csv`, Zeile 6: `vollstaendig`, `korrekt`, `statistiktyp_eindeutig`, `begruendung`.

## Fall 7 — NCT01648582 (bmv2:0e0be4ea9cabdb79)

- Split: `train`
- Zielzeitpunkt: Baseline, 26 Weeks, 52 Weeks | SBP 52 Weeks
- Outcome: Change From Baseline to 26 Weeks and 52 Weeks on Blood Pressure (BP)

**Goldwerte**

| Arm | Feld | Wert |
| --- | --- | ---: |
| intervention | Interventionsarm, Fallzahl | 258 |
| comparator | Kontrollarm, Fallzahl | 253 |

**Druckbeleg aus der Publikation**

  - Arm intervention: Tabelle 2, Zeile 63 — gedruckt `-2.18 (11.134)`
    Zeilenlabel: Systolic Δ
    Tabellenkopf: Variable  ·  Week 26  ·  Week 52  /  Dulaglutide  ·  Glargine  ·  Dulaglutide  ·  Glargine  /  1.5 mg  ·  0.75 mg  ·    ·  1.5 mg  ·  0.75 mg  ·   /  n = 258  ·  n = 257  ·  n = 253  ·  n = 258  ·  n = 257  ·  n = 253  /  Death, n (%)  ·  1 (0.4)  ·  0 (0.0)  ·  0 (0.0)  ·  1 (0.4)  ·  0 (0.0)  ·  0
  - Arm comparator: Tabelle 2, Zeile 63 — gedruckt `-0.25 (11.717)`
    Zeilenlabel: Systolic Δ
    Tabellenkopf: Variable  ·  Week 26  ·  Week 52  /  Dulaglutide  ·  Glargine  ·  Dulaglutide  ·  Glargine  /  1.5 mg  ·  0.75 mg  ·    ·  1.5 mg  ·  0.75 mg  ·   /  n = 258  ·  n = 257  ·  n = 253  ·  n = 258  ·  n = 257  ·  n = 253  /  Death, n (%)  ·  1 (0.4)  ·  0 (0.0)  ·  0 (0.0)  ·  1 (0.4)  ·  0 (0.0)  ·  0

Im Tabellenkopf gedruckte Fallzahlen: n=258, n=257, n=253

**Fragen an die pruefende Person**

1. Steht der Goldwert so in der Publikation? (ja / nein / anderer Wert: ____)
2. Ist der Goldwert vollstaendig — fehlt ein Arm, ein Zeitpunkt, eine Streuung?
3. Ist der Statistiktyp eindeutig (Mittelwert, LS-Mean, Median, SD, SE, KI)?
4. Gehoert der Wert zur richtigen Analysepopulation (FAS, Safety, PP)?

Bewertung in `bogen.csv`, Zeile 7: `vollstaendig`, `korrekt`, `statistiktyp_eindeutig`, `begruendung`.

## Fall 8 — NCT01648582 (bmv2:334e1977ac7d1136)

- Split: `train`
- Zielzeitpunkt: Baseline, 26 Weeks, 52 Weeks | DBP 52 Weeks
- Outcome: Change From Baseline to 26 Weeks and 52 Weeks on Blood Pressure (BP)

**Goldwerte**

| Arm | Feld | Wert |
| --- | --- | ---: |
| intervention | Interventionsarm, Fallzahl | 258 |
| comparator | Kontrollarm, Fallzahl | 253 |

**Druckbeleg aus der Publikation**

  - Arm intervention: Tabelle 2, Zeile 65 — gedruckt `-0.19 (7.542)`
    Zeilenlabel: Diastolic Δ
    Tabellenkopf: Variable  ·  Week 26  ·  Week 52  /  Dulaglutide  ·  Glargine  ·  Dulaglutide  ·  Glargine  /  1.5 mg  ·  0.75 mg  ·    ·  1.5 mg  ·  0.75 mg  ·   /  n = 258  ·  n = 257  ·  n = 253  ·  n = 258  ·  n = 257  ·  n = 253  /  Death, n (%)  ·  1 (0.4)  ·  0 (0.0)  ·  0 (0.0)  ·  1 (0.4)  ·  0 (0.0)  ·  0
  - Arm comparator: Tabelle 2, Zeile 65 — gedruckt `-1.13 (8.810)`
    Zeilenlabel: Diastolic Δ
    Tabellenkopf: Variable  ·  Week 26  ·  Week 52  /  Dulaglutide  ·  Glargine  ·  Dulaglutide  ·  Glargine  /  1.5 mg  ·  0.75 mg  ·    ·  1.5 mg  ·  0.75 mg  ·   /  n = 258  ·  n = 257  ·  n = 253  ·  n = 258  ·  n = 257  ·  n = 253  /  Death, n (%)  ·  1 (0.4)  ·  0 (0.0)  ·  0 (0.0)  ·  1 (0.4)  ·  0 (0.0)  ·  0

Im Tabellenkopf gedruckte Fallzahlen: n=258, n=257, n=253

**Fragen an die pruefende Person**

1. Steht der Goldwert so in der Publikation? (ja / nein / anderer Wert: ____)
2. Ist der Goldwert vollstaendig — fehlt ein Arm, ein Zeitpunkt, eine Streuung?
3. Ist der Statistiktyp eindeutig (Mittelwert, LS-Mean, Median, SD, SE, KI)?
4. Gehoert der Wert zur richtigen Analysepopulation (FAS, Safety, PP)?

Bewertung in `bogen.csv`, Zeile 8: `vollstaendig`, `korrekt`, `statistiktyp_eindeutig`, `begruendung`.

## Fall 9 — NCT01648582 (bmv2:69ca6197c0099cf3)

- Split: `train`
- Zielzeitpunkt: Baseline, 26 Weeks, 52 Weeks | DBP 26 Weeks
- Outcome: Change From Baseline to 26 Weeks and 52 Weeks on Blood Pressure (BP)

**Goldwerte**

| Arm | Feld | Wert |
| --- | --- | ---: |
| intervention | Interventionsarm, Fallzahl | 257 |
| comparator | Kontrollarm, Fallzahl | 253 |

**Druckbeleg aus der Publikation**

  - Arm intervention: Tabelle 2, Zeile 65 — gedruckt `-0.92 (7.898)`
    Zeilenlabel: Diastolic Δ
    Tabellenkopf: Variable  ·  Week 26  ·  Week 52  /  Dulaglutide  ·  Glargine  ·  Dulaglutide  ·  Glargine  /  1.5 mg  ·  0.75 mg  ·    ·  1.5 mg  ·  0.75 mg  ·   /  n = 258  ·  n = 257  ·  n = 253  ·  n = 258  ·  n = 257  ·  n = 253  /  Death, n (%)  ·  1 (0.4)  ·  0 (0.0)  ·  0 (0.0)  ·  1 (0.4)  ·  0 (0.0)  ·  0
  - Arm comparator: Tabelle 2, Zeile 65 — gedruckt `-1.61 (8.417)`
    Zeilenlabel: Diastolic Δ
    Tabellenkopf: Variable  ·  Week 26  ·  Week 52  /  Dulaglutide  ·  Glargine  ·  Dulaglutide  ·  Glargine  /  1.5 mg  ·  0.75 mg  ·    ·  1.5 mg  ·  0.75 mg  ·   /  n = 258  ·  n = 257  ·  n = 253  ·  n = 258  ·  n = 257  ·  n = 253  /  Death, n (%)  ·  1 (0.4)  ·  0 (0.0)  ·  0 (0.0)  ·  1 (0.4)  ·  0 (0.0)  ·  0

Im Tabellenkopf gedruckte Fallzahlen: n=258, n=257, n=253

**Fragen an die pruefende Person**

1. Steht der Goldwert so in der Publikation? (ja / nein / anderer Wert: ____)
2. Ist der Goldwert vollstaendig — fehlt ein Arm, ein Zeitpunkt, eine Streuung?
3. Ist der Statistiktyp eindeutig (Mittelwert, LS-Mean, Median, SD, SE, KI)?
4. Gehoert der Wert zur richtigen Analysepopulation (FAS, Safety, PP)?

Bewertung in `bogen.csv`, Zeile 9: `vollstaendig`, `korrekt`, `statistiktyp_eindeutig`, `begruendung`.

## Fall 10 — NCT01648582 (bmv2:718b4a9599593322)

- Split: `train`
- Zielzeitpunkt: Baseline, 26 Weeks, 52 Weeks | SBP 26 Weeks
- Outcome: Change From Baseline to 26 Weeks and 52 Weeks on Blood Pressure (BP)

**Goldwerte**

| Arm | Feld | Wert |
| --- | --- | ---: |
| intervention | Interventionsarm, Fallzahl | 258 |
| comparator | Kontrollarm, Fallzahl | 253 |

**Druckbeleg aus der Publikation**

  - Arm intervention: Tabelle 2, Zeile 63 — gedruckt `-5.53 (12.037)`
    Zeilenlabel: Systolic Δ
    Tabellenkopf: Variable  ·  Week 26  ·  Week 52  /  Dulaglutide  ·  Glargine  ·  Dulaglutide  ·  Glargine  /  1.5 mg  ·  0.75 mg  ·    ·  1.5 mg  ·  0.75 mg  ·   /  n = 258  ·  n = 257  ·  n = 253  ·  n = 258  ·  n = 257  ·  n = 253  /  Death, n (%)  ·  1 (0.4)  ·  0 (0.0)  ·  0 (0.0)  ·  1 (0.4)  ·  0 (0.0)  ·  0
  - Arm comparator: Tabelle 2, Zeile 63 — gedruckt `-2.22 (12.743)`
    Zeilenlabel: Systolic Δ
    Tabellenkopf: Variable  ·  Week 26  ·  Week 52  /  Dulaglutide  ·  Glargine  ·  Dulaglutide  ·  Glargine  /  1.5 mg  ·  0.75 mg  ·    ·  1.5 mg  ·  0.75 mg  ·   /  n = 258  ·  n = 257  ·  n = 253  ·  n = 258  ·  n = 257  ·  n = 253  /  Death, n (%)  ·  1 (0.4)  ·  0 (0.0)  ·  0 (0.0)  ·  1 (0.4)  ·  0 (0.0)  ·  0

Im Tabellenkopf gedruckte Fallzahlen: n=258, n=257, n=253

**Fragen an die pruefende Person**

1. Steht der Goldwert so in der Publikation? (ja / nein / anderer Wert: ____)
2. Ist der Goldwert vollstaendig — fehlt ein Arm, ein Zeitpunkt, eine Streuung?
3. Ist der Statistiktyp eindeutig (Mittelwert, LS-Mean, Median, SD, SE, KI)?
4. Gehoert der Wert zur richtigen Analysepopulation (FAS, Safety, PP)?

Bewertung in `bogen.csv`, Zeile 10: `vollstaendig`, `korrekt`, `statistiktyp_eindeutig`, `begruendung`.

## Fall 11 — NCT01648582 (bmv2:9134e16d438f6dac)

- Split: `train`
- Zielzeitpunkt: Baseline, 26 Weeks, 52 Weeks | DBP 26 Weeks
- Outcome: Change From Baseline to 26 Weeks and 52 Weeks on Blood Pressure (BP)

**Goldwerte**

| Arm | Feld | Wert |
| --- | --- | ---: |
| intervention | Interventionsarm, Fallzahl | 258 |
| comparator | Kontrollarm, Fallzahl | 253 |

**Druckbeleg aus der Publikation**

  - Arm intervention: Tabelle 2, Zeile 65 — gedruckt `-1.58 (7.842)`
    Zeilenlabel: Diastolic Δ
    Tabellenkopf: Variable  ·  Week 26  ·  Week 52  /  Dulaglutide  ·  Glargine  ·  Dulaglutide  ·  Glargine  /  1.5 mg  ·  0.75 mg  ·    ·  1.5 mg  ·  0.75 mg  ·   /  n = 258  ·  n = 257  ·  n = 253  ·  n = 258  ·  n = 257  ·  n = 253  /  Death, n (%)  ·  1 (0.4)  ·  0 (0.0)  ·  0 (0.0)  ·  1 (0.4)  ·  0 (0.0)  ·  0
  - Arm comparator: Tabelle 2, Zeile 65 — gedruckt `-1.61 (8.417)`
    Zeilenlabel: Diastolic Δ
    Tabellenkopf: Variable  ·  Week 26  ·  Week 52  /  Dulaglutide  ·  Glargine  ·  Dulaglutide  ·  Glargine  /  1.5 mg  ·  0.75 mg  ·    ·  1.5 mg  ·  0.75 mg  ·   /  n = 258  ·  n = 257  ·  n = 253  ·  n = 258  ·  n = 257  ·  n = 253  /  Death, n (%)  ·  1 (0.4)  ·  0 (0.0)  ·  0 (0.0)  ·  1 (0.4)  ·  0 (0.0)  ·  0

Im Tabellenkopf gedruckte Fallzahlen: n=258, n=257, n=253

**Fragen an die pruefende Person**

1. Steht der Goldwert so in der Publikation? (ja / nein / anderer Wert: ____)
2. Ist der Goldwert vollstaendig — fehlt ein Arm, ein Zeitpunkt, eine Streuung?
3. Ist der Statistiktyp eindeutig (Mittelwert, LS-Mean, Median, SD, SE, KI)?
4. Gehoert der Wert zur richtigen Analysepopulation (FAS, Safety, PP)?

Bewertung in `bogen.csv`, Zeile 11: `vollstaendig`, `korrekt`, `statistiktyp_eindeutig`, `begruendung`.

## Fall 12 — NCT01648582 (bmv2:a02dc00860c85cc4)

- Split: `train`
- Zielzeitpunkt: Baseline, 26 Weeks, 52 Weeks | Change From Baseline on Pulse rate at Week 52
- Outcome: Change From Baseline at 26 Weeks and 52 Weeks on Pulse Rate

**Goldwerte**

| Arm | Feld | Wert |
| --- | --- | ---: |
| intervention | Interventionsarm, Fallzahl | 257 |
| comparator | Kontrollarm, Fallzahl | 253 |

**Druckbeleg aus der Publikation**

  - Arm intervention: Tabelle 2, Zeile 67 — gedruckt `3.18 (8.917)`
    Zeilenlabel: Pulse rate Δ
    Tabellenkopf: Variable  ·  Week 26  ·  Week 52  /  Dulaglutide  ·  Glargine  ·  Dulaglutide  ·  Glargine  /  1.5 mg  ·  0.75 mg  ·    ·  1.5 mg  ·  0.75 mg  ·   /  n = 258  ·  n = 257  ·  n = 253  ·  n = 258  ·  n = 257  ·  n = 253  /  Death, n (%)  ·  1 (0.4)  ·  0 (0.0)  ·  0 (0.0)  ·  1 (0.4)  ·  0 (0.0)  ·  0
  - Arm comparator: Tabelle 2, Zeile 67 — gedruckt `0.07 (8.205)`
    Zeilenlabel: Pulse rate Δ
    Tabellenkopf: Variable  ·  Week 26  ·  Week 52  /  Dulaglutide  ·  Glargine  ·  Dulaglutide  ·  Glargine  /  1.5 mg  ·  0.75 mg  ·    ·  1.5 mg  ·  0.75 mg  ·   /  n = 258  ·  n = 257  ·  n = 253  ·  n = 258  ·  n = 257  ·  n = 253  /  Death, n (%)  ·  1 (0.4)  ·  0 (0.0)  ·  0 (0.0)  ·  1 (0.4)  ·  0 (0.0)  ·  0

Im Tabellenkopf gedruckte Fallzahlen: n=258, n=257, n=253

**Fragen an die pruefende Person**

1. Steht der Goldwert so in der Publikation? (ja / nein / anderer Wert: ____)
2. Ist der Goldwert vollstaendig — fehlt ein Arm, ein Zeitpunkt, eine Streuung?
3. Ist der Statistiktyp eindeutig (Mittelwert, LS-Mean, Median, SD, SE, KI)?
4. Gehoert der Wert zur richtigen Analysepopulation (FAS, Safety, PP)?

Bewertung in `bogen.csv`, Zeile 12: `vollstaendig`, `korrekt`, `statistiktyp_eindeutig`, `begruendung`.

## Fall 13 — NCT01648582 (bmv2:bb871190a30ab8e2)

- Split: `train`
- Zielzeitpunkt: Baseline, 26 Weeks, 52 Weeks | Change From Baseline on Pulse rate at Week 52
- Outcome: Change From Baseline at 26 Weeks and 52 Weeks on Pulse Rate

**Goldwerte**

| Arm | Feld | Wert |
| --- | --- | ---: |
| intervention | Interventionsarm, Fallzahl | 258 |
| comparator | Kontrollarm, Fallzahl | 253 |

**Druckbeleg aus der Publikation**

  - Arm intervention: Tabelle 2, Zeile 67 — gedruckt `4.18 (8.336)`
    Zeilenlabel: Pulse rate Δ
    Tabellenkopf: Variable  ·  Week 26  ·  Week 52  /  Dulaglutide  ·  Glargine  ·  Dulaglutide  ·  Glargine  /  1.5 mg  ·  0.75 mg  ·    ·  1.5 mg  ·  0.75 mg  ·   /  n = 258  ·  n = 257  ·  n = 253  ·  n = 258  ·  n = 257  ·  n = 253  /  Death, n (%)  ·  1 (0.4)  ·  0 (0.0)  ·  0 (0.0)  ·  1 (0.4)  ·  0 (0.0)  ·  0
  - Arm comparator: Tabelle 2, Zeile 67 — gedruckt `0.07 (8.205)`
    Zeilenlabel: Pulse rate Δ
    Tabellenkopf: Variable  ·  Week 26  ·  Week 52  /  Dulaglutide  ·  Glargine  ·  Dulaglutide  ·  Glargine  /  1.5 mg  ·  0.75 mg  ·    ·  1.5 mg  ·  0.75 mg  ·   /  n = 258  ·  n = 257  ·  n = 253  ·  n = 258  ·  n = 257  ·  n = 253  /  Death, n (%)  ·  1 (0.4)  ·  0 (0.0)  ·  0 (0.0)  ·  1 (0.4)  ·  0 (0.0)  ·  0

Im Tabellenkopf gedruckte Fallzahlen: n=258, n=257, n=253

**Fragen an die pruefende Person**

1. Steht der Goldwert so in der Publikation? (ja / nein / anderer Wert: ____)
2. Ist der Goldwert vollstaendig — fehlt ein Arm, ein Zeitpunkt, eine Streuung?
3. Ist der Statistiktyp eindeutig (Mittelwert, LS-Mean, Median, SD, SE, KI)?
4. Gehoert der Wert zur richtigen Analysepopulation (FAS, Safety, PP)?

Bewertung in `bogen.csv`, Zeile 13: `vollstaendig`, `korrekt`, `statistiktyp_eindeutig`, `begruendung`.

## Fall 14 — NCT01648582 (bmv2:e1203dba3eb468bc)

- Split: `train`
- Zielzeitpunkt: Baseline, 26 Weeks, 52 Weeks | SBP 26 Weeks
- Outcome: Change From Baseline to 26 Weeks and 52 Weeks on Blood Pressure (BP)

**Goldwerte**

| Arm | Feld | Wert |
| --- | --- | ---: |
| intervention | Interventionsarm, Fallzahl | 257 |
| comparator | Kontrollarm, Fallzahl | 253 |

**Druckbeleg aus der Publikation**

  - Arm intervention: Tabelle 2, Zeile 63 — gedruckt `-2.77 (11.920)`
    Zeilenlabel: Systolic Δ
    Tabellenkopf: Variable  ·  Week 26  ·  Week 52  /  Dulaglutide  ·  Glargine  ·  Dulaglutide  ·  Glargine  /  1.5 mg  ·  0.75 mg  ·    ·  1.5 mg  ·  0.75 mg  ·   /  n = 258  ·  n = 257  ·  n = 253  ·  n = 258  ·  n = 257  ·  n = 253  /  Death, n (%)  ·  1 (0.4)  ·  0 (0.0)  ·  0 (0.0)  ·  1 (0.4)  ·  0 (0.0)  ·  0
  - Arm comparator: Tabelle 2, Zeile 63 — gedruckt `-2.22 (12.743)`
    Zeilenlabel: Systolic Δ
    Tabellenkopf: Variable  ·  Week 26  ·  Week 52  /  Dulaglutide  ·  Glargine  ·  Dulaglutide  ·  Glargine  /  1.5 mg  ·  0.75 mg  ·    ·  1.5 mg  ·  0.75 mg  ·   /  n = 258  ·  n = 257  ·  n = 253  ·  n = 258  ·  n = 257  ·  n = 253  /  Death, n (%)  ·  1 (0.4)  ·  0 (0.0)  ·  0 (0.0)  ·  1 (0.4)  ·  0 (0.0)  ·  0

Im Tabellenkopf gedruckte Fallzahlen: n=258, n=257, n=253

**Fragen an die pruefende Person**

1. Steht der Goldwert so in der Publikation? (ja / nein / anderer Wert: ____)
2. Ist der Goldwert vollstaendig — fehlt ein Arm, ein Zeitpunkt, eine Streuung?
3. Ist der Statistiktyp eindeutig (Mittelwert, LS-Mean, Median, SD, SE, KI)?
4. Gehoert der Wert zur richtigen Analysepopulation (FAS, Safety, PP)?

Bewertung in `bogen.csv`, Zeile 14: `vollstaendig`, `korrekt`, `statistiktyp_eindeutig`, `begruendung`.

## Fall 15 — NCT01648582 (bmv2:f5f69359e27fde69)

- Split: `train`
- Zielzeitpunkt: Baseline, 26 Weeks, 52 Weeks | DBP 52 Weeks
- Outcome: Change From Baseline to 26 Weeks and 52 Weeks on Blood Pressure (BP)

**Goldwerte**

| Arm | Feld | Wert |
| --- | --- | ---: |
| intervention | Interventionsarm, Fallzahl | 257 |
| comparator | Kontrollarm, Fallzahl | 253 |

**Druckbeleg aus der Publikation**

  - Arm intervention: Tabelle 2, Zeile 65 — gedruckt `0.44 (7.582)`
    Zeilenlabel: Diastolic Δ
    Tabellenkopf: Variable  ·  Week 26  ·  Week 52  /  Dulaglutide  ·  Glargine  ·  Dulaglutide  ·  Glargine  /  1.5 mg  ·  0.75 mg  ·    ·  1.5 mg  ·  0.75 mg  ·   /  n = 258  ·  n = 257  ·  n = 253  ·  n = 258  ·  n = 257  ·  n = 253  /  Death, n (%)  ·  1 (0.4)  ·  0 (0.0)  ·  0 (0.0)  ·  1 (0.4)  ·  0 (0.0)  ·  0
  - Arm comparator: Tabelle 2, Zeile 65 — gedruckt `-1.13 (8.810)`
    Zeilenlabel: Diastolic Δ
    Tabellenkopf: Variable  ·  Week 26  ·  Week 52  /  Dulaglutide  ·  Glargine  ·  Dulaglutide  ·  Glargine  /  1.5 mg  ·  0.75 mg  ·    ·  1.5 mg  ·  0.75 mg  ·   /  n = 258  ·  n = 257  ·  n = 253  ·  n = 258  ·  n = 257  ·  n = 253  /  Death, n (%)  ·  1 (0.4)  ·  0 (0.0)  ·  0 (0.0)  ·  1 (0.4)  ·  0 (0.0)  ·  0

Im Tabellenkopf gedruckte Fallzahlen: n=258, n=257, n=253

**Fragen an die pruefende Person**

1. Steht der Goldwert so in der Publikation? (ja / nein / anderer Wert: ____)
2. Ist der Goldwert vollstaendig — fehlt ein Arm, ein Zeitpunkt, eine Streuung?
3. Ist der Statistiktyp eindeutig (Mittelwert, LS-Mean, Median, SD, SE, KI)?
4. Gehoert der Wert zur richtigen Analysepopulation (FAS, Safety, PP)?

Bewertung in `bogen.csv`, Zeile 15: `vollstaendig`, `korrekt`, `statistiktyp_eindeutig`, `begruendung`.

## Fall 16 — NCT01855919 (bmv2:0e3875453af159ff)

- Split: `train`
- Zielzeitpunkt: Baseline, Week 14 | Sleep
- Outcome: Change From Baseline in BPI Pain Severity Items (BPI-S) and Interference Items (BPI-I) Scores to Week 14

**Goldwerte**

| Arm | Feld | Wert |
| --- | --- | ---: |
| intervention | Interventionsarm, Fallzahl | 230 |
| comparator | Kontrollarm, Fallzahl | 226 |

**Druckbeleg aus der Publikation**

  - Arm intervention: Tabelle 2, Zeile 33 — gedruckt `-1.41 ± 0.11 (209)`
    Zeilenlabel: Sleep
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 209
    gedruckte Streuung: 0.11
  - Arm comparator: Tabelle 2, Zeile 33 — gedruckt `-1.40 ± 0.11 (200)`
    Zeilenlabel: Sleep
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 200
    gedruckte Streuung: 0.11

**Fragen an die pruefende Person**

1. Steht der Goldwert so in der Publikation? (ja / nein / anderer Wert: ____)
2. Ist der Goldwert vollstaendig — fehlt ein Arm, ein Zeitpunkt, eine Streuung?
3. Ist der Statistiktyp eindeutig (Mittelwert, LS-Mean, Median, SD, SE, KI)?
4. Gehoert der Wert zur richtigen Analysepopulation (FAS, Safety, PP)?

Bewertung in `bogen.csv`, Zeile 16: `vollstaendig`, `korrekt`, `statistiktyp_eindeutig`, `begruendung`.

## Fall 17 — NCT01855919 (bmv2:199b4a50d1c5b4ad)

- Split: `train`
- Zielzeitpunkt: Baseline, Week 14 | Mental Health
- Outcome: Change From Baseline in 36-Item Short-Form Health Survey (SF-36) to Week 14

**Goldwerte**

| Arm | Feld | Wert |
| --- | --- | ---: |
| intervention | Interventionsarm, Fallzahl | 230 |
| comparator | Kontrollarm, Fallzahl | 226 |

**Druckbeleg aus der Publikation**

  - Arm intervention: Tabelle 2, Zeile 48 — gedruckt `5.63 ± 0.81 (230)`
    Zeilenlabel: Mental health
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 230
    gedruckte Streuung: 0.81
  - Arm comparator: Tabelle 2, Zeile 24 — gedruckt `-2.42 ± 0.12 (209)`
    Zeilenlabel: Right now pain, MMRM
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 209
    gedruckte Streuung: 0.12
  - Arm comparator: Tabelle 2, Zeile 33 — gedruckt `2.65 ± 2.42 (226)`
    Zeilenlabel: Sleep
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 226
    gedruckte Streuung: 2.42
  - Arm comparator: Tabelle 2, Zeile 48 — gedruckt `2.42 ± 0.82 (226)`
    Zeilenlabel: Mental health
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 226
    gedruckte Streuung: 0.82

**Fragen an die pruefende Person**

1. Steht der Goldwert so in der Publikation? (ja / nein / anderer Wert: ____)
2. Ist der Goldwert vollstaendig — fehlt ein Arm, ein Zeitpunkt, eine Streuung?
3. Ist der Statistiktyp eindeutig (Mittelwert, LS-Mean, Median, SD, SE, KI)?
4. Gehoert der Wert zur richtigen Analysepopulation (FAS, Safety, PP)?

Bewertung in `bogen.csv`, Zeile 17: `vollstaendig`, `korrekt`, `statistiktyp_eindeutig`, `begruendung`.

## Fall 18 — NCT01855919 (bmv2:2a7880cca65eb681)

- Split: `train`
- Zielzeitpunkt: Baseline, Week 14 | Vitality
- Outcome: Change From Baseline in 36-Item Short-Form Health Survey (SF-36) to Week 14

**Goldwerte**

| Arm | Feld | Wert |
| --- | --- | ---: |
| intervention | Interventionsarm, Fallzahl | 230 |
| comparator | Kontrollarm, Fallzahl | 226 |

**Druckbeleg aus der Publikation**

  - Arm intervention: Tabelle 2, Zeile 45 — gedruckt `5.56 ± 0.97 (230)`
    Zeilenlabel: Vitality
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 230
    gedruckte Streuung: 0.97
  - Arm comparator: Tabelle 2, Zeile 45 — gedruckt `4.41 ± 0.97 (226)`
    Zeilenlabel: Vitality
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 226
    gedruckte Streuung: 0.97

**Fragen an die pruefende Person**

1. Steht der Goldwert so in der Publikation? (ja / nein / anderer Wert: ____)
2. Ist der Goldwert vollstaendig — fehlt ein Arm, ein Zeitpunkt, eine Streuung?
3. Ist der Statistiktyp eindeutig (Mittelwert, LS-Mean, Median, SD, SE, KI)?
4. Gehoert der Wert zur richtigen Analysepopulation (FAS, Safety, PP)?

Bewertung in `bogen.csv`, Zeile 18: `vollstaendig`, `korrekt`, `statistiktyp_eindeutig`, `begruendung`.

## Fall 19 — NCT01855919 (bmv2:3c7bbcb5a031db27)

- Split: `train`
- Zielzeitpunkt: Baseline, Week 14 | Average Pain
- Outcome: Change From Baseline in Weekly Mean of 24 Hour Average Pain and Worst Daily Pain Severity Scores to Week 14

**Goldwerte**

| Arm | Feld | Wert |
| --- | --- | ---: |
| intervention | Interventionsarm, Fallzahl | 230 |
| comparator | Kontrollarm, Fallzahl | 226 |

**Druckbeleg aus der Publikation**

  - Arm intervention: Tabelle 2, Zeile 25 — gedruckt `-2.15 ± 0.10 (210)`
    Zeilenlabel: Diary (24-h average pain), MMRM
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 210
    gedruckte Streuung: 0.10
  - Arm intervention: Tabelle 2, Zeile 29 — gedruckt `-2.15 ± 0.11 (209)`
    Zeilenlabel: Mood
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 209
    gedruckte Streuung: 0.11
  - Arm comparator: Tabelle 2, Zeile 25 — gedruckt `-1.73 ± 0.11 (202)`
    Zeilenlabel: Diary (24-h average pain), MMRM
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 202
    gedruckte Streuung: 0.11

**Fragen an die pruefende Person**

1. Steht der Goldwert so in der Publikation? (ja / nein / anderer Wert: ____)
2. Ist der Goldwert vollstaendig — fehlt ein Arm, ein Zeitpunkt, eine Streuung?
3. Ist der Statistiktyp eindeutig (Mittelwert, LS-Mean, Median, SD, SE, KI)?
4. Gehoert der Wert zur richtigen Analysepopulation (FAS, Safety, PP)?

Bewertung in `bogen.csv`, Zeile 19: `vollstaendig`, `korrekt`, `statistiktyp_eindeutig`, `begruendung`.

## Fall 20 — NCT01855919 (bmv2:3f7ea88798422fe8)

- Split: `train`
- Zielzeitpunkt: Baseline, Week 14 | Role (Emotional)
- Outcome: Change From Baseline in 36-Item Short-Form Health Survey (SF-36) to Week 14

**Goldwerte**

| Arm | Feld | Wert |
| --- | --- | ---: |
| intervention | Interventionsarm, Fallzahl | 230 |
| comparator | Kontrollarm, Fallzahl | 226 |

**Druckbeleg aus der Publikation**

  - Arm intervention: Tabelle 2, Zeile 47 — gedruckt `5.78 ± 1.13 (230)`
    Zeilenlabel: Role-emotional
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 230
    gedruckte Streuung: 1.13
  - Arm comparator: Tabelle 2, Zeile 47 — gedruckt `6.18 ± 1.14 (226)`
    Zeilenlabel: Role-emotional
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 226
    gedruckte Streuung: 1.14

**Fragen an die pruefende Person**

1. Steht der Goldwert so in der Publikation? (ja / nein / anderer Wert: ____)
2. Ist der Goldwert vollstaendig — fehlt ein Arm, ein Zeitpunkt, eine Streuung?
3. Ist der Statistiktyp eindeutig (Mittelwert, LS-Mean, Median, SD, SE, KI)?
4. Gehoert der Wert zur richtigen Analysepopulation (FAS, Safety, PP)?

Bewertung in `bogen.csv`, Zeile 20: `vollstaendig`, `korrekt`, `statistiktyp_eindeutig`, `begruendung`.

## Fall 21 — NCT01855919 (bmv2:430d5fa7f9568ad3)

- Split: `train`
- Zielzeitpunkt: Baseline, Week 14 | General Health
- Outcome: Change From Baseline in 36-Item Short-Form Health Survey (SF-36) to Week 14

**Goldwerte**

| Arm | Feld | Wert |
| --- | --- | ---: |
| intervention | Interventionsarm, Fallzahl | 230 |
| comparator | Kontrollarm, Fallzahl | 226 |

**Druckbeleg aus der Publikation**

  - Arm intervention: Tabelle 2, Zeile 44 — gedruckt `6.72 ± 0.85 (230)`
    Zeilenlabel: General health
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 230
    gedruckte Streuung: 0.85
  - Arm comparator: Tabelle 2, Zeile 44 — gedruckt `3.78 ± 0.86 (226)`
    Zeilenlabel: General health
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 226
    gedruckte Streuung: 0.86

**Fragen an die pruefende Person**

1. Steht der Goldwert so in der Publikation? (ja / nein / anderer Wert: ____)
2. Ist der Goldwert vollstaendig — fehlt ein Arm, ein Zeitpunkt, eine Streuung?
3. Ist der Statistiktyp eindeutig (Mittelwert, LS-Mean, Median, SD, SE, KI)?
4. Gehoert der Wert zur richtigen Analysepopulation (FAS, Safety, PP)?

Bewertung in `bogen.csv`, Zeile 21: `vollstaendig`, `korrekt`, `statistiktyp_eindeutig`, `begruendung`.

## Fall 22 — NCT01855919 (bmv2:5770c34bd8c3e745)

- Split: `train`
- Zielzeitpunkt: Baseline, Week 14 | Worst Pain
- Outcome: Change From Baseline in Weekly Mean of 24 Hour Average Pain and Worst Daily Pain Severity Scores to Week 14

**Goldwerte**

| Arm | Feld | Wert |
| --- | --- | ---: |
| intervention | Interventionsarm, Fallzahl | 230 |
| comparator | Kontrollarm, Fallzahl | 226 |

**Druckbeleg aus der Publikation**

  - Arm intervention: Tabelle 2, Zeile 26 — gedruckt `-2.25 ± 0.12 (210)`
    Zeilenlabel: Diary (worst pain), MMRM
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 210
    gedruckte Streuung: 0.12
  - Arm comparator: Tabelle 2, Zeile 26 — gedruckt `-1.91 ± 0.12 (202)`
    Zeilenlabel: Diary (worst pain), MMRM
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 202
    gedruckte Streuung: 0.12

**Fragen an die pruefende Person**

1. Steht der Goldwert so in der Publikation? (ja / nein / anderer Wert: ____)
2. Ist der Goldwert vollstaendig — fehlt ein Arm, ein Zeitpunkt, eine Streuung?
3. Ist der Statistiktyp eindeutig (Mittelwert, LS-Mean, Median, SD, SE, KI)?
4. Gehoert der Wert zur richtigen Analysepopulation (FAS, Safety, PP)?

Bewertung in `bogen.csv`, Zeile 22: `vollstaendig`, `korrekt`, `statistiktyp_eindeutig`, `begruendung`.

## Fall 23 — NCT01855919 (bmv2:5aa94f6ede9c5218)

- Split: `train`
- Zielzeitpunkt: Week 14
- Outcome: Patient Global Impression of Improvement (PGI-I) at Week 14

**Goldwerte**

| Arm | Feld | Wert |
| --- | --- | ---: |
| intervention | Interventionsarm, Fallzahl | 230 |
| comparator | Kontrollarm, Fallzahl | 226 |

**Druckbeleg aus der Publikation**

  - Arm intervention: Tabelle 2, Zeile 28 — gedruckt `-2.46 ± 0.13 (209)`
    Zeilenlabel: Activity
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 209
    gedruckte Streuung: 0.13
  - Arm intervention: Tabelle 2, Zeile 37 — gedruckt `2.46 ± 0.07 (209)*`
    Zeilenlabel: PGI improvement, MMRM
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 209
    gedruckte Streuung: 0.07
  - Arm comparator: Tabelle 2, Zeile 37 — gedruckt `2.76 ± 0.07 (200)*`
    Zeilenlabel: PGI improvement, MMRM
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 200
    gedruckte Streuung: 0.07

**Fragen an die pruefende Person**

1. Steht der Goldwert so in der Publikation? (ja / nein / anderer Wert: ____)
2. Ist der Goldwert vollstaendig — fehlt ein Arm, ein Zeitpunkt, eine Streuung?
3. Ist der Statistiktyp eindeutig (Mittelwert, LS-Mean, Median, SD, SE, KI)?
4. Gehoert der Wert zur richtigen Analysepopulation (FAS, Safety, PP)?

Bewertung in `bogen.csv`, Zeile 23: `vollstaendig`, `korrekt`, `statistiktyp_eindeutig`, `begruendung`.

## Fall 24 — NCT01855919 (bmv2:5c541f799d9a448d)

- Split: `train`
- Zielzeitpunkt: Baseline, Week 14 | Impairment at work (n=136, 140)
- Outcome: Change From Baseline in Work Productivity and Activity Impairment (WPAI) Instrument to Week 14

**Goldwerte**

| Arm | Feld | Wert |
| --- | --- | ---: |
| intervention | Interventionsarm, Fallzahl | 230 |
| comparator | Kontrollarm, Fallzahl | 226 |

**Druckbeleg aus der Publikation**

  - Arm intervention: Tabelle 2, Zeile 51 — gedruckt `-0.13 ± 0.02 (140)`
    Zeilenlabel: Impairment at work
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 140
    gedruckte Streuung: 0.02
  - Arm intervention: Tabelle 2, Zeile 52 — gedruckt `-0.13 ± 0.02 (140)`
    Zeilenlabel: Work productivity loss
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 140
    gedruckte Streuung: 0.02
  - Arm comparator: Tabelle 2, Zeile 51 — gedruckt `-0.09 ± 0.02 (143)`
    Zeilenlabel: Impairment at work
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 143
    gedruckte Streuung: 0.02
  - Arm comparator: Tabelle 2, Zeile 52 — gedruckt `-0.09 ± 0.02 (143)`
    Zeilenlabel: Work productivity loss
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 143
    gedruckte Streuung: 0.02

**Fragen an die pruefende Person**

1. Steht der Goldwert so in der Publikation? (ja / nein / anderer Wert: ____)
2. Ist der Goldwert vollstaendig — fehlt ein Arm, ein Zeitpunkt, eine Streuung?
3. Ist der Statistiktyp eindeutig (Mittelwert, LS-Mean, Median, SD, SE, KI)?
4. Gehoert der Wert zur richtigen Analysepopulation (FAS, Safety, PP)?

Bewertung in `bogen.csv`, Zeile 24: `vollstaendig`, `korrekt`, `statistiktyp_eindeutig`, `begruendung`.

## Fall 25 — NCT01855919 (bmv2:740f0e90010a2851)

- Split: `train`
- Zielzeitpunkt: Baseline, Week 14 | Social Functioning
- Outcome: Change From Baseline in 36-Item Short-Form Health Survey (SF-36) to Week 14

**Goldwerte**

| Arm | Feld | Wert |
| --- | --- | ---: |
| intervention | Interventionsarm, Fallzahl | 230 |
| comparator | Kontrollarm, Fallzahl | 226 |

**Druckbeleg aus der Publikation**

  - Arm intervention: Tabelle 2, Zeile 46 — gedruckt `6.40 ± 1.00 (230)`
    Zeilenlabel: Social functioning
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 230
    gedruckte Streuung: 1.00
  - Arm intervention: Tabelle 4, Zeile 67 — gedruckt `15 (6.4)`
    Zeilenlabel: Dizziness
    Tabellenkopf:  ·  Placebo n = 224  ·  Duloxetine n = 234  ·  P  /  Constipation  ·  5 (2.2)  ·  25 (10.7)  ·  0.0002*  /  Nausea  ·  6 (2.7)  ·  21 (9.0)  ·  0.0049*  /  Dry mouth  ·  0 (0.0)  ·  14 (6.0)  ·  0.0001*  /  Nasopharyngitis  ·  39 (17.4)  ·  26 (11.1)  ·  0.0610  /  Contusion  ·  7 (3.1)  ·  16 (6.8)
  - Arm comparator: Tabelle 2, Zeile 38 — gedruckt `7.77 ± 4.77 (226)`
    Zeilenlabel: RDQ-24, LOCF
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 226
    gedruckte Streuung: 4.77
  - Arm comparator: Tabelle 2, Zeile 46 — gedruckt `4.77 ± 1.01 (226)`
    Zeilenlabel: Social functioning
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 226
    gedruckte Streuung: 1.01

Im Tabellenkopf gedruckte Fallzahlen: n=224, n=234

**Fragen an die pruefende Person**

1. Steht der Goldwert so in der Publikation? (ja / nein / anderer Wert: ____)
2. Ist der Goldwert vollstaendig — fehlt ein Arm, ein Zeitpunkt, eine Streuung?
3. Ist der Statistiktyp eindeutig (Mittelwert, LS-Mean, Median, SD, SE, KI)?
4. Gehoert der Wert zur richtigen Analysepopulation (FAS, Safety, PP)?

Bewertung in `bogen.csv`, Zeile 25: `vollstaendig`, `korrekt`, `statistiktyp_eindeutig`, `begruendung`.

## Fall 26 — NCT01855919 (bmv2:7ebeb160caa1c976)

- Split: `train`
- Zielzeitpunkt: Baseline, Week 14 | Least Pain
- Outcome: Change From Baseline in BPI Pain Severity Items (BPI-S) and Interference Items (BPI-I) Scores to Week 14

**Goldwerte**

| Arm | Feld | Wert |
| --- | --- | ---: |
| intervention | Interventionsarm, Fallzahl | 230 |
| comparator | Kontrollarm, Fallzahl | 226 |

**Druckbeleg aus der Publikation**

  - Arm intervention: Tabelle 2, Zeile 23 — gedruckt `-1.69 ± 0.10 (209)`
    Zeilenlabel: Least pain, MMRM
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 209
    gedruckte Streuung: 0.10
  - Arm comparator: Tabelle 2, Zeile 23 — gedruckt `-1.19 ± 0.11 (200)`
    Zeilenlabel: Least pain, MMRM
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 200
    gedruckte Streuung: 0.11

**Fragen an die pruefende Person**

1. Steht der Goldwert so in der Publikation? (ja / nein / anderer Wert: ____)
2. Ist der Goldwert vollstaendig — fehlt ein Arm, ein Zeitpunkt, eine Streuung?
3. Ist der Statistiktyp eindeutig (Mittelwert, LS-Mean, Median, SD, SE, KI)?
4. Gehoert der Wert zur richtigen Analysepopulation (FAS, Safety, PP)?

Bewertung in `bogen.csv`, Zeile 26: `vollstaendig`, `korrekt`, `statistiktyp_eindeutig`, `begruendung`.

## Fall 27 — NCT01855919 (bmv2:836f892be73e6513)

- Split: `train`
- Zielzeitpunkt: Baseline, Week 14
- Outcome: Change From Baseline to Week 14 in Brief Pain Inventory (BPI) 24-Hour Average Pain Severity Item

**Goldwerte**

| Arm | Feld | Wert |
| --- | --- | ---: |
| intervention | Interventionsarm, Fallzahl | 230 |
| comparator | Kontrollarm, Fallzahl | 226 |

**Druckbeleg aus der Publikation**

  - Arm intervention: Tabelle 2, Zeile 17 — gedruckt `-2.43 ± 0.11 (209)`
    Zeilenlabel: MMRM
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)
    gedrucktes n: 209
    gedruckte Streuung: 0.11
  - Arm comparator: Tabelle 2, Zeile 17 — gedruckt `-1.96 ± 0.11 (200)`
    Zeilenlabel: MMRM
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)
    gedrucktes n: 200
    gedruckte Streuung: 0.11

**Fragen an die pruefende Person**

1. Steht der Goldwert so in der Publikation? (ja / nein / anderer Wert: ____)
2. Ist der Goldwert vollstaendig — fehlt ein Arm, ein Zeitpunkt, eine Streuung?
3. Ist der Statistiktyp eindeutig (Mittelwert, LS-Mean, Median, SD, SE, KI)?
4. Gehoert der Wert zur richtigen Analysepopulation (FAS, Safety, PP)?

Bewertung in `bogen.csv`, Zeile 27: `vollstaendig`, `korrekt`, `statistiktyp_eindeutig`, `begruendung`.

## Fall 28 — NCT01855919 (bmv2:83c6f356dc628902)

- Split: `train`
- Zielzeitpunkt: Baseline, Week 14 | Work activity impairment (n=230, 226)
- Outcome: Change From Baseline in Work Productivity and Activity Impairment (WPAI) Instrument to Week 14

**Goldwerte**

| Arm | Feld | Wert |
| --- | --- | ---: |
| intervention | Interventionsarm, Fallzahl | 230 |
| comparator | Kontrollarm, Fallzahl | 226 |

**Druckbeleg aus der Publikation**

  - Arm intervention: Tabelle 2, Zeile 53 — gedruckt `-0.14 ± 0.01 (230)`
    Zeilenlabel: Work activity impairment
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 230
    gedruckte Streuung: 0.01
  - Arm comparator: Tabelle 2, Zeile 53 — gedruckt `-0.12 ± 0.01 (226)`
    Zeilenlabel: Work activity impairment
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 226
    gedruckte Streuung: 0.01

**Fragen an die pruefende Person**

1. Steht der Goldwert so in der Publikation? (ja / nein / anderer Wert: ____)
2. Ist der Goldwert vollstaendig — fehlt ein Arm, ein Zeitpunkt, eine Streuung?
3. Ist der Statistiktyp eindeutig (Mittelwert, LS-Mean, Median, SD, SE, KI)?
4. Gehoert der Wert zur richtigen Analysepopulation (FAS, Safety, PP)?

Bewertung in `bogen.csv`, Zeile 28: `vollstaendig`, `korrekt`, `statistiktyp_eindeutig`, `begruendung`.

## Fall 29 — NCT01855919 (bmv2:a7fa54f63c9cc436)

- Split: `train`
- Zielzeitpunkt: Baseline, Week 14 | Physical Functioning
- Outcome: Change From Baseline in 36-Item Short-Form Health Survey (SF-36) to Week 14

**Goldwerte**

| Arm | Feld | Wert |
| --- | --- | ---: |
| intervention | Interventionsarm, Fallzahl | 230 |
| comparator | Kontrollarm, Fallzahl | 226 |

**Druckbeleg aus der Publikation**

  - Arm intervention: Tabelle 2, Zeile 41 — gedruckt `8.47 ± 0.79 (230)`
    Zeilenlabel: Physical functioning
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 230
    gedruckte Streuung: 0.79
  - Arm comparator: Tabelle 2, Zeile 41 — gedruckt `7.20 ± 0.80 (226)`
    Zeilenlabel: Physical functioning
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 226
    gedruckte Streuung: 0.80

**Fragen an die pruefende Person**

1. Steht der Goldwert so in der Publikation? (ja / nein / anderer Wert: ____)
2. Ist der Goldwert vollstaendig — fehlt ein Arm, ein Zeitpunkt, eine Streuung?
3. Ist der Statistiktyp eindeutig (Mittelwert, LS-Mean, Median, SD, SE, KI)?
4. Gehoert der Wert zur richtigen Analysepopulation (FAS, Safety, PP)?

Bewertung in `bogen.csv`, Zeile 29: `vollstaendig`, `korrekt`, `statistiktyp_eindeutig`, `begruendung`.

## Fall 30 — NCT01855919 (bmv2:b1c9a7fe776bab55)

- Split: `train`
- Zielzeitpunkt: Baseline, Week 14 | Role (Physical)
- Outcome: Change From Baseline in 36-Item Short-Form Health Survey (SF-36) to Week 14

**Goldwerte**

| Arm | Feld | Wert |
| --- | --- | ---: |
| intervention | Interventionsarm, Fallzahl | 230 |
| comparator | Kontrollarm, Fallzahl | 226 |

**Druckbeleg aus der Publikation**

  - Arm intervention: Tabelle 2, Zeile 42 — gedruckt `10.58 ± 1.15 (230)`
    Zeilenlabel: Role-Physical
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 230
    gedruckte Streuung: 1.15
  - Arm comparator: Tabelle 1, Zeile 11 — gedruckt `BPI average pain (0-10)`
    Zeilenlabel: BPI average pain (0-10)
    Tabellenkopf:  ·  Placebo (n = 226)  ·  Duloxetine (n = 230)  ·  P*  /  Age, years  ·  57.8 ± 13.7  ·  60.0 ± 13.2  ·  0.0745  /  Male  ·  104 (46.0)  ·  115 (50.0)  ·  0.4007  /  Female  ·  122 (54.0)  ·  115 (50.0)  /  Weight, kg  ·  63.15 ± 13.42  ·  63.56 ± 12.75  ·  0.7377  /  Height, cm  ·  159.81 ± 9.23  ·
  - Arm comparator: Tabelle 2, Zeile 42 — gedruckt `10.00 ± 1.16 (226)`
    Zeilenlabel: Role-Physical
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 226
    gedruckte Streuung: 1.16

Im Tabellenkopf gedruckte Fallzahlen: n=226, n=230

**Fragen an die pruefende Person**

1. Steht der Goldwert so in der Publikation? (ja / nein / anderer Wert: ____)
2. Ist der Goldwert vollstaendig — fehlt ein Arm, ein Zeitpunkt, eine Streuung?
3. Ist der Statistiktyp eindeutig (Mittelwert, LS-Mean, Median, SD, SE, KI)?
4. Gehoert der Wert zur richtigen Analysepopulation (FAS, Safety, PP)?

Bewertung in `bogen.csv`, Zeile 30: `vollstaendig`, `korrekt`, `statistiktyp_eindeutig`, `begruendung`.

## Fall 31 — NCT01855919 (bmv2:c7d5f013c2cc0e1f)

- Split: `train`
- Zielzeitpunkt: Baseline, Week 14
- Outcome: Change From Baseline in Clinical Global Impression of Severity (CGI-Severity) to Week 14

**Goldwerte**

| Arm | Feld | Wert |
| --- | --- | ---: |
| intervention | Interventionsarm, Fallzahl | 230 |
| comparator | Kontrollarm, Fallzahl | 226 |

**Druckbeleg aus der Publikation**

  - Arm intervention: Tabelle 2, Zeile 36 — gedruckt `-1.46 ± 0.06 (209)`
    Zeilenlabel: CGI severity, MMRM
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 209
    gedruckte Streuung: 0.06
  - Arm comparator: Tabelle 2, Zeile 36 — gedruckt `-1.17 ± 0.06 (200)`
    Zeilenlabel: CGI severity, MMRM
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 200
    gedruckte Streuung: 0.06

**Fragen an die pruefende Person**

1. Steht der Goldwert so in der Publikation? (ja / nein / anderer Wert: ____)
2. Ist der Goldwert vollstaendig — fehlt ein Arm, ein Zeitpunkt, eine Streuung?
3. Ist der Statistiktyp eindeutig (Mittelwert, LS-Mean, Median, SD, SE, KI)?
4. Gehoert der Wert zur richtigen Analysepopulation (FAS, Safety, PP)?

Bewertung in `bogen.csv`, Zeile 31: `vollstaendig`, `korrekt`, `statistiktyp_eindeutig`, `begruendung`.

## Fall 32 — NCT01855919 (bmv2:ccbdbc59a1453963)

- Split: `train`
- Zielzeitpunkt: Baseline, Week 14 | Current Pain
- Outcome: Change From Baseline in BPI Pain Severity Items (BPI-S) and Interference Items (BPI-I) Scores to Week 14

**Goldwerte**

| Arm | Feld | Wert |
| --- | --- | ---: |
| intervention | Interventionsarm, Fallzahl | 230 |
| comparator | Kontrollarm, Fallzahl | 226 |

**Druckbeleg aus der Publikation**

  - Arm intervention: Tabelle 2, Zeile 24 — gedruckt `-2.42 ± 0.12 (209)`
    Zeilenlabel: Right now pain, MMRM
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 209
    gedruckte Streuung: 0.12
  - Arm comparator: Tabelle 2, Zeile 24 — gedruckt `-2.03 ± 0.12 (200)`
    Zeilenlabel: Right now pain, MMRM
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 200
    gedruckte Streuung: 0.12

**Fragen an die pruefende Person**

1. Steht der Goldwert so in der Publikation? (ja / nein / anderer Wert: ____)
2. Ist der Goldwert vollstaendig — fehlt ein Arm, ein Zeitpunkt, eine Streuung?
3. Ist der Statistiktyp eindeutig (Mittelwert, LS-Mean, Median, SD, SE, KI)?
4. Gehoert der Wert zur richtigen Analysepopulation (FAS, Safety, PP)?

Bewertung in `bogen.csv`, Zeile 32: `vollstaendig`, `korrekt`, `statistiktyp_eindeutig`, `begruendung`.

## Fall 33 — NCT01855919 (bmv2:cfaa4b16beb7896b)

- Split: `train`
- Zielzeitpunkt: Baseline, Week 14 | Work time missed (n=135, 140)
- Outcome: Change From Baseline in Work Productivity and Activity Impairment (WPAI) Instrument to Week 14

**Goldwerte**

| Arm | Feld | Wert |
| --- | --- | ---: |
| intervention | Interventionsarm, Fallzahl | 230 |
| comparator | Kontrollarm, Fallzahl | 226 |

**Druckbeleg aus der Publikation**

  - Arm intervention: Tabelle 2, Zeile 50 — gedruckt `-0.01 ± 0.01 (140)`
    Zeilenlabel: Work time missed
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 140
    gedruckte Streuung: 0.01
  - Arm comparator: Tabelle 2, Zeile 50 — gedruckt `0.02 ± 0.01 (143)`
    Zeilenlabel: Work time missed
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 143
    gedruckte Streuung: 0.01
  - Arm comparator: Tabelle 2, Zeile 50 — gedruckt `0.02 ± 0.08 (135)`
    Zeilenlabel: Work time missed
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 135
    gedruckte Streuung: 0.08
  - Arm comparator: Tabelle 2, Zeile 51 — gedruckt `-0.09 ± 0.02 (143)`
    Zeilenlabel: Impairment at work
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 143
    gedruckte Streuung: 0.02
  - Arm comparator: Tabelle 2, Zeile 51 — gedruckt `-0.13 ± 0.02 (140)`
    Zeilenlabel: Impairment at work
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 140
    gedruckte Streuung: 0.02
  - Arm comparator: Tabelle 2, Zeile 52 — gedruckt `-0.09 ± 0.02 (143)`
    Zeilenlabel: Work productivity loss
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 143
    gedruckte Streuung: 0.02
  - Arm comparator: Tabelle 2, Zeile 52 — gedruckt `-0.13 ± 0.02 (140)`
    Zeilenlabel: Work productivity loss
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 140
    gedruckte Streuung: 0.02

**Fragen an die pruefende Person**

1. Steht der Goldwert so in der Publikation? (ja / nein / anderer Wert: ____)
2. Ist der Goldwert vollstaendig — fehlt ein Arm, ein Zeitpunkt, eine Streuung?
3. Ist der Statistiktyp eindeutig (Mittelwert, LS-Mean, Median, SD, SE, KI)?
4. Gehoert der Wert zur richtigen Analysepopulation (FAS, Safety, PP)?

Bewertung in `bogen.csv`, Zeile 33: `vollstaendig`, `korrekt`, `statistiktyp_eindeutig`, `begruendung`.

## Fall 34 — NCT01855919 (bmv2:d5d974512a42bd6f)

- Split: `train`
- Zielzeitpunkt: Baseline, Week 14 | Work productivity loss (n=135, 140)
- Outcome: Change From Baseline in Work Productivity and Activity Impairment (WPAI) Instrument to Week 14

**Goldwerte**

| Arm | Feld | Wert |
| --- | --- | ---: |
| intervention | Interventionsarm, Fallzahl | 230 |
| comparator | Kontrollarm, Fallzahl | 226 |

**Druckbeleg aus der Publikation**

  - Arm intervention: Tabelle 2, Zeile 51 — gedruckt `-0.13 ± 0.02 (140)`
    Zeilenlabel: Impairment at work
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 140
    gedruckte Streuung: 0.02
  - Arm intervention: Tabelle 2, Zeile 52 — gedruckt `-0.13 ± 0.02 (140)`
    Zeilenlabel: Work productivity loss
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 140
    gedruckte Streuung: 0.02
  - Arm comparator: Tabelle 2, Zeile 51 — gedruckt `-0.09 ± 0.02 (143)`
    Zeilenlabel: Impairment at work
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 143
    gedruckte Streuung: 0.02
  - Arm comparator: Tabelle 2, Zeile 52 — gedruckt `-0.09 ± 0.02 (143)`
    Zeilenlabel: Work productivity loss
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 143
    gedruckte Streuung: 0.02

**Fragen an die pruefende Person**

1. Steht der Goldwert so in der Publikation? (ja / nein / anderer Wert: ____)
2. Ist der Goldwert vollstaendig — fehlt ein Arm, ein Zeitpunkt, eine Streuung?
3. Ist der Statistiktyp eindeutig (Mittelwert, LS-Mean, Median, SD, SE, KI)?
4. Gehoert der Wert zur richtigen Analysepopulation (FAS, Safety, PP)?

Bewertung in `bogen.csv`, Zeile 34: `vollstaendig`, `korrekt`, `statistiktyp_eindeutig`, `begruendung`.

## Fall 35 — NCT01855919 (bmv2:e19b4d00dbec8add)

- Split: `train`
- Zielzeitpunkt: Baseline, Week 14 | Mood
- Outcome: Change From Baseline in BPI Pain Severity Items (BPI-S) and Interference Items (BPI-I) Scores to Week 14

**Goldwerte**

| Arm | Feld | Wert |
| --- | --- | ---: |
| intervention | Interventionsarm, Fallzahl | 230 |
| comparator | Kontrollarm, Fallzahl | 226 |

**Druckbeleg aus der Publikation**

  - Arm intervention: Tabelle 2, Zeile 25 — gedruckt `-2.15 ± 0.10 (210)`
    Zeilenlabel: Diary (24-h average pain), MMRM
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 210
    gedruckte Streuung: 0.10
  - Arm intervention: Tabelle 2, Zeile 29 — gedruckt `-2.15 ± 0.11 (209)`
    Zeilenlabel: Mood
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 209
    gedruckte Streuung: 0.11
  - Arm comparator: Tabelle 2, Zeile 18 — gedruckt `-1.83 ± 0.11 (226)`
    Zeilenlabel: LOCF
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡
    gedrucktes n: 226
    gedruckte Streuung: 0.11
  - Arm comparator: Tabelle 2, Zeile 29 — gedruckt `-1.83 ± 0.11 (200)`
    Zeilenlabel: Mood
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 200
    gedruckte Streuung: 0.11
  - Arm comparator: Tabelle 2, Zeile 35 — gedruckt `-1.83 ± 0.10 (209)`
    Zeilenlabel: Average of 7 questions
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 209
    gedruckte Streuung: 0.10

**Fragen an die pruefende Person**

1. Steht der Goldwert so in der Publikation? (ja / nein / anderer Wert: ____)
2. Ist der Goldwert vollstaendig — fehlt ein Arm, ein Zeitpunkt, eine Streuung?
3. Ist der Statistiktyp eindeutig (Mittelwert, LS-Mean, Median, SD, SE, KI)?
4. Gehoert der Wert zur richtigen Analysepopulation (FAS, Safety, PP)?

Bewertung in `bogen.csv`, Zeile 35: `vollstaendig`, `korrekt`, `statistiktyp_eindeutig`, `begruendung`.

## Fall 36 — NCT01855919 (bmv2:e79fd3f6e32b5ac6)

- Split: `train`
- Zielzeitpunkt: Baseline, Week 14 | Bodily Pain
- Outcome: Change From Baseline in 36-Item Short-Form Health Survey (SF-36) to Week 14

**Goldwerte**

| Arm | Feld | Wert |
| --- | --- | ---: |
| intervention | Interventionsarm, Fallzahl | 230 |
| comparator | Kontrollarm, Fallzahl | 226 |

**Druckbeleg aus der Publikation**

  - Arm intervention: Tabelle 2, Zeile 43 — gedruckt `12.56 ± 0.94 (230)`
    Zeilenlabel: Bodily pain
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 230
    gedruckte Streuung: 0.94
  - Arm comparator: Tabelle 2, Zeile 43 — gedruckt `11.01 ± 0.95 (226)`
    Zeilenlabel: Bodily pain
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 226
    gedruckte Streuung: 0.95

**Fragen an die pruefende Person**

1. Steht der Goldwert so in der Publikation? (ja / nein / anderer Wert: ____)
2. Ist der Goldwert vollstaendig — fehlt ein Arm, ein Zeitpunkt, eine Streuung?
3. Ist der Statistiktyp eindeutig (Mittelwert, LS-Mean, Median, SD, SE, KI)?
4. Gehoert der Wert zur richtigen Analysepopulation (FAS, Safety, PP)?

Bewertung in `bogen.csv`, Zeile 36: `vollstaendig`, `korrekt`, `statistiktyp_eindeutig`, `begruendung`.

## Fall 37 — NCT01855919 (bmv2:e833f51c1abdba9a)

- Split: `train`
- Zielzeitpunkt: Baseline, Week 14 | General Activity
- Outcome: Change From Baseline in BPI Pain Severity Items (BPI-S) and Interference Items (BPI-I) Scores to Week 14

**Goldwerte**

| Arm | Feld | Wert |
| --- | --- | ---: |
| intervention | Interventionsarm, Fallzahl | 230 |
| comparator | Kontrollarm, Fallzahl | 226 |

**Druckbeleg aus der Publikation**

  - Arm intervention: Tabelle 2, Zeile 28 — gedruckt `-2.46 ± 0.13 (209)`
    Zeilenlabel: Activity
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 209
    gedruckte Streuung: 0.13
  - Arm comparator: Tabelle 2, Zeile 28 — gedruckt `-2.16 ± 0.13 (200)`
    Zeilenlabel: Activity
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 200
    gedruckte Streuung: 0.13

**Fragen an die pruefende Person**

1. Steht der Goldwert so in der Publikation? (ja / nein / anderer Wert: ____)
2. Ist der Goldwert vollstaendig — fehlt ein Arm, ein Zeitpunkt, eine Streuung?
3. Ist der Statistiktyp eindeutig (Mittelwert, LS-Mean, Median, SD, SE, KI)?
4. Gehoert der Wert zur richtigen Analysepopulation (FAS, Safety, PP)?

Bewertung in `bogen.csv`, Zeile 37: `vollstaendig`, `korrekt`, `statistiktyp_eindeutig`, `begruendung`.

## Fall 38 — NCT01855919 (bmv2:eefb37b2c23ad1dc)

- Split: `train`
- Zielzeitpunkt: Baseline, Week 14 | Worst Pain
- Outcome: Change From Baseline in BPI Pain Severity Items (BPI-S) and Interference Items (BPI-I) Scores to Week 14

**Goldwerte**

| Arm | Feld | Wert |
| --- | --- | ---: |
| intervention | Interventionsarm, Fallzahl | 230 |
| comparator | Kontrollarm, Fallzahl | 226 |

**Druckbeleg aus der Publikation**

  - Arm intervention: Tabelle 2, Zeile 22 — gedruckt `-2.63 ± 0.13 (209)`
    Zeilenlabel: Worst pain, MMRM
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 209
    gedruckte Streuung: 0.13
  - Arm comparator: Tabelle 2, Zeile 22 — gedruckt `-2.33 ± 0.13 (200)`
    Zeilenlabel: Worst pain, MMRM
    Tabellenkopf:  ·  Placebo N = 226  ·  Duloxetine N = 230  ·   /  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  ·  Baseline Mean ± SD (n)  ·  Week 14 LS Mean Change ± SE (n)  /  MMRM  ·  5.09 ± 1.04 (226)  ·  -1.96 ± 0.11 (200)  ·  5.14 ± 1.11 (230)  ·  -2.43 ± 0.11 (209)  ·  0.0026‡  /  LOCF  ·  5.0
    gedrucktes n: 200
    gedruckte Streuung: 0.13

**Fragen an die pruefende Person**

1. Steht der Goldwert so in der Publikation? (ja / nein / anderer Wert: ____)
2. Ist der Goldwert vollstaendig — fehlt ein Arm, ein Zeitpunkt, eine Streuung?
3. Ist der Statistiktyp eindeutig (Mittelwert, LS-Mean, Median, SD, SE, KI)?
4. Gehoert der Wert zur richtigen Analysepopulation (FAS, Safety, PP)?

Bewertung in `bogen.csv`, Zeile 38: `vollstaendig`, `korrekt`, `statistiktyp_eindeutig`, `begruendung`.

