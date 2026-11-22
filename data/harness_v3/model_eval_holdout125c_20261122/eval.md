# Harness v3 - Modelllauf (gemessen)

Split: **holdout** · Records: 125 · Modell: `gwdg/glm-5.3`

| Variante | TP | FP | FN | Precision | Recall | F1 | Conditional F1 | Evidenzabdeckung | Arm verworfen | Prozent verworfen | Baseline verworfen | Endpunkt verworfen | Tokens/Record | s/Record |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| E v3-Modellpfad (Arm- + Prozent- + Baseline- + Endpunktpruefung) | 199 | 101 | 265 | 0.6633 | 0.4289 | 0.5209 | 0.5606 | 1.0000 | 12 | 3 | 146 | 1655 | 2538.4 | 1.23 |
| E3 ohne Baselinepruefung (Arm + Prozent + Endpunkt) | 197 | 104 | 267 | 0.6545 | 0.4246 | 0.5150 | 0.5495 | 1.0000 | 12 | 3 | 0 | 1655 | 2538.4 | 1.23 |
| E2 ohne Prozentpruefung (Arm + Baseline + Endpunkt) | 199 | 104 | 265 | 0.6568 | 0.4289 | 0.5189 | 0.5582 | 1.0000 | 12 | 0 | 146 | 1655 | 2538.4 | 1.23 |
| E1 nur Endpunktpruefung | 197 | 107 | 267 | 0.6480 | 0.4246 | 0.5130 | 0.5472 | 1.0000 | 0 | 0 | 0 | 1655 | 2538.4 | 1.23 |
| E0 ohne Pruefungen | 197 | 107 | 267 | 0.6480 | 0.4246 | 0.5130 | 0.5503 | 1.0000 | 0 | 0 | 0 | 0 | 2538.4 | 1.23 |

## E v3-Modellpfad (Arm- + Prozent- + Baseline- + Endpunktpruefung)

- Verifikation: {'VERIFIED': 510, 'REJECTED': 1883, 'DISPUTED': 2, 'INSUFFICIENT_EVIDENCE': 76}
- Armplatz verworfen: 12 ({'widerspruch': 9, 'dritter_arm': 3})
  - `yun2024:550` comparator_group_size = 6.0 (widerspruch)
  - `yun2024:550` comparator_group_size = 5.0 (dritter_arm)
  - `yun2024:550` comparator_group_size = 2.0 (widerspruch)
- Prozentwert verworfen: 3 ({'intervention_mean': 2, 'comparator_mean': 1})
  - `yun2024:187` intervention_mean = 49%
  - `yun2024:544` intervention_mean = 65 %
  - `yun2024:544` comparator_mean = 53 %
- Baseline-Zeile verworfen: 146 ({'intervention_standard_deviation': 19, 'comparator_events': 54, 'comparator_mean': 5, 'comparator_standard_deviation': 10, 'intervention_events': 41, 'intervention_group_size': 8, 'comparator_group_size': 8, 'intervention_mean': 1})
  - `yun2024:134` intervention_standard_deviation = 66.3
  - `yun2024:134` intervention_standard_deviation = 4.2
  - `yun2024:134` intervention_standard_deviation = 3.6
- Zellen mit Beleg: 325 · Evidenzabdeckung 1.0
- Kosten: 317294 Tokens gesamt (295767 Prompt, 21527 Antwort, davon 4074 Reasoning), 154.0 s Laufzeit
- Feldgenauigkeit 0.892377 · Armgenauigkeit 0.919283
- Beispiele der Endpunktpruefung:
  - `yun2024:134` intervention_standard_deviation = 4.6 (Beleg ['PMC4574984_table_01_cell_01_01'])
  - `yun2024:134` intervention_standard_deviation = 5.1 (Beleg ['PMC4574984_table_01_cell_01_02'])
  - `yun2024:134` intervention_standard_deviation = 70.9 (Beleg ['PMC4574984_table_01_cell_02_02'])
  - `yun2024:134` intervention_standard_deviation = 69.3 (Beleg ['PMC4574984_table_01_cell_05_01'])
  - `yun2024:134` intervention_standard_deviation = 67.8 (Beleg ['PMC4574984_table_01_cell_05_02'])

## E3 ohne Baselinepruefung (Arm + Prozent + Endpunkt)

- Verifikation: {'VERIFIED': 653, 'REJECTED': 1737, 'DISPUTED': 5, 'INSUFFICIENT_EVIDENCE': 76}
- Armplatz verworfen: 12 ({'widerspruch': 9, 'dritter_arm': 3})
  - `yun2024:550` comparator_group_size = 6.0 (widerspruch)
  - `yun2024:550` comparator_group_size = 5.0 (dritter_arm)
  - `yun2024:550` comparator_group_size = 2.0 (widerspruch)
- Prozentwert verworfen: 3 ({'intervention_mean': 2, 'comparator_mean': 1})
  - `yun2024:187` intervention_mean = 49%
  - `yun2024:544` intervention_mean = 65 %
  - `yun2024:544` comparator_mean = 53 %
- Zellen mit Beleg: 327 · Evidenzabdeckung 1.0
- Kosten: 317294 Tokens gesamt (295767 Prompt, 21527 Antwort, davon 4074 Reasoning), 154.0 s Laufzeit
- Feldgenauigkeit 0.895455 · Armgenauigkeit 0.918182
- Beispiele der Endpunktpruefung:
  - `yun2024:134` intervention_standard_deviation = 4.6 (Beleg ['PMC4574984_table_01_cell_01_01'])
  - `yun2024:134` intervention_standard_deviation = 5.1 (Beleg ['PMC4574984_table_01_cell_01_02'])
  - `yun2024:134` intervention_standard_deviation = 70.9 (Beleg ['PMC4574984_table_01_cell_02_02'])
  - `yun2024:134` intervention_standard_deviation = 69.3 (Beleg ['PMC4574984_table_01_cell_05_01'])
  - `yun2024:134` intervention_standard_deviation = 67.8 (Beleg ['PMC4574984_table_01_cell_05_02'])

## E2 ohne Prozentpruefung (Arm + Baseline + Endpunkt)

- Verifikation: {'VERIFIED': 513, 'REJECTED': 1880, 'DISPUTED': 2, 'INSUFFICIENT_EVIDENCE': 76}
- Armplatz verworfen: 12 ({'widerspruch': 9, 'dritter_arm': 3})
  - `yun2024:550` comparator_group_size = 6.0 (widerspruch)
  - `yun2024:550` comparator_group_size = 5.0 (dritter_arm)
  - `yun2024:550` comparator_group_size = 2.0 (widerspruch)
- Baseline-Zeile verworfen: 146 ({'intervention_standard_deviation': 19, 'comparator_events': 54, 'comparator_mean': 5, 'comparator_standard_deviation': 10, 'intervention_events': 41, 'intervention_group_size': 8, 'comparator_group_size': 8, 'intervention_mean': 1})
  - `yun2024:134` intervention_standard_deviation = 66.3
  - `yun2024:134` intervention_standard_deviation = 4.2
  - `yun2024:134` intervention_standard_deviation = 3.6
- Zellen mit Beleg: 328 · Evidenzabdeckung 1.0
- Kosten: 317294 Tokens gesamt (295767 Prompt, 21527 Antwort, davon 4074 Reasoning), 154.0 s Laufzeit
- Feldgenauigkeit 0.892377 · Armgenauigkeit 0.919283
- Beispiele der Endpunktpruefung:
  - `yun2024:134` intervention_standard_deviation = 4.6 (Beleg ['PMC4574984_table_01_cell_01_01'])
  - `yun2024:134` intervention_standard_deviation = 5.1 (Beleg ['PMC4574984_table_01_cell_01_02'])
  - `yun2024:134` intervention_standard_deviation = 70.9 (Beleg ['PMC4574984_table_01_cell_02_02'])
  - `yun2024:134` intervention_standard_deviation = 69.3 (Beleg ['PMC4574984_table_01_cell_05_01'])
  - `yun2024:134` intervention_standard_deviation = 67.8 (Beleg ['PMC4574984_table_01_cell_05_02'])

## E1 nur Endpunktpruefung

- Verifikation: {'VERIFIED': 668, 'REJECTED': 1722, 'DISPUTED': 5, 'INSUFFICIENT_EVIDENCE': 76}
- Zellen mit Beleg: 330 · Evidenzabdeckung 1.0
- Kosten: 317294 Tokens gesamt (295767 Prompt, 21527 Antwort, davon 4074 Reasoning), 154.0 s Laufzeit
- Feldgenauigkeit 0.895455 · Armgenauigkeit 0.918182
- Beispiele der Endpunktpruefung:
  - `yun2024:134` intervention_standard_deviation = 4.6 (Beleg ['PMC4574984_table_01_cell_01_01'])
  - `yun2024:134` intervention_standard_deviation = 5.1 (Beleg ['PMC4574984_table_01_cell_01_02'])
  - `yun2024:134` intervention_standard_deviation = 70.9 (Beleg ['PMC4574984_table_01_cell_02_02'])
  - `yun2024:134` intervention_standard_deviation = 69.3 (Beleg ['PMC4574984_table_01_cell_05_01'])
  - `yun2024:134` intervention_standard_deviation = 67.8 (Beleg ['PMC4574984_table_01_cell_05_02'])

## E0 ohne Pruefungen

- Verifikation: {'VERIFIED': 2297, 'REJECTED': 67, 'DISPUTED': 27, 'INSUFFICIENT_EVIDENCE': 80}
- Zellen mit Beleg: 330 · Evidenzabdeckung 1.0
- Kosten: 317294 Tokens gesamt (295767 Prompt, 21527 Antwort, davon 4074 Reasoning), 154.0 s Laufzeit
- Feldgenauigkeit 0.895455 · Armgenauigkeit 0.918182
