# Phase 5: Meta-Analyse durch den Content-Stream-Harness

Auftrag: den Pfad aus Phase E3 auf die Reproduktionsfrage arXiv 2512.01431 anwenden. **Offline**, kein Netz, kein Modellaufruf, keine Aktivierung, keine Aenderung an Parser, Gold oder Scoring.

## 1. Ergebnis

| Kennzahl | Wert |
|---|---:|
| Goldeffekte insgesamt | 12 |
| vom Harness deterministisch reproduziert | **2** (16.7 %) |
| groesste Abweichung g gegen die Referenz | 0.00e+00 |

Der Content-Stream liefert heute **einen Teil** der Meta-Analyse, nicht die ganze: er liest Mittelwerttabellen mit ANOVA-Kopf. Die uebrigen Effekte stammen aus Regressionen (b/SE), Odds Ratios, F-Werten oder XML-Dokumenten und liegen ausserhalb dieses Pfads.

## 2. Substitutionstest

Die vom Harness gerechneten Werte ersetzen die Datensatzwerte an ihrer Stelle; alles andere bleibt. Bleibt der Pool gleich, traegt der Harness denselben Beitrag wie die Referenz.

| Groesse | Referenz | nach Substitution | |diff| |
|---|---:|---:|---:|
| Pooled g | 0.022627 | 0.022627 | 0.00e+00 |
| SE | 0.035987 | 0.035987 | 0.00e+00 |
| KI unten | -0.047906 | -0.047906 | 0.00e+00 |
| KI oben | 0.093161 | 0.093161 | 0.00e+00 |
| tau^2 | 0.010117 | 0.010117 | 0.00e+00 |
| Q | 40.066000 | 40.066000 | 0.00e+00 |
| I^2 | 75.967717 | 75.967717 | 0.00e+00 |

## 3. Einzelpruefung

| Effekt | Outcome | Referenzweg | g Referenz | g Harness | Status |
|---|---|---|---:|---:|---|
| S001/R001 | compliance rate | Mean+SD | 0.005530 | - | nicht gefunden: Content-Stream findet in diesem Dokument keine Zelle mit Messkopf (kein M (SD)-ANOVA-Kopf) |
| S002/R001 | attitude change | Reg b/SE -> t -> SMD | 0.017610 | - | nicht gefunden: Content-Stream findet in diesem Dokument keine Zelle mit Messkopf (kein M (SD)-ANOVA-Kopf) |
| S002/R002 | attitude change | Reg b/SE -> t -> SMD | -0.070267 | - | nicht gefunden: Content-Stream findet in diesem Dokument keine Zelle mit Messkopf (kein M (SD)-ANOVA-Kopf) |
| S003/R001 | attitude change | OR to d | 0.326902 | - | nicht abgedeckt: nur JATS-XML vorhanden - kein PDF fuer den Content-Stream |
| S003/R002 | attitude change | OR to d | 0.108905 | - | nicht abgedeckt: nur JATS-XML vorhanden - kein PDF fuer den Content-Stream |
| S004/R001 | policy support | Mean+SD | -0.070311 | -0.070311 | reproduziert (|diff| 0.0e+00), 4 Armbloecke (Dublette zaehlt einmal) |
| S004/R002 | behavioral intention | Mean+SD | -0.035622 | -0.035622 | reproduziert (|diff| 0.0e+00), 4 Armbloecke (Dublette zaehlt einmal) |
| S005/R001 | scaled agreement | Mean+SD | -0.131359 | - | nicht abgedeckt: nur JATS-XML vorhanden - kein PDF fuer den Content-Stream |
| S006/R001 | perceived message effectiveness | F to d | 0.148504 | - | nicht abgedeckt: keine freie Kopie im Arbeitsverzeichnis |
| S006/R002 | perceived message effectiveness | Mean+SD | 0.195395 | - | nicht abgedeckt: keine freie Kopie im Arbeitsverzeichnis |
| S007/R001 | policy support | Reg b/SE -> t -> SMD | 0.022318 | - | nicht abgedeckt: nur JATS-XML vorhanden - kein PDF fuer den Content-Stream |
| S007/R002 | policy support | Reg b/SE -> t -> SMD | -0.052794 | - | nicht abgedeckt: nur JATS-XML vorhanden - kein PDF fuer den Content-Stream |

## 4. Studienbefund

| Studie | Dokument | Befund | Zellen | Arme mit Faktor+Stufe |
|---|---|---|---:|---:|
| S001 | S001.pdf | gelesen | 0 | 0 |
| S002 | S002.pdf | gelesen | 0 | 0 |
| S003 | S003.xml | nur JATS-XML vorhanden - kein PDF fuer den Content-Stream | - | - |
| S004 | S004.pdf | gelesen | 179 | 176 |
| S005 | S005.xml | nur JATS-XML vorhanden - kein PDF fuer den Content-Stream | - | - |
| S006 | - | keine freie Kopie im Arbeitsverzeichnis | - | - |
| S007 | S007.xml | nur JATS-XML vorhanden - kein PDF fuer den Content-Stream | - | - |

## 5. Grenzen

- Die Fallzahl je Arm stammt aus dem Studiendatensatz, nicht aus der Tabelle: S004 druckt nur M (SD). Der Harness liefert Mittelwerte und Streuungen, die Praezision kommt von aussen.
- Die Zuordnung *welcher Faktor ist der LLM-gegen-Mensch-Kontrast* ist nicht automatisiert. Gesucht wird der Armblock, dessen gedruckte Werte den Rohwerten entsprechen (wie im Audit); die Kontrastwahl selbst bleibt eine semantische Entscheidung.
- Abgedeckt sind nur Studien mit PDF und Mittelwerttabelle. S003, S005 und S007 liegen als JATS-XML vor, S002 und S001 berichten Regressionen beziehungsweise Proportionen, S006 fehlt.
- Ein reproduzierter Effekt ist eine Rechnung aus zwei gelesenen Armen, kein Beweis, dass die Arme die richtigen sind. Diese Frage beantwortet Phase E4 (20/20 am Bild), nicht dieser Lauf.

## 6. Vergleich zum Pipeline-Lauf (Phase 2B)

Der alte Pfad lieferte fuer S004 **0 Effektzeilen**, obwohl 87.876 Zeichen Text und drei Tabellenbloecke vorlagen (`pipeline_report.md`, Abschnitt 4). Der Content-Stream rekonstruiert beide S004-Effekte ohne Modellaufruf und ohne Abweichung. Damit ist die Ursache der damaligen Null belegt: nicht der Text fehlte, sondern die Spaltenzuordnung im Layouttext.

Fuer die uebrigen zehn Effekte aendert der Lauf nichts: sie brauchen Regressionen, Odds Ratios, F-Werte, XML-Dokumente oder die fehlende Studie S006. Der Pfad ersetzt den Modellpfad dort nicht.

Erzeugt von `scripts/phase5_metaanalyse_lauf.py`, offline.
