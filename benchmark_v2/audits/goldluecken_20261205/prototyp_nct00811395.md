# Leseprototyp: sind die 9 Faelle eindeutig loesbar?

Studie `NCT00811395`, Snapshot `2026-12-05_2134`, Text `benchmark_v2/runs/bm_v2_20261205_glm/texts/PMC5433345.txt`.
Rein lesend, nichts repariert, keine Regel aktiviert.

## Ergebnis

| Urteil | Faelle | Bedeutung |
| --- | ---: | --- |
| `eindeutig` | 0 | Gold-Kontext und Zeilenlabel bestimmen genau eine Zeile |
| `outcome_und_zeitpunkt_trennen_aber_label_fehlt` | 0 | genau ein Record, aber kein Labelbezug |
| `mehrdeutig` | 9 | mehrere Records teilen Outcome und Zeitpunkt |

## Einzelfaelle

| # | record_id | Feld | Wert | Records mit gleichem Outcome+Zeitpunkt | Zeilenlabel im Text | Urteil |
| ---: | --- | --- | ---: | ---: | --- | --- |
| 1 | `a5575e` | `intervention_group_size` | 41 | 3 | ; Age, y, mean (SD); Caucasian, n (%); Adverse event; MRI outcome | `mehrdeutig` |
| 2 | `a5575e` | `intervention_events` | 2 | 3 | Secondary progressive; Mean (SD); Median (range); Any adverse event leading to discontinua | `mehrdeutig` |
| 3 | `1df6a7` | `intervention_group_size` | 41 | 4 | ; Age, y, mean (SD); Caucasian, n (%); Adverse event; MRI outcome | `mehrdeutig` |
| 4 | `1df6a7` | `intervention_events` | 5 | 4 | Secondary progressive; Time since first diagnosis of MS, y, mean (SD); Median (range); Any | `mehrdeutig` |
| 5 | `1e8089` | `intervention_group_size` | 42 | 4 | ; Age, y, mean (SD); Adverse event; MRI outcome | `mehrdeutig` |
| 6 | `0bff0a` | `intervention_group_size` | 41 | 3 | ; Age, y, mean (SD); Caucasian, n (%); Adverse event; MRI outcome | `mehrdeutig` |
| 7 | `0bff0a` | `intervention_events` | 7 | 3 | ; Age, y, mean (SD); Secondary progressive; Time since first diagnosis of MS, y, mean (SD) | `mehrdeutig` |
| 8 | `4ddecb` | `comparator_group_size` | 41 | 2 | ; Age, y, mean (SD); Caucasian, n (%); Adverse event; MRI outcome | `mehrdeutig` |
| 9 | `549414` | `intervention_group_size` | 42 | 2 | ; Age, y, mean (SD); Adverse event; MRI outcome | `mehrdeutig` |

## Warum das die Grenze zeigt

Die Gold-Records dieser Studie tragen im Kontext nur ein grobes Outcome
(`Overview of Adverse Events [AE]`, `Overview of AE With Potential Risk of
Occurence`) und denselben Zeitpunkt. Was sie unterscheidet — das Ereignis,
also das Zeilenlabel der Tabelle — steht **nicht** im Gold.

Damit ist die Zuordnung nicht durch Regelanwendung zu gewinnen, sondern nur
durch eine Entscheidung: entweder das Gold um das Zeilenlabel erweitern oder
die Zelle offen lassen. Zahlennaehe hilft nicht, weil dieselben Werte in
mehreren Zeilen gedruckt sind.

Genau die Evidenzfelder, die hier fehlen (Tabellen-ID, Zeilenlabel,
Spaltenlabel, Zuordnungssicherheit), stehen im Schema
`evidence_datensatz_schema.md`.

