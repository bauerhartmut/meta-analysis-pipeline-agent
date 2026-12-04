# Phase 2 — Evidenzdiagnose der V2-Fehler

Stichprobe 20/20/10, gezogen vor der Sichtung mit Seed `20261204` aus 50
verschiedenen Records. Gold- und Modellwerte stammen aus der eingefrorenen
V2-Baseline; die Dokumenttexte aus `yun699_volltext_v2.jsonl`. Keine
Modellaufrufe, keine Netzverbindung, keine Änderung an Scorer oder Gold.

## Kernbefund

**17 von 50 Zellen haben im bereitgestellten Markdown keinen
belegbaren Goldwert** (10 in Gruppe A, 7 in
Gruppe B). Das heißt nicht, dass der Goldstandard falsch ist — es heißt, dass
der Wert im vorliegenden Text nicht steht. Bei diesen Zellen kann weder eine
Auslassung noch eine Fehlzuordnung des Modells gegen die Quelle geprüft
werden.

Die 20 falschen Werte verteilen sich auf B1 3, B2 1, B3 3, B4 5, B5 1, B6 7. Der einfache
Arm-Swap ist mit 3 von 20 Fällen eine Nebenursache, nicht das
Muster. Häufiger sind Tabellenbindung (5) und eine andere
Kennzahl als die verlangte (3).

## 1. Protokoll und Auswahl

- Vorregistrierung: `vorregistrierung.md`, eingefrorene Baseline:
  `baseline_freeze.json` (SHA-256 von Predictions, Records, Scorer,
  `auswerte_yun699.py`, `phase1_zellen.csv`).
- Nachtrag 1: Gruppe A umfasst nur die 273 nie genannten Zellen in Records
  der Gruppe `vollstaendig`; die 116 Auslassungen in Ausfallrecords sind
  bereits in Phase 1 behandelt.
- Ziehung: `ziehe_stichprobe.py`, SHA-256-Rang mit Seed `20261204`, Gruppen
  A→B→C, höchstens eine Zelle pro Record. Ergebnis: `stichprobe.csv`.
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

A1 3, A2 4, A3 10, A4 3

- **A3 (10):** Der Goldwert kommt im Markdown in keiner
  exakten Form vor. Beispiele: 6.953 Ereignisse (yun2024:85), 131
  (yun2024:87), 1.279 (yun2024:477), 1.116 (yun2024:476), 8.362
  (yun2024:619).
- **A2 (4):** Der Wert steht in einer Tabelle, die das Modell
  nicht als Quelle nutzt. Beispiel yun2024:233: `Cardiorespiratory endurance |
  36.39±3.20 (37.99±2.24)`, Kontrollgruppe vor der Intervention.
- **A1 (3):** Der Wert steht im Fließtext, der eine
  abgeflachte Tabelle enthält (yun2024:336, yun2024:331), oder er steht dort
  mit anderer Bedeutung (yun2024:334: 0,40 als Mittelwertsdifferenz statt SD).
- **A4 (3):** Die Zahl kommt an mehreren Stellen mit
  unterschiedlicher Bedeutung vor, ohne eindeutige Stelle: 20 als
  Stichprobengröße und Stundenangabe (yun2024:459, yun2024:460), 8 als
  Literaturverweis und Tubusdurchmesser (yun2024:223).

Für Gruppe A heißt das: Bei 10 der 20 Zellen fehlt die Evidenz ganz. Vier
stehen in einer Markdown-Tabelle, drei im Fließtext (zwei davon in
abgeflachter Tabelle), drei an mehreren Stellen ohne eindeutige Zuordnung.
Die 273 nie genannten Zellen sind damit mindestens teilweise ein
Korpusproblem, kein Extraktionsproblem.

| Record | Feld | Gold | Code | Beleg | Begründung |
|---|---|---|---|---|---|
| yun2024:331 | intervention_standard_deviation | 1,3 | A1 | Z77 | Abgeflachte Tabelle im Fließtext: -11,4 (1,3), Standardabweichung in Klammern. |
| yun2024:334 | comparator_standard_deviation | 0,4 | A1 | Z93, Z101 | 0,40 steht im Fließtext, ist aber eine Mittelwertsdifferenz beim BMI (0,40 versus 0,03), keine Standardabweichung. |
| yun2024:336 | intervention_standard_deviation | 0,5 | A1 | Z77 | Fundstelle im Fließtext, der eine abgeflachte Tabelle enthält: 7,6 (0,5), Standardabweichung in Klammern. |
| yun2024:179 | comparator_standard_deviation | 4,85 | A2 | Z315 | Tabelle BMI Preintervention 32,93 (4,85), Mittelwert mit SD in Klammern. |
| yun2024:233 | comparator_mean | 37,99 | A2 | Z179 | Tabellenzeile Cardiorespiratory endurance, Kontrollgruppe vor der Intervention: 37,99 im Klammerausdruck (37,99±2,24). |
| yun2024:380 | comparator_events | 19 | A2 | Z201 | Tabelle: Digoxin 19 in der Kontrollspalte (n = 64), 25 in der Interventionsspalte. |
| yun2024:446 | comparator_mean | 0,3 | A2 | Z210 | Tabelle Mean Change: Gruppe C 0,30 (-0,35, 0,95); als Vergleichsgruppe lesbar, aber als Veränderung nicht als Mittelwert. |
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
| yun2024:459 | intervention_mean | 20 | A4 | Z37, Z71 | 20 nur als Stichprobengröße (20 samples) und als Stundenangabe (20 h); keine Mittelwert-Fundstelle. |
| yun2024:460 | comparator_events | 20 | A4 | Z37, Z71 | 20 nur als Stichprobengröße und Stundenangabe; keine Ereigniszahl. |

## 4. Gruppe B — falsch (20 Zellen)

B1 3, B2 1, B3 3, B4 5, B5 1, B6 7

- **B1 — falscher Arm (3):** yun2024:115 und yun2024:113
  verwechseln die Basisgruppe (n=456) mit der Plus-Gruppe (n=459);
  yun2024:657 nimmt 7,40 (Buprenorphin) statt 7,28 (Bupivacain).
- **B2 — falscher Zeitpunkt (1):** yun2024:669 nimmt die
  Änderungs-SD 36,9 statt der Baseline-SD 55,9 derselben Pioglitazon-Gruppe.
- **B3 — anderes Outcome / andere Kennzahl (3):** Der
  Modellwert ist eine andere Größe, nicht nur ein anderer Arm. Beispiele:
  SD des Composite-z-Scores statt SD der spatial span (yun2024:240),
  BMI-SD statt Triglycerid-SD (yun2024:667), PONV-Anteil über 24 h statt
  totaler PONV-Zahl (yun2024:128).
- **B4 — falsche Tabellenzeile oder -spalte (5):** Der
  Modellwert steht in derselben Tabelle, aber in der Nachbarzeile oder
  -spalte: 6,29 statt 5,71 (yun2024:355), 1,39 statt 1,08 (yun2024:196),
  0,3 statt 0,4 (yun2024:215), 12,8 statt 9,8 (yun2024:291), 7 statt 23
  (yun2024:505).
- **B5 — falsche Einheit (1):** yun2024:246: 0,74 g/l und
  74 mg/dl sind derselbe Wert; das Modell übernahm die mg/dl-Zahl.
- **B6 — Goldwert im Text nicht belegt (7):** Der Modellwert
  ist belegt, der Goldwert nicht. Auffällig: Die Goldzahlen erscheinen nur
  als Literaturzitat (20, 14, 13), als Dosis (90 mg) oder als Zeitangabe
  (8 weeks), während das Modell einen Prozentwert aus dem Text nimmt. Diese
  Fälle sind keine belegten Fehlzuordnungen; sie sind ohne Quelle nicht
  auflösbar.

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
| yun2024:667 | intervention_standard_deviation | 42,3 | 29,5 | B3 | Z63 | Gold: Triglycerid-SD 42,3. Modell: BMI-SD 29,5, anderes Outcome. |
| yun2024:196 | comparator_mean | 1,08 | 1,39 | B4 | Z176, Z149 | Tabelle: 1,08 in einer Zeile, 1,39 in einer anderen Zeile (Woche 24); falsche Tabellenzeile. |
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

## 5. Gruppe C — korrekt (10 Zellen)

C1 8, C2 1, C4 1

8 von 10 Fällen stehen wörtlich im Fließtext, einer in einer
Tabelle, einer ist nur als Prozentwert auffindbar. Die Kontrollgruppe zeigt:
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
2. **Tabellenbindung ist der größte technische Hebel.** 5 von
   20 falschen Werten stammen aus der Nachbarzeile oder -spalte. Ein
   Evidence-Mapping, das Zeilenlabel, Armspalte und Kopfhierarchie bindet,
   adressiert diese Fälle direkt — nicht ein weiterer Prompt.
3. **Arm und Gruppengröße getrennt auflösen.** Die drei B1-Fälle sind
   Gruppenverwechslungen; zwei davon sind Zahlengrößen (456/459), einer ein
   Mittelwert (7,28/7,40). Ein Gruppengrößen-Resolver mit expliziten Armnamen
   ist billiger und präziser als ein Arm-Swap-Postprozessor.
4. **Einheiten normalisieren.** Ein klarer Fall (g/l gegen mg/dl) reicht als
   Beleg, dass die Extraktion die Einheit mitführen muss. Das ist eine
   kleine, deterministische Regel.
5. **Keine Recovery auf den 357 falschen Zellen, bevor die B6-Fälle geprüft
   sind.** Sonst wird ein Teil der Fehler „repariert", der nie einer war.

## 7. Grenzen

- 50 Zellen aus 50 Records; keine Prävalenzschätzung. Die Verteilung ist
  explorativ.
- Die Evidenzsuche ist numerisch, nicht semantisch. Sie findet Zahlen, keine
  Aussagen. Die Sichtung stützte sich auf die ersten zwei bis drei
  Fundstellen je Wert; die Volldatei enthält alle Treffer. Weitere
  Fundstellen können die Einordnung ändern.
- Markdown-Tabellen sind teilweise abgeflacht; Supplemente sind nicht im
  Korpus. A3 und B6 bedeuten „im bereitgestellten Text nicht belegt", nicht
  „Goldstandard falsch".
- Ein Bearbeiter, keine Doppelkodierung. Die Konfidenz je Fall steht in
  `phase2_klassifikation.json`; niedrige Konfidenz betrifft vor allem B6.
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
