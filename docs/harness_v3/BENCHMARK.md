# Harness v3 — Benchmark (gemessen, 22.11.2026)

Alle Zahlen dieses Dokuments stammen aus Rohdateien im Repository und sind mit
den Befehlen unten reproduzierbar. Kein Wert ist geschätzt. Varianten, die
einen Modellaufruf brauchen, sind als **nicht gemessen** ausgewiesen.

## 1. Datenbasis und Selbsttest

| Größe | Wert |
|---|---|
| Records | 699 (`public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl`) |
| Dokumente | 120 (699 Records, 120 eindeutige PMC-IDs und Dateihashes) |
| Rohzeilen Vorhersagen | 737 → 699 zusammengeführt (je Record letzte Zeile mit Zellen) |
| Goldzellen (numerisch) | 2 773 (End-to-End-Grundmenge) |
| Vorhersagezellen | 2 581 |
| Conditional-Grundmenge | 631 Records |

Der **Selbsttest** läuft vor jeder Messung und prüft die veröffentlichte
v2-Bilanz. Ergebnis: bestanden.

```
python -m research_agent.harness_v3.cli benchmark \
  --records public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl \
  --predictions public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/predictions_nachzug_20261122.jsonl \
  --variants A B --gaps --out data/harness_v3/benchmark_20261122b
```

## 2. Varianten A und B

| Variante | Umfang | TP | FP | FN | Precision | Recall | F1 |
|---|---|---:|---:|---:|---:|---:|---:|
| A v2 unverändert | End-to-End | 2 027 | 511 | 746 | 0,7987 | 0,7310 | **0,7633** |
| A v2 unverändert | Conditional | 2 027 | 511 | 630 | 0,7987 | 0,7629 | **0,7804** |
| B v3-Hartfilter (goldfrei) | End-to-End | 2 027 | 496 | 746 | 0,8034 | 0,7310 | **0,7655** |
| B v3-Hartfilter (goldfrei) | Conditional | 2 027 | 496 | 630 | 0,8034 | 0,7629 | **0,7826** |

**Variante A ist bitgenau die veröffentlichte v2-Bilanz** (TP 2 027 / FP 511 /
FN 746; conditional FN 630). Damit ist der Port der Metriken belegt und jede
weitere Zahl auf derselben Basis messbar.

Variante B entfernt 15 FP und **keine** TP: +0,0022 End-to-End-F1,
+0,0023 Conditional-F1. Das ist kein Fortschritt der Extraktion, sondern eine
Nachbereinigung — genau die Rolle, die der Auftrag dem harten Filter zuweist.

### 2.1 Warum B nicht besser ist als der v2-Filter

Der veröffentlichte v2-Filter (Konsistenzfilter 21.11.) erreichte 2 027 / 491 /
630 (F1 0,7662). v3 kommt auf 2 027 / 496 / 630. Die Differenz von 5 Zellen
hat einen Grund, der im Bericht stehen muss:

* Der v2-Filter nimmt für „Ereignisse > Gruppe" die **Gold**-Gruppengröße
  („Gold zuerst, sonst Vorhersage").
* Die v3-Regel nimmt ausschließlich die **vorhergesagte** Gruppengröße.
  Fehlt sie oder ist sie falsch, schweigt die Regel. Das kostet 5 Treffer und
  ist der Preis für Goldfreiheit.

Ein Filter, der Gold liest, ist als Messung zulässig, als Produktivfilter
nicht. v3 wählt die kleinere, aber ehrliche Zahl.

## 3. Regel-Sweep: jede Regel einzeln

```
python -m research_agent.harness_v3.cli rule-sweep \
  --records …/yun699_volltext_v2.jsonl --predictions …/predictions_nachzug_20261122.jsonl
```

| Regel | TP-Treffer | FP-Treffer | F1 | Δ F1 |
|---|---:|---:|---:|---:|
| H3-EVT-001 Ereignisse > Gruppe | 0 | 13 | 0,7652 | +0,0019 |
| H3-SD-002 IQR als SD | 0 | 2 | 0,7636 | +0,0003 |
| **H3-EVT-001 + H3-SD-002** | **0** | **15** | **0,7655** | **+0,0022** |
| H3-NEG-003 negative Streuung/Anzahl | 0 | 0 | 0,7633 | ±0 |
| H3-PCT-006 Prozent als Anzahl | 0 | 0 | 0,7633 | ±0 |
| H3-CNT-007 Anzahl als Prozent | 0 | 0 | 0,7633 | ±0 |
| H3-COPY-008 Streuung = Mittelwert | 0 | 0 | 0,7633 | ±0 |
| H3-DUP-005 Dublette | 0 | 0 | 0,7633 | ±0 |
| H3-ROW-009 Baseline-Zeile | 0 | 0 | 0,7633 | ±0 |
| H3-TP-010 Zeitpunkt unbelegt | 0 | 0 | 0,7633 | ±0 |
| H3-PRV-004 kein Beleg | 2 027 | 554 | — | −0,7633 |

Drei Befunde, die die Regelarbeit bestimmen:

1. **H3-PRV-004 ist offline nicht anwendbar.** Die v2-Zeilen tragen keine
   Evidence-IDs; die Regel entfernt folgerichtig alles. Sie ist die
   DoD-Regel für den v3-Ausgabepfad, nicht für eine Nachbereinigung. Deshalb
   ist sie nicht Teil von Variante B.
2. **H3-NEG-003 wurde durch die Messung korrigiert.** In der ersten Fassung
   galt sie für alle Felder und traf **45 korrekte Goldzellen** — Mittelwerte
   dürfen negativ sein (Change from baseline). Sie gilt jetzt nur für
   Gruppengröße, Ereigniszahl und Streuung. Das ist der Auftrag §11 in
   Reinform: „ungewöhnliche Werte sind nicht automatisch falsch".
3. Die übrigen Regeln treffen auf diesem Predictionssatz nichts, weil ihre
   Eingaben (Statistik je Zelle, Zeilenschild, Evidence) in den v2-Zeilen
   fehlen. Sie sind deshalb **nicht** als wirkungslos abzutun, sondern
   offline schlicht nicht prüfbar. Aktiv bleiben nur EVT und SD.

## 4. Evidenz, Coverage, Kosten

| Kennzahl | Wert | Bedeutung |
|---|---:|---|
| Record-Coverage | 0,9027 | 631 von 699 Records tragen Zellen |
| Zell-Coverage | 0,9153 | 2 581 Vorhersagezellen zu 2 773 Goldzellen |
| Evidenzabdeckung | **0,0** | v2-Zeilen tragen keine Evidence-IDs |
| verifiziert / strittig | nicht erhoben | ohne Evidence nicht definierbar |
| Antwort-Tokens | 2 167 249 | 3 100,5 je Record |
| Laufzeit | 15 222 s | 21,78 s je Record (Summe der Zeilen) |
| Feldgenauigkeit | 0,9750 | unter Zellen, deren Zahl als Goldwert vorkommt |
| Armgenauigkeit | 0,9822 | dito |
| Zeitpunkt/Statistik/Einheit | nicht erhoben | v2 erfasst sie nicht je Zelle |

Die Evidenzabdeckung 0,0 ist die zentrale Aussage: der v2-Lauf liefert keine
Zelle, die auf eine Quelleinheit zeigt. Genau das kann v3 strukturell nicht
nachrüsten — es braucht einen Lauf mit dem v3-Extraktionspfad.

## 5. FP nach Fehlerklasse

Alle 554 FP (Zellen ohne Gold, auf Records mit Gold) — zwei Sichten, weil die
erste sonst alles verdeckt:

| Sicht | Klassen |
|---|---|
| mit Belegprüfung | `fehlende_evidenz` 554 |
| **ohne Belegprüfung** | `wert_im_dokument` 303, `schluessel_ohne_gold` 190, `wert_anderer_schluessel` 25, `falscher_arm` 12, `skalierung` 12, `unbekannt` 9, `dublette` 3 |

Die zweite Sicht ist die fachlich relevante: **303 FP stehen als Zahl im
Dokument** (falsche Zeile/Arm/Statistik), 190 Schlüssel existieren im Gold
gar nicht, 25 sind Werte eines anderen Feldes, 12 Armfehler, 12
Skalierungsfehler. Nur 9 bleiben unerklärt.

Wichtig zur Einordnung: Gold wird hier **nur zur Bewertung** gelesen, nie im
Retrieval oder in der Extraktion. Die Fehlerklassifikation ist Diagnose, keine
Pipeline.

## 6. Goldlücken (Auftrag §17)

746 nicht getroffene Goldzellen (End-to-End-Recall-Verlust) wurden gegen den
Volltext geprüft. Gold unverändert (`gold_changed: false`):

| Status | Zellen |
|---|---:|
| `wert_im_volltext` — Zahl steht wörtlich im Text | 632 |
| `nur_indirekt_ableitbar` — Endpunktbegriffe ja, Zahl nicht wörtlich | 92 |
| `unklar` | 22 |
| `dokument_fehlt` / `volltext_leer` | 0 |

Damit ist die frühere Annahme „die 164 fehlenden Werte stehen nicht im
Volltext" für den 699er-Lauf **nicht** haltbar: 85 % der verfehlten Goldzellen
sind im Text vorhanden. Einschränkung: geprüft wird, ob die Zahlzeichenfolge
irgendwo im Dokument vorkommt — bei kurzen Ganzzahlen ist ein Zufallstreffer
möglich. Die Zahl ist eine **Obergrenze der Verfügbarkeit**, kein Beweis der
richtigen Stelle. `wert_im_volltext` heißt: der Lauf hat sie verfehlt, obwohl
sie lesbar war.

## 7. Splits (Auftrag §18)

Hashbasiert auf **Dokumentebene** (`sha256("harness-v3:" + PMC-ID)`), damit kein
Paper über zwei Splits verteilt wird:

| Split | Dokumente | Records |
|---|---:|---:|
| dev | 67 | 379 |
| validation | 30 | 195 |
| holdout | 23 | 125 |

`assert_development()` bricht ab, wenn ein Holdout-Dokument in der Entwicklung
auftaucht. Der Holdout wurde in dieser Sitzung **nicht** benutzt (keine
Prompt-, Regel- oder Schwellenwahl auf ihm).

## 8. Was nicht gemessen ist

| Variante | Status | Grund |
|---|---|---|
| C Retrieval + Evidence Objects | nicht gemessen | braucht Modellaufruf je Record |
| D C + Semantic Validation | nicht gemessen | dito; Semantik läuft deterministisch mit |
| E vollständiger v3-Harness | nicht gemessen | dito plus Verifikationslauf |
| Ablationen (ohne Tabellenlayout, ohne adversarialen Prüfer …) | nicht gemessen | setzen C–E voraus |

Es wird für C–E **keine Zahl geschätzt**. Der Auftrag verbietet, einen
Fortschritt ohne Messung zu behaupten; dieselbe Regel gilt hier für die
Nichtmessung.

Was gemessen wurde, ist der komplette Offline-Pfad: Ingestion (120 Dokumente,
0 Identitätskonflikte), Parsing/Index auf dem echten Korpus, Kandidaten und
Verifikation auf drei echten Records (`test_pipeline_runs_on_real_corpus`),
68 Tests, Varianten A und B sowie der Regel-Sweep.

Ein Befund aus dem ersten Lauf auf echten Records ist inzwischen behoben und
durch zwei Tests abgesichert: `yun2024` meldete einen Wertkonflikt für eine
Gruppengröße, die es nicht gab (regionales Zeilenschild als Arm, `0 (0)` als
Gruppengröße). Ebenso belegt: derselbe Lauf fand in `yun2024:3` einen
wörtlichen SD-Wert aus einer Tabelle zu einem **anderen** Endpunkt — numerisch
korrekt, semantisch falsch. Die Endpunktprüfung ist inzwischen umgesetzt und
gemessen (§9).

## 9. Modelllauf v3 (GLM 5.3, Dev-Slice, 22.11.2026)

Erster Lauf durch den v3-Extraktionspfad. Modell `gwdg/glm-5.3`,
`reasoning_effort: "low"`, Temperatur 0, eine Anfrage je Record, 40 Records aus
dem Dev-Split (Holdout unberuehrt, 0 Holdout-Records im Lauf). Die Antworten
liegen replaybar in `data/harness_v3/model_run_dev40b_20261122/answers.jsonl`;
die Pipeline laeuft danach deterministisch ueber diese Antworten — gleiche
Verifikation, gleiche Endpunktpruefung, gleiche Regeln wie im Offline-Pfad.

### 9.1 Aufbau

| Punkt | Regel |
|---|---|
| Prompt | Record-Metadaten (Endpunkt, Arme, Zeitpunkt) plus bis zu 4 woertliche Belegstellen je Feld; Zellen vor Zeilen vor Prosa |
| Gold | nicht im Prompt, nur in der Auswertung |
| Antwort | `{"cells":[{field, raw_value, evidence_id, statistic, timepoint}]}` |
| Kandidat | nur mit existierender Beleg-ID; Wert = gelesene Zahl, keine Rechnung |
| Vorrang | nennt das Modell (Feld, Arm), treten die Heuristik-Kandidaten dieses Schluessels zurueck; ausgelassene Felder bleiben Tabellenpfad |

### 9.2 Zwei Laeufe, ein Befund

R1 nahm die Belegstellen in Rangfolge des Retrievals. Darin waren 214 von 360
Stellen ganze Prosa-Abschnitte und nur 92 Zellen — bei 420 numerischen Zellen
im Dokument. R2 ordnet Zellen vor Zeilen vor Prosa; das ist eine strukturelle
Aenderung am Prompt, kein Gold-Tuning. Beide Laeufe, gleiche 40 Records:

| Lauf | TP | FP | FN | Precision | Recall | F1 | Evidenz | Tokens/Record |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| R1 Prosa-lastiger Prompt | 48 | 19 | 84 | 0,7164 | 0,3636 | 0,4824 | 1,0 | 2 272,5 |
| **R2 Zellen zuerst** | **55** | **20** | **77** | **0,7333** | **0,4167** | **0,5314** | **1,0** | **2 422,3** |

Conditional (nur Records mit Vorhersagezelle): R2 TP 55 / FP 20 / FN 47,
Precision 0,7333, Recall 0,5392, F1 0,6215.

### 9.3 Vergleich mit v2 auf denselben 40 Records

| System | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| v2 (`predictions_nachzug_20261122`) | 75 | 33 | 57 | 0,6944 | 0,5682 | **0,6250** |
| v3 + GLM 5.3 (R2) | 55 | 20 | 77 | 0,7333 | 0,4167 | 0,5314 |

v3 ist **praeziser, aber deutlich unvollstaendiger**. Ursache ist die
Abdeckung: 75 Antwortzellen fuer 132 Goldzellen (Zell-Coverage 0,568), 30 von
40 Records mit mindestens einer Zelle. Wo v2 raet oder eine falsche Zeile
nimmt, schweigt v3 — das kostet Recall.

### 9.4 Evidenz und Kosten

| Kennzahl | Wert |
|---|---:|
| Zellen mit Beleg-ID | 75 von 75 (1,0) |
| verifizierter Anteil | 0,84 |
| Modell-Verifikation | 59 VERIFIED, 11 REJECTED, 12 INSUFFICIENT_EVIDENCE (ohne Armplatzpruefung, §9.7) |
| Tabellen-Verifikation | 12 VERIFIED, 392 REJECTED (Endpunkt), 14 INSUFFICIENT_EVIDENCE |
| Tokens gesamt | 96 891 (92 687 Prompt, 4 204 Antwort, davon 799 Reasoning) |
| Tokens je Record | 2 422,3 |
| Laufzeit | 33,2 s gesamt, 0,83 s je Record |
| Feld-/Armgenauigkeit | 0,931 / 0,931 |

Damit ist die DoD-Bedingung „jede Zelle auf Evidenz zurueckfuehrbar" im
Modellpfad erfuellt: keine ausgegebene Zelle ohne Beleg-ID.

### 9.5 Endpunktpruefung

Die Pruefung sitzt in der Verifikation (Modul `endpoints.py`) und entscheidet
**je Belegstelle**, nicht ueber die Vereinigung mehrerer Stellen: derselbe Wert
kann in einer passenden und einer unpassenden Tabelle stehen. Sie verwirft 392
Kandidaten des Tabellenpfads (alle aus Tabellen zu anderen Endpunkten) und im
finalen Lauf **keine** Modellzelle.

Beleg am dokumentierten Fall `yun2024:3` (Frage: mittlere Gewichtszunahme):

| Endpunktpruefung | Ausgabe |
|---|---|
| aus | `comparator_standard_deviation = 27.4` — Beleg `PMC1216327_table_05_cell_02_02`, woertlich aus der Tabelle zur Diarrhoe-Dauer |
| an | Kandidat `REJECTED` (`tabelle_beschreibt_anderen_endpunkt`, `zeile_nennt_anderen_endpunkt`), `FOUND` leer |

Vor der Akronymregel kostete die Pruefung einen korrekten Wert
(`yun2024:150`: „Total nasal resistance" gegen „TNR"); die Initialenregel
behebt das. Auf den 40 Records ist der F1-Effekt der Pruefung **null** (0,5314
mit und ohne): das Modell nannte dort keine Zelle aus einer falschen Tabelle.
Der Nutzen ist strukturell — der Tabellenpfad kann ohne sie weiterhin
Fremdendpunkte ausgeben.

### 9.6 FP-Profil der 20 Fehlzellen

| Klasse | Anzahl | Anteil |
|---|---:|---:|
| `wert_im_dokument` | 8 | 0,40 |
| `schluessel_ohne_gold` | 8 | 0,40 |
| `wert_anderer_schluessel` | 4 | 0,20 |

8 der 20 sind vertauschte Gruppengroessen 456/459 (`yun2024:110` bis `115`),
4 weitere das Baseline-Alter (49,05/10,62) aus derselben Tabelle. Die
Kopfpruefung half dort nicht: die Prosa-Aufzaehlung nennt gar keinen
Spaltenkopf. Diese 8 sind mit der Armplatzpruefung behoben (§9.7); sechs
weitere sind Prozentwerte in Mittelfeldern und mit der Prozentpruefung behoben
(§9.8). Die vier Alterszellen sind ein eigener Fall (Baseline-Eigenschaft als
Endpunkt) und mit der Baselinepruefung behoben (§9.9).

### 9.7 Armplatzpruefung fuer Gruppengroessen

`arm_swap.py` beantwortet die Frage, die der Spaltenkopf offenlaesst: steht
diese Zahl im Dokument beim eigenen Arm oder beim anderen? Drei Quellen, in
dieser Rangfolge: Tabellenkopf ("Control n=434"), Prosa-Klammer
("plus (...; n=459)"), Aufzaehlung ("50, 49, and 50 patients in groups H0,
H1, and H2"). Befund: `eigener_arm`, `anderer_arm`, `dritter_arm`,
`widerspruch` oder `stumm` — ohne Bindung urteilt die Pruefung nicht.

Korpusfall `PMC4319071`: die Prosa nennt basic=456 / plus=459, Tabelle 1 aber
"Basic n=459" / "Plus n=456". Bei Widerspruch gilt die Tabelle (der Standardort
fuer "n"), der Konflikt steht als `conflict` im Befund.

Gemessen offline ueber die gespeicherten R2-Antworten (kein Netzlauf, Gold
unveraendert, `data/harness_v3/model_eval_dev40c_20261122/`):

| Variante | TP | FP | FN | Precision | F1 | Conditional F1 | Arm verworfen |
|---|---:|---:|---:|---:|---:|---:|---:|
| E Arm- + Endpunktpruefung | 55 | 12 | 77 | 0,8209 | **0,5528** | **0,6509** | 8 |
| E1 nur Endpunktpruefung | 55 | 20 | 77 | 0,7333 | 0,5314 | 0,6215 | 0 |
| E0 ohne Pruefungen | 55 | 20 | 77 | 0,7333 | 0,5314 | 0,6215 | 0 |

Alle 8 Verwerfungen sind FP (4 `anderer_arm`, 4 `dritter_arm`), **kein TP
verloren**. Feld- und Armgenauigkeit steigen von 0,931 auf 1,0. Von 52
Gruppengroessen-Zellen urteilt die Pruefung bei 21 (13 eigener Arm
bestaetigt, 8 verworfen); 31 bleiben `stumm`, weil das Dokument keine
Gruppengroesse an einen Arm bindet. Die Wirksamkeit haengt damit an der
Dokumentlage, nicht an einer Regel, die immer greift.

### 9.8 Prozentwert statt Mittelwert

`percent_mean.py` prueft, was weder Worthuelle noch Arm- noch Endpunktpruefung
abdecken: die **Groessenart**. Ein Anteil von Patienten mit einem Ereignis ist
kein arithmetischer Mittelwert. Im Korpusfall `PMC4493951` steht "the total
incidence of PONV within 24 h was lower in groups H1 and H2 than in group H0
(29, 24, and 54 % in groups H1, H2, and H0)"; das Modell macht daraus
`intervention_mean`/`comparator_mean`.

Die Pruefung bindet den Wert an ein Prozentzeichen im Belegtext — unmittelbar
("54 %") oder als Aufzaehlung, die mit `%` endet ("29, 24, and 54 %") — und
verwirft ihn fuer ein Mittelfeld, solange die Umgebung (Zelle, Spaltenkopf,
Zeilenschild, Caption) ihn nicht ausdruecklich als Mittelwert ausweist
("mean", "average", `±`, "(SD)", "(SE)"). Eine Zelle "45.2 (12.3) %" bindet
bewusst nicht: die Streuung steht zwischen Zahl und Prozentzeichen. Ohne
Prozentbindung urteilt die Pruefung nicht.

Gemessen offline ueber dieselben gespeicherten R2-Antworten (kein Netzlauf,
Gold unveraendert, `data/harness_v3/model_eval_dev40d_20261122/`):

| Variante | TP | FP | FN | Precision | F1 | Conditional F1 | Arm verworfen | Prozent verworfen |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| E Arm + Prozent + Endpunkt | 55 | 7 | 77 | 0,8871 | **0,5670** | **0,6707** | 8 | 5 |
| E2 Arm + Endpunkt (ohne Prozent) | 55 | 12 | 77 | 0,8209 | 0,5528 | 0,6509 | 8 | 0 |
| E1 nur Endpunkt | 55 | 20 | 77 | 0,7333 | 0,5314 | 0,6215 | 0 | 0 |
| E0 ohne Pruefungen | 55 | 20 | 77 | 0,7333 | 0,5314 | 0,6215 | 0 | 0 |

Alle 5 Verwerfungen sind FP (`yun2024:127` comparator 54 %, `128` intervention
24 % und comparator 54 %, `130` intervention 29 und comparator 24), **kein TP
verloren**. Das sechste Prozent-Kandidat (`yun2024:127` intervention 29 %) war
schon vorher verworfen. Rechnerisch: FP 12 − 5 = 7 bei unveraendertem TP 55.
Nach der Messung wurde die Pruefung vereinfacht (ungenutzter Parameter, totes
Feld, doppelte Zahlenregex) - dieselben 5 Verwerfungen, kein Unterschied.

Damit blieben 7 FP auf den 40 Dev-Records: 4 Baseline-Alterszellen
(`yun2024:113`/`115`, 49,05/10,62), 2 Events 503/524 (`139`), 1 Mean 480
(`169`). Von den 7 sind die vier Alterszellen mit der Baselinepruefung behoben
(§9.9).

### 9.9 Baseline-Zeile statt Endpunkt

`baseline_row.py` prueft die Zeile, nicht nur die Zelle. Die Endpunktpruefung
springt Baseline-Zeilen bewusst aus; im Korpusfall `PMC4319071` trug die Zelle
als `row_label` aber nur das Gruppenschild "Background characteristics", das
eigentliche Schild "Age (years), mean (SD)" steht in der Tabellenzeile.
Deshalb blieb 49,05 (10,62) aus Tabelle 1 als `comparator_mean` stehen, obwohl
gefragt war, wie viel Gemuese gegessen wurde.

Die Pruefung liest das echte Zeilenschild aus der Tabelle (`row_label_for`) und
verwirft den Wert, wenn die Zeile eine Baseline-Eigenschaft beschreibt und
diese nicht der gefragte Endpunkt ist. Befund: `baseline_eigenschaft`,
`endpunktzeile` oder `stumm`. Geschuetzt sind der Fall "Age" als gefragter
Endpunkt und der Fall ohne Endpunkt in der Frage; ausserdem muss **jede**
Belegstelle eine Baseline-Zeile sein - eine passende Stelle genuegt.

Geschuetzt sind auch Synonyme: "BMI" und "Body mass index" gelten als
dieselbe Eigenschaft, ebenso "Sex" und "Gender" (`EQUIVALENT` in
`baseline_row.py`). Ohne diese Zusammenfuehrung haette eine richtige BMI-Zeile
als fremde Baseline gegolten und der Wert waere verworfen worden.

Gemessen offline ueber dieselben gespeicherten R2-Antworten (kein Netzlauf,
Gold unveraendert, `data/harness_v3/model_eval_dev40e_20261122/`):

| Variante | TP | FP | FN | Precision | F1 | Conditional F1 | Prozent verworfen | Baseline verworfen |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| E Arm + Prozent + Baseline + Endpunkt | 55 | 3 | 77 | 0,9483 | **0,5789** | **0,7432** | 5 | 22 |
| E3 ohne Baselinepruefung | 55 | 7 | 77 | 0,8871 | 0,5670 | 0,6707 | 5 | 0 |
| E2 ohne Prozentpruefung | 55 | 8 | 77 | 0,8730 | 0,5641 | 0,7190 | 0 | 22 |
| E1 nur Endpunktpruefung | 55 | 20 | 77 | 0,7333 | 0,5314 | 0,6215 | 0 | 0 |
| E0 ohne Pruefungen | 55 | 20 | 77 | 0,7333 | 0,5314 | 0,6215 | 0 | 0 |

Die 4 entfernten FP sind genau die Alterszellen (`yun2024:113`/`115`,
`comparator_mean` 49,05 und `comparator_standard_deviation` 10,62 aus
`PMC4319071_table_01_cell_02_02`), **kein TP verloren**. Von den 22
Verwerfungen sind die uebrigen 18 Tabellenkandidaten, die ohnehin keinen
`FOUND`-Platz gewonnen haetten: Geschlechtszeilen ("Men"/"Women", PMC4996097,
`yun2024:149`-`151`) und Dubletten aus PMC4319071. Es bleiben 3 FP:
2 Events 503/524 (`yun2024:139`), 1 Mean 480 (`yun2024:169`).

### 9.10 Holdout (125 Records, einmalig gemessen)

Nach den Dev-Ergebnissen wurde der Holdout erstmals gemessen: 125 Records aus
dem dokumentbasierten Split (kein Dokument aus Dev oder Validation), GLM 5.3,
`reasoning_effort low`, ein Lauf.

Lauf: 125/125 Antworten mit Status `ok`, 295 767 Prompt- und 21 527
Antwort-Tokens (2 538 Tokens/Record), 154 s (1,23 s/Record). Der erste
Versuch traf HTTP 503 ("No instance available for service 'glm-5.3'"); die
eine betroffene Zeile liegt als `versuche/fehlversuch_2118_503.jsonl` im
Artefaktordner, nach 150 s Wartezeit lief der Proberecord durch.

Gemessen offline (`data/harness_v3/model_eval_holdout125_20261122/`):

| Variante | TP | FP | FN | Precision | Recall | F1 | Conditional F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| E Arm + Prozent + Baseline + Endpunkt | 191 | 99 | 273 | 0,6586 | 0,4116 | 0,5066 | 0,5457 |
| E3 ohne Baselinepruefung | 190 | 104 | 274 | 0,6463 | 0,4095 | 0,5013 | 0,5352 |
| E2 ohne Prozentpruefung | 191 | 102 | 273 | 0,6519 | 0,4116 | 0,5046 | 0,5434 |
| E1 nur Endpunktpruefung | 197 | 107 | 267 | 0,6480 | 0,4246 | 0,5130 | 0,5472 |
| E0 ohne Pruefungen | 197 | 107 | 267 | 0,6480 | 0,4246 | 0,5130 | 0,5503 |

Isoliert je Pruefung (jeweils nur Endpunktpruefung plus diese eine):

| Zusatz | TP | FP | F1 | Wirkung |
|---|---:|---:|---:|---|
| Armplatz | 190 | 107 | 0,4993 | −7 TP, ±0 FP |
| Prozent | 197 | 104 | 0,5150 | ±0 TP, −3 FP |
| Baseline | 198 | 102 | 0,5183 | **+1 TP, −5 FP** |

Auf dem Holdout ist die Baselinepruefung die einzige Pruefung, die TP gewinnt
und FP spart. Ein Zellmengen-Vergleich E gegen E3 zeigt: **kein Goldwert geht
durch sie verloren** (E3-TP ⊂ E-TP; der einzige Unterschied ist
`yun2024:257` `intervention_events` 1). Die Prozentpruefung kostet keinen TP,
verwirft aber auch nur 3 Zellen. Die Armplatzpruefung kostet in dieser
Erstmessung 7 TP (6 Records mit `comparator_group_size` 459/425/25,
`yun2024:158`-`163` und `366`) und spart keinen FP; die Ursachen und die
Reparatur stehen in §9.12.

Insgesamt sinkt F1 in der Erstmessung gegenueber "nur Endpunktpruefung" leicht
(0,5130 → 0,5066): +8 entfernte FP wiegen −6 TP nicht auf. Der Holdout war damit
keine Bestaetigung der Dev-Reihenfolge (dort kostete die Kette keinen TP),
sondern zeigte, wo die Pruefungen zu scharf sind. Daraus folgte genau eine
gezielte Reparatur der Armplatzpruefung (§9.12), abgeleitet aus der
Dokumentstruktur; danach ist der Holdout fuer diese Regel verbraucht und bleibt
fuer weitere Tuning-Runden gesperrt. Der CLI-Guard (§9.13) verlangt fuer jeden
Holdout-Lauf jetzt eine ausdrueckliche Freigabe.

### 9.11 Grenzen

- **Ein Holdout-Lauf, 125 Records.** Keine Signifikanzbehauptung: bei 197 TP
  und 107 FP sind Differenzen von wenigen Zellen nicht belastbar. Der Holdout
  wurde nach der Erstmessung einmal gezielt repariert (§9.12); die Zahl 0,5204
  ist deshalb keine unabhaengige Schaetzung mehr.
- ~~Doppelte `candidate_id`s.~~ Behoben: `table_candidates` zaehlt jetzt ueber
  alle Tabellen eines Records durch, 3 002 Kandidaten / 0 doppelte IDs auf dem
  Holdout (vorher 407 doppelte IDs, 646 ueberzaehlige Eintraege). Die frueheren
  Ablationszahlen waren durch die Kollisionen verzerrt — Details und die
  korrigierte Reihe in §9.14.
- **40 von 379 Dev-Records, alle aus `yun2024`.** Keine Aussage ueber andere
  Datensaetze, keine Signifikanzbehauptung.
- **Zwei Messlaeufe** (R1/R2) auf denselben Records; die drei Pruefungen
  wurden danach additiv auf denselben Antworten gemessen. R2 korrigiert eine
  strukturelle Prompt-Schwaeche; ein Gold-Tuning fand nicht statt, ein
  Overfitting-Risiko auf diesem Slice bleibt aber bestehen.
- **Yun-Gold ist nicht fehlerfrei.** Ein Teil der FN ist Gold-Rauschen; ohne
  manuelle Sichtung ist der Anteil nicht bezifferbar.
- **Reasoning-Kosten.** GLM 5.3 denkt bei `reasoning_effort: "none"` bis zum
  Token-Deckel und liefert leeren `content` (gemessen: 1 500 bis 6 000 Tokens
  ohne Antwort). Der v3-Pfad setzt deshalb `low`; die geschuetzte Engine bleibt
  unberuehrt.
- **Baselinepruefung braucht das Zeilenschild.** Sie liest es aus der
  Tabellenzeile; steht der Wert nur im Fliessstext, bleibt sie stumm. Ist die
  Baseline-Eigenschaft selbst der Endpunkt ("Age"), schuetzt sie die Zeile.
- **Nicht gemessen:** Ablationen (ohne Tabellenlayout, ohne adversarialen
  Pruefer), Zeitpunktgenauigkeit, andere Datensaetze.

### 9.12 Armplatzpruefung: sieben falsche Verwerfungen behoben

Die Holdout-Messung zeigte 7 Goldtreffer, die die Armplatzpruefung verwarf,
ohne dafuer einen FP zu sparen. Die Offline-Untersuchung der Bindungen
(`data/harness_v3/arm_holdout_analyse_20261122/`, gleiche Antworten, kein
Netzlauf) fand zwei Ursachen:

| Ursache | Dokument | Falsch verworfen | Mechanik |
|---|---|---|---|
| Kuerzel bindet Arm | `PMC5056957` (`158`-`163`) | 459, 425 | "Usual **PE** and sport programmes" traf ueber das zweistellige Wort "PE" ein Methodenfragment (`... group PE teachers (n=35)`); 459/425 galten als Widerspruch zur "Prosa" |
| beide Arme ein Schild | `PMC5976949` (`366`) | 25 | Vergleichsarm "normal **glucose** tolerance" traf die GDM1-Bindung; 25 (`Control (N = 25)`) galt als dritter Arm |

Reparatur, beide konservativ (im Zweifel `stumm`, kein Urteil):

1. `arm_swap.MIN_LABEL_TOKEN = 4` — Wortueberlappung bindet einen Arm nur noch
   ueber Woerter ab 4 Zeichen. Der exakte Kurzschild-Vergleich ("Control" →
   `control`, "H1" → `h1`) bleibt, damit kurze Armschilder weiter binden.
2. Loesen beide Arme auf dasselbe Schild auf, urteilt die Pruefung nicht
   (`stumm / arme_im_dokument_nicht_unterscheidbar`).

Nachmessung auf denselben 125 Antworten
(`data/harness_v3/model_eval_holdout125b_20261122/`):

| Stand | Arm-Verwerfungen | davon Gold | TP | FP | F1 |
|---|---:|---:|---:|---:|---:|
| vorher | 19 | 7 | 191 | 99 | 0,5066 |
| nachher | 12 | 0 | 198 | 99 | 0,5204 |

Die Pruefung kostet jetzt 0 TP (vorher −7 TP). Ihr isolierter FP-Beitrag ist
0, nicht 8: die 8 FP Unterschied zwischen Endpunkt-Pfad und E stammen aus
Baseline- und Prozentpruefung (isoliert gemessen in §9.14). Alle 12
verbleibenden Verwerfungen liegen in `PMC3648394` (`yun2024:550`, `553`,
`554`: Zellwerte 6/5/2/0 einer Baseline-Tabelle als Gruppengroesse); sie sind
sachlich falsche Gruppengroessen, aendern aber keine Metrik, weil das Feld
ohne gueltigen 19er-Kandidaten mehrdeutig bleibt (§9.15). Die Zahlen dieses
Abschnitts entstanden vor der ID-Bereinigung; die aktuelle Reihe steht in
§9.14. Dev ist unveraendert: TP 55 / FP 3 / F1 0,5789
(`data/harness_v3/model_eval_dev40h_20261122/`), 134 Tests gruen.

Grenze: die Reparatur wurde nach der Holdout-Messung aus der Dokumentstruktur
abgeleitet, nicht aus Goldwerten; Gold diente nur der Diagnose. Der Holdout ist
fuer diese Regel trotzdem verbraucht.

### 9.13 Holdout-Sperre im CLI

Der Holdout ist der Messsplit. `model-run` und `model-eval` brechen deshalb bei
`--split holdout` (und `all`, das Holdout-Records enthaelt) ohne
`--holdout-freigabe` mit `Holdout-Sperre: ...` und Exitcode 2 ab; `dev` und
`validation` bleiben frei. Mit Freigabe steht die Entscheidung in
`run_meta.json` bzw. `eval.json` (`holdout_freigabe`) und der Lauf meldet auf
stderr, dass er eine Messung ist. Der Guard sitzt vor jedem Datei- und
Netzwerkzugriff (`evaluation.assert_holdout_clearance`, Tests:
`test_holdout_lauf_verlangt_freigabe`, `test_cli_verweigert_holdout_ohne_freigabe`).
Die frueheren Holdout-Messungen liefen vor dem Guard und bleiben als Artefakte
unveraendert.

### 9.14 Eindeutige `candidate_id`s — und was die Ablationen darueber verraten

`table_candidates` begann je Tabelle bei 001. Auf dem Holdout trugen dadurch
407 IDs einen Doppelgaenger (646 ueberzaehlige Eintraege auf 17 Records,
`yun2024:474`-`482`). Das war kein Schoenheitsfehler: `pipeline`
(`verification_by_candidate`) und `conflicts` (`outcome_by_candidate`) sind
Dicts ueber die ID, eine Verifikation ueberschrieb also die andere. Eine
Verwerfung des einen Kandidaten konnte einen anderen durchwinken.

Behoben: `extract_candidates` setzt den Zaehler ueber alle Tabellen eines
Records fort (`table_candidates(counter_start=...)`). Ergebnis: 3 002
Kandidaten, **0 doppelte IDs**; Test
`test_candidate_ids_sind_je_record_eindeutig`. Dev und Holdout bleiben in der
Vollvariante praktisch unveraendert (Dev 55/3, Holdout 199/101); die
Ablationen werden ehrlich:

| Pfad | Holdout TP/FP/F1 | Dev TP/FP/F1 |
|---|---|---|
| nur Endpunkt | 197/107/0,5130 | 55/28/0,5116 |
| Endpunkt + Armplatz | 197/107/0,5130 | 55/20/0,5314 |
| Endpunkt + Baseline | 199/104/0,5189 | 55/16/0,5419 |
| alle Pruefungen | 199/101/0,5209 | 55/3/0,5789 |

Isoliert: Armplatz 0 TP / 0 FP auf dem Holdout, −8 FP auf Dev; Baseline
+2 TP / −3 FP und Prozent 0 TP / −3 FP auf dem Holdout. Die frueheren
Ablationszahlen (§9.10) waren durch die Kollisionen verzerrt — auf Dev war E3
55/7 statt 55/15 und E1 55/20 statt 55/28. Artefakte:
`model_eval_holdout125c_20261122/`, `model_eval_dev40h_20261122/`.

### 9.15 PMC3648394: die 12 verbleibenden Armplatz-Verwerfungen

Die 12 Verwerfungen (6/5/2/0) sind **richtig**, aber sie retten keine
Precision. `PMC3648394_table_01` ist eine zusammengefasste Baseline-Tabelle;
ihr Kopfstring lautet `Control group (n = 19) / 39 ± 13 / ...`, die Koerperzeilen
sind Berufsgruppen (`• Administrative staff`, `• Technical support`, ...) mit
Haeufigkeiten je Arm. Weil der Kopf `n = 19` traegt, haelt die Tabellen-
heuristik jede Zahl dieser Spalte fuer eine Gruppengroesse.

Die Armplatzpruefung verwirft 6/2/0 als `widerspruch` (gebunden: control = 19)
und 5 als `dritter_arm` (Prosa `hypertension = 5`); die Interventionsseite
bleibt `stumm`. Messbar aendert das nichts: nur Endpunkt 197/107, Endpunkt +
Armplatz 197/107. Ohne gueltigen 19er-Kandidaten bleibt das Feld mehrdeutig und
wird nie `FOUND` — die Stoerzahlen sind auch ohne Armpruefung keine FP.

Der Fehler sitzt eine Stufe frueher: `classify_column_kind` macht aus einer
Berufszeile eine Gruppengroessen-Zeile, sobald der (zusammengefasste) Kopf
`n =` nennt. Sauber waere, `group_size` nur bei einer N-Zeile oder einer Zelle,
die die Groesse selbst traegt, zuzulassen. **Nicht umgesetzt** (Verhaltens-
aenderung der Heuristik, keine Metrikwirkung versprochen); Rohdaten:
`data/harness_v3/arm_pmc3648394_analyse_20261122/`.
