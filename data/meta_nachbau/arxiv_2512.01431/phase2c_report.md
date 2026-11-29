# Phase 2C: gezielte Fehlerbehebung und Validierung

Kein neuer Sechs-Studien-Lauf. Zwei gezielte Modellaufrufe (S004 bei
24.000 Zeichen, S001 bei 60.000 Zeichen mit hoeherem Ausgabelimit),
danach deterministische Auswertung und Regressionstests.

## 1. Schritt 1: warum S004 null Zeilen liefert

| Kennzahl | Wert |
|---|---:|
| Volltext | 87876 Zeichen |
| Tabellenbloecke | 3 |
| Prompt | 23623 Zeichen (23.1 % des augmentierten Texts) |
| Goldwerte im Prompt | 6 von 8 |
| Antwort | 15 Zeichen, JSON lesbar: True |
| extrahierte Zeilen | 0 |

Der Prompt enthaelt die gesuchten Zahlen (`4.17`, `4.21`, `0.62`,
`0.51`, `3.85`, `0.87`); es fehlen `3.88` und `0.81`. Das Modell
antwortet mit `{"effects": []}` - kein Abbruch, kein Parse-Fehler.
Damit ist die Ursache weder die Promptgroesse noch das Ausgabelimit:
Der Tabellentext aus dem PDF ist als Spaltenbild nicht mehr lesbar.
Belegt im Fenster um die Fundstelle:

```
Individual Solution    4.21 (0.86) 3.98 (1.07)   0.30   0.015  ...
                       3.02 (0.87) 2.97 (0.88)  0.001  2.96 ...
                       4.21 (0.51) 4.17 (0.62)         0.007
```

Die Wertepaare stehen ohne zugehoerige Spaltenkoepfe in derselben
Zeile; welche Zahl Mittelwert und welche Streuung ist, laesst sich aus
dem Textlayer nicht entscheiden. Konsequenz: S004 braucht den
Layout-/Bildpfad der Tabellenerkennung, nicht mehr Prompt-Budget.

## 2. Schritt 4: das Ausgabelimit bei S001

| Lauf | Prompt | Ausgabelimit | Antwort | Zeilen |
|---|---:|---:|---:|---:|
| Phase 2B | 60.000 | 4096 | - (3 x JSON-Fehler) | 0 |
| Phase 2C | 57194 | 8192 | 18241 Zeichen | 22 |

Die Antwort braucht 18241 Zeichen; mit 4096 Token wurde sie mitten im
JSON abgeschnitten, der Parser scheiterte dreimal, das Dokument
lieferte 0 Zeilen. Mit 8192 Token: 22 Zeilen, alle plausibel, und
die Goldwerte `7.61`, `4.66`, `10.56` stehen in der Antwort.

Codeaenderung: `EffectExtractor.MAX_OUTPUT_TOKENS = 8192`. Zusaetzlich
setzt `_one_pass` bei fehlgeschlagenem JSON `last_failure`, und der
Lauf schreibt den Grund ins Artefakt (`fehlschlag`) - ein Fehlschlag
ist damit nicht mehr von "nichts gefunden" zu unterscheiden.

## 3. Schritt 2: Schema um Armgroessen und Rohwert erweitert

Neu im Zeilenschema (`StudyEffect`, DB-Migration, Prompt-Felder):

* `n_treatment`, `n_control` - Armgroessen, leer wenn der Text sie
  nicht nennt, nie aus `n` geteilt.
* `raw_value`, `raw_unit`, `transformation` - der gedruckte Wert, was
  er ist und die Regel, mit der `effect` daraus wurde.

Pruefung: Schreib-/Lesetest auf einer frischen DB (alle fuenf Spalten
kommen zurueck), Patch-Pruefskript Exit 0, volle Testsuite gruen
(Abschnitt 5).

Wirkung an S007 (Armgroessen 300/300 bzw. 504/504):

* S007/R001: mit n/2 g = 0.0183, mit Armen g = **0.0223**, Gold 0.0223
* S007/R002: mit n/2 g = -0.0431, mit Armen g = **-0.0526**, Gold -0.0528

**Einschraenkung:** die Armgroessen stammen hier aus dem Datensatz
(`effects_raw.csv`), nicht aus dem Text. Die Konversion ist damit
belegt, die Extraktion der Armgroessen noch nicht gemessen - dafuer
ist ein Lauf mit dem neuen Schema noetig.

## 4. Schritt 3: Skalenregel, deterministisch

Neu: `research_agent/meta/scales.py` mit `normalize()` und 8 Tests.
Regel: steht im Zitat eine Odds-Prozentangabe ("the odds ... is
+81.2%") und traegt die Zeile den Prozentwert, wird OR = 1 + p/100
gesetzt, `raw_unit = percent_odds_change`, `transformation =
OR=1+p/100`. Steht "percentage point(s)" im Zitat, bleibt die
Einheit absolut. Ohne Beleg im Zitat passiert nichts.

Wirkung an S003:

* S003/R001: Skala normalisiert - rekonstruiert (g Schema 0.3277, Gold 0.3269)
* S003/R002: Skala: OR aus Prozentangabe ((OR-1) gelesen) (g Schema -0.8373, Gold 0.1089)

R001 ist damit rekonstruiert (0,3277 gegen 0,3269 = 0,2 %). R002
bleibt offen: das Zitat der Zeile 0,219 enthaelt das Wort "odds"
nicht, die Regel darf dort nicht greifen. Der naechste Lauf liefert
`raw_unit` aus dem Prompt und entscheidet den Fall belegbar.

## 5. Schritt 5: Regression und Stand je Gold-Effekt

| Studie | Rep | Befund | g Gold | rekonstruiert |
|---|---|---|---:|---|
| S001 | R001 | keine Zeile (Antwort am Token-Limit abgeschnitten) | 0.0055 | nein |
| S002 | R001 | keine Zeile mit passendem Rohwert | 0.0176 | nein |
| S002 | R002 | keine Zeile mit passendem Rohwert | -0.0703 | nein |
| S003 | R001 | Skala normalisiert - rekonstruiert | 0.3269 | ja (deterministisch) |
| S003 | R002 | Skala: OR aus Prozentangabe ((OR-1) gelesen) | 0.1089 | nein |
| S004 | R001 | keine Zeile (0 Zeilen trotz Text) | -0.0703 | nein |
| S004 | R002 | keine Zeile (0 Zeilen trotz Text) | -0.0356 | nein |
| S005 | R001 | keine Zeile mit passendem Rohwert | -0.1314 | nein |
| S006 | R001 | Studie nicht im Lauf (keine freie Kopie) | 0.1485 | nein |
| S006 | R002 | Studie nicht im Lauf (keine freie Kopie) | 0.1954 | nein |
| S007 | R001 | Schema (Armgroessen) - mit Armen rekonstruiert | 0.0223 | ja, wenn Armgroessen aus dem Text kommen |
| S007 | R002 | Schema (Armgroessen) - mit Armen rekonstruiert | -0.0528 | ja, wenn Armgroessen aus dem Text kommen |

S001 steht in dieser Tabelle mit dem Phase-2B-Lauf (Limit 4096). Die
2C-Messung mit 8192 Token liefert 22 Zeilen (Abschnitt 2); ein Lauf mit
dem neuen Limit ist nicht Teil von Phase 2C und steht aus.

Damit: **1 von 12** ohne Zusatzannahme rekonstruiert, **2 weitere**
mit den berichteten Armgroessen. Vor Phase 2C waren es 0 von 12.

Tests: volle Suite `research_agent/tests` - **1781 bestanden, 2 uebersprungen** in
431 Sekunden (`python -m pytest research_agent/tests -q`); Auszug davon sind die 8 neuen Skalentests.
Kein Test wurde abgeschwaecht; die neuen Felder sind additiv, alte
Zeilen behalten Default `None`/`''`.

## 6. Abnahmekriterien

| Kriterium | Stand |
|---|---|
| Keine erfundenen Werte | erfuellt - Rohwerte aus `effects_raw.csv`, Transformationen benannt |
| Jede Extraktion mit Originalfundstelle | erfuellt fuer S001 (15/15 Zitate im Prompt) |
| Keine mehrdeutigen Zuordnungen | **offen** - der wertbasierte Abgleich erzeugt Zufallstreffer (S002/R001) |
| Deterministische Konversionen | erfuellt - `scales.py`, 8 Tests |
| Vorher/Nachher dokumentiert | erfuellt - diese Tabelle |

## 7. Offene Punkte

1. **S004**: Tabellenlayout. Ohne Spaltenzuordnung bleibt der Fall
   offen, auch mit groesserem Prompt.
2. **S003/R002**: braucht `raw_unit` aus einem Lauf mit neuem Schema.
3. **S005, S002**: die konkreten Vergleichszeilen fehlen weiter.
4. **S006**: keine freie Kopie, 2 von 12 Effekten nicht erreichbar.
5. **Armgroessen-Extraktion**: noch nicht gemessen (nur die Konversion).

## 8. Reproduktion

```
.venv/bin/python.exe scripts/phase2c_diagnose.py
.venv/bin/python.exe scripts/phase2b_2512_schema_diagnose.py
.venv/bin/python.exe scripts/phase2c_validierung.py
.venv/bin/python.exe -m pytest research_agent/tests/test_fulltext.py \
    research_agent/tests/test_scales.py research_agent/tests/test_components.py -q
```

Rohdaten: `daten/phase2c_diagnose.json` (beide Messungen),
`daten/phase2c_validierung.json`, `daten/schema_diagnose.json`.
Prompt- und Antwortvolltexte: `phase2c/` (gitignored, Paper-Text).

## 9. Commit

Rohdaten Phase 2B: `f3cb86c`. Phase-2C-Aenderungen: siehe Commit dieses
Berichts.

