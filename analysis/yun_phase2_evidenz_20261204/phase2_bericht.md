# Phase 2 — Evidenzdiagnose der V2-Fehler

Stichprobe 20/20/10, gezogen vor der Sichtung mit Seed `20261204` aus 50
verschiedenen Records (35 Dokumenten). Gold- und Modellwerte stammen aus der eingefrorenen
V2-Baseline; die Dokumenttexte aus `yun699_volltext_v2.jsonl`. Keine
Modellaufrufe, keine Netzverbindung, keine Änderung an Scorer oder Gold.

## Kernbefund

**17 von 50 Zellen haben im bereitgestellten Markdown keinen
belegbaren Goldwert** (10 in Gruppe A, 7 in
Gruppe B; 14 Dokumente). Das heißt nicht, dass der Goldstandard falsch ist — es heißt, dass
der Wert im vorliegenden Text nicht steht. Bei diesen Zellen kann weder eine
Auslassung noch eine Fehlzuordnung des Modells gegen die Quelle geprüft
werden.

Die 20 falschen Werte verteilen sich auf B1 3, B2 1, B3 3, B4 4, B5 1, B6 7, B8 1. Der einfache
Arm-Swap ist mit 3 von 20 Fällen eine Nebenursache, nicht das
Muster. Häufiger sind Tabellenbindung (4) und eine andere
Kennzahl als die verlangte (3); dazu kommt ein
Populationswechsel (1).

## 1. Protokoll und Auswahl

- Vorregistrierung: `vorregistrierung.md`, eingefrorene Baseline:
  `baseline_freeze.json` (SHA-256 von Predictions, Records, Scorer,
  `auswerte_yun699.py`, `phase1_zellen.csv`).
- Nachtrag 1: Gruppe A umfasst nur die 273 nie genannten Zellen in Records
  der Gruppe `vollstaendig`; die 116 Auslassungen in Ausfallrecords sind
  bereits in Phase 1 behandelt.
- Ziehung: `ziehe_stichprobe.py`, SHA-256-Rang mit Seed `20261204`, Gruppen
  A→B→C, höchstens eine Zelle pro Record. Ergebnis: `stichprobe.csv`.
- Clusterung: Die 50 Zellen stammen aus 50 Records, aber 35
  Dokumenten; 12 Dokumente liefern mehr als eine Zelle. yun2024:372
  und yun2024:374 sind dieselbe Zelle (PMC1475568,
  `intervention_group_size` 59). Die Stichprobe bleibt unverändert; für
  unabhängige Beobachtungen zählt sie 49 distinkte Zellen.
- Keine Häufigkeitsschätzung für den Gesamtkorpus. Die Zahlen unten gelten
  für die 50 gezogenen Zellen.

## 2. Methode der Evidenzsuche

`extrahiere_evidenz.py` sucht für jeden Gold- und Modellwert exakte
numerische Schreibweisen im Dokumenttext: dieselbe Stellenzahl, nachgestellte
Nullen und Tausendertrenner, Punkt und Komma. Gerundete Formen werden
bewusst nicht akzeptiert (2,63 passt nicht auf ein gedrucktes 2,6).
Zahlengrenzen verhindern Treffer in `12,34` oder `-0,3`. Je Fundstelle werden
Zeile, Abschnitt, Tabelle/Fließtext, Tabellenkopf und ±90 Zeichen Kontext
erfasst (`evidenz.jsonl`, `evidenz.md`, `evidenz_kompakt.md`).

Die Suche ist rein numerisch. Sie belegt, dass eine Zahl im Text steht, nicht
dass sie die verlangte Kennzahl ist. Die Zuordnung zur Ursache erfolgt
deshalb manuell anhand des unmittelbaren Kontexts; bei fehlendem Label wird
keine Ursache vergeben.

## 3. Gruppe A — nie genannt (20 Zellen)

A1 3, A2 3, A3 10, A4 4

- **A3 (10):** Der Goldwert kommt im Markdown in keiner
  exakten Form vor. Beispiele: 6.953 Ereignisse (yun2024:85), 131
  (yun2024:87), 1.279 (yun2024:477), 1.116 (yun2024:476), 8.362
  (yun2024:619).
- **A2 (3):** Der Wert steht in einer Tabelle, die das Modell
  nicht als Quelle nutzt. Beispiel yun2024:233: `Cardiorespiratory endurance |
  36.39±3.20 (37.99±2.24)`, Kontrollgruppe vor der Intervention. A2 ist ein
  Ortscode: Bei yun2024:446 ist 0,30 ein Mean Change, kein Mittelwert.
- **A1 (3):** Der Wert steht im Fließtext, der eine
  abgeflachte Tabelle enthält (yun2024:336, yun2024:331), oder er steht dort
  mit anderer Bedeutung (yun2024:334: 0,40 als Mittelwertsdifferenz statt SD).
- **A4 (4):** Die Zahl kommt an mehreren Stellen mit
  unterschiedlicher Bedeutung vor, ohne eindeutige Stelle: 20 als
  Stichprobengröße und Stundenangabe (yun2024:459, yun2024:460), 8 als
  Literaturverweis und Tubusdurchmesser (yun2024:223), 19 als Zitat und
  Prozentwert (yun2024:380).

Für Gruppe A heißt das: Bei 10 der 20 Zellen fehlt die Evidenz
ganz. 3 stehen in einer Markdown-Tabelle, 3 im
Fließtext (zwei davon in abgeflachter Tabelle), 4 an mehreren
Stellen ohne eindeutige Zuordnung. Die 273 nie genannten Zellen sind damit
mindestens teilweise ein Korpusproblem, kein Extraktionsproblem.

| Record | Feld | Gold | Code | Beleg | Begründung |
|---|---|---|---|---|---|
| yun2024:331 | intervention_standard_deviation | 1,3 | A1 | Z77 | Abgeflachte Tabelle im Fließtext: -11,4 (1,3), Standardabweichung in Klammern. |
| yun2024:334 | comparator_standard_deviation | 0,4 | A1 | Z93, Z101 | 0,40 steht im Fließtext, ist aber eine Mittelwertsdifferenz beim BMI (0,40 versus 0,03), keine Standardabweichung. |
| yun2024:336 | intervention_standard_deviation | 0,5 | A1 | Z77 | Fundstelle im Fließtext, der eine abgeflachte Tabelle enthält: 7,6 (0,5), Standardabweichung in Klammern. |
| yun2024:179 | comparator_standard_deviation | 4,85 | A2 | Z315 | Tabelle BMI Preintervention 32,93 (4,85), Mittelwert mit SD in Klammern. |
| yun2024:233 | comparator_mean | 37,99 | A2 | Z179 | Tabellenzeile Cardiorespiratory endurance, Kontrollgruppe vor der Intervention: 37,99 als Kontrollmittelwert im Klammerausdruck (Mittelwert ± SD). |
| yun2024:446 | comparator_mean | 0,3 | A2 | Z210 | Tabelle Mean Change: Gruppe C 0,30 (-0,35, 0,95); 0,30 ist eine mittlere Veränderung, kein Mittelwert. |
| yun2024:110 | intervention_standard_deviation | 2,79 | A3 | - | Keine exakte numerische Fundstelle im Volltext (0 Treffer). |
| yun2024:160 | comparator_standard_deviation | 1,69 | A3 | - | Keine exakte numerische Fundstelle im Volltext (0 Treffer). |
| yun2024:207 | comparator_standard_deviation | 1.210,9 | A3 | - | Keine exakte numerische Fundstelle im Volltext (0 Treffer). |
| yun2024:345 | intervention_standard_deviation | 2,63 | A3 | - | Keine exakte Fundstelle; 2,6 in der Tabelle ist gerundet und nicht der Goldwert 2,63. |
| yun2024:450 | comparator_standard_deviation | 2,32 | A3 | - | Keine exakte numerische Fundstelle im Volltext (0 Treffer). |
| yun2024:476 | intervention_events | 1.116 | A3 | - | Keine exakte numerische Fundstelle im Volltext (0 Treffer). |
| yun2024:477 | intervention_events | 1.279 | A3 | - | Keine exakte numerische Fundstelle im Volltext (0 Treffer). |
| yun2024:619 | comparator_mean | 8.362 | A3 | - | Keine exakte numerische Fundstelle im Volltext (0 Treffer). |
| yun2024:85 | intervention_events | 6.953 | A3 | - | Keine exakte numerische Fundstelle im Volltext (0 Treffer). |
| yun2024:87 | intervention_events | 131 | A3 | - | Keine exakte numerische Fundstelle im Volltext (0 Treffer). |
| yun2024:223 | intervention_group_size | 8 | A4 | Z13, Z39 | 8 nur als Literaturverweis [8] und als 8-mm-Tubus; keine Gruppengröße. |
| yun2024:380 | comparator_events | 19 | A4 | Z63, Z201 | 19 nur als Zitat [19] (Z63) und als Prozentwert in Tabelle 1, Zeile Medications, % (Z201); keine Ereigniszahl. |
| yun2024:459 | intervention_mean | 20 | A4 | Z37, Z71 | 20 nur als Stichprobengröße (20 samples) und als Stundenangabe (20 h); keine Mittelwert-Fundstelle. |
| yun2024:460 | comparator_events | 20 | A4 | Z37, Z71 | 20 nur als Stichprobengröße und Stundenangabe; keine Ereigniszahl. |

## 4. Gruppe B — falsch (20 Zellen)

B1 3, B2 1, B3 3, B4 4, B5 1, B6 7, B8 1

- **B1 — falscher Arm (3):** yun2024:115 und yun2024:113
  verwechseln die Basisgruppe (n=456) mit der Plus-Gruppe (n=459);
  yun2024:657 nimmt 7,40 (Buprenorphin) statt 7,28 (Bupivacain).
- **B2 — falscher Zeitpunkt (1):** yun2024:669 nimmt die
  Änderungs-SD 36,9 statt der Baseline-SD 55,9 derselben Pioglitazon-Gruppe.
- **B3 — anderes Outcome / andere Kennzahl (3):** Der
  Modellwert ist eine andere Größe, nicht nur ein anderer Arm. Beispiele:
  SD des Composite-z-Scores statt SD der spatial span (yun2024:240),
  Gesamtcholesterin-SD statt BMI-SD (yun2024:667), PONV-Anteil über 24 h
  statt totaler PONV-Zahl (yun2024:128).
- **B4 — falsche Tabellenzeile oder -spalte (4):** Der
  Modellwert steht in derselben Tabelle, aber in der Nachbarzeile oder
  -spalte: 6,29 statt 5,71 (yun2024:355), 0,3 statt 0,4 (yun2024:215),
  12,8 statt 9,8 (yun2024:291), 7 statt 23 (yun2024:505).
- **B5 — falsche Einheit (1):** yun2024:246: 0,74 g/l und
  74 mg/dl sind derselbe Wert; das Modell übernahm die mg/dl-Zahl.
- **B6 — Goldwert im Text nicht belegt (7):** Der Modellwert
  ist belegt, der Goldwert nicht. Von 7 Fällen erscheint der
  Goldwert bei 5 nur als Literaturzitat (20, 14, 13), als
  Dosis (90 mg) oder als Zeitangabe (8 weeks); bei zwei (158, 361) gar nicht.
  Das Modell nimmt stattdessen einen anderen belegten Wert. Diese Fälle sind
  keine belegten Fehlzuordnungen; sie sind ohne Quelle nicht auflösbar.
- **B8 — falsche Population (1):** yun2024:196: Gold 1,08 aus
  Tabelle 3 (MMSE-J 20–23, Woche 28), Modell 1,39 aus Tabelle 2 (alle
  Patienten, Woche 24).

4 Fälle haben Nebenursachen (196: B2/B4, 291: B1/B2, 215: B1/B3, 505:
B8); gezählt wird der Primärcode.

Der B2-Fall wird erst über die Zeilenbeschriftung der Tabelle sichtbar: V2
trägt keine Zeitpunktannotation. Die frühere v7-Zeitpunktdiagnose (248 von
281 falschen Zellen mit Zeitpunkt) lässt sich deshalb nicht direkt auf V2
übertragen.

| Record | Feld | Gold | Modell | Code | Beleg | Begründung |
|---|---|---|---|---|---|---|
| yun2024:113 | intervention_group_size | 456 | 459 | B1 | Z15, Z51 | Text: basic n=456, plus n=459. Modell nahm die Plus-Gruppe statt der Basisgruppe. |
| yun2024:115 | comparator_group_size | 459 | 456 | B1 | Z15, Z51 | Text: basic n=456, plus n=459, control n=434. Modell nahm die Basisgruppe statt der Plus-Gruppe. |
| yun2024:657 | comparator_mean | 7,28 | 7,4 | B1 | Z65 | Text: 7,40 Buprenorphin-Gruppe, 7,28 Bupivacain-Gruppe. Modell nahm den anderen Arm. |
| yun2024:669 | intervention_standard_deviation | 55,9 | 36,9 | B2 | Z63, Z67 | Gold: Baseline-SD Triglyceride 200,1 (±55,9) in der Pioglitazon-Gruppe. Modell: Änderungs-SD 53,3 ± 36,9 derselben Gruppe, also Baseline statt Änderung. |
| yun2024:128 | comparator_events | 21 | 54 | B3 | Z55, Z15 | Gold: 21 totale PONV in H0 (42 %). Modell: 54 % PONV über 24 h, andere Definition als die Ereigniszahl. |
| yun2024:240 | intervention_standard_deviation | 0,9 | 0,81 | B3 | Z87 | Gold: SD der spatial span (4,8 (0,9)). Modell: SD des Composite-z-Scores (0,11 (SD 0,81)), anderes Outcome. |
| yun2024:667 | intervention_standard_deviation | 42,3 | 29,5 | B3 | Z63 | Gold: Gesamtcholesterin-SD 42,3 (207,2 ± 42,3, Pioglitazon). Modell: BMI-SD 29,5, anderes Outcome. |
| yun2024:215 | intervention_standard_deviation | 0,4 | 0,3 | B4 | Z97, Z128 | Tabelle: 0,4±0,1 in Gruppe D, 0,3 in Gruppe C; falsche Tabellenspalte. |
| yun2024:291 | comparator_standard_deviation | 9,8 | 12,8 | B4 | Z175, Z170 | Tabelle: 9,8 in der Post-Zeile (visuelles Lernen), 12,8 in der FAT-Pre-Zeile; falsche Tabellenzeile. |
| yun2024:355 | intervention_mean | 5,71 | 6,29 | B4 | Z92, Z89 | Tabelle: HC3Jnd 5,71, H3Jnd 6,29. Modell nahm die nächste Zeile (anderes Outcome). |
| yun2024:505 | comparator_group_size | 23 | 7 | B4 | Z89, Z119 | Gold: 23 HCPs gesamt. Modell: 7 aus der Tabellenzeile <30 Jahre (7 (30)). |
| yun2024:246 | intervention_mean | 0,74 | 74 | B5 | Z55, Z15 | 0,74 g/l und 74 mg/dl sind derselbe Wert in verschiedenen Einheiten; Modell übernahm die mg/dl-Zahl. |
| yun2024:152 | intervention_events | 14 | 35 | B6 | Z130, Z19 | Goldwert 14 nur als Zitat (14); Modellwert 35 ist der Anteil sedierter Patienten in Prozent. |
| yun2024:158 | comparator_standard_deviation | 14,76 | 12,6 | B6 | Z170 | Goldwert im Text nicht belegt; Modellwert 12,60 ist die Gewichts-SD zum Mid-point. |
| yun2024:357 | comparator_group_size | 13 | 20 | B6 | Z33, Z121 | Goldwert 13 nur als Zitat (12, 13); Modellwert 20,0 ist ein Sensibilisierungsanteil (3 (20,0)). |
| yun2024:361 | comparator_events | 169 | 24,8 | B6 | Z83 | Goldwert 169 im Text nicht belegt; Modellwert 24,8 ist der Worsening-Anteil in Prozent. |
| yun2024:587 | comparator_events | 90 | 25,2 | B6 | Z11, Z55 | Goldwert 90 im Text nur als Dosis (90 mg); Modellwert 25,2 ist der Discontinuation-Anteil. |
| yun2024:61 | intervention_events | 20 | 87 | B6 | Z61, Z15 | Goldwert 20 nur als Zitat (Pfirrmann20) und in 20s; Modellwert 87 ist der Disc-Herniation-Anteil in Prozent. |
| yun2024:625 | intervention_events | 8 | 9,9 | B6 | Z33, Z45 | Goldwert 8 nur in 4 to 8 weeks und 8 hours; Modellwert 9,9 ist ein Compliance-Anteil. |
| yun2024:196 | comparator_mean | 1,08 | 1,39 | B8 | Z176 (Tabelle 3), Z149 (Tabelle 2) | Gold 1,08 in Tabelle 3 (MMSE-J 20-23), Woche 28, Placebo; Modell 1,39 in Tabelle 2 (alle Patienten), Woche 24. Andere Population, anderer Zeitpunkt. |

## 5. Gruppe C — korrekt (10 Zellen)

C1 8, C2 1, C4 1

8 von 10 Zellen stehen wörtlich im Fließtext (7
distinkte; yun2024:372 und yun2024:374 sind dieselbe Zelle), eine in einer
Tabelle, eine ist nur als Prozentwert auffindbar. Die Kontrollgruppe zeigt:
Einfache Gruppengrößen und SD-Angaben aus dem Fließtext funktionieren
zuverlässig. Der Bruch entsteht dort, wo Arm, Tabellenposition und Kennzahl
zusammentreffen.

| Record | Feld | Gold | Code | Beleg | Begründung |
|---|---|---|---|---|---|
| yun2024:157 | intervention_group_size | 40 | C1 | Z75 | Fließtext: 40 in the clonidine group. |
| yun2024:184 | comparator_standard_deviation | 0,5 | C1 | Z89 | Fließtext: 3,2 ± 0,5 in der Placebo-Gruppe. |
| yun2024:360 | comparator_standard_deviation | 13,2 | C1 | Z73 | Fließtext: 3,1 (13,2) zur Woche 144. |
| yun2024:372 | intervention_group_size | 59 | C1 | Z15, Z179 | Fließtext 59 intervention, zusätzlich Tabellenspalte Intervention (n = 59). |
| yun2024:374 | intervention_group_size | 59 | C1 | Z15, Z179 | Fließtext 59 intervention, zusätzlich Tabellenspalte Intervention (n = 59). |
| yun2024:5 | comparator_standard_deviation | 1,63 | C1 | Z5, Z114 | Abstract: 2,19 ± 1,63; zusätzlich Tabellenwert 1,63. |
| yun2024:692 | comparator_group_size | 30 | C1 | Z11 | Fließtext: four groups of 30 patients. |
| yun2024:91 | comparator_group_size | 10 | C1 | Z11 | Fließtext: control group of 10 adults. |
| yun2024:383 | comparator_mean | 0,79 | C2 | Z79 | Tabellenwert 0,79 (0,06-2,16) in der RSA-Ergebnistabelle. |
| yun2024:265 | intervention_events | 3 | C4 | Z61 | Nur als Prozentwert (20 % vs 3 %) und Zitat auffindbar; keine Ereigniszahl im Text. |

## 6. Was das für die Architektur bedeutet

1. **Vor dem Evidence-Mapping die Ziele prüfen.** 17 von 50 Zellen
   haben keinen belegbaren Goldwert im Text. Ein Prototyp, der gegen diese
   Zellen optimiert, lernt gegen ein Ziel, das die Quelle nicht hergibt.
   Zuerst muss geklärt werden, ob die Werte in der PDF, in Supplementen oder
   in einer anderen Korpusversion stehen.
2. **Tabellenbindung ist der größte technische Hebel.** 4 von
   20 falschen Werten stammen aus der Nachbarzeile oder -spalte. Ein
   Evidence-Mapping, das Zeilenlabel, Armspalte und Kopfhierarchie bindet,
   adressiert diese Fälle direkt — nicht ein weiterer Prompt.
3. **Arm und Gruppengröße getrennt auflösen.** Die 3 B1-Fälle sind
   Gruppenverwechslungen; zwei davon sind Zahlengrößen (456/459), einer ein
   Mittelwert (7,28/7,40). Ein Gruppengrößen-Resolver mit expliziten Armnamen
   ist billiger und präziser als ein Arm-Swap-Postprozessor.
4. **Einheiten normalisieren.** 1 klarer Fall (g/l gegen mg/dl) reicht als
   Beleg, dass die Extraktion die Einheit mitführen muss. Das ist eine
   kleine, deterministische Regel.
5. **Keine Recovery auf den 357 falschen Zellen, bevor die B6-Fälle geprüft
   sind.** Sonst wird ein Teil der Fehler „repariert", der nie einer war.

## 7. Grenzen

- 50 Zellen aus 50 Records, aber 35 Dokumenten und 49
  distinkten Zellen; keine Prävalenzschätzung. Die Verteilung ist explorativ.
- Die Stichprobe ist auf Zellebene gezogen, nicht auf Studienebene.
  12 Dokumente liefern mehr als eine Zelle; die 50 Fälle sind keine
  50 unabhängigen Studien.
- Die Evidenzsuche ist numerisch, nicht semantisch. Sie findet Zahlen, keine
  Aussagen. Die Sichtung stützte sich auf die ersten zwei bis drei
  Fundstellen je Wert; die Volldatei enthält alle Treffer. Weitere
  Fundstellen können die Einordnung ändern.
- Markdown-Tabellen sind teilweise abgeflacht; Supplemente sind nicht im
  Korpus. A3 und B6 bedeuten „im bereitgestellten Text nicht belegt", nicht
  „Goldstandard falsch".
- Ein Bearbeiter, keine Doppelkodierung. Die Konfidenz je Fall steht in
  `phase2_klassifikation.json`; niedrige Konfidenz betrifft die B6-Fälle und
  yun2024:380.
- Die Stichprobe enthält nur Zellen aus vollständigen Antworten. Für
  Ausfallrecords gilt weiter Phase 1.

## 8. Empfehlung für den nächsten Schritt

**Korpus- und Gold-Audit der 17 nicht belegten Zellen, ohne
Modellaufrufe.** Prüfen, ob die Werte in der PDF, in Supplementen oder in
einer vollständigeren Korpusversion stehen. Erst danach die
V23-Recovery-Analyse und der Evidence-Mapping-Prototyp, sonst wird die
Architektur gegen einen teilweise nicht belegbaren Goldstandard gebaut.

Die eingefrorene V2-Baseline bleibt unverändert. Kein Scorer-Eingriff, keine
Gold-Anpassung.

## Anhang: Belegstellen je Fall

Datei ist der Dateiname unter `public_benchmark/raw_data/yun_volltexte_20261121/markdown_v2/`; Zeile und Ausschnitt beziehen sich auf diese Datei. Bei A3 gibt es keine Goldfundstelle; bei B6 zeigt die Zeile die Stelle, an der der Goldwert nur als Zitat, Dosis oder Zeitangabe erscheint.

| Record | Feld | Gruppe | Code | Datei | Zeile | Ausschnitt |
|---|---|---|---|---|---|---|
| yun2024:113 | intervention_group_size | falsch | B1 | PMC4319071.md | 15 | ic (tailored intervention targeting individual cognition and self-regulation processes; n=456), plus (basic intervention additionally targeting environmental-level factors; n=459), an |
| yun2024:115 | comparator_group_size | falsch | B1 | PMC4319071.md | 15 | s; n=456), plus (basic intervention additionally targeting environmental-level factors; n=459), and control (generic nutrition information; n=434) group. Participants were recruited f |
| yun2024:657 | comparator_mean | falsch | B1 | PMC5773985.md | 65 | erse was the case with the mean of 7.40 ± 1.93 min in buprenorphine combination group and 7.28 ± 1.59 min in bupivacaine group [Table 1]. Statistically, no significant difference was o |
| yun2024:669 | intervention_standard_deviation | falsch | B2 | PMC4987981.md | 63 | ±36.2)207.2 (±42.3)0.95Triglycerides (mg/dl), Mean (±SD)181.8 (±61.3)194.3 (±63.1)200.1 (±55.9)0.623HDL (mg/dl), Mean (±SD)45.1 (±13.5)44.3 (±6.6)45.0 (±9.7)0.968LDL (mg/dl), Mean (±SD |
| yun2024:128 | comparator_events | falsch | B3 | PMC4493951.md | 55 | –24 h) Nausea17 (34 %)10 (20 %)9 (18 %)0.13 Vomiting6 (12 %)5 (10 %)3 (6 %)0.57 Total PONV21 (42 %)11 (22 %)10 (20 %)0.03 Rescue anti-emetics11 (22 %)7 (14 %)7 (14 %)0.48Values are n |
| yun2024:240 | intervention_standard_deviation | falsch | B3 | PMC5534041.md | 87 | (2,22)Friedman’s Test χ2 p valueWMS-III, spatial span backward, longest span (blocks)4.8 (0.9)6.2 (1.8)6.0 (0.9)9.240.01WMS-III, digit span backward, longest span (digits)5.3 (1.5)5.5 |
| yun2024:667 | intervention_standard_deviation | falsch | B3 | PMC4987981.md | 63 | )103.4 (±28.9)0.797Total Cholesterol (mg/dl), Mean (±SD)184.4 (±37.5)206.9 (±36.2)207.2 (±42.3)0.95Triglycerides (mg/dl), Mean (±SD)181.8 (±61.3)194.3 (±63.1)200.1 (±55.9)0.623HDL (mg/ |
| yun2024:215 | intervention_standard_deviation | falsch | B4 | PMC5459456.md | 97 | **Table 2** Ranges of motion profiles of the cervical segmen […] --/ / C2-4 (in Degrees) /  /  /  /  / / Flexion-Extension / 4.0±0.6 / 3.9±0.6 / 4.0±0.3 / 0.4±0.1a,b / / Lateral bending / 5.9±0.7 / 5.6±0.8 / 5.8±0.5 / 1.3±0.3a,b / / Rotatio |
| yun2024:291 | comparator_standard_deviation | falsch | B4 | PMC4215531.md | 175 | **Table 2** MATRICS consensus cognitive battery (MCCB) test  […] 3 / 39.9 ± 12.3 / / Post / 48.2 ± 12.3 / 41.3 ± 10.1 / 50.8 ± 12.1 / 47.3 ± 10.4 / 46.5 ± 9.8 / 45.4 ± 7.7 / 42.8 ± 11.7 / 43.3 ± 10.8 /  / / Time F1,56 / 33.56** / 15.82** /  |
| yun2024:355 | intervention_mean | falsch | B4 | PMC5874317.md | 92 | **Table 2** Changes in athletic performance following bilate […] * / 5.8 (1.7; 10.0) / 0.65 (0.20; 1.10) / 95/5/0% / Likely / / HC3Jnd (m) / 5.49 ± 0.47 / 5.71 ± 0.71 / 4.0 (−0.8; 9.1) / 0.39 (−0.08; 0.87) / 76/21/2% / Likely / 5.28 ± 0.56  |
| yun2024:505 | comparator_group_size | falsch | B4 | PMC5419060.md | 89 |  the facility managers and family physicians of the four facilities. There was a total of 23 HCPs who attended the training programme. Convenience sampling of HCPs was done. There we |
| yun2024:246 | intervention_mean | falsch | B5 | PMC5571493.md | 55 | lucose  The mean capillary glycemia during 4 h of infusion were 0.83 ± 0.05, 0.92 ± 0.07, 0.74 ± 0.05 and 0.82 ± 0.05 g/l on normal saline, dextrose 5%, normal saline containing quinin |
| yun2024:152 | intervention_events | falsch | B6 | PMC5055753.md | 130 | lam in producing sedation, and in decreasing post-operative pain and emergence agitation (14). Studies have demonstrated the effectiveness of oral clonidine premedication as a sedati |
| yun2024:158 | comparator_standard_deviation | falsch | B6 | PMC5056957.md | — | keine Goldfundstelle |
| yun2024:357 | comparator_group_size | falsch | B6 | PMC5884950.md | 33 | e been found between CCL17 and CCL22 and AD severity in infants as well as in adults (12, 13). Recently, immune activation in non-lesional skin in pediatric patients with AD has been |
| yun2024:361 | comparator_events | falsch | B6 | PMC5971365.md | — | keine Goldfundstelle |
| yun2024:587 | comparator_events | falsch | B6 | PMC115849.md | 11 | rthritis upon withdrawal of prestudy NSAIDs. Patients received either placebo, etoricoxib 90 mg once daily, or naproxen 500 mg twice daily (2:2:1 allocation ratio). Primary efficacy  |
| yun2024:61 | intervention_events | falsch | B6 | PMC3309311.md | 61 |  according to Aprill and Bogduk's definition (Fig. 1).19  The scale described by Pfirrmann20 was used for lumbar disc degeneration (LDD), and a grade ≥3 (a grade at which the overall |
| yun2024:625 | intervention_events | falsch | B6 | PMC3493722.md | 33 | id urease test, histological examination, or 13C urea breath tests were performed at 4 to 8 weeks after the end of quadruple therapy. Patients were fasted for 8 hours before 13C-ure |
| yun2024:196 | comparator_mean | falsch | B8 | PMC5360580.md | 176 | **Table 3** Mean difference from the baseline, in patients w […] 9; 1.99) / 47 / 0.30 / (− 0.39; 0.99) / 0.067 /  / / 28 / 24 / 1.29 / (0.04; 2.55) / 24 / 1.08 / (0.46; 1.70) / 0.76 /  / / WMS-R (30 min) / 12 / 55 / 0.47 / (− 0.02; 0.96) /  |
| yun2024:157 | intervention_group_size | korrekt | C1 | PMC5055753.md | 75 | cant.  ### 4. Results  In a randomized clinical, trial 80 patients enrolled in the study, 40 in the clonidine group and 40 in the midazolam group. All demographic variables, includin |
| yun2024:184 | comparator_standard_deviation | korrekt | C1 | PMC5122613.md | 89 | 4 ± 1.0*n.s. (Δ)(0.3 ± 1.0)(0.3 ± 1.2)(0.6 ± 0.8) Placebo2.8 ± 0.83.2 ± 0.83.2 ± 0.73.2 ± 0.5 (Δ)(0.4 ± 1.0)(0.4 ± 0.9)(0.4 ± 0.8)Values expressed as mean ± SD (standard deviation Δ:  |
| yun2024:360 | comparator_standard_deviation | korrekt | C1 | PMC5971365.md | 73 | ported previously (Figure 1).18 This effect was sustained at week 144 (6.3 (12.6) vs 3.1 (13.2); p = 0.0024) in a limited number of patients completing 144 weeks of treatment with avai |
| yun2024:372 | intervention_group_size | korrekt | C1 | PMC1475568.md | 179 | **Table 1** Baseline characteristics. […]  **Table 1** Baseline characteristics.  / Variable / Control (n = 64) / Intervention (n = 59) / P value / /---/---/---/---/ / Mean Age, years (SD) / 62 (11) / 63 (9) / 0.37 / / Afric |
| yun2024:374 | intervention_group_size | korrekt | C1 | PMC1475568.md | 179 | **Table 1** Baseline characteristics. […]  **Table 1** Baseline characteristics.  / Variable / Control (n = 64) / Intervention (n = 59) / P value / /---/---/---/---/ / Mean Age, years (SD) / 62 (11) / 63 (9) / 0.37 / / Afric |
| yun2024:5 | comparator_standard_deviation | korrekt | C1 | PMC1216327.md | 114 | **Table 6** Fecal losses throughout the study and on the fir […]  / 4.13** / 2.90 / / White Grape Juice / 3.59 / 2.35 / 3.28** / 2.39 / / Waterx / 2.19* / 1.63 / 1.78*** / 1.80 /  The stool excretion data were treated for possible confoundi |
| yun2024:692 | comparator_group_size | korrekt | C1 | PMC5712123.md | 11 | lled with age between 18 and 70 years. Patients were divided randomly into four groups of 30 patients: group P received placebo, group E received etoricoxib 120 mg, group D received  |
| yun2024:91 | comparator_group_size | korrekt | C1 | PMC3912320.md | 11 | ided into a group of 19 firefighters exposed to occupational noise and a control group of 10 adults who were not exposed to such noise. All subjects were assigned a sound localizatio |
| yun2024:383 | comparator_mean | korrekt | C2 | PMC3278655.md | 79 | **Table 2.** Summary of radiostereometric analysis (RSA) dat […] (0.12–3.25) / 0.57 (0.16–1.87) / 0.92 (0.06–3.40) / 0.65 (0.18–2.12) / 0.98 (0.16–3.11) / 0.79 (0.06–2.16) / 0.9 / / Lateral/medial translation (SD) / –0.02 (0.13) / 0.01 (0.1 |
| yun2024:265 | intervention_events | korrekt | C4 | PMC2430617.md | 61 |  30 µg group and placebo group (response rate in 60 µg YIC group vs placebo group, 35% vs 3%; and response rate in 30 µg YIC group vs placebo group, 20% vs 3%) with a statistical po |
| yun2024:331 | intervention_standard_deviation | nie_genannt | A1 | PMC5617873.md | 77 | eMean change from baselineABC-J irritability subscale26.1 (1.0)−7.5 (1.4)26.9 (1.0)−11.4 (1.3)−3.94 (−7.77, −0.12)b 0.044Response rate9 (20.0)a 19 (40.4)a 2.02 (1.02, 3.99)c 0.033ABC- |
| yun2024:334 | comparator_standard_deviation | nie_genannt | A1 | PMC5617873.md | 93 | BMI from baseline to week 8 was significantly different between aripiprazole and placebo (0.40 versus 0.03 kg/m2; p = 0.035). After treatment, the incidence rates of total cholesterol  |
| yun2024:336 | intervention_standard_deviation | nie_genannt | A1 | PMC5617873.md | 77 | (0.6)−0.67 (−2.42, 1.08)b 0.450ABC-J inappropriate speech subscale7.3 (0.6)−1.5 (0.4)7.6 (0.5)−2.2 (0.4)−0.77 (−1.94, 0.41)b 0.197ABC-J lethargy/social withdrawal subscale14.8 (1.4)−4 |
| yun2024:179 | comparator_standard_deviation | nie_genannt | A2 | PMC5086025.md | 315 | **Table 4** Changes from pre- (n=26) to postintervention (n= […] 0.87) / −0.23, 0.49 / .45 / / BMIh (kg/m2) /  /  /  /  /  / /  / Preintervention / 32.93 (4.85) / — / — / — / /  / Postintervention / 32.81 (5.31) / −0.13 (0.88) / −0.48, 0.23 |
| yun2024:233 | comparator_mean | nie_genannt | A2 | PMC5498715.md | 179 | **Table 2** Comparison of SDT Components, Physical fitness t […]  / 13.21±1.44 (13.80±1.14) / <0.001 (>0.05) / / Cardiorespiratory endurance / 36.39±3.20 (37.99±2.24) / - / 39.10±2.76 (37.99±2.14) / <0.001 (>0.05) / / Total Physical activit |
| yun2024:446 | comparator_mean | nie_genannt | A2 | PMC4879328.md | 210 | **Table 2** Mean changes within the ‘Get Healthy, Stay Healt […]  /  / Weight (kg) / 1 kg / I / − 0.89 (−1.53, −0.25) b / .007 / Improved / /  /  /  / C / 0.30 (−0.35, 0.95) / .357 / Maintained / /  / Waist circumferencec(cm) / 1 cm / I / − |
| yun2024:110 | intervention_standard_deviation | nie_genannt | A3 | PMC4319071.md | — | keine Goldfundstelle |
| yun2024:160 | comparator_standard_deviation | nie_genannt | A3 | PMC5056957.md | — | keine Goldfundstelle |
| yun2024:207 | comparator_standard_deviation | nie_genannt | A3 | PMC5380326.md | — | keine Goldfundstelle |
| yun2024:345 | intervention_standard_deviation | nie_genannt | A3 | PMC5686687.md | — | keine Goldfundstelle |
| yun2024:450 | comparator_standard_deviation | nie_genannt | A3 | PMC4879328.md | — | keine Goldfundstelle |
| yun2024:476 | intervention_events | nie_genannt | A3 | PMC4144850.md | — | keine Goldfundstelle |
| yun2024:477 | intervention_events | nie_genannt | A3 | PMC4144850.md | — | keine Goldfundstelle |
| yun2024:619 | comparator_mean | nie_genannt | A3 | PMC1863515.md | — | keine Goldfundstelle |
| yun2024:85 | intervention_events | nie_genannt | A3 | PMC3687098.md | — | keine Goldfundstelle |
| yun2024:87 | intervention_events | nie_genannt | A3 | PMC3687098.md | — | keine Goldfundstelle |
| yun2024:223 | intervention_group_size | nie_genannt | A4 | PMC5459456.md | 13 | seems to be as safe as ACCF and is becoming a substitute for fusion. Cepoiu-Martin et al.[8] performed a systematic review and reported that ACDR appeared to be at least as effectiv |
| yun2024:380 | comparator_events | nie_genannt | A4 | PMC1475568.md | 201 | **Table 1** Baseline characteristics. […]  % /  /  /  / / ACEI or ARB / 69 / 78 / 0.25 / / β-blocker / 72 / 54 / 0.04 / / Digoxin / 19 / 25 / 0.39 / / Knowledge, mean percent / 57 / 55 / 0.67 / / Self-efficacy, mean score /  |
| yun2024:459 | intervention_mean | nie_genannt | A4 | PMC4483334.md | 37 | ng GmbH, Tübingen, Deutschlan) was used to allocate the specimens to each group including 20 samples.  • Group A: Distilled and deionized water (negative control).  • Group B: Nd:YAG |
| yun2024:460 | comparator_events | nie_genannt | A4 | PMC4483334.md | 37 | ng GmbH, Tübingen, Deutschlan) was used to allocate the specimens to each group including 20 samples.  • Group A: Distilled and deionized water (negative control).  • Group B: Nd:YAG |
