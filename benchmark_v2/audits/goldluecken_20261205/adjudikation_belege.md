# Adjudikation: Belege aus den Publikationen

Lauf `bm_v2_20261205_glm`. Zeilen: **38** (Train/Dev).
Test-Zeilen (nur `audit_exposed`, nicht bearbeitet): 2.

Keine Entscheidung in diesem Blatt. Es enthaelt nur, was in der Tabelle
steht: Wert, gedruckte Fallzahl in derselben Zelle, Streuung hinter `±`,
Spaltenkopf und Zeilenlabel.

## NCT00941798

### Tabelle 2: Time to first serious exacerbation — summary statistical and Cox regression analysis

```
| QMF149(n=749) | MF(n=759)
Patients with serious asthma exacerbation | 2 (0.3%) | 6 (0.8%)
Difference in cumulative incidences % (95% CI) | -0.52 (-1.25 to 0.21) | p=0.160
Follow-up time, median months (range) | 13.3 (0-19.6) | 13.4 (0-20.3)
Event-free rates % (95% CI) |  |
6 months | 99.7 (98.8 to 99.9) | 99.7 (98.9 to 99.9)
12 months | 99.7 (98.8 to 99.9) | 99.3 (98.2 to 99.7)
18 months | 99.7 (98.8 to 99.9) | 99.0 (97.6 to 99.5)
21 months | - | -
Cox regression analysis |  |
HR QMF149/MF (95% CI) | 0.31 (0.06 to 1.54) | p=0.151
```

### Tabelle 3: Changes from baseline in trough FEV1 and ACQ-7 average score by visit, and asthma symptoms summarised throughout the treatment period

```
| QMF149 | MF | Treatment difference: QMF149-MF
Variable | n (%) | LS mean | SE | n (%) | LS mean | SE | LS mean | SE | 95% CI
Overall | 727 (100) | 0.07 | 0.023 | 746 (100) | -0.05 | 0.023 | 0.12*** | 0.014 | (0.09 to 0.15)
Week 4 | 709 (97.5) | 0.09 | 0.023 | 728 (97.6) | -0.04 | 0.023 | 0.13*** | 0.014 | (0.10 to 0.16)
Week 12 | 681 (93.7) | 0.08 | 0.024 | 693 (92.9) | -0.02 | 0.024 | 0.11*** | 0.016 | (0.08 to 0.14)
Week 26 | 643 (88.4) | 0.08 | 0.024 | 658 (88.2) | -0.04 | 0.024 | 0.12*** | 0.017 | (0.08 to 0.15)
Week 52 | 431 (59.3) | 0.07 | 0.025 | 443 (59.4) | -0.07 | 0.025 | 0.14*** | 0.018 | (0.11 to 0.18)
Week 68 | 176 (24.2) | 0.06 | 0.028 | 171 (22.9) | -0.05 | 0.028 | 0.10*** | 0.026 | (0.05 to 0.15)
Final visit | 674 (92.7) | 0.06 | 0.025 | 699 (93.7) | -0.07 | 0.024 | 0.12*** | 0.018 | (0.09 to 0.16)
Overall | 728 (100) | -0.49 | 0.049 | 745 (100) | -0.29 | 0.049 | -0.19*** | 0.028 | (-0.25 to -0.14)
Week 4 | 709 (97.4) | -0.35 | 0.049 | 734 (98.5) | -0.15 | 0.049 | -0.20*** | 0.031 | (-0.26 to -0.14)
Week 12 | 679 (93.3) | -0.45 | 0.050 | 697 (93.6) | -0.24 | 0.050 | -0.21*** | 0.034 | (-0.28 to -0.15)
Week 26 | 648 (89.0) | -0.50 | 0.051 | 660 (88.6) | -0.38 | 0.051 | -0.13*** | 0.035 | (-0.20 to -0.06)
Week 52 | 432 (59.3) | -0.52 | 0.052 | 447 (60.0) | -0.35 | 0.052 | -0.17*** | 0.038 | (-0.24 to -0.10)
Week 68 | 178 (24.5) | -0.55 | 0.056 | 173 (23.2) | -0.32 | 0.057 | -0.23*** | 0.050 | (-0.33 to -0.13)
Final visit | 675 (92.7) | -0.55 | 0.052 | 687 (92.2) | -0.32 | 0.052 | -0.22*** | 0.040 | (-0.30 to -0.14)
Morning | 730 | 22.3 | 2.17 | 746 | 18.4 | 2.17 | 3.9*** | 1.20 | (1.5 to 6.3)
Daytime | 731 | 27.1 | 2.96 | 749 | 19.5 | 2.95 | 7.7*** | 1.63 | (4.5 to 10.9)
Night-time | 730 | 23.6 | 2.69 | 746 | 17.3 | 2.68 | 6.3*** | 1.49 | (3.4 to 9.2)
```

### Zeilen

| record_id | Registry-Wert | Typ | Zelle | n gedruckt | Gold-n | Label |
| --- | --- | --- | --- | ---: | ---: | --- |
| `bmv2:10531c24f730f552` | 13.3 / 13.4 | median | 13.3 (0-19.6) | — | 749 | Follow-up time, median months (range) |
| `bmv2:36cd40e65c199243` | 0.06 / -0.07 | least_squares_mean | 0.31 (0.06 to 1.54) | — | 674 | HR QMF149/MF (95% CI) |
| `bmv2:846a886537986d36` | 22.3 / 18.4 | least_squares_mean | 22.3 | — | 731 | Morning |
| `bmv2:b6a87f96cb7e06e5` | 27.1 / 19.5 | least_squares_mean | 27.1 | — | 731 | Daytime |
| `bmv2:ed1c18d8891f1a2d` | -0.55 / -0.32 | least_squares_mean | -0.55 | — | 675 | Week 68 |

## NCT01648582

### Tabelle 2: Safety assessments

```
Variable | Week 26 | Week 52
Dulaglutide | Glargine | Dulaglutide | Glargine
1.5 mg | 0.75 mg |  | 1.5 mg | 0.75 mg |
n = 258 | n = 257 | n = 253 | n = 258 | n = 257 | n = 253
Death, n (%) | 1 (0.4) | 0 (0.0) | 0 (0.0) | 1 (0.4) | 0 (0.0) | 0 (0.0)
SAEs, n (%) | 14 (5.4) | 7 (2.7) | 5 (2.0) | 24 (9.3) | 15 (5.8) | 9 (3.6)
Treatment‐emergent AEs: patients with ≥1, n (%) | 157 (60.9) | 151 (58.8) | 122 (48.2) | 174 (67.4) | 177 (68.9) | 149 (58.9)
Gastrointestinal AEs: ≥5% patients, n (%) | 81 (31.4) | 67 (26.1) | 20 (7.9) | 82 (31.8) | 72 (28.0) | 22 (8.7)
Diarrhoea | 41 (15.9) | 24 (9.3) | 6 (2.4) | 42 (16.3) | 28 (10.9) | 7 (2.8)
Nausea | 26 (10.1) | 14 (5.4) | 2 (0.8) | 26 (10.1) | 14 (5.4) | 2 (0.8)
Abdominal distention | 18 (7.0) | 13 (5.1) | 0 (0.0) | 18 (7.0) | 13 (5.1) | 0 (0.0)
Vomiting | 15 (5.8) | 4 (1.6) | 2 (0.8) | 16 (6.2) | 6 (2.3) | 2 (0.8)
Decreased appetite | 19 (7.4) | 14 (5.4) | 0 (0.0) | 19 (7.4) | 14 (5.4) | 0 (0.0)
Infections and infestations, n (%) | 38 (14.7) | 32 (12.5) | 40 (15.8) | 54 (20.9) | 52 (20.2) | 57 (22.5)
Nasopharyngitis | 13 (5.0) | 14 (5.4) | 17 (6.7) | 18 (7.0) | 16 (6.2) | 22 (8.7)
Total hypoglycaemic incidence, n (%) | 50 (19.4) | 43 (16.7) | 75 (29.6) | 58 (22.5) | 51 (19.8) | 88 (34.8)
Mean (SD) total hypoglycaemia rate, events/patient/year | 1.27 (4.485) | 0.98 (4.202) | 2.13 (6.724) | 0.89 (3.777) | 0.80 (3.914) | 1.92 (6.983)
Nocturnal hypoglycaemia incidence, n (%) | 16 (6.2) | 10 (3.9) | 28 (11.1) | 18 (7.0) | 11 (4.3) | 35 (13.8)
Mean (SD) nocturnal hypoglycaemia rate, events/patient/year | 0.19 (0.904) | 0.13 (0.762) | 0.38 (1.444) | 0.11 (0.488) | 0.10 (0.551) | 0.31 (1.261)
Severe hypoglycaemia, n (%) | 0 (0.0) | 0 (0.0) | 0 (0.0) | 0 (0.0) | 0 (0.0) | 0 (0.0)
Mean (SD) pancreatic enzymes, units/L |  |  |  |  |  |
Lipase: baseline | 39.47 (20.765) | 41.81 (25.492) | 41.46 (22.347) | 39.47 (20.765) | 41.81 (25.492) | 41.46 (22.347)
Lipase Δ | 11.00 (34.134) | 10.67 (39.989) | -2.74 (21.818) | 10.76 (27.360) | 9.64 (33.715) | -3.66 (20.484)
Total amylase: baseline | 57.28 (21.000) | 59.70 (23.881) | 60.56 (26.618) | 57.28 (21.000) | 59.70 (23.881) | 60.56 (26.618)
Total amylase Δ | 7.50 (18.755) | 7.54 (22.388) | -0.37 (18.196) | 7.82 (16.250) | 6.42 (20.675) | 0.64 (18.696)
Pancreatic amylase: baseline | 25.31 (12.761) | 26.91 (15.568) | 26.76 (14.662) | 25.31 (12.761) | 26.91 (15.568) | 26.76 (14.662)
Pancreatic amylase Δ | 5.83 (14.607) | 5.14 (19.360) | -0.21 (11.287) | 5.48 (12.449) | 4.05 (15.490) | -0.49 (12.756)
Pancreatic enzymes: patients with >3 ULNa, n (%) |  |  |  |  |  |
Lipase: baseline | 1 (0.4) | 3 (1.2) | 0 (0.0) | 1 (0.4) | 3 (1.2) | 0 (0.0)
Lipase | 3 (1.2) | 3 (1.2) | 1 (0.4) | 4 (1.6) | 4 (1.6) | 0 (0.0)
Total amylase: baseline | 0 (0.0) | 0 (0.0) | 0 (0.0) | 0 (0.0) | 0 (0.0) | 0 (0.0)
Total amylase | 0 (0.0) | 0 (0.0) | 0 (0.0) | 0 (0.0) | 0 (0.0) | 0 (0.0)
Pancreatic amylase: baseline | 0 (0.0) | 1 (0.4) | 1 (0.4) | 0 (0.0) | 1 (0.4) | 1 (0.4)
Pancreatic amylase | 0 (0.0) | 1 (0.4) | 0 (0.0) | 0 (0.0) | 0 (0.0) | 0 (0.0)
Median calcitonin, pmol/L |  |  |  |  |  |
Calcitionin: baseline | 0.29 | 0.29 | 0.29 | 0.29 | 0.29 | 0.29
Calcitionin | 0.29 | 0.29 | 0.29 | 0.29 | 0.29 | 0.29
Mean (SD) vital signs |  |  |  |  |  |
Sitting blood pressure, mm Hg |  |  |  |  |  |
Systolic: baseline | 130.79 (13.033) | 129.36 (12.642) | 131.42 (14.313) | 130.79 (13.033) | 129.36 (12.642) | 131.42 (14.313)
Systolic Δ | -5.53 (12.037) | -2.77 (11.920) | -2.22 (12.743) | -2.18 (11.134) | -0.61 (12.081) | -0.25 (11.717)
Diastolic: baseline | 78.31 (8.419) | 77.87 (9.161) | 79.15 (8.690) | 78.31 (8.419) | 77.87 (9.161) | 79.15 (8.690)
Diastolic Δ | -1.58 (7.842) | -0.92 (7.898) | -1.61 (8.417) | -0.19 (7.542) | 0.44 (7.582) | -1.13 (8.810)
Sitting pulse rate: baseline, bpm | 75.25 (10.033) | 76.09 (9.662) | 75.91 (9.761) | 75.25 (10.033) | 76.09 (9.662) | 75.91 (9.761)
Pulse rate Δ | 4.63 (8.681) | 3.26 (8.611) | -0.03 (8.816) | 4.18 (8.336) | 3.18 (8.917) | 0.07 (8.205)
Treatment‐emergent dulaglutide anti‐drug antibodyb, n (%) | NA | NA | NA | 10 (3.9) | 11 (4.3) | NA
Neutralizing dulaglutide | NA | NA | NA | 2 (0.8) | 4 (1.6) | NA
Neutralizing native‐sequence GLP‐1 | NA | NA | NA | 0 (0.0) | 0 (0.0) | NA
```

### Zeilen

| record_id | Registry-Wert | Typ | Zelle | n gedruckt | Gold-n | Label |
| --- | --- | --- | --- | ---: | ---: | --- |
| `bmv2:08d962d404b2a772` | -0.61 / -0.25 | least_squares_mean | -0.61 (12.081) | — | 257 | Systolic Δ |
| `bmv2:0e0be4ea9cabdb79` | -2.18 / -0.25 | least_squares_mean | -2.18 (11.134) | — | 258 | Systolic Δ |
| `bmv2:334e1977ac7d1136` | -0.19 / -1.13 | least_squares_mean | -0.19 (7.542) | — | 258 | Diastolic Δ |
| `bmv2:69ca6197c0099cf3` | -0.92 / -1.61 | least_squares_mean | -0.92 (7.898) | — | 257 | Diastolic Δ |
| `bmv2:718b4a9599593322` | -5.53 / -2.22 | least_squares_mean | -5.53 (12.037) | — | 258 | Systolic Δ |
| `bmv2:9134e16d438f6dac` | -1.58 / -1.61 | least_squares_mean | -1.58 (7.842) | — | 258 | Diastolic Δ |
| `bmv2:a02dc00860c85cc4` | 3.18 / 0.07 | least_squares_mean | 3.18 (8.917) | — | 257 | Pulse rate Δ |
| `bmv2:bb871190a30ab8e2` | 4.18 / 0.07 | least_squares_mean | 4.18 (8.336) | — | 258 | Pulse rate Δ |
| `bmv2:e1203dba3eb468bc` | -2.77 / -2.22 | least_squares_mean | -2.77 (11.920) | — | 257 | Systolic Δ |
| `bmv2:f5f69359e27fde69` | 0.44 / -1.13 | least_squares_mean | 0.44 (7.582) | — | 257 | Diastolic Δ |

## NCT01855919

### Tabelle 1: Baseline Demographic and Clinical Characteristics (Full Analysis Set)

```
| Placebo (n = 226) | Duloxetine (n = 230) | P*
Age, years | 57.8 ± 13.7 | 60.0 ± 13.2 | 0.0745
Male | 104 (46.0) | 115 (50.0) | 0.4007
Female | 122 (54.0) | 115 (50.0)
Weight, kg | 63.15 ± 13.42 | 63.56 ± 12.75 | 0.7377
Height, cm | 159.81 ± 9.23 | 161.05 ± 9.43 | 0.1558
Duration of CLBP, years | 10.3 ± 10.6 | 9.8 ± 10.1 | 0.6442
BPI average pain (0-10) | 5.1 ± 1.0 | 5.1 ± 1.1 | 0.6165
Pretreatment (physical therapy) | 120 (53.1) | 119 (51.7) | 0.7793
```

### Tabelle 2: Least-squares Mean Changes in Secondary Efficacy Measures From Baseline to Week 14 of Treatment

```
| Placebo N = 226 | Duloxetine N = 230 |
Baseline Mean ± SD (n) | Week 14 LS Mean Change ± SE (n) | Baseline Mean ± SD (n) | Week 14 LS Mean Change ± SE (n)
MMRM | 5.09 ± 1.04 (226) | -1.96 ± 0.11 (200) | 5.14 ± 1.11 (230) | -2.43 ± 0.11 (209) | 0.0026‡
LOCF | 5.09 ± 1.04 (226) | -1.83 ± 0.11 (226) | 5.14 ± 1.11 (230) | -2.29 ± 0.11 (230) | 0.0024‡
BOCF | 5.09 ± 1.04 (226) | -1.74 ± 0.11 (226) | 5.14 ± 1.11 (230) | -2.19 ± 0.11 (230) | 0.0034‡
m-BOCF | 5.09 ± 1.04 (226) | -1.78 ± 0.11 (226) | 5.14 ± 1.11 (230) | -2.23 ± 0.11 (230) | 0.0034‡
Worst pain, MMRM | 6.60 ± 1.26 (226) | -2.33 ± 0.13 (200) | 6.63 ± 1.30 (230) | -2.63 ± 0.13 (209) | 0.1010
Least pain, MMRM | 3.41 ± 1.58 (226) | -1.19 ± 0.11 (200) | 3.53 ± 1.63 (230) | -1.69 ± 0.10 (209) | 0.0009‡
Right now pain, MMRM | 4.87 ± 1.45 (226) | -2.03 ± 0.12 (200) | 4.76 ± 1.61 (230) | -2.42 ± 0.12 (209) | 0.0230‡
Diary (24-h average pain), MMRM | 4.88 ± 1.07 (226) | -1.73 ± 0.11 (202) | 4.94 ± 1.15 (230) | -2.15 ± 0.10 (210) | 0.0049‡
Diary (worst pain), MMRM | 6.30 ± 1.20 (226) | -1.91 ± 0.12 (202) | 6.32 ± 1.22 (230) | -2.25 ± 0.12 (210) | 0.0442‡
Activity | 4.05 ± 2.11 (226) | -2.16 ± 0.13 (200) | 4.36 ± 2.17 (230) | -2.46 ± 0.13 (209) | 0.0874
Mood | 3.31 ± 2.27 (226) | -1.83 ± 0.11 (200) | 3.43 ± 2.39 (230) | -2.15 ± 0.11 (209) | 0.0436‡
Walk | 3.53 ± 2.36 (226) | -1.92 ± 0.11 (200) | 3.40 ± 2.37 (230) | -2.05 ± 0.11 (209) | 0.3902
Work | 3.91 ± 2.30 (226) | -2.17 ± 0.12 (200) | 3.93 ± 2.37 (230) | -2.17 ± 0.12 (209) | 0.9910
Relate | 2.10 ± 2.22 (226) | -0.98 ± 0.10 (200) | 1.91 ± 2.12 (230) | -1.02 ± 0.10 (209) | 0.7848
Sleep | 2.65 ± 2.42 (226) | -1.40 ± 0.11 (200) | 2.63 ± 2.33 (230) | -1.41 ± 0.11 (209) | 0.9424
Enjoy | 2.86 ± 2.41 (226) | -1.48 ± 0.11 (200) | 2.77 ± 2.30 (230) | -1.52 ± 0.11 (209) | 0.7932
Average of 7 questions | 3.20 ± 1.92 (226) | -1.70 ± 0.10 (200) | 3.20 ± 1.90 (230) | -1.83 ± 0.10 (209) | 0.3761
CGI severity, MMRM | 4.22 ± 0.71 (226) | -1.17 ± 0.06 (200) | 4.23 ± 0.66 (230) | -1.46 ± 0.06 (209) | 0.0019‡
PGI improvement, MMRM | - | 2.76 ± 0.07 (200)* | - | 2.46 ± 0.07 (209)* | 0.0026‡
RDQ-24, LOCF | 7.77 ± 4.77 (226) | -3.23 ± 0.22 (226) | 7.59 ± 4.38 (230) | -3.86 ± 0.22 (230) | 0.0439‡
EQ-5D, LOCF | 0.69 ± 0.10 (226) | 0.08 ± 0.01 (226) | 0.69 ± 0.11 (230) | 0.09 ± 0.01 (230) | 0.5237
Physical functioning | 72.52 ± 19.53 (226) | 7.20 ± 0.80 (226) | 71.87 ± 18.30 (230) | 8.47 ± 0.79 (230) | 0.2581
Role-Physical | 71.79 ± 22.07 (226) | 10.00 ± 1.16 (226) | 70.41 ± 22.28 (230) | 10.58 ± 1.15 (230) | 0.7208
Bodily pain | 48.96 ± 11.76 (226) | 11.01 ± 0.95 (226) | 49.11 ± 12.24 (230) | 12.56 ± 0.94 (230) | 0.2487
General health | 58.35 ± 16.78 (226) | 3.78 ± 0.86 (226) | 58.54 ± 16.53 (230) | 6.72 ± 0.85 (230) | 0.0151‡
Vitality | 57.44 ± 17.35 (226) | 4.41 ± 0.97 (226) | 59.78 ± 17.61 (230) | 5.56 ± 0.97 (230) | 0.4000
Social functioning | 82.25 ± 20.83 (226) | 4.77 ± 1.01 (226) | 81.79 ± 20.78 (230) | 6.40 ± 1.00 (230) | 0.2529
Role-emotional | 80.57 ± 22.57 (226) | 6.18 ± 1.14 (226) | 82.14 ± 23.22 (230) | 5.78 ± 1.13 (230) | 0.8042
Mental health | 72.99 ± 16.69 (226) | 2.42 ± 0.82 (226) | 73.67 ± 16.37 (230) | 5.63 ± 0.81 (230) | 0.0058‡
Work time missed | 0.01 ± 0.05 (140) | 0.02 ± 0.01 (143) | 0.02 ± 0.08 (135) | -0.01 ± 0.01 (140) | 0.0460‡
Impairment at work | 0.31 ± 0.24 (140) | -0.09 ± 0.02 (143) | 0.29 ± 0.24 (136) | -0.13 ± 0.02 (140) | 0.0753
Work productivity loss | 0.31 ± 0.25 (140) | -0.09 ± 0.02 (143) | 0.30 ± 0.24 (135) | -0.13 ± 0.02 (140) | 0.0795
Work activity impairment | 0.35 ± 0.22 (226) | -0.12 ± 0.01 (226) | 0.34 ± 0.23 (230) | -0.14 ± 0.01 (230) | 0.1466
```

### Tabelle 4: Adverse Events That Occurred at an Incidence of ≥5%

```
| Placebo n = 224 | Duloxetine n = 234 | P
Constipation | 5 (2.2) | 25 (10.7) | 0.0002*
Nausea | 6 (2.7) | 21 (9.0) | 0.0049*
Dry mouth | 0 (0.0) | 14 (6.0) | 0.0001*
Nasopharyngitis | 39 (17.4) | 26 (11.1) | 0.0610
Contusion | 7 (3.1) | 16 (6.8) | 0.0867
Somnolence | 16 (7.1) | 45 (19.2) | 0.0002*
Dizziness | 2 (0.9) | 15 (6.4) | 0.0020*
```

### Zeilen

| record_id | Registry-Wert | Typ | Zelle | n gedruckt | Gold-n | Label |
| --- | --- | --- | --- | ---: | ---: | --- |
| `bmv2:0e3875453af159ff` | -1.41 / -1.4 | least_squares_mean | -1.41 ± 0.11 (209) | 209 | 230 | Sleep |
| `bmv2:199b4a50d1c5b4ad` | 5.63 / 2.42 | least_squares_mean | 5.63 ± 0.81 (230) | 230 | 230 | Mental health |
| `bmv2:2a7880cca65eb681` | 5.56 / 4.41 | least_squares_mean | 5.56 ± 0.97 (230) | 230 | 230 | Vitality |
| `bmv2:3c7bbcb5a031db27` | -2.15 / -1.73 | least_squares_mean | -2.15 ± 0.10 (210) | 210 | 230 | Diary (24-h average pain), MMRM |
| `bmv2:3f7ea88798422fe8` | 5.78 / 6.18 | least_squares_mean | 5.78 ± 1.13 (230) | 230 | 230 | Role-emotional |
| `bmv2:430d5fa7f9568ad3` | 6.72 / 3.78 | least_squares_mean | 6.72 ± 0.85 (230) | 230 | 230 | General health |
| `bmv2:5770c34bd8c3e745` | -2.25 / -1.91 | least_squares_mean | -2.25 ± 0.12 (210) | 210 | 230 | Diary (worst pain), MMRM |
| `bmv2:5aa94f6ede9c5218` | 2.46 / 2.76 | least_squares_mean | -2.46 ± 0.13 (209) | 209 | 230 | Activity |
| `bmv2:5c541f799d9a448d` | -0.13 / -0.09 | least_squares_mean | -0.13 ± 0.02 (140) | 140 | 230 | Impairment at work |
| `bmv2:740f0e90010a2851` | 6.4 / 4.77 | least_squares_mean | 6.40 ± 1.00 (230) | 230 | 230 | Social functioning |
| `bmv2:7ebeb160caa1c976` | -1.69 / -1.19 | least_squares_mean | -1.69 ± 0.10 (209) | 209 | 230 | Least pain, MMRM |
| `bmv2:836f892be73e6513` | -2.43 / -1.96 | least_squares_mean | -2.43 ± 0.11 (209) | 209 | 230 | MMRM |
| `bmv2:83c6f356dc628902` | -0.14 / -0.12 | least_squares_mean | -0.14 ± 0.01 (230) | 230 | 230 | Work activity impairment |
| `bmv2:a7fa54f63c9cc436` | 8.47 / 7.2 | least_squares_mean | 8.47 ± 0.79 (230) | 230 | 230 | Physical functioning |
| `bmv2:b1c9a7fe776bab55` | 10.58 / 10.0 | least_squares_mean | 10.58 ± 1.15 (230) | 230 | 230 | Role-Physical |
| `bmv2:c7d5f013c2cc0e1f` | -1.46 / -1.17 | least_squares_mean | -1.46 ± 0.06 (209) | 209 | 230 | CGI severity, MMRM |
| `bmv2:ccbdbc59a1453963` | -2.42 / -2.03 | least_squares_mean | -2.42 ± 0.12 (209) | 209 | 230 | Right now pain, MMRM |
| `bmv2:cfaa4b16beb7896b` | -0.01 / 0.02 | least_squares_mean | -0.01 ± 0.01 (140) | 140 | 230 | Work time missed |
| `bmv2:d5d974512a42bd6f` | -0.13 / -0.09 | least_squares_mean | -0.13 ± 0.02 (140) | 140 | 230 | Impairment at work |
| `bmv2:e19b4d00dbec8add` | -2.15 / -1.83 | least_squares_mean | -2.15 ± 0.10 (210) | 210 | 230 | Diary (24-h average pain), MMRM |
| `bmv2:e79fd3f6e32b5ac6` | 12.56 / 11.01 | least_squares_mean | 12.56 ± 0.94 (230) | 230 | 230 | Bodily pain |
| `bmv2:e833f51c1abdba9a` | -2.46 / -2.16 | least_squares_mean | -2.46 ± 0.13 (209) | 209 | 230 | Activity |
| `bmv2:eefb37b2c23ad1dc` | -2.63 / -2.33 | least_squares_mean | -2.63 ± 0.13 (209) | 209 | 230 | Worst pain, MMRM |

