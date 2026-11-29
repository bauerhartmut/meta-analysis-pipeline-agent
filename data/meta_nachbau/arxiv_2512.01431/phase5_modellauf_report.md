# Phase 5: Modelllauf zur Reproduktion der Meta-Analyse

Stand 2026-11-29. Auftrag: die Meta-Analyse (arXiv 2512.01431, 7 Studien,
12 Effekte) durch den Agenten selbst reproduzieren - mit Modell, nicht nur
statistisch nachgerechnet.

## 1. Was schon reproduziert war

Die **Statistik** ist unabhaengig nachgerechnet: Pooled g 0,022627 gegen
0,0226 der Autoren, KI [-0,0479; 0,0932], tau^2 0,010117, I^2 75,9677
(`reproduction_report.md`, Abschnitt 3). Diese Rechnung startet aber bei den
Rohwerten der Autorentabelle (`effects_raw.csv`), nicht bei dem, was der
Agent aus den PDFs liest. Der Pipeline-Pfad lag bei **0 von 12** Effekten
(`pipeline_report.md`, Abschnitt 2).

## 2. Dieser Lauf

| Einstellung | Wert |
|---|---|
| Modell | `gwdg/qwen3.5-397b-a17b` |
| Lesungen | Doppelpass plus dritte Lesung bei Konflikt |
| Textbudget | 24.000 Zeichen (S001 belegt: bei 60k lief die Antwort ins Limit) |
| S005 | 60.000 Zeichen (bei 24k lieferte es 0 Zeilen) |
| Suche / Netz | keine; nur die Modell-API |
| Dokumente | 5 von 6 lokal vorhandenen (S006 fehlt weiterhin) |

Der Lauf musste in drei Prozessen gefahren werden, weil das SYNC-Zeitlimit
bei S003 abbrach: 1) S001-S003 (abgebrochen), 2) S003-S007, 3) S005 mit 60k.
Ergebnis: **137 Zeilen** aus 5 Dokumenten (S001 49, S002 8, S003 33, S005 6,
S007 41, S004 **0**).

Stoerungen: `429` (Rate Limit) und `502` (Bad Gateway) mehrfach, jeweils mit
Retry; zwei Antworten wurden vom Token-Limit abgeschnitten und aus dem
Fragment geborgen ("Recovered JSON ... cap 8192").

## 3. Kernbefund S004

S004 liefert **0 Zeilen bei 24.000 und bei 60.000 Zeichen**, ohne Fehler im
Log. Damit ist die in Phase 2B offene Frage beantwortet: es ist **nicht** das
Ausgabelimit. Das Modell liest aus dem Layouttext der ANOVA-Tabelle keine
einzige Effektzeile. Genau diese Tabelle liest der Content-Stream
deterministisch (E3/E4: 176 Zellen, 20/20 Arme am Bild geprueft).

## 4. Abgleich, zwei Stufen

**Stufe 1 - g-Naehe (wie Phase 2B, irrefuehrend).** 7 von 12 Effekten haben
eine Zeile, 3 liegen innerhalb 1 %. Der Abgleich paart aber ueber den
Abstand der g-Werte: S002/R001 paart eine Zeile mit 0,018 gegen Gold 0,014,
S007/R001 eine Zeile mit 0,01 gegen Gold 0,26. Beides sind Koinzidenzen, keine
Treffer.

**Stufe 2 - Rohwert (streng, `phase5_rohwert_report.md`).** Gepaart wird der
gedruckte Rohwert mit 0,5 % Toleranz:

| Kennzahl | Wert |
|---|---:|
| Effekte insgesamt | 12 |
| ueber Rohwert pruefbar | 7 |
| **Rohwert gelesen** | **4** |
| nur als Armwerte berichtet (Schema kennt keine Arme) | 5 |

Gelesen: S003/R001 (OR 1,812), S003/R002 (OR 1,219), S007/R001
(M_diff 0,26), S007/R002 (M_diff -0,52). Nicht gelesen: S002/R001 (0,014),
S002/R002 (-0,059), S006/R001 (F 4,43).

## 5. Was daraus fuer den Pool folgt

Fuer die vier gelesenen Effekte ergibt die Projekt-Konversion:

| Effekt | Gold-g | Pipeline-g | Abweichung |
|---|---:|---:|---:|
| S003/R001 | 0,326902 | 0,327727 | 0,0008 (0,25 %) |
| S003/R002 | 0,108905 | 0,109180 | 0,0003 (0,25 %) |
| S007/R001 | 0,022318 | 0,023025 | 0,0007 (3,2 %) |
| S007/R002 | -0,052794 | -0,054538 | 0,0017 (3,3 %) |

Die S003-Abweichung kommt aus der J-Korrektur-Logik, die S007-Abweichung aus
dem aus dem KI abgeleiteten SE (Gold rechnet mit dem berichteten SE_diff).
Ein Pool aus 4 von 12 Effekten ist **nicht** die Meta-Analyse; er wird hier
deshalb nicht ausgewiesen.

**Verdikt:** Die Meta-Analyse ist durch den Agenten **nicht** reproduziert.
Er hat in diesem Lauf 4 von 7 pruefbaren Rohwerten richtig gelesen und 2
Effekte innerhalb 1 % rekonstruiert - gegen 0 in Phase 2B. Der Pooled
Estimate 0,022627 bleibt eine Rechnung aus der Autorentabelle.

## 6. Warum die restlichen acht Effekte strukturell fehlen

| Ursache | Effekte | Behebbar? |
|---|---:|---|
| Schema kennt keine Armwerte (M/SD je Arm) | 5 (S001, S004 x2, S005, S006/R002) | ja, Schemaaenderung |
| Zeile nicht gelesen (Regression, S002) | 2 | offen - Modell liest die Vergleichszeile nicht |
| Quelle fehlt (S006) | 1 (S006/R001, F-Wert) | nein, ohne Beschaffung |

Die Armwerte sind der groesste Hebel. Bei S004 kommen beide Ursachen
zusammen: das Modell liest aus der ANOVA-Tabelle keine Zeile, und selbst mit
Zeile fehlten die Arme. Dass die Studien als XML statt PDF vorliegen, ist
fuer den Modellpfad **kein** Hindernis - S003 wurde aus dem XML vollstaendig
gelesen (33 Zeilen); es blockiert nur den Content-Stream.

## 7. Grenzen

- Drei Prozesse, zwei Textbudgets: der Lauf ist nicht in einem Durchgang
  gefahren worden; S005 wurde mit anderem Budget nachgeholt.
- Der Rohwertabgleich prueft, ob die Zahl im Output steht, nicht ob die Zeile
  zum richtigen Kontrast gehoert.
- S004 blieb ohne Zeile; die deterministischen Arme (E3) sind noch nicht in
  den Modellpfad verdrahtet.
- Ein Lauf sagt nichts ueber Reproduzierbarkeit: derselbe Lauf mit gleicher
  Temperatur ist nicht wiederholt worden.

## 8. Empfehlung

**Naechster Hebel: Armwerte ins Zeilenschema** (`n_treatment`, `n_control`,
`M`/`SD` je Arm) - damit werden 5 der 12 Effekte ueberhaupt erreichbar, und
der Content-Stream kann sie ohne Modell liefern. Kosten: eine Schema- und
Extraktionsaenderung plus Tests, kein Modelllauf. Danach **ein** Modelllauf
fuer den Rest. Risiko: niedrig, additiv; das bestehende Zeilenschema bleibt
gueltig.

Erzeugt aus `phase5_pipeline_lauf*.log`, `daten/pipeline_extraktion_phase5.json`,
`daten/pipeline_abgleich_phase5.json`, `daten/pipeline_rohwert_abgleich_phase5.json`.
