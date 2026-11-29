# Phase 2B: Pipeline-Lauf mit reparierter Textauswahl

Sechs verfuegbare Primaerstudien aus arXiv 2512.01431 durch die
Effekt-Extraktion der Projekt-Pipeline. Einstellungen wie im Vorlauf:
Budget 60000 Zeichen, eine Lesung je Dokument (kein Doppelpass), Modell
`gwdg/qwen3.5-397b-a17b`, keine Suche, kein Netzzugriff ausser dem
Modellaufruf. Die Lauf-DB wurde fuer diesen Lauf neu angelegt; der
Vorlauf liegt unveraendert in `pipeline_lauf_alt_20261129.db`.

## 1. Extraktion je Dokument

| Dokument | Zeichen | Zeilen (neu) | Zeilen (Vorlauf) |
|---|---:|---:|---:|
| S001 | 135120 | 0 | 13 |
| S002 | 114147 | 17 | 8 |
| S003 | 45089 | 11 | 11 |
| S004 | 87876 | 0 | 0 |
| S005 | 27597 | 6 | 6 |
| S007 | 65618 | 13 | 12 |
| **gesamt** | | **47** | **50** |

S001 lieferte in diesem Lauf **0 Zeilen** - nicht wegen fehlendem Text,
sondern weil die Modellantwort am Ausgabelimit abgeschnitten wurde
(`max_tokens` 4096, drei fehlgeschlagene JSON-Versuche im Lauf-Log).
Bei 24.000 Zeichen Budget liest dieselbe Pipeline S001 dagegen mit 15
Zeilen inklusive der gesuchten Werte (Abschnitt 4).

## 2. Wertbasierter Abgleich (wie bisher)

| Kennzahl | Vorlauf | dieser Lauf |
|---|---:|---:|
| Gold-Effekte mit passender Pipeline-Zeile | 6 | 6 |
| davon innerhalb 1 % des Gold-g | 0 | 0 |

Diese Kennzahl ist **irrefuehrend** und wird hier nur fortgeschrieben:
sie paart ueber die Wertnaehe und erzeugt Zufallstreffer. Belegt ist das
an S002/R001 - der Abgleich meldet eine Zeile mit g 0,0162, die Zeile
gehoert aber zu `long_conf_immig` (0,018) und der Effekt ist 0,014.

## 3. Kausale Zuordnung ueber die Rohwerte

`daten/schema_diagnose.json` paart jeden Gold-Effekt ueber seine
Rohwerte aus `effects_raw.csv` (M_diff, M_t-M_c, OR) mit enger Toleranz
(0.5 % relativ) und rechnet drei Werte:

* `g Schema` = Konversion der Pipeline (`n1 = n2 = n/2`)
* `g Arme` = dieselbe Zeile mit den berichteten Armgroessen
* `g Gold` = Goldwert des Datensatzes

| Studie | Rep | Befund | g Gold | g Schema | g Arme |
|---|---|---|---:|---:|---:|
| S001 | R001 | keine Zeile (Antwort am Token-Limit abgeschnitten) | 0.0055 | - | - |
| S002 | R001 | keine Zeile mit passendem Rohwert | 0.0176 | - | - |
| S002 | R002 | keine Zeile mit passendem Rohwert | -0.0703 | - | - |
| S003 | R001 | Skala: OR aus Prozentangabe ((OR-1) gelesen) | 0.3269 | -0.1148 | - |
| S003 | R002 | Skala: OR aus Prozentangabe ((OR-1) gelesen) | 0.1089 | -0.8373 | - |
| S004 | R001 | keine Zeile (0 Zeilen trotz Text) | -0.0703 | - | - |
| S004 | R002 | keine Zeile (0 Zeilen trotz Text) | -0.0356 | - | - |
| S005 | R001 | keine Zeile mit passendem Rohwert | -0.1314 | - | - |
| S006 | R001 | Studie nicht im Lauf (keine freie Kopie) | 0.1485 | - | - |
| S006 | R002 | Studie nicht im Lauf (keine freie Kopie) | 0.1954 | - | - |
| S007 | R001 | Schema (Armgroessen) - mit Armen rekonstruiert | 0.0223 | 0.0183 | 0.0223 |
| S007 | R002 | Schema (Armgroessen) - mit Armen rekonstruiert | -0.0528 | -0.0431 | -0.0526 |

Klassen:

* 3 x keine Zeile mit passendem Rohwert
* 2 x Skala: OR aus Prozentangabe ((OR-1) gelesen)
* 2 x keine Zeile (0 Zeilen trotz Text)
* 2 x Studie nicht im Lauf (keine freie Kopie)
* 2 x Schema (Armgroessen) - mit Armen rekonstruiert
* 1 x keine Zeile (Antwort am Token-Limit abgeschnitten)

## 4. Textauswahl oder Schema?

**Die Textauswahl war ein echter Defekt, und sie ist behoben.** Der
A/B auf S001 bei identischem Prompt und Modell liefert:

| Arm | Goldwerte im Prompt | Zeilen | Zitate im Prompt |
|---|---:|---:|---:|
| alt (`select_text`) | 0/8 | 0 | 0 |
| neu (`select_text_for_effects`) | 8/8 | 15 | 15 |

**Die 0 von 12 erklaert sie aber nicht.** Die kausale Zuordnung verteilt
die zwoelf Effekte so:

* **2 x Schema (Armgroessen)** - S007. Mit den berichteten
  Armgroessen (300/300 bzw. 504/504) werden 0.0223 und -0.0526
  getroffen (Gold 0.0223 und -0.0528, Abweichung 0.11 % bzw. 0.40 %). Die Zahlen waren also im Prompt
  und wurden richtig gelesen; nur die Konversion rechnet mit n/2.
* **2 x Skalenkonvention (OR aus Prozent)** - S003. Dort steht
  "the odds ... is +81.2%", also OR 1,812; die Zeile liest 0,812, also
  den Prozentwert als Proportion. Dasselbe bei +21.9 % (OR 1,219) und
  der Zeile 0,219. Richtig gelesen, falsch skaliert.
* **3 x nicht extrahiert** - S002/R001 (0,014), S002/R002 (-0,059),
  S005/R001 (-2,9 Prozentpunkte). Diese Zeilen stehen nicht im Output.
* **2 x 0 Zeilen trotz Text** - S004 (beide Effekte). Das PDF liefert
  87.876 Zeichen und drei Tabellenbloecke, das Modell liest daraus aber
  keine einzige Effektzeile - ohne JSON-Fehler im Log. Ursache offen.
* **2 x Studie nicht im Lauf** - S006, keine freie Kopie.
* **1 x Ausgabelimit** - S001 bei 60k Budget (Abschnitt 1).

Kurz: von den zwoelf Effekten sind **zwei** eine reine Schema-Frage und
**zwei** eine Skalenfrage. Die uebrigen **acht** scheitern daran, dass die
Zeile oder die Quelle fehlt (3 nicht extrahiert, 2 null Zeilen trotz
Text, 2 Quelle fehlt, 1 Ausgabelimit). Die Textauswahl war die Ursache
dafuer, dass S001 im Vorlauf gar nichts lieferte - nicht die der 0/12.

## 5. Was das fuer die Aussendarstellung heisst

Die Pipeline rekonstruiert die Meta-Analyse weiterhin **nicht**: 0 von 12
Gold-Effekten liegen nach der Standardkonversion innerhalb 1 %. Was sie
nach diesem Lauf belegbar kann: die berichteten Werte aus dem Text holen
(15/15 Zitate im Prompt, S001) und sie mit den richtigen Armgroessen
rechnerisch auf den Goldwert bringen (S007, 2/2). Die Formulierung
"die Pipeline hat die Meta-Analyse reproduziert" ist damit weiterhin
nicht belegt. Belegt ist: die Textauswahl war fehlerhaft und ist behoben,
und zwei weitere Ursachen (Armgroessen, OR-Skala) sind lokalisiert und
rechnerisch bestaetigt.

## 6. Verbleibende Fehler, nach Hebel

1. **Armgroessen ins Schema** (`n_treatment`, `n_control`, bei mehreren
   Armen je Arm eine Zeile). Belegt: bringt S007 2/2 auf den Punkt.
2. **Skalenregel fuer OR aus Prozentangaben**: steht im Text "+81.2 %",
   ist OR = 1 + p/100 und nicht p/100. Betrifft S003 (2 Effekte).
3. **`max_tokens` fuer die Effekt-Extraktion** anheben oder die Extraktion
   in Abschnitte teilen: bei 60k Prompt schneidet die Antwort ab.
4. **S004**: 0 Zeilen trotz 87.876 Zeichen Text und drei Tabellenbloecken;
   das Modell antwortet ohne Fehler, findet aber nichts. Zu pruefen: ist der
   PDF-Text lesbar (Spalten, Tabellen als Bild) oder fehlt der Prompt-Teil?
   Ausschlussverfahren: derselbe Text mit 24k Budget, dann ist es kein
   Ausgabelimit.
5. **S002/S005**: die konkreten Vergleichszeilen stehen nicht im Output;
   ohne Arm- und Kontrastangabe im Schema ist die Auswahl der Zeile
   nicht steuerbar.
6. **S006** fehlt als Quelle; 2 von 12 Effekten sind damit nicht
   erreichbar, unabhaengig von der Pipeline.

## 7. Reproduktion

```
.venv/bin/python.exe scripts/phase2b_2512_pipeline_lauf.py --alle --einfach --budget 60000
.venv/bin/python.exe scripts/phase2b_2512_pipeline_abgleich.py
.venv/bin/python.exe scripts/phase2b_2512_schema_diagnose.py
.venv/bin/python.exe scripts/phase2b_2512_pipeline_bericht.py
```

Rohdaten: `daten/pipeline_extraktion.json` (47 Zeilen),
`daten/pipeline_abgleich.json`, `daten/schema_diagnose.json`,
Vorlauf: `daten/pipeline_extraktion_alt.json`,
`daten/pipeline_abgleich_alt.json`.

## 8. Commit

Rohdaten und Diagnose: `f3cb86c`. Der Bericht ist daraus erzeugt;
Praezisierungen am Text aendern die Zahlen nicht.

