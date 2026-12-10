# Prophylaktisches Ondansetron gegen Placebo zur Prevention von postoperativer Uebelkeit und Erbrechen (PONV) bei Erwachsenen nach Operationen

*Eine span-verifizierte quantitative Synthese mit Doppellektüre und unabhängiger Gegenrechnung*

Erzeugt mit dem Meta-Harness (`research_agent/meta/`) im Lauf-Verzeichnis `berichte/`. Alle Zahlen stammen aus `analyse.json`, `lauf.json` und den gedruckten 2x2-Zellen; die Gegenrechnung aus `05_metafor_abgleich.md`. 

## Strukturierte Zusammenfassung

**Hintergrund.** Prophylaktisches Ondansetron gegen Placebo zur Prevention von postoperativer Uebelkeit und Erbrechen (PONV) bei Erwachsenen nach Operationen. Die Synthese folgt diesen Festlegungen: Population: Erwachsene nach Operationen (adults undergoing surgery); Intervention: Ondansetron; Vergleich: Placebo (placebo); Outcome: Inzidenz von PONV (postoperative nausea and vomiting). Ein belastbarer Schätzwert setzt voraus, dass jede Primärstudie ihre Rohdaten selbst druckt - Armzahlen und Ereigniszahlen je Arm - und dass jede gelesene Zahl im Text auffindbar bleibt.

**Methoden.** Systematische Suche in Europe PMC REST (search, resultType=core), deterministische Titel- und Abstract-Prüfung, Volltextprüfung auf gedruckte 2x2-Ereigniszahlen, Doppellektüre mit span-verifizierten Zitaten, Random-Effects-Modell (REML, Hartung-Knapp-Sidak), Heterogenität über I², τ² und Q, Publikationsbias über den Egger-Test, Sensitivität über Leave-one-out, Gegenrechnung in R `metafor`.

**Ergebnisse.** 8 Studien wurden eingeschlossen, 3 davon mit einer poolbaren 2x2-Zeile. Der gepoolte Effekt beträgt **-1,163** (95 %-KI -1,741 bis -0,585; HKSJ), I² = 0,0 %, τ² = 0,0000. Auf der ln(OR)-Skala: -2,140 (95 %-KI -3,212 bis -1,068).

**Schlussfolgerung.** Das Intervall liegt vollständig unter null: Der gepoolte Effekt ist negativ, und die Streuung allein erklärt den Abstand zu null nicht. Die Heterogenität ist niedrig bis moderat, und die Aussagekraft ist bei k = 3 begrenzt. 3 von 3 Effektzeilen tragen einen verifizierten Belegspan.

## 1. Einleitung und Forschungsfrage

Gegenstand dieser Arbeit ist die folgende Frage: Prophylaktisches Ondansetron gegen Placebo zur Prevention von postoperativer Uebelkeit und Erbrechen (PONV) bei Erwachsenen nach Operationen.

Eine quantitative Synthese ist nur so gut wie ihre Rohdaten. Deshalb prüft der Ablauf hier zuerst, ob die Primärstudie die Zellen überhaupt druckt, und liest erst danach. Jede Zahl trägt das wörtliche Zitat, aus dem sie stammt; der Zeichenbereich wird gegen den gespeicherten Volltext geprüft. Wo zwei unabhängige Lesungen sich widersprechen, bleibt die Zeile strittig und geht nicht in den Pool.

Das Protokoll wurde vor der ersten gepoolten Zahl festgeschrieben und danach nicht geändert (`00_protokoll.md`).

**PICO**

| Element | Festlegung |
|---|---|
| Population | Erwachsene nach Operationen (adults undergoing surgery) |
| Intervention | Ondansetron |
| Comparison | Placebo (placebo) |
| Outcome | Inzidenz von PONV (postoperative nausea and vomiting) |

## 2. Methoden

### 2.1 Datenbank und Suchstring

Datenbank: Europe PMC REST (search, resultType=core). Der Suchstring wurde vor dem Screening festgelegt und vom Modell vorgeschlagen (`query_quelle = modell`).

```
OPEN_ACCESS:Y AND HAS_FT:Y AND PUB_TYPE:"Randomized Controlled Trial" AND TITLE_ABS:(adult* OR patient*) AND TITLE_ABS:(surgery OR surgical OR postoperative OR "post-operative") AND TITLE_ABS:ondansetron AND TITLE_ABS:placebo AND TITLE_ABS:("postoperative nausea and vomiting" OR PONV OR "nausea and vomiting")
```

- Treffer insgesamt: **9**
- exportiert und gescreent: **9**
- Abrufzeitpunkt: 2026-12-10T14:11:18

### 2.2 Ein- und Ausschlusskriterien

Eingeschlossen wurden randomisierte kontrollierte Studien zur Intervention „Ondansetron“ gegen „Placebo (placebo)“, bei denen beide Armzahlen und beide Ereigniszahlen des Outcomes „Inzidenz von PONV (postoperative nausea and vomiting)“ im Volltext gedruckt sind. Ausgeschlossen wurden nicht randomisierte Designs, fehlende freie Volltexte, Outcomes ohne gedruckte Ereigniszahlen (nur Mittelwerte, nur Prozentangaben ohne Nenner, nur Grafiken) und Konstellationen, in denen die Intervention keinen eigenen Arm hat.

### 2.3 Doppellektüre und Zitat-Span-Verifikation

Jede eingeschlossene Studie wurde zweimal unabhängig gelesen (`EffectExtractor`, zwei Durchgänge mit eigener Rahmung). Jede Zeile trägt das wörtliche Zitat; `extraction._store` sucht es im gespeicherten Volltext und speichert den Zeichenbereich nur bei Treffer. `validation.run_validation` prüft jeden Bereich erneut (`fulltext[start:end] == quote`). Widersprüchliche Lesungen bleiben `disputed` und gehen nicht in den Pool.

### 2.3a Armprüfung der poolbaren Zeilen

Eine Studie kann mehrere Arme drucken. Ein Modellaufruf prüft deshalb je poolbarer Zeile, ob der gedruckte Vergleich die Intervention gegen die Vergleichsbedingung stellt; er sieht dazu Titel und Abstract der Studie, das Vergleichsfeld und das Zitat. Ohne ausdrückliche Bestätigung bleibt die Zeile draußen: 2 Zeile(n) wurden so entfernt und stehen in Abschnitt 5.

### 2.4 Statistisches Modell

2x2-Tafeln werden mit `meta/convert.py` über ln(OR) und den Faktor √3/π nach Hedges' g gebracht (J-Korrektur nach Hedges 1981). Die Zellen sind die gedruckten Ereigniszahlen und Armzahlen; die Umrechnung rechnet der Harness, nicht das Modell. Wo das Modell zusätzlich eine Ratio lieferte, wurde sie nicht gepoolt. Gepoolt wird mit `meta/pooling.py`: Random Effects, τ² per REML, Intervall nach Hartung-Knapp-Sidak, dazu I², Q und τ². Publikationsbias: Egger-Test. Sensitivität: Leave-one-out. Die unabhängige Gegenrechnung läuft in R `metafor` (`rma(..., method = "REML", test = "knha")`, Version 5.2.1).

## 3. Ergebnisse

### 3.1 PRISMA-Selektionsfluss

| Stufe | Anzahl |
|---|---|
| Identifizierte Datensätze | 9 |
| Exportiert und auf Titel/Abstract gescreent | 9 |
| Ausgeschlossen auf Titel/Abstract | 1 |
| Kein freier Volltext (kein PMCID) | 0 |
| Volltexte lokal geprüft | 8 |
| Ausgeschlossen im Volltext: keine gedruckten 2x2-Zahlen | 0 |
| Nach Volltextprüfung geeignet | 8 |
| Eingeschlossen | 8 |
| Davon mit poolbarer 2x2-Zeile | 3 |
| Gepoolt | 3 |

Ausschlussgründe aus der Lauf-DB:

| Grund | Anzahl |
|---|---|
| Titel: Protokoll/Studiendesign ohne Ergebnisdaten | 1 |

Ausgeschlossen ohne poolbare Zeile: 8 Zielzeilen mit Grund, 0 Zeilen am Plausibilitätsgate.

### 3.2 Tabelle 1: Studiencharakteristika

| Studie | PMCID | Jahr | Arme (n1/n2) | Ereignisse (E1/E2) | Outcome | Poolbar | Belegzitat |
|---|---|---|---|---|---|---|---|
| S01 | PMC11186684 | 2024 | 40/40 | 2/10 | Postoperative nausea and vomiting | ja | "/Nausea and vomiting/2 hr/2 (5%)/10 (25%)/0.03" |
| S02 | PMC10717277 | 2023 | - | - | - | nein (siehe 5.) | - |
| S03 | PMC9984261 | 2023 | - | - | - | nein (siehe 5.) | - |
| S04 | PMC9540995 | 2022 | 18/27 | 8/23 | Postoperative nausea | ja | "/Any nausea/31 (68.9)/8 (44.4)/23 (85.2)/0.52 (0.30, 0.90)/.008" |
| S05 | PMC7712529 | 2020 | - | - | - | nein (siehe 5.) | - |
| S06 | PMC4957928 | 2016 | - | - | - | nein (siehe 5.) | - |
| S07 | PMC4429329 | 2015 | 25/25 | 2/14 | Post-operative nausea | ja | "/Post-operative nausea/14 (56%)/2 (8%)/< 0.001" |
| S08 | PMC2077107 | 1996 | - | - | - | nein (siehe 5.) | - |

Die Armzahlen der poolbaren Zeilen stammen aus den Zitaten der Doppellektüre und wurden zusätzlich als Stichprobe im Studienregister gespeichert (`meta/studies.py`). 5 eingeschlossene Studie(n) tragen keine poolbare Zeile; der Grund steht in Abschnitt 5.

### 3.3 Tabelle 2: Quantitative Synthese (Forest-Plot-Daten)

| Studie | E1/n1 | E2/n2 | Effekt | SE | 95 %-KI | Gewicht (%) |
|---|---|---|---|---|---|---|
| S07 | 2/25 | 14/25 | -1,456 | 0,456 | [-2,350; -0,563] | 29,2 |
| S04 | 8/18 | 23/27 | -1,068 | 0,390 | [-1,833; -0,304] | 39,9 |
| S01 | 2/40 | 10/40 | -1,008 | 0,443 | [-1,877; -0,139] | 30,9 |
| **Gepoolt (REML, HKSJ)** | | | **-1,163** | 0,134 | [-1,741; -0,585] | 100 |

- Gepoolter Effekt (REML): **-1,1630**, SE 0,2464.
- 95 %-KI (HKSJ): -1,7413 bis -0,5847.
- 95 %-KI (z-Intervall, REML): -1,6459 bis -0,6800.
- τ² = 0,0000, τ = 0,0019, I² = 0,0 %, Q = 0,595 (df = 2, p = 0.7426).
- Prediction Interval: -4,294 bis 1,968.
- Zweite Skala (ln(OR), REML): -2,1401, 95 %-KI -3,2125 bis -1,0678; OR = 0,118 (HKSJ).
- Gegenrechnung R `metafor`: größte Abweichung 3.68e-06 (Ziel < 1e-5).

### 3.4 Heterogenität, Sensitivität und Publikationsbias

I² = 0,0 %, τ² = 0,0000. Egger-Test: Intercept -3,538, t = -0,658, p = 0,6295 (k < 10: der Test ist schwach, ein nicht-signifikantes Ergebnis beweist keine Symmetrie).

| ausgelassene Studie | Effekt ohne sie | 95 %-KI |
|---|---|---|
| S07 (Post-operative nausea) | -1,042 | [-1,423; -0,661] |
| S04 (Postoperative nausea) | -1,226 | [-4,074; 1,622] |
| S01 (Postoperative nausea and vomiting) | -1,232 | [-3,667; 1,203] |

Spanne der Leave-one-out-Schätzungen: -1,232 bis -1,042.

## 4. Diskussion

Die gepoolte Schätzung liegt bei -1,163 (-1,741 bis -0,585). Das Intervall liegt vollständig unter null: Der gepoolte Effekt ist negativ, und die Streuung allein erklärt den Abstand zu null nicht. Das Vorzeichen ist skalenabhängig zu lesen: Tabelle 2 nennt die Skala je Zeile, und ein negatives g bedeutet einen niedrigeren Wert in der Interventionsgruppe als in der Kontrollgruppe.

**Methodische Stärken.** Jede Zahl hat ein wörtliches Zitat mit Zeichenbereich im gespeicherten Volltext. Die Zuordnung Zahl zu Arm kommt aus zwei unabhängigen Lesungen; Widersprüche werden nicht gemittelt, sondern ausgeschlossen. Der Gatekeeper hat vor der Extraktion geprüft, dass die 2x2-Zahlen überhaupt gedruckt sind - Studien ohne gedruckte Armzahlen wurden nicht ersetzt und nicht geschätzt. Die Pooling-Kennzahlen wurden unabhängig in R `metafor` nachgerechnet.

## 5. Limitationen

- Die Suche ist auf Europe PMC und Open Access beschränkt; lizenzpflichtige Volltexte fehlen.
- Zwei Lesungen können denselben Satz gleich falsch lesen; die Span-Prüfung zeigt den Beleg, nicht die inhaltliche Wahrheit.
- Der Egger-Test hat bei wenigen Studien geringe Power; ein nicht-signifikantes Ergebnis beweist keine Symmetrie.
- Die Definition des Ziel-Outcomes unterscheidet sich zwischen den Primärstudien (Erhebung, Zeitfenster, Diagnostik).
- k = 3 ist klein; Intervall und Heterogenitätsmaße sind entsprechend unsicher.
- 5 der 8 eingeschlossenen Studien tragen keine poolbare Effektzeile: die 2x2-Tafel steht nicht in einer Zeile mit beiden Armen, der Zeichenbereich im Textlayer ist nicht abbildbar, oder die Zellen sind getrennt gedruckt. Sie bleiben in Tabelle 1 belegt, gehen aber nicht in den Pool.

## 6. Literaturverzeichnis der eingeschlossenen Studien

S01. Khoori M, Mirghaderi P, Azarboo A, et al. Effect of Ondansetron on Postoperative Pain and Vomiting after Acute Appendicitis Surgery: A Placebo-Controlled Double-Blinded Randomized Clinical Trial. *Pain research & management*. 2024. DOI: 10.1155/2024/6429874; PMCID: PMC11186684; PMID: 38899063.
S02. Alam M, Shakeri A, Khorsand A, et al. Assessing the impact of aprepitant and ondansetron on postoperative nausea and vomiting in orthognathic surgeries: a randomized controlled trial. *BMC anesthesiology*. 2023. DOI: 10.1186/s12871-023-02371-y; PMCID: PMC10717277; PMID: 38093201.
S03. Sane S, Nasiri AA, Bahrami A, et al. The Prophylaxis Effect of Ephedrine on Hemodynamic Variation in Patients Undergoing Percutaneous Nephrolithotomy Surgery with Spinal Anesthesia. *International journal of clinical practice*. 2023. DOI: 10.1155/2023/8966501; PMCID: PMC9984261; PMID: 36874385.
S04. Putnam EM, Hong RA, Park JM, et al. Intravenous ondansetron reduced nausea but not pruritus following intrathecal morphine in children: Interim results of a randomized, double-blinded, placebo-control trial. *Paediatric anaesthesia*. 2022. DOI: 10.1111/pan.14517; PMCID: PMC9540995; PMID: 35778960.
S05. Xie J, Cai Y, Ma J, et al. Oral mosapride can provide additional anti-emetic efficacy following total joint arthroplasty under general anesthesia: a randomized, double-blinded clinical trial. *BMC anesthesiology*. 2020. DOI: 10.1186/s12871-020-01214-4; PMCID: PMC7712529; PMID: 33267769.
S06. Joo J, Park S, Park HJ, et al. Ramosetron versus ondansetron for postoperative nausea and vomiting in strabismus surgery patients. *BMC anesthesiology*. 2016. DOI: 10.1186/s12871-016-0210-5; PMCID: PMC4957928; PMID: 27449404.
S07. Koju RB, Gurung BS, Dongol Y. Prophylactic administration of ondansetron in prevention of intrathecal morphine-induced pruritus and post-operative nausea and vomiting in patients undergoing caesarean section. *BMC anesthesiology*. 2015. DOI: 10.1186/1471-2253-15-18; PMCID: PMC4429329; PMID: 25971957.
S08. Hursti TJ, Avall-Lundqvist E, Börjeson S, et al. Impact of tumour burden on chemotherapy-induced nausea and vomiting. *British journal of cancer*. 1996. DOI: 10.1038/bjc.1996.499; PMCID: PMC2077107; PMID: 8855984.

## 7. Reproduzierbarkeit

```bash
PYTHONIOENCODING=utf-8 .venv/bin/python -m research_agent.meta run \
  --verzeichnis data/meta_nachbau/autonom_e2e_20261210 \
  --frage "Prophylaktisches Ondansetron gegen Placebo zur Prevention von postoperativer Uebelkeit und Erbrechen (PONV) bei Erwachse ..." \
  --max-studien 8
```

- Modellaufrufe: 20
- Validierungsstatus: `needs_review` mit 0 Blockern und 1 Warnungen.
- Poolbare Zeilen: 3; gepoolt: 3.
- R-Gegenrechnung: größte Abweichung 3.68e-06.

## 8. Rolle von Automatisierung und Prüfung

Der Orchestrator legt die Gates fest: Suchstring, Screensung, Volltextprüfung und die Regel, dass nur gedruckte Zellen zählen. Das Modell liest die Zahlen und liefert das Zitat; es rechnet nicht. Der Harness prüft jeden Zeichenbereich, konvertiert die 2x2-Tafeln und pooled die Zeilen. Eine unabhängige Rechnung in R `metafor` prüft die Pooling-Kennzahlen nach. Diese Arbeitsteilung ist Teil des Ergebnisses: Kein Schritt verlässt sich auf eine Zahl ohne Beleg.
