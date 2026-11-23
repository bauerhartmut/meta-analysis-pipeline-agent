# Phase 0 - Einzelfallmatrix der v3-Verluste

Erzeugt: 2026-11-23T10:10:07 · Holdout, E alle Pruefungen, 125 Records, kein Netzlauf.

Reproduktion der eingefrorenen Zahl (199/101/265): **getroffen** - ist 199/101/265.

Zellzerlegung: 187 beide richtig · 12 nur v3 · **167 nur v2 (verloren)** · 98 beide falsch = 464 Goldzellen; v3-TP 199 (eingefroren: 199).

Die dokumentierte Zahl 172 ist unter dieser Zuordnung nicht exakt reproduzierbar; 172 + 182 + 12 + 98 = 464, aber v3-korrekt waeren dann nur 194 statt 199. Die reproduzierte Zerlegung steht oben.

## Klassen

| Klasse | Faelle | dokumentiert |
|---|---:|---:|
| sonstige | 73 | - |
| falscher_wert | 33 | 38 |
| wert_nicht_woertlich | 31 | 31 |
| spaltenkopf_anderer_arm | 17 | 17 |
| zeile_anderer_endpunkt | 4 | 4 |
| baseline_eigenschaft | 4 | 4 |
| gruppengroesse_widerspruch | 3 | 3 |
| prozent_statt_mittelwert | 2 | 2 |

## Stufen

| Stufe | Faelle |
|---|---:|
| 3_kandidatengenerierung | 55 |
| 7_ausgabe_wert | 33 |
| 5_evidenz | 31 |
| 4_semantik_arm | 17 |
| 6_konfliktaufloesung | 14 |
| 4_semantik_endpunkt | 8 |
| 2_retrieval | 4 |
| 4_semantik_armplatz | 3 |
| 4_semantik_statistik | 2 |

## Reparaturpotenzial (nur Diagnose)

- Goldwert steht irgendwo im Dokument: 163
- Goldwert steht in einer Tabellenzelle: 47
- davon mit Armhinweis in Kopf/Zeile: 29
- ohne jede Fundstelle: 4

## Faelle

| Record | Feld | Arm | Gold | v3 | Ursache | Stufe | Wert im Dok. | Armhinweis |
|---|---|---|---:|---|---|---|---:|---:|
| `yun2024:131` | comparator_group_size | comparator | 326 | INSUFFICIENT_EVIDENCE | spaltenkopf_anderer_arm | 4_semantik_arm | 13 | 0 |
| `yun2024:131` | comparator_events | comparator | 241 | INSUFFICIENT_EVIDENCE | spaltenkopf_anderer_arm | 4_semantik_arm | 4 | 0 |
| `yun2024:132` | comparator_group_size | comparator | 326 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 13 | 0 |
| `yun2024:132` | comparator_events | comparator | 261 | INSUFFICIENT_EVIDENCE | spaltenkopf_anderer_arm | 4_semantik_arm | 3 | 0 |
| `yun2024:133` | comparator_group_size | comparator | 326 | INSUFFICIENT_EVIDENCE | spaltenkopf_anderer_arm | 4_semantik_arm | 13 | 0 |
| `yun2024:136` | comparator_group_size | comparator | 326 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 13 | 0 |
| `yun2024:160` | intervention_group_size | intervention | 592 | INSUFFICIENT_EVIDENCE | spaltenkopf_anderer_arm | 4_semantik_arm | 5 | 1 |
| `yun2024:160` | intervention_mean | intervention | 0.61 | 0.62 | falscher_wert_ausgegeben | 7_ausgabe_wert | 6 | 1 |
| `yun2024:160` | comparator_mean | comparator | 0.66 | 0.61 | falscher_wert_ausgegeben | 7_ausgabe_wert | 3 | 1 |
| `yun2024:161` | intervention_group_size | intervention | 560 | INSUFFICIENT_EVIDENCE | spaltenkopf_anderer_arm | 4_semantik_arm | 5 | 1 |
| `yun2024:163` | intervention_mean | intervention | 0.69 | 0.66 | falscher_wert_ausgegeben | 7_ausgabe_wert | 3 | 2 |
| `yun2024:164` | intervention_group_size | intervention | 21 | INSUFFICIENT_EVIDENCE | spaltenkopf_anderer_arm | 4_semantik_arm | 2 | 0 |
| `yun2024:165` | intervention_group_size | intervention | 21 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 2 | 0 |
| `yun2024:165` | intervention_mean | intervention | 34.57 | INSUFFICIENT_EVIDENCE | spaltenkopf_anderer_arm | 4_semantik_arm | 2 | 0 |
| `yun2024:165` | intervention_standard_deviation | intervention | 14.64 | INSUFFICIENT_EVIDENCE | spaltenkopf_anderer_arm | 4_semantik_arm | 2 | 0 |
| `yun2024:165` | comparator_group_size | comparator | 21 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 2 | 0 |
| `yun2024:166` | intervention_group_size | intervention | 21 | INSUFFICIENT_EVIDENCE | spaltenkopf_anderer_arm | 4_semantik_arm | 2 | 0 |
| `yun2024:191` | intervention_group_size | intervention | 125 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 2 | 0 |
| `yun2024:191` | comparator_group_size | comparator | 133 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 2 | 0 |
| `yun2024:194` | intervention_group_size | intervention | 169 | INSUFFICIENT_EVIDENCE | wert_nicht_woertlich | 5_evidenz | 2 | 0 |
| `yun2024:194` | comparator_group_size | comparator | 167 | INSUFFICIENT_EVIDENCE | wert_nicht_woertlich | 5_evidenz | 2 | 1 |
| `yun2024:195` | intervention_group_size | intervention | 19 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 5 | 0 |
| `yun2024:195` | intervention_mean | intervention | 1.84 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 3 | 0 |
| `yun2024:195` | comparator_group_size | comparator | 21 | CONFLICTING_EVIDENCE | konflikt | 6_konfliktaufloesung | 9 | 3 |
| `yun2024:195` | comparator_mean | comparator | 0 | CONFLICTING_EVIDENCE | konflikt | 6_konfliktaufloesung | 99 | 0 |
| `yun2024:197` | intervention_group_size | intervention | 38 | INSUFFICIENT_EVIDENCE | spaltenkopf_anderer_arm | 4_semantik_arm | 2 | 0 |
| `yun2024:198` | intervention_group_size | intervention | 38 | INSUFFICIENT_EVIDENCE | spaltenkopf_anderer_arm | 4_semantik_arm | 2 | 0 |
| `yun2024:199` | intervention_group_size | intervention | 38 | INSUFFICIENT_EVIDENCE | spaltenkopf_anderer_arm | 4_semantik_arm | 2 | 0 |
| `yun2024:200` | intervention_group_size | intervention | 38 | INSUFFICIENT_EVIDENCE | spaltenkopf_anderer_arm | 4_semantik_arm | 2 | 0 |
| `yun2024:201` | intervention_group_size | intervention | 38 | INSUFFICIENT_EVIDENCE | spaltenkopf_anderer_arm | 4_semantik_arm | 2 | 0 |
| `yun2024:239` | intervention_group_size | intervention | 12 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 5 | 0 |
| `yun2024:239` | intervention_mean | intervention | 0.11 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 2 | 0 |
| `yun2024:239` | intervention_standard_deviation | intervention | 0.81 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 3 | 0 |
| `yun2024:239` | comparator_group_size | comparator | 12 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 5 | 0 |
| `yun2024:239` | comparator_mean | comparator | -0.25 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 3 | 0 |
| `yun2024:239` | comparator_standard_deviation | comparator | 0.71 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 2 | 0 |
| `yun2024:240` | intervention_group_size | intervention | 12 | INSUFFICIENT_EVIDENCE | wert_nicht_woertlich | 5_evidenz | 5 | 0 |
| `yun2024:240` | comparator_group_size | comparator | 12 | INSUFFICIENT_EVIDENCE | wert_nicht_woertlich | 5_evidenz | 5 | 0 |
| `yun2024:241` | intervention_group_size | intervention | 12 | INSUFFICIENT_EVIDENCE | wert_nicht_woertlich | 5_evidenz | 5 | 0 |
| `yun2024:241` | comparator_group_size | comparator | 12 | INSUFFICIENT_EVIDENCE | wert_nicht_woertlich | 5_evidenz | 5 | 0 |
| `yun2024:242` | intervention_group_size | intervention | 12 | INSUFFICIENT_EVIDENCE | wert_nicht_woertlich | 5_evidenz | 5 | 0 |
| `yun2024:242` | comparator_group_size | comparator | 12 | INSUFFICIENT_EVIDENCE | wert_nicht_woertlich | 5_evidenz | 5 | 0 |
| `yun2024:243` | intervention_group_size | intervention | 12 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 5 | 0 |
| `yun2024:243` | intervention_mean | intervention | 0.13 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 2 | 0 |
| `yun2024:243` | intervention_standard_deviation | intervention | 0.82 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 2 | 0 |
| `yun2024:243` | comparator_group_size | comparator | 12 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 5 | 0 |
| `yun2024:243` | comparator_mean | comparator | -0.25 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 3 | 0 |
| `yun2024:243` | comparator_standard_deviation | comparator | 0.71 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 2 | 0 |
| `yun2024:256` | intervention_group_size | intervention | 38 | INSUFFICIENT_EVIDENCE | wert_nicht_woertlich | 5_evidenz | 9 | 0 |
| `yun2024:256` | comparator_group_size | comparator | 39 | INSUFFICIENT_EVIDENCE | wert_nicht_woertlich | 5_evidenz | 9 | 0 |
| `yun2024:258` | intervention_group_size | intervention | 38 | INSUFFICIENT_EVIDENCE | wert_nicht_woertlich | 5_evidenz | 9 | 0 |
| `yun2024:258` | comparator_group_size | comparator | 39 | INSUFFICIENT_EVIDENCE | wert_nicht_woertlich | 5_evidenz | 9 | 0 |
| `yun2024:259` | intervention_group_size | intervention | 38 | INSUFFICIENT_EVIDENCE | wert_nicht_woertlich | 5_evidenz | 9 | 0 |
| `yun2024:259` | comparator_group_size | comparator | 39 | INSUFFICIENT_EVIDENCE | wert_nicht_woertlich | 5_evidenz | 9 | 0 |
| `yun2024:363` | intervention_group_size | intervention | 20 | INSUFFICIENT_EVIDENCE | wert_nicht_woertlich | 5_evidenz | 17 | 0 |
| `yun2024:363` | intervention_standard_deviation | intervention | 25.6 | 23.1 | falscher_wert_ausgegeben | 7_ausgabe_wert | 2 | 0 |
| `yun2024:363` | comparator_group_size | comparator | 25 | INSUFFICIENT_EVIDENCE | wert_nicht_woertlich | 5_evidenz | 9 | 0 |
| `yun2024:363` | comparator_standard_deviation | comparator | 104.6 | 98.3 | falscher_wert_ausgegeben | 7_ausgabe_wert | 2 | 1 |
| `yun2024:364` | intervention_group_size | intervention | 20 | INSUFFICIENT_EVIDENCE | wert_nicht_woertlich | 5_evidenz | 17 | 0 |
| `yun2024:365` | intervention_mean | intervention | 1.7 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 3 | 0 |
| `yun2024:365` | intervention_standard_deviation | intervention | 1.66 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 2 | 0 |
| `yun2024:366` | intervention_mean | intervention | 0.97 | INSUFFICIENT_EVIDENCE | zeile_anderer_endpunkt | 4_semantik_endpunkt | 3 | 0 |
| `yun2024:366` | intervention_standard_deviation | intervention | 1.31 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 2 | 0 |
| `yun2024:366` | comparator_mean | comparator | 0.72 | INSUFFICIENT_EVIDENCE | zeile_anderer_endpunkt | 4_semantik_endpunkt | 3 | 2 |
| `yun2024:366` | comparator_standard_deviation | comparator | 0.46 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 2 | 1 |
| `yun2024:385` | intervention_standard_deviation | intervention | 4 | INSUFFICIENT_EVIDENCE | spaltenkopf_anderer_arm | 4_semantik_arm | 7 | 1 |
| `yun2024:420` | intervention_group_size | intervention | 18 | CONFLICTING_EVIDENCE | konflikt | 6_konfliktaufloesung | 18 | 0 |
| `yun2024:420` | comparator_group_size | comparator | 21 | CONFLICTING_EVIDENCE | konflikt | 6_konfliktaufloesung | 14 | 0 |
| `yun2024:422` | intervention_group_size | intervention | 18 | 48.0 | falscher_wert_ausgegeben | 7_ausgabe_wert | 18 | 0 |
| `yun2024:422` | comparator_group_size | comparator | 21 | 55.0 | falscher_wert_ausgegeben | 7_ausgabe_wert | 14 | 0 |
| `yun2024:423` | intervention_group_size | intervention | 30 | CONFLICTING_EVIDENCE | konflikt | 6_konfliktaufloesung | 23 | 0 |
| `yun2024:423` | comparator_group_size | comparator | 34 | CONFLICTING_EVIDENCE | konflikt | 6_konfliktaufloesung | 16 | 0 |
| `yun2024:424` | intervention_group_size | intervention | 18 | 48.0 | falscher_wert_ausgegeben | 7_ausgabe_wert | 18 | 0 |
| `yun2024:424` | comparator_group_size | comparator | 21 | 55.0 | falscher_wert_ausgegeben | 7_ausgabe_wert | 14 | 0 |
| `yun2024:425` | intervention_group_size | intervention | 30 | 48.0 | falscher_wert_ausgegeben | 7_ausgabe_wert | 23 | 0 |
| `yun2024:425` | comparator_group_size | comparator | 34 | 55.0 | falscher_wert_ausgegeben | 7_ausgabe_wert | 16 | 0 |
| `yun2024:427` | intervention_mean | intervention | 17.97 | INSUFFICIENT_EVIDENCE | baseline_eigenschaft | 4_semantik_endpunkt | 1 | 0 |
| `yun2024:427` | intervention_standard_deviation | intervention | 6.58 | INSUFFICIENT_EVIDENCE | baseline_eigenschaft | 4_semantik_endpunkt | 1 | 0 |
| `yun2024:427` | comparator_mean | comparator | 11.28 | INSUFFICIENT_EVIDENCE | baseline_eigenschaft | 4_semantik_endpunkt | 1 | 0 |
| `yun2024:427` | comparator_standard_deviation | comparator | 4.35 | INSUFFICIENT_EVIDENCE | baseline_eigenschaft | 4_semantik_endpunkt | 1 | 0 |
| `yun2024:440` | intervention_group_size | intervention | 8 | INSUFFICIENT_EVIDENCE | wert_nicht_woertlich | 5_evidenz | 2 | 0 |
| `yun2024:440` | comparator_group_size | comparator | 8 | INSUFFICIENT_EVIDENCE | wert_nicht_woertlich | 5_evidenz | 2 | 0 |
| `yun2024:441` | intervention_group_size | intervention | 8 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 2 | 0 |
| `yun2024:441` | comparator_group_size | comparator | 8 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 2 | 0 |
| `yun2024:442` | intervention_group_size | intervention | 8 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 2 | 0 |
| `yun2024:442` | comparator_group_size | comparator | 8 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 2 | 0 |
| `yun2024:443` | intervention_group_size | intervention | 8 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 2 | 0 |
| `yun2024:443` | comparator_group_size | comparator | 8 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 2 | 0 |
| `yun2024:444` | intervention_group_size | intervention | 8 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 2 | 0 |
| `yun2024:444` | comparator_group_size | comparator | 8 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 2 | 0 |
| `yun2024:474` | intervention_group_size | intervention | 1525 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 20 | 2 |
| `yun2024:474` | comparator_group_size | comparator | 1514 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 20 | 4 |
| `yun2024:475` | intervention_group_size | intervention | 1525 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 20 | 2 |
| `yun2024:476` | intervention_group_size | intervention | 1525 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 20 | 2 |
| `yun2024:477` | intervention_group_size | intervention | 1525 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 20 | 2 |
| `yun2024:479` | intervention_group_size | intervention | 1919 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 3 | 1 |
| `yun2024:479` | comparator_group_size | comparator | 1922 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 3 | 2 |
| `yun2024:481` | intervention_events | intervention | 630 | CONFLICTING_EVIDENCE | konflikt | 6_konfliktaufloesung | 1 | 0 |
| `yun2024:482` | intervention_events | intervention | 310 | CONFLICTING_EVIDENCE | konflikt | 6_konfliktaufloesung | 1 | 0 |
| `yun2024:482` | comparator_events | comparator | 331 | CONFLICTING_EVIDENCE | konflikt | 6_konfliktaufloesung | 1 | 0 |
| `yun2024:483` | intervention_group_size | intervention | 59 | INSUFFICIENT_EVIDENCE | spaltenkopf_anderer_arm | 4_semantik_arm | 7 | 0 |
| `yun2024:534` | intervention_mean | intervention | 1.13 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 3 | 0 |
| `yun2024:534` | intervention_standard_deviation | intervention | 1.15 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 2 | 0 |
| `yun2024:534` | comparator_mean | comparator | 2.23 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 3 | 0 |
| `yun2024:534` | comparator_standard_deviation | comparator | 1.57 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 2 | 0 |
| `yun2024:538` | intervention_group_size | intervention | 120 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 4 | 0 |
| `yun2024:538` | comparator_group_size | comparator | 120 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 4 | 0 |
| `yun2024:539` | intervention_group_size | intervention | 120 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 4 | 0 |
| `yun2024:539` | comparator_group_size | comparator | 120 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 4 | 0 |
| `yun2024:540` | intervention_group_size | intervention | 120 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 4 | 0 |
| `yun2024:540` | comparator_group_size | comparator | 120 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 4 | 0 |
| `yun2024:541` | intervention_group_size | intervention | 120 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 4 | 0 |
| `yun2024:541` | comparator_group_size | comparator | 120 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 4 | 0 |
| `yun2024:544` | intervention_mean | intervention | 3.18 | INSUFFICIENT_EVIDENCE | prozent_statt_mittelwert | 4_semantik_statistik | 3 | 0 |
| `yun2024:544` | intervention_standard_deviation | intervention | 2.27 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 2 | 0 |
| `yun2024:544` | comparator_mean | comparator | 4.45 | INSUFFICIENT_EVIDENCE | prozent_statt_mittelwert | 4_semantik_statistik | 3 | 0 |
| `yun2024:544` | comparator_standard_deviation | comparator | 2.16 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 2 | 0 |
| `yun2024:550` | intervention_group_size | intervention | 18 | CONFLICTING_EVIDENCE | konflikt | 6_konfliktaufloesung | 7 | 0 |
| `yun2024:550` | intervention_mean | intervention | 0.35 | 0.13 | falscher_wert_ausgegeben | 7_ausgabe_wert | 5 | 0 |
| `yun2024:550` | intervention_standard_deviation | intervention | 0.43 | 0.33 | falscher_wert_ausgegeben | 7_ausgabe_wert | 2 | 0 |
| `yun2024:550` | comparator_group_size | comparator | 19 | INSUFFICIENT_EVIDENCE | gruppengroesse_widerspruch | 4_semantik_armplatz | 9 | 0 |
| `yun2024:550` | comparator_mean | comparator | 0.04 | 0.35 | falscher_wert_ausgegeben | 7_ausgabe_wert | 16 | 1 |
| `yun2024:550` | comparator_standard_deviation | comparator | 0.38 | 0.43 | falscher_wert_ausgegeben | 7_ausgabe_wert | 2 | 1 |
| `yun2024:551` | intervention_group_size | intervention | 18 | CONFLICTING_EVIDENCE | konflikt | 6_konfliktaufloesung | 7 | 0 |
| `yun2024:551` | intervention_mean | intervention | 21 | 17.0 | falscher_wert_ausgegeben | 7_ausgabe_wert | 7 | 0 |
| `yun2024:551` | intervention_standard_deviation | intervention | 11 | 10.0 | falscher_wert_ausgegeben | 7_ausgabe_wert | 16 | 0 |
| `yun2024:551` | comparator_group_size | comparator | 19 | INSUFFICIENT_EVIDENCE | wert_nicht_woertlich | 5_evidenz | 9 | 0 |
| `yun2024:551` | comparator_mean | comparator | 20 | 21.0 | falscher_wert_ausgegeben | 7_ausgabe_wert | 6 | 1 |
| `yun2024:551` | comparator_standard_deviation | comparator | 13 | 11.0 | falscher_wert_ausgegeben | 7_ausgabe_wert | 8 | 0 |
| `yun2024:552` | intervention_group_size | intervention | 18 | CONFLICTING_EVIDENCE | konflikt | 6_konfliktaufloesung | 7 | 0 |
| `yun2024:552` | intervention_mean | intervention | 47.5 | 49.4 | falscher_wert_ausgegeben | 7_ausgabe_wert | 5 | 0 |
| `yun2024:552` | intervention_standard_deviation | intervention | 2.7 | 2.9 | falscher_wert_ausgegeben | 7_ausgabe_wert | 2 | 0 |
| `yun2024:552` | comparator_group_size | comparator | 19 | INSUFFICIENT_EVIDENCE | wert_nicht_woertlich | 5_evidenz | 9 | 0 |
| `yun2024:552` | comparator_mean | comparator | 46.9 | 47.5 | falscher_wert_ausgegeben | 7_ausgabe_wert | 5 | 2 |
| `yun2024:552` | comparator_standard_deviation | comparator | 4.8 | 2.7 | falscher_wert_ausgegeben | 7_ausgabe_wert | 4 | 1 |
| `yun2024:553` | intervention_group_size | intervention | 18 | CONFLICTING_EVIDENCE | konflikt | 6_konfliktaufloesung | 7 | 0 |
| `yun2024:553` | intervention_mean | intervention | 47.5 | 45.3 | falscher_wert_ausgegeben | 7_ausgabe_wert | 5 | 0 |
| `yun2024:553` | intervention_standard_deviation | intervention | 10.6 | 8.9 | falscher_wert_ausgegeben | 7_ausgabe_wert | 2 | 0 |
| `yun2024:553` | comparator_group_size | comparator | 19 | INSUFFICIENT_EVIDENCE | gruppengroesse_widerspruch | 4_semantik_armplatz | 9 | 0 |
| `yun2024:553` | comparator_mean | comparator | 48.5 | 47.5 | falscher_wert_ausgegeben | 7_ausgabe_wert | 3 | 1 |
| `yun2024:553` | comparator_standard_deviation | comparator | 7.7 | 10.6 | falscher_wert_ausgegeben | 7_ausgabe_wert | 3 | 2 |
| `yun2024:554` | intervention_group_size | intervention | 18 | CONFLICTING_EVIDENCE | konflikt | 6_konfliktaufloesung | 7 | 0 |
| `yun2024:554` | intervention_mean | intervention | 20.7 | 27.7 | falscher_wert_ausgegeben | 7_ausgabe_wert | 3 | 0 |
| `yun2024:554` | intervention_standard_deviation | intervention | 25.3 | 27.5 | falscher_wert_ausgegeben | 7_ausgabe_wert | 4 | 0 |
| `yun2024:554` | comparator_group_size | comparator | 19 | INSUFFICIENT_EVIDENCE | gruppengroesse_widerspruch | 4_semantik_armplatz | 9 | 0 |
| `yun2024:554` | comparator_mean | comparator | 19.4 | 20.7 | falscher_wert_ausgegeben | 7_ausgabe_wert | 3 | 1 |
| `yun2024:554` | comparator_standard_deviation | comparator | 18.4 | 25.3 | falscher_wert_ausgegeben | 7_ausgabe_wert | 2 | 1 |
| `yun2024:555` | intervention_group_size | intervention | 18 | INSUFFICIENT_EVIDENCE | wert_nicht_woertlich | 5_evidenz | 7 | 0 |
| `yun2024:555` | intervention_mean | intervention | 31 | INSUFFICIENT_EVIDENCE | zeile_anderer_endpunkt | 4_semantik_endpunkt | 4 | 0 |
| `yun2024:555` | intervention_standard_deviation | intervention | 8.7 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 2 | 0 |
| `yun2024:555` | comparator_group_size | comparator | 19 | INSUFFICIENT_EVIDENCE | wert_nicht_woertlich | 5_evidenz | 9 | 0 |
| `yun2024:555` | comparator_mean | comparator | 26.4 | INSUFFICIENT_EVIDENCE | zeile_anderer_endpunkt | 4_semantik_endpunkt | 3 | 1 |
| `yun2024:555` | comparator_standard_deviation | comparator | 10.4 | KEIN_KANDIDAT | kein_kandidat_wert_im_dokument | 3_kandidatengenerierung | 3 | 2 |
| `yun2024:627` | intervention_group_size | intervention | 6051 | INSUFFICIENT_EVIDENCE | wert_nicht_woertlich | 5_evidenz | 2 | 0 |
| `yun2024:627` | intervention_events | intervention | 247 | 515.0 | falscher_wert_ausgegeben | 7_ausgabe_wert | 3 | 0 |
| `yun2024:627` | comparator_group_size | comparator | 5892 | INSUFFICIENT_EVIDENCE | wert_nicht_woertlich | 5_evidenz | 2 | 0 |
| `yun2024:627` | comparator_events | comparator | 515 | 247.0 | falscher_wert_ausgegeben | 7_ausgabe_wert | 3 | 0 |
| `yun2024:628` | intervention_group_size | intervention | 6051 | INSUFFICIENT_EVIDENCE | wert_nicht_woertlich | 5_evidenz | 2 | 0 |
| `yun2024:628` | comparator_group_size | comparator | 5892 | INSUFFICIENT_EVIDENCE | wert_nicht_woertlich | 5_evidenz | 2 | 0 |
| `yun2024:629` | intervention_group_size | intervention | 6051 | INSUFFICIENT_EVIDENCE | wert_nicht_woertlich | 5_evidenz | 2 | 0 |
| `yun2024:629` | comparator_group_size | comparator | 5892 | INSUFFICIENT_EVIDENCE | wert_nicht_woertlich | 5_evidenz | 2 | 0 |
| `yun2024:630` | intervention_group_size | intervention | 6051 | INSUFFICIENT_EVIDENCE | wert_nicht_woertlich | 5_evidenz | 2 | 0 |
| `yun2024:630` | comparator_group_size | comparator | 5892 | INSUFFICIENT_EVIDENCE | wert_nicht_woertlich | 5_evidenz | 2 | 0 |
| `yun2024:93` | intervention_events | intervention | 0 | KEIN_KANDIDAT | kein_kandidat_wert_nicht_gefunden | 2_retrieval | 0 | 0 |
| `yun2024:93` | comparator_events | comparator | 0 | KEIN_KANDIDAT | kein_kandidat_wert_nicht_gefunden | 2_retrieval | 0 | 0 |
| `yun2024:94` | intervention_events | intervention | 0 | KEIN_KANDIDAT | kein_kandidat_wert_nicht_gefunden | 2_retrieval | 0 | 0 |
| `yun2024:94` | comparator_events | comparator | 0 | KEIN_KANDIDAT | kein_kandidat_wert_nicht_gefunden | 2_retrieval | 0 | 0 |
