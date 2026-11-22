# Harness v3 - Modelllauf (gemessen)

Split: **dev** · Records: 40 · Modell: `gwdg/glm-5.3`

| Variante | TP | FP | FN | Precision | Recall | F1 | Conditional F1 | Evidenzabdeckung | Endpunkt verworfen | Tokens/Record | s/Record |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| E v3-Modellpfad (Endpunktpruefung an) | 48 | 19 | 84 | 0.7164 | 0.3636 | 0.4824 | 0.5963 | 1.0000 | 392 | 2272.5 | 0.97 |
| E0 v3-Modellpfad (Endpunktpruefung aus) | 48 | 19 | 84 | 0.7164 | 0.3636 | 0.4824 | 0.5963 | 1.0000 | 0 | 2272.5 | 0.97 |

## E v3-Modellpfad (Endpunktpruefung an)

- Verifikation: {'VERIFIED': 74, 'REJECTED': 400, 'INSUFFICIENT_EVIDENCE': 24}
- Zellen mit Beleg: 67 · Evidenzabdeckung 1.0
- Kosten: 90901 Tokens gesamt (86754 Prompt, 4147 Antwort, davon 1005 Reasoning), 38.8 s Laufzeit
- Feldgenauigkeit 0.923077 · Armgenauigkeit 0.923077
- Beispiele der Endpunktpruefung:
  - `yun2024:110` comparator_mean = 0.12 (Beleg ['PMC4319071_table_02_cell_02_02'])
  - `yun2024:110` comparator_standard_deviation = 0.03 (Beleg ['PMC4319071_table_02_cell_02_02'])
  - `yun2024:110` comparator_mean = 130.53 (Beleg ['PMC4319071_table_02_cell_02_04'])
  - `yun2024:110` comparator_standard_deviation = 2.21 (Beleg ['PMC4319071_table_02_cell_02_04'])
  - `yun2024:110` comparator_mean = 4.75 (Beleg ['PMC4319071_table_02_cell_02_06'])

## E0 v3-Modellpfad (Endpunktpruefung aus)

- Verifikation: {'VERIFIED': 82, 'INSUFFICIENT_EVIDENCE': 388, 'DISPUTED': 20, 'REJECTED': 8}
- Zellen mit Beleg: 67 · Evidenzabdeckung 1.0
- Kosten: 90901 Tokens gesamt (86754 Prompt, 4147 Antwort, davon 1005 Reasoning), 38.8 s Laufzeit
- Feldgenauigkeit 0.923077 · Armgenauigkeit 0.923077
