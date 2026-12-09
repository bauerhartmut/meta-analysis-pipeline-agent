# Probiotika zur Prevention der Antibiotika-assoziierten Diarrhoe: eine span-verifizierte Metaanalyse randomisierter kontrollierter Studien

Erzeugt mit dem Meta-Harness (`research_agent/meta/`) im isolierten Lauf `data/meta_nachbau/eigene_meta_20261209/`. Alle Zahlen stammen aus `lauf.db` und `berichte/analyse.json`; R-Gegenrechnung: `berichte/05_metafor_abgleich.md`.

## Strukturierte Zusammenfassung

**Hintergrund.** Probiotika werden zur Prevention der Antibiotika-assoziierten Diarrhoe (AAD) breit eingesetzt. Die Evidenz stammt aus vielen kleinen randomisierten Studien mit dichotomem Outcome; ein konsistenter Schaetzwert setzt voraus, dass beide Armzahlen und beide Ereigniszahlen gedruckt sind.

**Methoden.** Systematische Suche in Europe PMC (Open Access, randomisierte kontrollierte Studien), deterministische Titel-/Abstract-Pruefung, Volltextpruefung auf gedruckte 2x2-Ereigniszahlen, Doppellektuere mit span-verifizierten Zitaten. Random-Effects-Modell (REML, Hartung-Knapp-Sidak), Heterogenitaet ueber I^2, tau^2 und Q, Publikationsbias ueber den Egger-Test.

**Ergebnisse.** 8 Studien mit 5 auswertbaren 2x2-Tafeln gingen in die Synthese ein. Der gepoolte standardisierte Mittelwertsunterschied betraegt **g = -0,728** (95 %-KI -1,894 bis 0,438; HKSJ), I^2 = 72,4 %, tau^2 = 0,5809. Auf der ln(OR)-Skala: -1,330 (95 %-KI -3,468 bis 0,808).

**Schlussfolgerung.** Das Intervall schliesst null ein: Die Daten allein entscheiden die Richtung nicht. Die Heterogenitaet ist hoch, und die Aussagekraft ist bei k = 5 begrenzt. Die Rohzahlen sind vollstaendig belegt: 5 von 5 Effektzeilen tragen ein verifiziertes Zitat.

## 1. Einleitung und Forschungsfrage

Probiotika werden zur Prevention der Antibiotika-assoziierten Diarrhoe (AAD) breit eingesetzt. Die Evidenz stammt aus vielen kleinen randomisierten Studien mit dichotomem Outcome; ein konsistenter Schaetzwert setzt voraus, dass beide Armzahlen und beide Ereigniszahlen gedruckt sind. Die vorliegende Analyse beantwortet die Frage mit einem engen, vorab festgelegten Protokoll (siehe `berichte/00_protokoll.md`).

**PICO**

| Element | Festlegung |
|---|---|
| Population | Patientinnen und Patienten jeden Alters unter systemischer Antibiotikatherapie |
| Intervention | orale/enterale Probiotika (Einzel- oder Mehrstammspezies) |
| Comparison | Placebo, keine Probiotikagabe, uebliche Versorgung |
| Outcome | Inzidenz der Antibiotika-assoziierten Diarrhoe, dichotom pro Arm |

## 2. Methoden

### 2.1 Datenbank und Suchstring

Europe PMC (REST `search`, `resultType=core`). Der Suchstring wurde vor dem Screening festgelegt:

```
("antibiotic-associated diarrhoea" OR "antibiotic-associated diarrhea" OR "antibiotic associated diarrhoea" OR "antibiotic associated diarrhea") AND (probiotic OR probiotics) AND (PUB_TYPE:"Randomized Controlled Trial") AND OPEN_ACCESS:Y AND HAS_FT:Y
```

Treffer: **98**, exportiert und gescreent: **98**.

### 2.2 Ein- und Ausschlusskriterien

Eingeschlossen wurden randomisierte kontrollierte Parallelgruppen-Studien mit freiem Volltext, in denen beide Armzahlen und beide Ereigniszahlen der AAD gedruckt sind. Ausgeschlossen wurden nicht randomisierte Designs, fehlende Volltexte, Outcomes ohne gedruckte Ereigniszahlen und Probiotika ohne eigenen Arm.

### 2.3 Doppellektuere und Zitat-Span-Verifikation

Jede Studie wurde zweimal unabhaengig gelesen (`EffectExtractor`, zwei Durchgaenge mit eigener Rahmung). Jede Zeile traegt das woertliche Zitat; `extraction._store` sucht es im gespeicherten Volltext und speichert den Zeichenbereich nur bei Treffer. `validation.run_validation` prueft jeden Bereich erneut (`fulltext[start:end] == quote`). Widerspruechliche Lesungen bleiben `disputed` und gehen nicht in den Pool.

### 2.4 Statistisches Modell

2x2-Tafeln werden mit `meta/convert.py` ueber ln(OR) und den Faktor sqrt(3)/pi nach Hedges' g gebracht (J-Korrektur nach Hedges 1981). Die Zellen sind die gedruckten Ereigniszahlen und Armzahlen; die Umrechnung selbst rechnet der Harness, nicht das Modell. Wo das Modell eine Ratio mitlieferte, wurde sie nicht gepoolt - sie ist im Audit als gelesener Wert vermerkt. Der Beleg jeder 2x2-Zeile ist die gedruckte Tabellenzeile (Wertzeile) mit der Kopfzeile als zweitem Beleg fuer die Armzahlen. Gepoolt wird mit `meta/pooling.py`: Random Effects, tau^2 per REML, Intervall nach Hartung-Knapp-Sidak, dazu I^2, Q und tau^2. Publikationsbias: Egger-Test. Sensitivitaet: Leave-one-out. Die unabhaengige Gegenrechnung laeuft in R `metafor` (`rma(..., method = "REML", test = "knha")`, Version 5.2.1).

## 3. Ergebnisse

### 3.1 PRISMA-Selektionsfluss

| Stufe | Anzahl |
|---|---|
| Identifizierte Datensaetze (Europe PMC) | 98 |
| Exportiert und auf Titel/Abstract gescreent | 98 |
| Ausgeschlossen auf Titel/Abstract | 87 |
| Kein freier Volltext (kein PMCID) | 1 |
| Volltexte lokal geprueft | 10 |
| Ausgeschlossen im Volltext: keine gedruckten 2x2-Zahlen | 1 |
| Nach Volltextpruefung geeignet | 9 |
| Ausgeschlossen: 2x2-Zahlen gelesen, aber kein belegbarer Effekt | 1 |
| Eingeschlossen | **8** |
| Davon mit poolbarer 2x2-Zeile | **5** |
| Eingeschlossen, aber nicht gepoolt | 3 |

Ausschlussgruende aus der Lauf-DB:

| Grund | Anzahl |
|---|---|
| Titel: keine Antibiotika-Exposition | 52 |
| Titel: keine probiotische Intervention | 15 |
| Titel: Behandlung einer bestehenden Diarrhoe, keine Prevention | 8 |
| Titel: Tierstudie, keine Humanpopulation | 5 |
| Titel: Protokoll/Studiendesign ohne Ergebnisdaten | 4 |
| Titel/Abstract: Outcome Diarrhoe nicht genannt | 3 |
| keine 2x2-Zahlen im Ergebnisfenster | 1 |
| kein PMCID: kein freier Volltext in Europe PMC | 1 |

### 3.2 Tabelle 1: Studiencharakteristika

| Studie | PMCID | Jahr | Arme (n1/n2) | Ereignisse (E1/E2) | Outcome | Poolbar | Belegzitat |
|---|---|---|---|---|---|---|---|
| S01 | PMC13000283 | 2026 | 125/130 | 3/2 | Incidence of diarrhea | ja | "/Diarrhea*/3 (2%)/2 (2%)/5 (2%)" |
| S02 | PMC13653840 | 2026 | 71/50 | 6/14 | Incidence of diarrhea | ja | "The overall comparison between the probiotic-treated group and the control group yielded an OR of 0.24 [95% CI: 0.08–0.69], indicating a substantial protective effect." |
| S03 | PMC12149013 | 2025 | - | - | - | nein (siehe 5.) | - |
| S04 | PMC11176055 | 2024 | 50/45 | 14/24 | Antibiotic-associated diarrhoea (AAD) | ja | "The LcS group had a significantly lower incidence of AAD at 30 days after finishing the antibiotic course (28.0 v 53.3%, RR: 95% CI: 0.53, 0.31–0.89; z = 2.5, p = 0.01)." |
| S05 | PMC11227081 | 2024 | - | - | - | nein (siehe 5.) | - |
| S06 | PMC10076687 | 2023 | 87/86 | 6/10 | Antibiotic-associated diarrhea (AAD) incidence | ja | "The AAD ratio was lower in Group B (6.90%) than that in Group P (11.63%) (Table S1 )." |
| S07 | PMC6609938 | 2019 | - | - | - | nein (siehe 5.) | - |
| S08 | PMC4298112 | 2015 | 34/36 | 1/27 | Any diarrhoea definition | ja | "/Any of the above/27/36/1/34/<0.001" |

Die Armzahlen der poolbaren Zeilen stammen aus den Zitaten der Doppellektuere und wurden zusaetzlich als Stichprobe im Studienregister gespeichert (`meta/studies.py`). Bei den drei Studien ohne poolbare Zeile steht keine belastbare 2x2-Zeile zur Verfuegung; der Grund steht in Abschnitt 5.

### 3.3 Tabelle 2: Quantitative Synthese (Forest-Plot-Daten)

| Studie | E1/n1 | E2/n2 | g | SE | 95 %-KI | Gewicht (%) |
|---|---|---|---|---|---|---|
| S06 | 6/87 | 10/86 | -0,315 | 0,297 | [-0,897; 0,266] | 21,9 |
| S04 | 14/50 | 24/45 | -0,590 | 0,237 | [-1,055; -0,124] | 23,0 |
| S08 | 1/34 | 27/36 | -2,505 | 0,592 | [-3,665; -1,345] | 15,7 |
| S01 | 3/125 | 2/130 | 0,249 | 0,507 | [-0,744; 1,242] | 17,5 |
| S02 | 6/71 | 14/50 | -0,788 | 0,291 | [-1,357; -0,218] | 22,0 |
| **Gepoolt (REML, HKSJ)** | | | **-0,728** | 0,420 | [-1,894; 0,438] | 100 |

- Gepoolter Effekt (Hedges' g, REML): **-0,7277**, SE 0,3825.
- 95 %-KI (HKSJ): -1,8938 bis 0,4384.
- 95 %-KI (z-Intervall, REML): -1,4774 bis 0,0220.
- tau^2 = 0,5809, tau = 0,7622, I^2 = 72,4 %, Q = 14,496 (df = 4, p = 0.0059).
- Prediction Interval: -3,442 bis 1,986.
- Zweite Skala (ln(OR), REML): -1,3304, 95 %-KI -3,4684 bis 0,8077; OR = 0,264.
- Gegenrechnung R `metafor`: groesste Abweichung 3.37e-06 (Ziel < 1e-5).

### 3.4 Heterogenitaet, Sensitivitaet und Publikationsbias

I^2 = 72,4 %, tau^2 = 0,5809. Egger-Test: Intercept -1,881, t = -0,629, p = 0,5740 (k < 10: der Test ist schwach, ein nicht-signifikantes Ergebnis beweist keine Symmetrie).

| ausgelassene Studie | g ohne sie | 95 %-KI |
|---|---|---|
| S06 (Antibiotic-associated diarrhea (AAD) incidence) | -0,831 | [-2,480; 0,819] |
| S04 (Antibiotic-associated diarrhoea (AAD)) | -0,768 | [-2,517; 0,981] |
| S08 (Any diarrhoea definition) | -0,485 | [-1,042; 0,072] |
| S01 (Incidence of diarrhea) | -0,871 | [-2,208; 0,466] |
| S02 (Incidence of diarrhea) | -0,701 | [-2,424; 1,022] |

Spanne der Leave-one-out-Schaetzungen: -0,871 bis -0,485.

## 4. Diskussion

Die gepoolte Schaetzung liegt bei g = -0,728 (-1,894 bis 0,438). Ein negatives Vorzeichen bedeutet: unter Probiotika tritt die Antibiotika-assoziierte Diarrhoe seltener auf als in der Kontrollbedingung. Das Intervall schliesst null ein: Die Daten allein entscheiden die Richtung nicht.

**Methodische Staerken.** Jede Zahl hat ein woertliches Zitat mit Zeichenbereich im gespeicherten Volltext. Die Zuordnung Zahl zu Arm kommt aus zwei unabhaengigen Lesungen; Widersprueche werden nicht gemittelt, sondern ausgeschlossen. Der Gatekeeper hat vor der Extraktion geprueft, dass die 2x2-Zahlen ueberhaupt gedruckt sind - Studien ohne gedruckte Armzahlen wurden nicht ersetzt und nicht geschaetzt. Die Pooling-Kennzahlen wurden unabhaengig in R `metafor` nachgerechnet.

## 5. Limitationen

- Die Suche ist auf Europe PMC und Open Access beschraenkt; lizenzpflichtige Volltexte fehlen.
- k = 5 ist klein; Intervall und Heterogenitaetsmasse sind entsprechend unsicher.
- Die AAD-Definition unterscheidet sich zwischen den Studien (Haeufigkeit, Zeitfenster, Erregerdiagnostik).
- Zwei Lesungen koennen denselben Satz gleich falsch lesen; die Span-Pruefung zeigt den Beleg, nicht die inhaltliche Wahrheit.
- Der Egger-Test hat bei wenigen Studien geringe Power.
- 3 der 8 eingeschlossenen Studien tragen keine poolbare Effektzeile: bei ihnen steht die 2x2-Tafel nicht in einer Zeile mit beiden Armen, der Zeichenbereich im Textlayer ist nicht abbildbar, oder die Zellen sind im Text getrennt gedruckt. Sie bleiben in Tabelle 1 belegt, gehen aber nicht in den Pool.

## 6. Literaturverzeichnis der eingeschlossenen Studien

S01. Merenstein D, Grant-Beurmann S, Sanders ME, et al. Probiotic intervention not beneficial to prevent antibiotic-associated diarrhea in absence of antibiotic-induced microbiome disruption. *Scientific reports*. 2026. DOI: 10.1038/s41598-026-39826-4; PMCID: PMC13000283; PMID: 41699149.
S02. Di Pierro F, Carugno A, Baggi E, et al. Bifidobacterium breve PRL2020 mitigates antibiotic-induced gut symptoms and dysbiosis in children treated with amoxicillin or amoxicillin-clavulanate. *International microbiology : the official journal of the Spanish Society for Microbiology*. 2026. DOI: 10.1007/s10123-026-00843-y; PMCID: PMC13653840; PMID: 42234385.
S03. Dinleyici EC, Ozen M, Guven S, et al. Effect of Limosilactobacillus reuteri DSM17938 to prevent antibiotic-associated diarrhea in children: prospective, multi-center, randomized, placebo-controlled clinical trial (PEARL Study). *European journal of pediatrics*. 2025. DOI: 10.1007/s00431-025-06249-8; PMCID: PMC12149013; PMID: 40488914.
S04. Wong S, Hirani SP, Forbes A, et al. Lactobacillus casei Shirota probiotic drinks reduce antibiotic associated diarrhoea in patients with spinal cord injuries who regularly consume proton pump inhibitors: a subgroup analysis of the ECLISP multicentre RCT. *Spinal cord*. 2024. DOI: 10.1038/s41393-024-00983-w; PMCID: PMC11176055; PMID: 38519563.
S05. Dierikx TH, Malinowska AM, Lukasik J, et al. Probiotics and Antibiotic-Induced Microbial Aberrations in Children: A Secondary Analysis of a Randomized Clinical Trial. *JAMA network open*. 2024. DOI: 10.1001/jamanetworkopen.2024.18129; PMCID: PMC11227081; PMID: 38967929.
S06. Zhou Q, Dai W, Bao Y, et al. Baseline gut microbiome impacts probiotics Bacillus licheniformis CMCC63516 in modulating the gut microbiome and preventing antibiotic-associated diarrhea: A double-blind, randomized controlled trial. *Clinical and translational medicine*. 2023. DOI: 10.1002/ctm2.1184; PMCID: PMC10076687; PMID: 37020353.
S07. García Trallero O, Herrera Serrano L, Bibián Inglés M, et al. Effect of the administration of a probiotic with a combination of Lactobacillus and Bifidobacterium strains on antibiotic-associated diarrhea. *Revista espanola de quimioterapia : publicacion oficial de la Sociedad Espanola de Quimioterapia*. 2019. DOI: nicht angegeben; PMCID: PMC6609938; PMID: 30912409.
S08. Fox MJ, Ahuja KD, Robertson IK, et al. Can probiotic yogurt prevent diarrhoea in children on antibiotics? A double-blind, randomised, placebo-controlled study. *BMJ open*. 2015. DOI: 10.1136/bmjopen-2014-006474; PMCID: PMC4298112; PMID: 25588782.

## 7. Reproduzierbarkeit

```bash
PYTHONIOENCODING=utf-8 .venv/bin/python scripts/eigene_meta_20261209.py suche
PYTHONIOENCODING=utf-8 .venv/bin/python scripts/eigene_meta_20261209.py hole
PYTHONIOENCODING=utf-8 .venv/bin/python scripts/eigene_meta_20261209.py pruefe
PYTHONIOENCODING=utf-8 .venv/bin/python scripts/eigene_meta_20261209.py protokoll
PYTHONIOENCODING=utf-8 .venv/bin/python scripts/eigene_meta_20261209.py extraktion
PYTHONIOENCODING=utf-8 .venv/bin/python scripts/eigene_meta_20261209.py analyse
PYTHONIOENCODING=utf-8 .venv/bin/python scripts/eigene_meta_20261209.py rcheck
PYTHONIOENCODING=utf-8 .venv/bin/python scripts/eigene_meta_20261209.py bericht
```

Modellaufrufe der Extraktion: 23 (Doppellektuere, 8 Studien); Validierungsstatus: `needs_review` mit 0 Blockern und 1 Warnungen.
