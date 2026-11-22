# Harness v3 - Modelllauf (gemessen)

Split: **validation** · Records: 195 · Modell: `gwdg/glm-5.3`

| Variante | TP | FP | FN | Precision | Recall | F1 | Conditional F1 | Evidenzabdeckung | Arm verworfen | Prozent verworfen | Baseline verworfen | Endpunkt verworfen | Tokens/Record | s/Record |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| E v3-Modellpfad (Arm- + Prozent- + Baseline- + Endpunktpruefung) | 238 | 145 | 600 | 0.6214 | 0.2840 | 0.3898 | 0.4862 | 1.0000 | 27 | 27 | 156 | 664 | 2601.6 | 10.01 |
| E3 ohne Baselinepruefung (Arm + Prozent + Endpunkt) | 238 | 151 | 600 | 0.6118 | 0.2840 | 0.3879 | 0.4746 | 1.0000 | 27 | 27 | 0 | 664 | 2601.6 | 10.01 |
| E2 ohne Prozentpruefung (Arm + Baseline + Endpunkt) | 246 | 160 | 592 | 0.6059 | 0.2936 | 0.3955 | 0.4740 | 1.0000 | 27 | 0 | 156 | 664 | 2601.6 | 10.01 |
| E1 nur Endpunktpruefung | 248 | 166 | 590 | 0.5990 | 0.2959 | 0.3962 | 0.4662 | 1.0000 | 0 | 0 | 0 | 664 | 2601.6 | 10.01 |
| E0 ohne Pruefungen | 257 | 170 | 581 | 0.6019 | 0.3067 | 0.4063 | 0.4635 | 1.0000 | 0 | 0 | 0 | 0 | 2601.6 | 10.01 |

## E v3-Modellpfad (Arm- + Prozent- + Baseline- + Endpunktpruefung)

- Verifikation: {'VERIFIED': 844, 'REJECTED': 1007, 'INSUFFICIENT_EVIDENCE': 119, 'DISPUTED': 11}
- Armplatz verworfen: 27 ({'widerspruch': 26, 'dritter_arm': 1})
  - `yun2024:207` intervention_group_size = 52.6 (widerspruch)
  - `yun2024:207` intervention_group_size = 5.76 (widerspruch)
  - `yun2024:207` intervention_group_size = 65.1 (widerspruch)
- Prozentwert verworfen: 27 ({'comparator_mean': 11, 'intervention_mean': 16})
  - `yun2024:11` comparator_mean = 37%
  - `yun2024:51` intervention_mean = 8.5%
  - `yun2024:52` intervention_mean = 13.6%
- Baseline-Zeile verworfen: 156 ({'intervention_events': 36, 'comparator_group_size': 10, 'intervention_group_size': 21, 'intervention_mean': 20, 'comparator_mean': 21, 'comparator_events': 15, 'intervention_standard_deviation': 21, 'comparator_standard_deviation': 12})
  - `yun2024:15` intervention_events = 60
  - `yun2024:73` comparator_group_size = 34
  - `yun2024:73` comparator_group_size = 23.84
- Zellen mit Beleg: 399 · Evidenzabdeckung 1.0
- Kosten: 507314 Tokens gesamt (475269 Prompt, 32045 Antwort, davon 7248 Reasoning), 1952.7 s Laufzeit
- Feldgenauigkeit 0.937008 · Armgenauigkeit 0.952756
- Beispiele der Endpunktpruefung:
  - `yun2024:12` intervention_mean = 25.4 (Beleg ['PMC2667135_table_01_cell_26_01'])
  - `yun2024:12` intervention_standard_deviation = 12.34 (Beleg ['PMC2667135_table_01_cell_26_01'])
  - `yun2024:12` comparator_mean = 13.5 (Beleg ['PMC2667135_table_01_cell_26_02'])
  - `yun2024:12` comparator_standard_deviation = 9.49 (Beleg ['PMC2667135_table_01_cell_26_02'])
  - `yun2024:14` intervention_events = 10.0 (Beleg ['PMC2667135_table_05_cell_12_01'])

## E3 ohne Baselinepruefung (Arm + Prozent + Endpunkt)

- Verifikation: {'VERIFIED': 982, 'REJECTED': 852, 'INSUFFICIENT_EVIDENCE': 131, 'DISPUTED': 16}
- Armplatz verworfen: 27 ({'widerspruch': 26, 'dritter_arm': 1})
  - `yun2024:207` intervention_group_size = 52.6 (widerspruch)
  - `yun2024:207` intervention_group_size = 5.76 (widerspruch)
  - `yun2024:207` intervention_group_size = 65.1 (widerspruch)
- Prozentwert verworfen: 27 ({'comparator_mean': 11, 'intervention_mean': 16})
  - `yun2024:11` comparator_mean = 37%
  - `yun2024:51` intervention_mean = 8.5%
  - `yun2024:52` intervention_mean = 13.6%
- Zellen mit Beleg: 405 · Evidenzabdeckung 1.0
- Kosten: 507314 Tokens gesamt (475269 Prompt, 32045 Antwort, davon 7248 Reasoning), 1952.7 s Laufzeit
- Feldgenauigkeit 0.933333 · Armgenauigkeit 0.94902
- Beispiele der Endpunktpruefung:
  - `yun2024:12` intervention_mean = 25.4 (Beleg ['PMC2667135_table_01_cell_26_01'])
  - `yun2024:12` intervention_standard_deviation = 12.34 (Beleg ['PMC2667135_table_01_cell_26_01'])
  - `yun2024:12` comparator_mean = 13.5 (Beleg ['PMC2667135_table_01_cell_26_02'])
  - `yun2024:12` comparator_standard_deviation = 9.49 (Beleg ['PMC2667135_table_01_cell_26_02'])
  - `yun2024:14` intervention_events = 10.0 (Beleg ['PMC2667135_table_05_cell_12_01'])

## E2 ohne Prozentpruefung (Arm + Baseline + Endpunkt)

- Verifikation: {'VERIFIED': 869, 'REJECTED': 980, 'INSUFFICIENT_EVIDENCE': 121, 'DISPUTED': 11}
- Armplatz verworfen: 27 ({'widerspruch': 26, 'dritter_arm': 1})
  - `yun2024:207` intervention_group_size = 52.6 (widerspruch)
  - `yun2024:207` intervention_group_size = 5.76 (widerspruch)
  - `yun2024:207` intervention_group_size = 65.1 (widerspruch)
- Baseline-Zeile verworfen: 156 ({'intervention_events': 36, 'comparator_group_size': 10, 'intervention_group_size': 21, 'intervention_mean': 20, 'comparator_mean': 21, 'comparator_events': 15, 'intervention_standard_deviation': 21, 'comparator_standard_deviation': 12})
  - `yun2024:15` intervention_events = 60
  - `yun2024:73` comparator_group_size = 34
  - `yun2024:73` comparator_group_size = 23.84
- Zellen mit Beleg: 426 · Evidenzabdeckung 1.0
- Kosten: 507314 Tokens gesamt (475269 Prompt, 32045 Antwort, davon 7248 Reasoning), 1952.7 s Laufzeit
- Feldgenauigkeit 0.938931 · Armgenauigkeit 0.954198
- Beispiele der Endpunktpruefung:
  - `yun2024:12` intervention_mean = 25.4 (Beleg ['PMC2667135_table_01_cell_26_01'])
  - `yun2024:12` intervention_standard_deviation = 12.34 (Beleg ['PMC2667135_table_01_cell_26_01'])
  - `yun2024:12` comparator_mean = 13.5 (Beleg ['PMC2667135_table_01_cell_26_02'])
  - `yun2024:12` comparator_standard_deviation = 9.49 (Beleg ['PMC2667135_table_01_cell_26_02'])
  - `yun2024:14` intervention_events = 10.0 (Beleg ['PMC2667135_table_05_cell_12_01'])

## E1 nur Endpunktpruefung

- Verifikation: {'VERIFIED': 1034, 'REJECTED': 798, 'INSUFFICIENT_EVIDENCE': 133, 'DISPUTED': 16}
- Zellen mit Beleg: 434 · Evidenzabdeckung 1.0
- Kosten: 507314 Tokens gesamt (475269 Prompt, 32045 Antwort, davon 7248 Reasoning), 1952.7 s Laufzeit
- Feldgenauigkeit 0.935849 · Armgenauigkeit 0.950943
- Beispiele der Endpunktpruefung:
  - `yun2024:12` intervention_mean = 25.4 (Beleg ['PMC2667135_table_01_cell_26_01'])
  - `yun2024:12` intervention_standard_deviation = 12.34 (Beleg ['PMC2667135_table_01_cell_26_01'])
  - `yun2024:12` comparator_mean = 13.5 (Beleg ['PMC2667135_table_01_cell_26_02'])
  - `yun2024:12` comparator_standard_deviation = 9.49 (Beleg ['PMC2667135_table_01_cell_26_02'])
  - `yun2024:14` intervention_events = 10.0 (Beleg ['PMC2667135_table_05_cell_12_01'])

## E0 ohne Pruefungen

- Verifikation: {'VERIFIED': 1655, 'REJECTED': 134, 'INSUFFICIENT_EVIDENCE': 169, 'DISPUTED': 23}
- Zellen mit Beleg: 447 · Evidenzabdeckung 1.0
- Kosten: 507314 Tokens gesamt (475269 Prompt, 32045 Antwort, davon 7248 Reasoning), 1952.7 s Laufzeit
- Feldgenauigkeit 0.911348 · Armgenauigkeit 0.932624
