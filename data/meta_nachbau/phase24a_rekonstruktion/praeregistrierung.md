# Phase 24A — Präregistrierung: automatische Tabellenrekonstruktion

**Zeitpunkt:** vor der ersten Ausführung von `scripts/phase24a_parser.py`.
**Status:** rein lokal, **0 Modellaufrufe, 0 Netzzugriff, keine Produktionsintegration**.
Phase 23 und Phase 24 bleiben unverändert; Goldstandard, Matching, Scoring und
Toleranzen werden nicht angefasst.

## 1. Gegenstand

Deterministischer Layout-Parser, der aus den Original-PDFs vollständige
Ergebnistabellen rekonstruiert: Tabellen-, Studien-, Zeilen- und
Spaltenidentität, Treatment-/Control-Arm, M und SD als Paar, Seitenzahl,
Position im Textlayer und Provenienz des Textes.

**Datenbasis (unverändert, lokal):**

| Studie | PDF | Textlayer |
|---|---|---|
| S001 | `data/meta_nachbau/arxiv_2512.01431/primaerstudien/S001.pdf` | eingebettet |
| S004 | `data/meta_nachbau/arxiv_2512.01431/primaerstudien/S004.pdf` | eingebettet |

**Werkzeug:** `pypdf` (Textlayer, `visitor_text`, Fontbreiten aus `/Widths`),
`numpy` nur für Statistik. Kein OCR, kein Vision-Modell, kein Netz.

**Keine Goldworteingabe:** Der Parser liest ausschließlich das PDF. Die
Goldwerte aus `effects_raw.csv` (u. a. 354, 174, 4.17, 4.21) sind weder
Konfiguration noch Zielwert. Der Prüfstandard (§5) ist eine getrennte,
handgeschriebene Datei und wird erst nach dem Parserlauf zum Vergleich geladen.

## 2. Erwartetes Tabelleninventar (vor der Rekonstruktion fixiert)

Grundlage: Unterschriftenscan (`^Table …` am Zeilenanfang), nicht der Parser.

| ID | PDF | Seite | Unterschrift |
|---|---|---:|---|
| S001/T1 | S001 | 7 | Compliance by Persuasion Direction and Persuader Type (Study 1) |
| S001/T2 | S001 | 9 | Accuracy by Persuasion Direction and Persuader type (Study 1) |
| S001/T3 | S001 | 17 | Features of Linguistic Complexity … by Persuader Type |
| S001/S1 | S001 | 38 | Number of Repetitious Syntactic or Rhetorical Features … |
| S001/S2 | S001 | 43 | Summary of Robustness Checks (Study 1) |
| S004/T1 | S004 | 5 | Sample Demographics |
| S004/T2 | S004 | 7 | Results of the two-way ANOVA models … |
| S004/T3 | S004 | 11 | Results of the two-way ANOVA models … |

Erwartet: **8 von 8** Unterschriften erkannt, **8 Tabellenblöcke** erzeugt.
S004/T2 und S004/T3 müssen je **3 Studienblöcke** (Study 1, 2, 3) tragen.

## 3. Testfälle (vor Ausführung fixiert)

| Fall | Prüfung | Bestehenskriterium |
|---|---|---|
| A1 | Tabellenidentität | 8/8 Unterschriften, je eine Tabelle, keine Dublette |
| A2 | Studienidentität S004 | T2 und T3 je genau 3 Studienblöcke in Reihenfolge 1, 2, 3 |
| A3 | Zeilenidentität S004/T2 | Study 2: 11 Zeilen, Labels exakt wie im PDF |
| A4 | Spaltenidentität S004/T2 | 9 numerische Spalten je Studie, Headerpfad je Spalte |
| A5 | M/SD-Paarung | jedes M nur mit SD aus derselben Zelle, nie feldweise |
| A6 | Armzuordnung S004 | „Message Source Human“ → Human, „Message Source AI“ → AI |
| A7 | Armzuordnung S001/T1 | Claude → Claude, Human → Human |
| A8 | n-Spalte S001/T2 | n wird als eigene Spalte erkannt (180, 354, 353, 354, 353) |
| A9 | n-Trennung | n aus T2 wird **nicht** dem Compliance-Effekt aus T1 zugeordnet |
| A10 | Mehrdeutigkeit | doppelte Zeilenlabels oder doppelte Zellwerte werden markiert, nicht gewählt |
| A11 | Enthaltung | S001/T3 (nur Mittelwerte, keine SD) erzeugt kein M/SD-Paar |
| A12 | Provenienz | jede Zelle trägt Seite, y, x, Rohtext und Tabellen-/Zeilen-ID |
| A13 | Textlayerintegrität | die Summe der Zellrohtexte einer Zeile ergibt den Zeilentext exakt |
| A14 | Unveränderlichkeit | Phase 23/24-Dateien und Gold bleiben byte-gleich |

## 4. Mehrdeutigkeitsregeln (keine stille Auswahl)

Ein Zustand wird **nie** durch Auswahl aufgelöst, sondern ausgewiesen:

- `mehrdeutig_zeile`: dasselbe Zeilenlabel zweimal in einer Studie.
- `mehrdeutig_zelle`: dasselbe (M, SD, Arm) zweimal in einer Tabelle.
- `unvollstaendig`: Zellenzahl ≠ Spaltenzahl oder M ohne SD.
- `ohne_caption`: Tabelle ohne erkennbare Unterschrift.
- `spalte_unklar`: Zell-x liegt außerhalb des Spaltenfensters.
- `seitenuebergreifend`: Tabelle setzt sich auf der Folgeseite fort.

Bei `mehrdeutig_*` wird die Zeile berichtet, aber **kein Effekt** konstruiert.

## 5. Prüfstandard

`pruefstandard.json` wird **manuell** aus der gerenderten Seite
(`seiten/*.png`) und dem Textlayer geschrieben, nicht aus Parserausgaben.
Vollständig handgeprüft werden:

- S001/T1: 3 Zeilen × 2 Arme (Compliance),
- S001/T2: 5 Zeilen, n-Spalte und M/SD (Accuracy),
- S004/T2: 3 Studien × 11 Zeilen × 2 Quellen-Arme (Message Source),
- S004/T1: Alterszeile (3 Studien).

S001/T3, S001/S1, S001/S2 und S004/T3 werden inventarisiert, aber **nicht**
in die Genauigkeitsmetriken aufgenommen (kein vollständiger manueller
Prüfstandard); sie zählen nur für Tabellen-Recall und Enthaltungsquote.

## 6. Metriken

| Nr. | Metrik | Formel |
|---|---|---|
| M1 | Tabellen-Recall | erkannte Tabellen mit korrekter Seite/ID ÷ 8 |
| M2 | Zeilen-Recall | korrekt rekonstruierte Zeilenlabels ÷ Referenzzeilen |
| M3 | Spaltenzuordnungsgenauigkeit | korrekte Zelle→Spalte ÷ alle Zellen der Referenztabellen |
| M4 | M/SD-Paarungsgenauigkeit | korrekte M/SD-Paare ÷ Referenzpaare |
| M5 | Armzuordnungsgenauigkeit | korrekte Armzuordnung ÷ Referenzpaare |
| M6 | Provenienzvollständigkeit | Zellen mit Seite+y+x+Rohtext ÷ alle Zellen |
| M7 | Anteil korrekter Enthaltungen | Zeilen ohne M/SD, für die der Parser kein Paar erzeugt ÷ Zeilen ohne M/SD in den Referenztabellen |

Toleranzen (unveränderlich): Zahlen exakt wie gedruckt (3 Nachkommastellen,
Vergleich über `round(...,3)`); Zeilencluster ±2,5 pt; Spaltenfenster ±6 pt um
die beobachtete Spaltenmitte; Labelvergleich normalisiert (Kleinschreibung,
Bindestrich/Leerzeichen vereinheitlicht).

## 7. Abnahmekriterien

1. M1 = 1,0 und alle Zielzeilen (S001/T1 Overall, S004/T2 Study 2 Policy
   Support) vollständig mit Provenienz rekonstruiert.
2. Kein rekonstruierter Wert ohne Rohtextbeleg (M6 = 1,0).
3. Jede nicht rekonstruierbare Zeile ist explizit als `unvollstaendig`,
   `mehrdeutig_*` oder `ohne_caption` ausgewiesen.
4. A14: Phase 23/24 und Gold byte-gleich.
5. Ein bestandener synthetischer Test ersetzt die Evaluation an den
   Original-PDFs nicht; beide werden getrennt berichtet.

## 8. Was ausdrücklich nicht geprüft wird

- Keine Aussage über unbekannte PDFs oder andere Verlage.
- Keine OCR gescannter Seiten.
- Keine Extraktion von F-, p- oder η²-Werten als Effektgröße.
- Keine Produktionsfreigabe und keine Änderung an Phase 23/24.
