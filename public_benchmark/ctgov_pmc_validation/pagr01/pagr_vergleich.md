# PAGR-01: Register-Gold gegen Paper-Anchored-Gold

Rein deskriptiv. Das alte Audit (`solvability_audit.csv`) und der alte Freeze
bleiben unveraendert; alle Zahlen des alten Stands stammen aus diesen Dateien.

## Kennzahlen

| Kennzahl | Register-Gold | Paper-Anchored-Gold |
|---|---|---|
| Studien | 23 | 11 (mit Gold) |
| Zellen insgesamt | 130 | 130 |
| Zellen im Gold | 130 | 44 |
| loesbar (R1+R2) | 22 | 44 |
| Loesbarkeitsquote | 16.9% | 33.8% |

## Statusverteilung

| Status | Register-Gold | Paper-Anchored-Gold |
|---|---|---|
| R1 | 18 | 42 |
| R2 | 4 | 2 |
| U1 | 16 | 10 |
| U2 | 8 | 0 |
| U3 | 84 | 76 |

## Direkter Vergleich der Werte

| Kennzahl | Anzahl |
|---|---|
| identische Werte | 36 |
| korrigierte Werte | 8 |
| neue Goldzellen ohne Register-Pendant | 0 |
| aufgeloeste Konflikte (zugunsten der Publikation) | 8 |
| unaufgeloeste Konflikte (U2) | 0 |
| weiterhin nicht loesbare Zellen | 86 |
| Zellen, die loesbar bleiben | 20 |
| Zellen, die neu loesbar werden | 24 |
| Zellen, die nicht mehr loesbar sind | 2 |

Neue Goldzellen ohne Register-Pendant gibt es nicht: das Register berichtet je
Outcome bereits alle Felder (Armgroessen, Mittelwerte, Streuung bzw. Ereignisse).
Der Zugewinn entsteht ausschliesslich dadurch, dass vorhandene Zellen mit einem
belegten Paper-Wert gefuellt werden.

## Jede Korrektur mit Beleg

### NCT01617434:5 (comparator_mean)

- Register: **-0.11** — Publikation: **-0.1** (gedruckt: `-0.1`)
- Stelle: Results, Absatz zur HbA1c-Aenderung nach 26 Wochen
- Beleg: `[−1.3% (−14.2 mmol/mol) vs −0.1% (−1.2 mmol/mol)]`
- Zuordnung: zweiter Wert = Placebo. Register druckt −0,11; die Publikation weist eine Dezimalstelle aus, daher −0,1.

### NCT02145949:4 (intervention_standard_deviation)

- Register: **12.08** — Publikation: **2.93** (gedruckt: `2.93`)
- Stelle: Tabelle 3, Zeile 'Involved leg', EAA 6 Wochen
- Beleg: `|Involved leg|44.81 ± 3.09|38.31 ± 2.39|48.66 ± 3.45|43.87 ± 2.93|0.03 (0.04)|`
- Zuordnung: SD steht hinter dem Mittelwert 43,87 in derselben Zelle. Register 12,08 stammt aus der Zeile 'Contralateral leg' (Placebo Baseline 108,29 ± 12,08) und gehoert nicht zu 'Involved leg'.

### NCT02145949:6 (comparator_standard_deviation)

- Register: **10.69** — Publikation: **2.39** (gedruckt: `2.39`)
- Stelle: Tabelle 3, Zeile 'Involved leg', Placebo 6 Wochen
- Beleg: `|Involved leg|44.81 ± 3.09|38.31 ± 2.39|48.66 ± 3.45|43.87 ± 2.93|0.03 (0.04)|`
- Zuordnung: SD hinter 38,31. Register 10,69 findet sich in dieser Zeile nicht und ist damit nicht belegt.

### NCT03569202:3 (intervention_mean)

- Register: **-24.64** — Publikation: **-24.6** (gedruckt: `-24.6`)
- Stelle: Tabelle 3, Zeile 'OSDI sum score (scale 0-100)', Unterzeile 'ITT', Spalte SIME
- Beleg: `|Symptoms|OSDI sum score (scale 0–100)|ITT|−24.6 ± 16.2 (p < 0.0001) *|−26.5 ± 14.6 (p < 0.0001) *|1.9 (p = 0.66)`
- Zuordnung: erste Wertspalte = SIME (Intervention). Register −24,64; das Paper weist eine Dezimalstelle aus.

### NCT03569202:4 (intervention_standard_deviation)

- Register: **16.186** — Publikation: **16.2** (gedruckt: `16.2`)
- Stelle: Tabelle 3, Zeile 'OSDI sum score (scale 0-100)', ITT, SIME
- Beleg: `|Symptoms|OSDI sum score (scale 0–100)|ITT|−24.6 ± 16.2 (p < 0.0001) *|−26.5 ± 14.6 (p < 0.0001) *|1.9 (p = 0.66)`
- Zuordnung: SD hinter −24,6. Register 16,186; Paper 16,2.

### NCT03569202:5 (comparator_mean)

- Register: **-26.53** — Publikation: **-26.5** (gedruckt: `-26.5`)
- Stelle: Tabelle 3, Zeile 'OSDI sum score (scale 0-100)', ITT, Spalte HA
- Beleg: `|Symptoms|OSDI sum score (scale 0–100)|ITT|−24.6 ± 16.2 (p < 0.0001) *|−26.5 ± 14.6 (p < 0.0001) *|1.9 (p = 0.66)`
- Zuordnung: zweite Wertspalte = HA (Comparator). Register −26,53; Paper −26,5.

### NCT03569202:6 (comparator_standard_deviation)

- Register: **14.62** — Publikation: **14.6** (gedruckt: `14.6`)
- Stelle: Tabelle 3, Zeile 'OSDI sum score (scale 0-100)', ITT, HA
- Beleg: `|Symptoms|OSDI sum score (scale 0–100)|ITT|−24.6 ± 16.2 (p < 0.0001) *|−26.5 ± 14.6 (p < 0.0001) *|1.9 (p = 0.66)`
- Zuordnung: SD hinter −26,5. Register 14,62; Paper 14,6.

### NCT05780424:2 (comparator_group_size)

- Register: **177.0** — Publikation: **178** (gedruckt: `178`)
- Stelle: Tabelle 2, Kopfzeile 'Placebo group (n=178)' und Nenner der Placebo-Spalte
- Beleg: `| | |Sotrovimab group (n=182)|Placebo group (n=178) *|BRII-196 plus BRII-198 group (n=176)`
- Zuordnung: zweite Wertspalte = Placebo (Comparator); Nenner 178 durchgehend. Register 177 ist im Paper nicht belegt.

## Zelluebergaenge gegenueber dem alten Audit

| Uebergang | Zellen |
|---|---|
| R1 -> R1 | 18 |
| R2 -> R1 | 2 |
| R2 -> U3 | 2 |
| U1 -> R1 | 6 |
| U1 -> U1 | 2 |
| U1 -> U3 | 8 |
| U2 -> R1 | 4 |
| U2 -> U1 | 2 |
| U2 -> U3 | 2 |
| U3 -> R1 | 12 |
| U3 -> R2 | 2 |
| U3 -> U1 | 6 |
| U3 -> U3 | 64 |

## Nicht mehr loesbare Zellen

- NCT04817176:1 (intervention_group_size): Armgroessen 26/24 nicht gedruckt; das Paper nennt nur N = 58 gesamt und outcomespezifische n (25/24, 26/23).
- NCT04817176:2 (comparator_group_size): Armgroesse 24 nicht gedruckt; nur N = 58 gesamt.

## Neu loesbare Zellen

- NCT00982228:1 (intervention_group_size): 472 — Tabelle 'No. of subjects', Trial 3583, Spalte IDeg
- NCT00982228:2 (comparator_group_size): 157 — Tabelle 'No. of subjects', Trial 3583, Spalte IGlar
- NCT01617434:3 (intervention_mean): -1.3 — Results, Absatz zur HbA1c-Aenderung nach 26 Wochen
- NCT01617434:5 (comparator_mean): -0.1 — Results, Absatz zur HbA1c-Aenderung nach 26 Wochen
- NCT02145949:1 (intervention_group_size): 19 — Tabelle 3, Kopfzeile 'EAA Group (N = 19)'
- NCT02145949:2 (comparator_group_size): 20 — Tabelle 3, Kopfzeile 'Placebo Group (N = 20)'
- NCT02145949:3 (intervention_mean): 43.87 — Tabelle 3, Zeile 'Involved leg', Spalte '6 Weeks Postop.' der EAA-Gruppe
- NCT02145949:4 (intervention_standard_deviation): 2.93 — Tabelle 3, Zeile 'Involved leg', EAA 6 Wochen
- NCT02145949:5 (comparator_mean): 38.31 — Tabelle 3, Zeile 'Involved leg', Placebo 6 Wochen
- NCT02145949:6 (comparator_standard_deviation): 2.39 — Tabelle 3, Zeile 'Involved leg', Placebo 6 Wochen
- NCT02963935:1 (intervention_group_size): 142 — Tabelle 1, Zeile 'Number of participants, n (N)', Spalte Liraglutide-IBT
- NCT02963935:2 (comparator_group_size): 140 — Tabelle 1, Zeile 'Number of participants, n (N)', Spalte Placebo-IBT
- NCT03569202:1 (intervention_group_size): 26 — Tabelle 3, Kopfzeile 'SIME ITT, n = 26'
- NCT03569202:2 (comparator_group_size): 26 — Tabelle 3, Kopfzeile 'HA ITT, n = 26'
- NCT03569202:3 (intervention_mean): -24.6 — Tabelle 3, Zeile 'OSDI sum score (scale 0-100)', Unterzeile 'ITT', Spalte SIME
- NCT03569202:4 (intervention_standard_deviation): 16.2 — Tabelle 3, Zeile 'OSDI sum score (scale 0-100)', ITT, SIME
- NCT03569202:5 (comparator_mean): -26.5 — Tabelle 3, Zeile 'OSDI sum score (scale 0-100)', ITT, Spalte HA
- NCT03569202:6 (comparator_standard_deviation): 14.6 — Tabelle 3, Zeile 'OSDI sum score (scale 0-100)', ITT, HA
- NCT03689374:3 (intervention_mean): 1.5 — Results, Absatz zur HbA1c-Aenderung bis EOT
- NCT03689374:5 (comparator_mean): 1.2 — Results, Absatz zur HbA1c-Aenderung bis EOT
- NCT05780424:1 (intervention_group_size): 173 — Tabelle 2, Zeile 'Category 1', Nenner der BRII-Spalte
- NCT05780424:2 (comparator_group_size): 178 — Tabelle 2, Kopfzeile 'Placebo group (n=178)' und Nenner der Placebo-Spalte
- NCT05780424:3 (intervention_events): 44 — Tabelle 2, Zeile 'Category 1: can independently do usual activities', BRII-Spalte
- NCT05780424:4 (comparator_events): 40 — Tabelle 2, Zeile 'Category 1', Placebo-Spalte
