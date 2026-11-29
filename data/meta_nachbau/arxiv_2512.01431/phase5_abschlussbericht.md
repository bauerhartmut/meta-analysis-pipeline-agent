# Phase 5: Abschlussbericht - eigenstaendige Problemloesung und Integration

Stand 2026-11-29. Auftrag: die Extraktionsprobleme der Meta-Analyse
(arXiv 2512.01431) eigenstaendig diagnostizieren, Loesungswege entwickeln,
pruefen und das Nachweisbare in den Harness integrieren. Keine Aenderung an
Gold, Matching oder Metriken; kein Netz, kein Modellaufruf in dieser Phase.

## 1. Diagnose je Problemfall

### 1.1 Fehlende Armwerte (5 Effekte)

**Befund.** Das Schema transportiert **Fallzahlen**, nicht Armwerte:
`StudyEffect` hat `n_treatment`/`n_control` (Migration Phase 2C), aber kein
Feld fuer Mittelwert und Streuung je Arm. Fuer `d = t*sqrt(1/n1+1/n2)` fehlt
also nicht die Rechnung, sondern die Zutat. Zusatzbefund: die Pipeline-Antwort
kann Arme gar nicht liefern, weil das Zeilenformat nur einen Effekt und eine
Praezision kennt - das Modell hat nichts, wohin es `M (SD)` je Arm schreiben
koennte.

**Warum keine reine Schemafrage.** Zwei der fuenf Faelle haben zusaetzlich ein
Lesbarkeitsproblem: S001 und S005 drucken zwar `M (SD)`, aber ohne
ANOVA-Kopf; S006 liegt gar nicht vor.

### 1.2 Regressionstabellen (S002/R001, S002/R002)

**Befund.** Die Koeffizienten stehen im Text, aber in zwei Formen:

* **benannte Spalten** (Tabelle A.11: `Category | Chatbot vs. Human
  Coefficient | SE | p-value`, Zeile `Scale DVs  -0.059  0.025  0.018`) -
  eindeutig lesbar, weil der Kopf die Bedeutung jeder Zahl nennt;
* **Klammernform** (`0.155 (0.013)`, Tabelle A.5) - mehrdeutig, solange kein
  Spaltenkopf die Klammer als Standardfehler ausweist. Hier ist die
  Zuordnung Zahl -> Groesse nicht belegbar.

S002/R002 (b = -0,059, SE = 0,025) ist damit deterministisch erreichbar.
S002/R001 (b = 0,014, SE = 0,027) **nicht**: der Datensatz nennt einen aus Z
berechneten Standardfehler, im Text steht `0.014 (0.020)`. Das ist kein
Lesefehler, sondern eine andere Praezisionsdefinition - und wird nicht
ueberbrueckt.

### 1.3 ANOVA-Tabelle (S004)

**Befund.** Der Modellpfad liefert bei 24.000 **und** 60.000 Zeichen null
Zeilen, ohne Fehler: das Ausgabelimit war nicht die Ursache. Der Content-Stream
liest dieselbe Tabelle deterministisch (179 Zellen, 176 mit Faktor und Stufe).
Es fehlt allein die **Fallzahl je Arm** - die Tabelle druckt nur `M (SD)`.

### 1.4 Fehlende Quelle (S006)

**Befund.** Kein Dokument im Arbeitsverzeichnis (nur eine Verlags-Host-Kopie,
`oa_status = bronze`). Der F-Wert 4,43 ist damit **nicht pruefbar** - das ist
eine fehlende Quelle, kein Extraktionsfehler. Es wird nichts geschaetzt.

## 2. Eigene Loesungsansaetze und ihre Bewertung

| Ansatz | Idee | Bewertung |
|---|---|---|
| A. Nur Schema erweitern (Vorschlag aus der Vorstufe) | Armfelder anlegen, Rest dem Modell ueberlassen | noetig, aber nicht hinreichend: das Modell liest S004 auch mit Schema nicht |
| B. Deterministische Armlesung ueber den Content-Stream | Arme aus Zellen bilden, Effekt erst in der Rechnung | **gewaehlt** - belegt 2 Effekte exakt, ohne Modellkosten |
| C. Generischer Tabellenleser fuer `M (SD)` ohne ANOVA-Kopf | auch S001/S005 erschliessen | verworfen fuer jetzt: ohne Gruppenzuordnung entsteht Rateergebnis; die Regel "unsicher heisst abstinieren" wiegt schwerer |
| D. Klammernform der Regressionstabellen mitlesen | S002/R001, S007 | verworfen: Klammer ist nicht belegbar SE; Zuordnung waere geraten |
| E. Regressionstabelle mit benannten Spalten lesen | S002/R002 | **gewaehlt** - exakt, mit Caption als Beleg |
| F. Armwerte ins Zeilenformat des Modells zwingen | Modell soll `M (SD)` je Arm ausgeben | verworfen: Modell liefert fuer S004 null Zeilen; ein Formatwechsel loest kein Leseproblem |

Kern der Entscheidung: **drei der Probleme sind keine Sprachaufgabe.** Was
eine Spalte druckt und was ein Zellenraster hergibt, wird gerechnet; was
unklar bleibt, wird nicht gelesen.

## 3. Implementierte Aenderungen

| Datei | Aenderung |
|---|---|
| `research_agent/models.py` | `StudyEffect` additiv: `arm1_label/n/mean/sd`, `arm2_*`, `extraction_kind` (Default `llm`), `confidence` |
| `research_agent/database.py` | Migration `study_effects`: dieselben zehn Spalten, additiv mit Defaults |
| `research_agent/meta/deterministic.py` | **neu**: `regression_zeilen()` (nur Tabellen mit benanntem Koeffizienten- und SE-Kopf, Caption als Beleg), `arm_zeilen()` (Content-Stream, Paar nur bei genau zwei Stufen, Effekt bleibt leer), `rows_for_document()` |
| `research_agent/meta/extraction.py` | `extract(..., pdf_pfad="")`: Modellpfad unveraendert, mit PDF zusaetzlich deterministische Zeilen (`extraction_kind='deterministic'`), getrennt gespeichert |
| `research_agent/tests/test_meta_deterministic.py` | **neu**: 11 Tests |
| `scripts/phase5_deterministisch_eval.py` | **neu**: Evaluation der 12 Effekte, offline |
| `scripts/phase5_pipeline_lauf.py` | gibt `pdf_pfad` an den Extraktor weiter |

Rueckwaertskompatibilitaet: alle neuen Felder haben Defaults (`extraction_kind`
= `llm`, `confidence` = `''`, Arme `NULL`), der Aufruf ohne `pdf_pfad` ist
bitgleich zum alten Verhalten. Gold, Matching und Metriken sind unberuehrt -
die Vorphasen-Skripte wurden nicht angefasst.

## 4. Tests

* neu: `pytest research_agent/tests/test_meta_deterministic.py` - 11 passed
  (benannte Spalten, Klammernform bleibt ungelesen, SE = 0 verworfen,
  Arm-Paar ohne n ohne Effekt, einseitiger Arm ohne Zeile, echtes S004-PDF,
  echtes S002-Textfile, Schema-Defaults, DB-Roundtrip).
* bestehend: `pytest research_agent/tests -k "meta or determin"` -
  **307 passed**, 1537 deselected.

## 5. Vorher / Nachher

| Kennzahl | Baseline (Modelllauf) | jetzt |
|---|---:|---:|
| Effekte mit gelesenem Rohwert | 4 von 7 pruefbaren | **7 von 12** |
| Effekte mit gueltiger Zeile | 7 von 12 (davon 3 Koinzidenz) | 7 von 12, davon 7 mit echtem Rohwert |
| g innerhalb 1 % des Gold | 2 | **5** |
| S004 | 0 Zeilen (Modell) | 0 Modellzeilen, **2 Armzeilen deterministisch** |
| Armwerte im Schema | nicht vorhanden | vorhanden |
| Pooled g | 0,022627 (Referenz) | 0,022627 nach Substitution |

## 6. Alle zwoelf Effekte

| Effekt | Weg | Rohwert gelesen | g deterministisch | g Gold | Abweichung |
|---|---|---|---:|---:|---|
| S001/R001 | kein `M (SD)`-Kopf | nein | - | 0,005530 | - |
| S002/R001 | SE aus Z, nicht gedruckt | nein | - | 0,017610 | - |
| S002/R002 | Regression, benannte Spalten | **ja** (-0,059 / 0,025) | -0,070267 | -0,070267 | 0,0e+00 |
| S003/R001 | Modell (OR) | ja (1,812) | - | 0,326902 | 0,0008 |
| S003/R002 | Modell (OR) | ja (1,219) | - | 0,108905 | 0,0003 |
| S004/R001 | Content-Stream (Arme) | **ja** (4,17/0,62; 4,21/0,51) | -0,070311 | -0,070311 | 0,0e+00 |
| S004/R002 | Content-Stream (Arme) | **ja** (3,85/0,87; 3,88/0,81) | -0,035622 | -0,035622 | 0,0e+00 |
| S005/R001 | kein PDF (JATS-XML) | nein | - | -0,131359 | - |
| S006/R001 | Quelle fehlt | nein | - | 0,148504 | - |
| S006/R002 | Quelle fehlt | nein | - | 0,195395 | - |
| S007/R001 | Modell (Regression) | ja (0,26) | - | 0,022318 | 0,0007 (3,2 %) |
| S007/R002 | Modell (Regression) | ja (-0,52) | - | -0,052794 | 0,0017 (3,3 %) |

Die S004- und S002-Werte sind deterministisch; die Fallzahl kommt dort aus dem
Studiendatensatz, weil die Tabelle sie nicht druckt (im JSON je Zeile als
`n_aus_datensatz` ausgewiesen).

## 7. Verbleibende Fehler und Grenzen

1. **S004 ohne Fallzahl nicht rechenbar.** Der Harness liest jetzt beide Arme,
   aber `n = 174/193` steht nur im Datensatz. Eine Zahl aus dem Methodenteil
   zu ziehen ist der naechste, noch nicht belegte Schritt.
2. **Sieben Effekte bleiben offen**: S001 (Tabelle ohne ANOVA-Kopf),
   S002/R001 (SE aus Z), S005 (kein PDF), S006 (Quelle fehlt), S007 (SE aus
   KI statt gedruckt, daher 3 % Abweichung).
3. **Der gepoolte Effekt ist weiterhin nicht aus der Extraktion gebaut.** Er
   bleibt bei 0,022627, weil 5 von 12 Effekten die Substitution tragen und die
   uebrigen aus der Autorentabelle stammen. Ein Pool aus 5/12 waere keine
   Reproduktion.
4. **Der Orchestrator uebergibt noch kein PDF.** `extract(pdf_pfad=...)` ist
   integriert und getestet, aber `research_agent/orchestrator.py` (geschuetzt)
   ruft den Extraktor ohne Pfad auf. Bis zu diesem Patch ist die Verbesserung
   in der Pipeline, nicht im Standardlauf aktiv.
5. **Kein Modelllauf in dieser Phase.** Die Verbesserung ist offline gemessen;
   ein Lauf nach der Integration steht aus.

## 8. Commit

`679b8aa` - "Deterministische Arm- und Regressionslesung im Harness".
Enthalten: `meta/deterministic.py`, die additiven Felder in `models.py`, die
drei Skripte und Berichte sowie die Patch-Eintraege fuer die beiden
geschuetzten Kerndateien. Nicht im Commit (gitignored, wie vorgeschrieben):
`database.py` und `meta/extraction.py`; Sicherungen unter
`local_patches/database_20261129_armwerte.py` und
`local_patches/extraction_20261129_deterministisch.py`.

## 9. Empfehlung

Naechster Hebel: **Fallzahl je Arm aus dem Methodenteil** (deterministisch:
"a sample of N participants", "n = 174 per condition") - damit werden die
beiden S004-Effekte ohne Datensatz rechenbar, und der Substitutionstest deckt
dann 5 von 12 Effekten echt ab. Kosten: eine Regel plus Tests, kein Guthaben.
Danach **ein** Modelllauf mit `pdf_pfad` als Integrationsnachweis.
