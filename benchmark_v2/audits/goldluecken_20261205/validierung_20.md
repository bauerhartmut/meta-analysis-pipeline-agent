# Validierungsstichprobe: 20 Kontrollfaelle

Lauf `bm_v2_20261205_glm`, Seed **20261205**, Ziehung ohne Zuruecklegen.

- Rahmen: alle Records ohne die 40 Audit-Zeilen, Test-Split ausgeschlossen.
- Rahmenumfang: **115** Faelle, gezogen: **20**.
- Festgelegt vor jeder Einsicht in Werte oder Tabellen dieser Faelle.

Der Bogen (`validierung_20.csv`) enthaelt bewusst **keinen Zahlenwert** und
keine Belegzelle. Die zweite Person sucht den Wert selbst in der Publikation
und traegt Typ, Streuung, Fallzahl am Wert, Population und Urteil ein. Damit
prueft der Bogen, ob das Auditverfahren auch bislang unbekannte Goldprobleme
findet.

| Nr | record_id | Studie | Split | Outcome | Zeitpunkt | Gold-Felder |
| ---: | --- | --- | --- | --- | --- | --- |
| 1 | `bmv2:14866cb4bb5de6ba` | NCT01027754 | dev |  | over the intervention period ( | comparator_events,comparator_group_size,intervention_events,intervention_group_size |
| 2 | `bmv2:3ad5fa38a20d1c59` | NCT01027754 | dev |  | over the intervention period ( | comparator_events,comparator_group_size,intervention_events,intervention_group_size |
| 3 | `bmv2:416c59d8b2d41a43` | NCT01027754 | dev |  | Week 12 | comparator_events,comparator_group_size,intervention_events,intervention_group_size |
| 4 | `bmv2:f5b15caa96aa3baf` | NCT01027754 | dev |  | Week 24 | comparator_events,comparator_group_size,intervention_events,intervention_group_size |
| 5 | `bmv2:ef2c5e3855fa776a` | NCT01166438 | dev |  | 6 months | Complete resolution | comparator_events,comparator_group_size,intervention_events,intervention_group_size |
| 6 | `bmv2:67d937b559c4e694` | NCT01648582 | train |  | Baseline through 26 weeks and  | comparator_group_size,comparator_mean,comparator_standard_deviation,intervention_group_size,intervention_mean,intervention_standard_deviation |
| 7 | `bmv2:34283456ea0bbd42` | NCT02216214 | train |  | From first dose of study drug  | comparator_events,comparator_group_size,intervention_events,intervention_group_size |
| 8 | `bmv2:953fb786cea7ffe4` | NCT02629861 | train |  | Baseline (Day 0), Treatment En | comparator_events,comparator_group_size,intervention_events,intervention_group_size |
| 9 | `bmv2:0d35abbe4cf093af` | NCT03175029 | dev |  | Baseline to Week 13 (12 weeks  | comparator_events,comparator_group_size,intervention_events,intervention_group_size |
| 10 | `bmv2:241451d09e87059d` | NCT03175029 | dev |  | Baseline to Week 13 (12 weeks  | comparator_events,comparator_group_size,intervention_events,intervention_group_size |
| 11 | `bmv2:26948de3bc55f8dc` | NCT03175029 | dev |  | Baseline to Week 13 (12 weeks  | comparator_events,comparator_group_size,intervention_events,intervention_group_size |
| 12 | `bmv2:437b63e43f05d2a8` | NCT03175029 | dev |  | Baseline to Week 13 (12 weeks  | comparator_events,comparator_group_size,intervention_events,intervention_group_size |
| 13 | `bmv2:4e23b4586590f211` | NCT03175029 | dev |  | Baseline to Week 13 (12 weeks  | comparator_events,comparator_group_size,intervention_events,intervention_group_size |
| 14 | `bmv2:8871318d026245e0` | NCT03175029 | dev |  | Baseline to Week 13 (12 weeks  | comparator_events,comparator_group_size,intervention_events,intervention_group_size |
| 15 | `bmv2:9b87d2014d10b142` | NCT03175029 | dev |  | Baseline to Week 13 (12 weeks  | comparator_events,comparator_group_size,intervention_events,intervention_group_size |
| 16 | `bmv2:a8459ed8380c1b5b` | NCT03175029 | dev |  | Baseline to Week 13 (12 weeks  | comparator_events,comparator_group_size,intervention_events,intervention_group_size |
| 17 | `bmv2:c990cf2c32182e3d` | NCT03175029 | dev |  | Baseline to Week 13 (12 weeks  | comparator_events,comparator_group_size,intervention_events,intervention_group_size |
| 18 | `bmv2:dcdfe321730ba785` | NCT03175029 | dev |  | Baseline to Week 13 (12 weeks  | comparator_events,comparator_group_size,intervention_events,intervention_group_size |
| 19 | `bmv2:e7c6eb98a52a520a` | NCT03423121 | train |  | Baseline to 16 weeks | Lithoch | comparator_group_size,comparator_mean,intervention_group_size,intervention_mean |
| 20 | `bmv2:9cab297f5d27b60d` | NCT04633460 | train |  | Assessed 30 minutes after the  | comparator_group_size,comparator_mean,comparator_standard_deviation,intervention_group_size,intervention_mean,intervention_standard_deviation |

Die Auswertung erfolgt zusammen mit den 38 Auditfaellen: Rohuebereinstimmung,
Cohens Kappa, Konfusionsmatrix, Uebereinstimmung je Feld und Konfliktquote
(`22_kappa.py --rater1 A.csv --rater2 B.csv`).

