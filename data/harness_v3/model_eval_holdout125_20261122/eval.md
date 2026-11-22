# Harness v3 - Modelllauf (gemessen)

Split: **holdout** · Records: 125 · Modell: `gwdg/glm-5.3`

| Variante | TP | FP | FN | Precision | Recall | F1 | Conditional F1 | Evidenzabdeckung | Arm verworfen | Prozent verworfen | Baseline verworfen | Endpunkt verworfen | Tokens/Record | s/Record |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| E v3-Modellpfad (Arm- + Prozent- + Baseline- + Endpunktpruefung) | 191 | 99 | 273 | 0.6586 | 0.4116 | 0.5066 | 0.5457 | 1.0000 | 19 | 3 | 146 | 1655 | 2538.4 | 1.23 |
| E3 ohne Baselinepruefung (Arm + Prozent + Endpunkt) | 190 | 104 | 274 | 0.6463 | 0.4095 | 0.5013 | 0.5352 | 1.0000 | 19 | 3 | 0 | 1655 | 2538.4 | 1.23 |
| E2 ohne Prozentpruefung (Arm + Baseline + Endpunkt) | 191 | 102 | 273 | 0.6519 | 0.4116 | 0.5046 | 0.5434 | 1.0000 | 19 | 0 | 146 | 1655 | 2538.4 | 1.23 |
| E1 nur Endpunktpruefung | 197 | 107 | 267 | 0.6480 | 0.4246 | 0.5130 | 0.5472 | 1.0000 | 0 | 0 | 0 | 1655 | 2538.4 | 1.23 |
| E0 ohne Pruefungen | 197 | 107 | 267 | 0.6480 | 0.4246 | 0.5130 | 0.5503 | 1.0000 | 0 | 0 | 0 | 0 | 2538.4 | 1.23 |

## E v3-Modellpfad (Arm- + Prozent- + Baseline- + Endpunktpruefung)

- Verifikation: {'VERIFIED': 503, 'REJECTED': 1890, 'DISPUTED': 2, 'INSUFFICIENT_EVIDENCE': 76}
- Armplatz verworfen: 19 ({'widerspruch': 15, 'dritter_arm': 4})
  - `yun2024:158` comparator_group_size = 459.0 (widerspruch)
  - `yun2024:159` comparator_group_size = 459.0 (widerspruch)
  - `yun2024:160` comparator_group_size = 459.0 (widerspruch)
- Prozentwert verworfen: 3 ({'intervention_mean': 2, 'comparator_mean': 1})
  - `yun2024:187` intervention_mean = 49%
  - `yun2024:544` intervention_mean = 65 %
  - `yun2024:544` comparator_mean = 53 %
- Baseline-Zeile verworfen: 146 ({'intervention_standard_deviation': 19, 'comparator_events': 54, 'comparator_mean': 5, 'comparator_standard_deviation': 10, 'intervention_events': 41, 'intervention_group_size': 8, 'comparator_group_size': 8, 'intervention_mean': 1})
  - `yun2024:134` intervention_standard_deviation = 11.0
  - `yun2024:134` intervention_standard_deviation = 2.1
  - `yun2024:134` intervention_standard_deviation = 16.6
- Zellen mit Beleg: 315 · Evidenzabdeckung 1.0
- Kosten: 317294 Tokens gesamt (295767 Prompt, 21527 Antwort, davon 4074 Reasoning), 154.0 s Laufzeit
- Feldgenauigkeit 0.892523 · Armgenauigkeit 0.915888
- Beispiele der Endpunktpruefung:
  - `yun2024:134` intervention_standard_deviation = 73.0 (Beleg ['PMC4574984_table_01_cell_01_01'])
  - `yun2024:134` intervention_standard_deviation = 73.9 (Beleg ['PMC4574984_table_01_cell_01_02'])
  - `yun2024:134` intervention_standard_deviation = 9.2 (Beleg ['PMC4574984_table_01_cell_02_02'])
  - `yun2024:134` intervention_standard_deviation = 6.4 (Beleg ['PMC4574984_table_01_cell_05_01'])
  - `yun2024:134` intervention_standard_deviation = 4.0 (Beleg ['PMC4574984_table_01_cell_05_02'])

## E3 ohne Baselinepruefung (Arm + Prozent + Endpunkt)

- Verifikation: {'VERIFIED': 646, 'REJECTED': 1744, 'DISPUTED': 5, 'INSUFFICIENT_EVIDENCE': 76}
- Armplatz verworfen: 19 ({'widerspruch': 15, 'dritter_arm': 4})
  - `yun2024:158` comparator_group_size = 459.0 (widerspruch)
  - `yun2024:159` comparator_group_size = 459.0 (widerspruch)
  - `yun2024:160` comparator_group_size = 459.0 (widerspruch)
- Prozentwert verworfen: 3 ({'intervention_mean': 2, 'comparator_mean': 1})
  - `yun2024:187` intervention_mean = 49%
  - `yun2024:544` intervention_mean = 65 %
  - `yun2024:544` comparator_mean = 53 %
- Zellen mit Beleg: 320 · Evidenzabdeckung 1.0
- Kosten: 317294 Tokens gesamt (295767 Prompt, 21527 Antwort, davon 4074 Reasoning), 154.0 s Laufzeit
- Feldgenauigkeit 0.892019 · Armgenauigkeit 0.915493
- Beispiele der Endpunktpruefung:
  - `yun2024:134` intervention_standard_deviation = 73.0 (Beleg ['PMC4574984_table_01_cell_01_01'])
  - `yun2024:134` intervention_standard_deviation = 73.9 (Beleg ['PMC4574984_table_01_cell_01_02'])
  - `yun2024:134` intervention_standard_deviation = 9.2 (Beleg ['PMC4574984_table_01_cell_02_02'])
  - `yun2024:134` intervention_standard_deviation = 6.4 (Beleg ['PMC4574984_table_01_cell_05_01'])
  - `yun2024:134` intervention_standard_deviation = 4.0 (Beleg ['PMC4574984_table_01_cell_05_02'])

## E2 ohne Prozentpruefung (Arm + Baseline + Endpunkt)

- Verifikation: {'VERIFIED': 506, 'REJECTED': 1887, 'DISPUTED': 2, 'INSUFFICIENT_EVIDENCE': 76}
- Armplatz verworfen: 19 ({'widerspruch': 15, 'dritter_arm': 4})
  - `yun2024:158` comparator_group_size = 459.0 (widerspruch)
  - `yun2024:159` comparator_group_size = 459.0 (widerspruch)
  - `yun2024:160` comparator_group_size = 459.0 (widerspruch)
- Baseline-Zeile verworfen: 146 ({'intervention_standard_deviation': 19, 'comparator_events': 54, 'comparator_mean': 5, 'comparator_standard_deviation': 10, 'intervention_events': 41, 'intervention_group_size': 8, 'comparator_group_size': 8, 'intervention_mean': 1})
  - `yun2024:134` intervention_standard_deviation = 11.0
  - `yun2024:134` intervention_standard_deviation = 2.1
  - `yun2024:134` intervention_standard_deviation = 16.6
- Zellen mit Beleg: 318 · Evidenzabdeckung 1.0
- Kosten: 317294 Tokens gesamt (295767 Prompt, 21527 Antwort, davon 4074 Reasoning), 154.0 s Laufzeit
- Feldgenauigkeit 0.892523 · Armgenauigkeit 0.915888
- Beispiele der Endpunktpruefung:
  - `yun2024:134` intervention_standard_deviation = 73.0 (Beleg ['PMC4574984_table_01_cell_01_01'])
  - `yun2024:134` intervention_standard_deviation = 73.9 (Beleg ['PMC4574984_table_01_cell_01_02'])
  - `yun2024:134` intervention_standard_deviation = 9.2 (Beleg ['PMC4574984_table_01_cell_02_02'])
  - `yun2024:134` intervention_standard_deviation = 6.4 (Beleg ['PMC4574984_table_01_cell_05_01'])
  - `yun2024:134` intervention_standard_deviation = 4.0 (Beleg ['PMC4574984_table_01_cell_05_02'])

## E1 nur Endpunktpruefung

- Verifikation: {'VERIFIED': 668, 'REJECTED': 1722, 'DISPUTED': 5, 'INSUFFICIENT_EVIDENCE': 76}
- Zellen mit Beleg: 330 · Evidenzabdeckung 1.0
- Kosten: 317294 Tokens gesamt (295767 Prompt, 21527 Antwort, davon 4074 Reasoning), 154.0 s Laufzeit
- Feldgenauigkeit 0.895455 · Armgenauigkeit 0.918182
- Beispiele der Endpunktpruefung:
  - `yun2024:134` intervention_standard_deviation = 73.0 (Beleg ['PMC4574984_table_01_cell_01_01'])
  - `yun2024:134` intervention_standard_deviation = 73.9 (Beleg ['PMC4574984_table_01_cell_01_02'])
  - `yun2024:134` intervention_standard_deviation = 9.2 (Beleg ['PMC4574984_table_01_cell_02_02'])
  - `yun2024:134` intervention_standard_deviation = 6.4 (Beleg ['PMC4574984_table_01_cell_05_01'])
  - `yun2024:134` intervention_standard_deviation = 4.0 (Beleg ['PMC4574984_table_01_cell_05_02'])

## E0 ohne Pruefungen

- Verifikation: {'VERIFIED': 2297, 'REJECTED': 67, 'DISPUTED': 27, 'INSUFFICIENT_EVIDENCE': 80}
- Zellen mit Beleg: 330 · Evidenzabdeckung 1.0
- Kosten: 317294 Tokens gesamt (295767 Prompt, 21527 Antwort, davon 4074 Reasoning), 154.0 s Laufzeit
- Feldgenauigkeit 0.895455 · Armgenauigkeit 0.918182
