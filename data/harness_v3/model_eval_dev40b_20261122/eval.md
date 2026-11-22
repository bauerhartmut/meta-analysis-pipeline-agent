# Harness v3 - Modelllauf (gemessen)

Split: **dev** · Records: 40 · Modell: `gwdg/glm-5.3`

| Variante | TP | FP | FN | Precision | Recall | F1 | Conditional F1 | Evidenzabdeckung | Endpunkt verworfen | Tokens/Record | s/Record |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| E v3-Modellpfad (Endpunktpruefung an) | 55 | 20 | 77 | 0.7333 | 0.4167 | 0.5314 | 0.6215 | 1.0000 | 392 | 2422.3 | 0.83 |
| E0 v3-Modellpfad (Endpunktpruefung aus) | 55 | 20 | 77 | 0.7333 | 0.4167 | 0.5314 | 0.6215 | 1.0000 | 0 | 2422.3 | 0.83 |

## E v3-Modellpfad (Endpunktpruefung an)

- Verifikation: {'REJECTED': 403, 'VERIFIED': 71, 'INSUFFICIENT_EVIDENCE': 26}
- Zellen mit Beleg: 75 · Evidenzabdeckung 1.0
- Kosten: 96891 Tokens gesamt (92687 Prompt, 4204 Antwort, davon 799 Reasoning), 33.2 s Laufzeit
- Feldgenauigkeit 0.932203 · Armgenauigkeit 0.932203
- Beispiele der Endpunktpruefung:
  - `yun2024:110` comparator_mean = 0.12 (Beleg ['PMC4319071_table_02_cell_02_02'])
  - `yun2024:110` comparator_standard_deviation = 0.03 (Beleg ['PMC4319071_table_02_cell_02_02'])
  - `yun2024:110` comparator_mean = 130.53 (Beleg ['PMC4319071_table_02_cell_02_04'])
  - `yun2024:110` comparator_standard_deviation = 2.21 (Beleg ['PMC4319071_table_02_cell_02_04'])
  - `yun2024:110` comparator_mean = 4.75 (Beleg ['PMC4319071_table_02_cell_02_06'])

## E0 v3-Modellpfad (Endpunktpruefung aus)

- Verifikation: {'REJECTED': 11, 'VERIFIED': 79, 'INSUFFICIENT_EVIDENCE': 390, 'DISPUTED': 20}
- Zellen mit Beleg: 75 · Evidenzabdeckung 1.0
- Kosten: 96891 Tokens gesamt (92687 Prompt, 4204 Antwort, davon 799 Reasoning), 33.2 s Laufzeit
- Feldgenauigkeit 0.932203 · Armgenauigkeit 0.932203
