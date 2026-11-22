# Harness v3 - Modelllauf (gemessen)

Split: **dev** · Records: 40 · Modell: `gwdg/glm-5.3`

| Variante | TP | FP | FN | Precision | Recall | F1 | Conditional F1 | Evidenzabdeckung | Arm verworfen | Prozent verworfen | Baseline verworfen | Endpunkt verworfen | Tokens/Record | s/Record |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| E v3-Modellpfad (Arm- + Prozent- + Baseline- + Endpunktpruefung) | 55 | 3 | 77 | 0.9483 | 0.4167 | 0.5789 | 0.7432 | 1.0000 | 8 | 5 | 22 | 392 | 2422.3 | 0.83 |
| E3 ohne Baselinepruefung (Arm + Prozent + Endpunkt) | 55 | 15 | 77 | 0.7857 | 0.4167 | 0.5446 | 0.6395 | 1.0000 | 8 | 5 | 0 | 392 | 2422.3 | 0.83 |
| E2 ohne Prozentpruefung (Arm + Baseline + Endpunkt) | 55 | 8 | 77 | 0.8730 | 0.4167 | 0.5641 | 0.7190 | 1.0000 | 8 | 0 | 22 | 392 | 2422.3 | 0.83 |
| E1 nur Endpunktpruefung | 55 | 28 | 77 | 0.6627 | 0.4167 | 0.5116 | 0.5946 | 1.0000 | 0 | 0 | 0 | 392 | 2422.3 | 0.83 |
| E0 ohne Pruefungen | 55 | 28 | 77 | 0.6627 | 0.4167 | 0.5116 | 0.5946 | 1.0000 | 0 | 0 | 0 | 0 | 2422.3 | 0.83 |

## E v3-Modellpfad (Arm- + Prozent- + Baseline- + Endpunktpruefung)

- Verifikation: {'REJECTED': 438, 'VERIFIED': 48, 'INSUFFICIENT_EVIDENCE': 14}
- Armplatz verworfen: 8 ({'dritter_arm': 4, 'anderer_arm': 4})
  - `yun2024:110` intervention_group_size = 456.0 (dritter_arm)
  - `yun2024:111` intervention_group_size = 459.0 (dritter_arm)
  - `yun2024:112` intervention_group_size = 459.0 (dritter_arm)
- Prozentwert verworfen: 5 ({'comparator_mean': 3, 'intervention_mean': 2})
  - `yun2024:127` comparator_mean = 54 %
  - `yun2024:128` intervention_mean = 24 %
  - `yun2024:128` comparator_mean = 54 %
- Baseline-Zeile verworfen: 22 ({'comparator_mean': 10, 'comparator_standard_deviation': 12})
  - `yun2024:110` comparator_mean = 49.05
  - `yun2024:110` comparator_standard_deviation = 10.62
  - `yun2024:111` comparator_mean = 49.05
- Zellen mit Beleg: 58 · Evidenzabdeckung 1.0
- Kosten: 96891 Tokens gesamt (92687 Prompt, 4204 Antwort, davon 799 Reasoning), 33.2 s Laufzeit
- Feldgenauigkeit 1.0 · Armgenauigkeit 1.0
- Beispiele der Endpunktpruefung:
  - `yun2024:110` comparator_mean = 1.81 (Beleg ['PMC4319071_table_02_cell_02_02'])
  - `yun2024:110` comparator_standard_deviation = 0.06 (Beleg ['PMC4319071_table_02_cell_02_02'])
  - `yun2024:110` comparator_mean = 158.93 (Beleg ['PMC4319071_table_02_cell_02_04'])
  - `yun2024:110` comparator_standard_deviation = 3.31 (Beleg ['PMC4319071_table_02_cell_02_04'])
  - `yun2024:110` comparator_mean = 3.21 (Beleg ['PMC4319071_table_02_cell_02_06'])

## E3 ohne Baselinepruefung (Arm + Prozent + Endpunkt)

- Verifikation: {'REJECTED': 416, 'VERIFIED': 70, 'INSUFFICIENT_EVIDENCE': 14}
- Armplatz verworfen: 8 ({'dritter_arm': 4, 'anderer_arm': 4})
  - `yun2024:110` intervention_group_size = 456.0 (dritter_arm)
  - `yun2024:111` intervention_group_size = 459.0 (dritter_arm)
  - `yun2024:112` intervention_group_size = 459.0 (dritter_arm)
- Prozentwert verworfen: 5 ({'comparator_mean': 3, 'intervention_mean': 2})
  - `yun2024:127` comparator_mean = 54 %
  - `yun2024:128` intervention_mean = 24 %
  - `yun2024:128` comparator_mean = 54 %
- Zellen mit Beleg: 70 · Evidenzabdeckung 1.0
- Kosten: 96891 Tokens gesamt (92687 Prompt, 4204 Antwort, davon 799 Reasoning), 33.2 s Laufzeit
- Feldgenauigkeit 1.0 · Armgenauigkeit 1.0
- Beispiele der Endpunktpruefung:
  - `yun2024:110` comparator_mean = 1.81 (Beleg ['PMC4319071_table_02_cell_02_02'])
  - `yun2024:110` comparator_standard_deviation = 0.06 (Beleg ['PMC4319071_table_02_cell_02_02'])
  - `yun2024:110` comparator_mean = 158.93 (Beleg ['PMC4319071_table_02_cell_02_04'])
  - `yun2024:110` comparator_standard_deviation = 3.31 (Beleg ['PMC4319071_table_02_cell_02_04'])
  - `yun2024:110` comparator_mean = 3.21 (Beleg ['PMC4319071_table_02_cell_02_06'])

## E2 ohne Prozentpruefung (Arm + Baseline + Endpunkt)

- Verifikation: {'REJECTED': 433, 'VERIFIED': 51, 'INSUFFICIENT_EVIDENCE': 16}
- Armplatz verworfen: 8 ({'dritter_arm': 4, 'anderer_arm': 4})
  - `yun2024:110` intervention_group_size = 456.0 (dritter_arm)
  - `yun2024:111` intervention_group_size = 459.0 (dritter_arm)
  - `yun2024:112` intervention_group_size = 459.0 (dritter_arm)
- Baseline-Zeile verworfen: 22 ({'comparator_mean': 10, 'comparator_standard_deviation': 12})
  - `yun2024:110` comparator_mean = 49.05
  - `yun2024:110` comparator_standard_deviation = 10.62
  - `yun2024:111` comparator_mean = 49.05
- Zellen mit Beleg: 63 · Evidenzabdeckung 1.0
- Kosten: 96891 Tokens gesamt (92687 Prompt, 4204 Antwort, davon 799 Reasoning), 33.2 s Laufzeit
- Feldgenauigkeit 1.0 · Armgenauigkeit 1.0
- Beispiele der Endpunktpruefung:
  - `yun2024:110` comparator_mean = 1.81 (Beleg ['PMC4319071_table_02_cell_02_02'])
  - `yun2024:110` comparator_standard_deviation = 0.06 (Beleg ['PMC4319071_table_02_cell_02_02'])
  - `yun2024:110` comparator_mean = 158.93 (Beleg ['PMC4319071_table_02_cell_02_04'])
  - `yun2024:110` comparator_standard_deviation = 3.31 (Beleg ['PMC4319071_table_02_cell_02_04'])
  - `yun2024:110` comparator_mean = 3.21 (Beleg ['PMC4319071_table_02_cell_02_06'])

## E1 nur Endpunktpruefung

- Verifikation: {'REJECTED': 403, 'VERIFIED': 81, 'INSUFFICIENT_EVIDENCE': 16}
- Zellen mit Beleg: 83 · Evidenzabdeckung 1.0
- Kosten: 96891 Tokens gesamt (92687 Prompt, 4204 Antwort, davon 799 Reasoning), 33.2 s Laufzeit
- Feldgenauigkeit 0.932203 · Armgenauigkeit 0.932203
- Beispiele der Endpunktpruefung:
  - `yun2024:110` comparator_mean = 1.81 (Beleg ['PMC4319071_table_02_cell_02_02'])
  - `yun2024:110` comparator_standard_deviation = 0.06 (Beleg ['PMC4319071_table_02_cell_02_02'])
  - `yun2024:110` comparator_mean = 158.93 (Beleg ['PMC4319071_table_02_cell_02_04'])
  - `yun2024:110` comparator_standard_deviation = 3.31 (Beleg ['PMC4319071_table_02_cell_02_04'])
  - `yun2024:110` comparator_mean = 3.21 (Beleg ['PMC4319071_table_02_cell_02_06'])

## E0 ohne Pruefungen

- Verifikation: {'REJECTED': 11, 'VERIFIED': 89, 'INSUFFICIENT_EVIDENCE': 380, 'DISPUTED': 20}
- Zellen mit Beleg: 83 · Evidenzabdeckung 1.0
- Kosten: 96891 Tokens gesamt (92687 Prompt, 4204 Antwort, davon 799 Reasoning), 33.2 s Laufzeit
- Feldgenauigkeit 0.932203 · Armgenauigkeit 0.932203
