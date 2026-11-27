# Experiment 17: F1 ueber 0,80 - Baseline, Filter, Kandidaten, Coverage

Stand: 27.11.2026 · Dev379 · offline, kein Modellaufruf, kein Netz
Baseline unveraendert: `predictions_v23b_dev379.jsonl`
(`sha256 32736613e1ee2a23d629e8bbdd3cd164b7cd596acb4856db051b42b74f26f93a`)

## Ergebnis in einer Zeile

Der Outcome-Filter liefert **+0,0022 auf 0,7873** (10 Zellen entfernt, 0 TP
verloren). Der Coverage-Pass liefert mit der heutigen Kandidatengenerierung
**nicht** die benoetigten 22 richtigen Ersetzungen: Der strenge Binder bietet
22 Goldwerte an (Obergrenze 0,8004), der breite Generator 29 (0,8053), ohne
Armfilter 44 (0,8158). Das Ziel 0,815 ist damit **nicht** erreicht; das
Abnahmeziel 0,80 waere nur mit einer perfekten Entscheidung auf genau 22 von
169 Zellen erreichbar (13 % Trefferquote im Angebot, kein Puffer).

## Phase 1 - Baseline eingefroren

| Groesse | Wert |
|---|---:|
| Records (Dev379) | 379 |
| TP / FP / FN | 1127 / 273 / 344 |
| Precision / Recall / F1 | 0,8050 / 0,7661 / 0,7851 |
| Goldzellen | 1471 |
| Vorhersagezellen | 1407 |

Die Kennzahlen sind mit dem unveraenderten Scorer exakt reproduziert
(`score_cells`, `feld_arm`, `end_to_end`, Toleranz 1e-6). Hashliste in
`e17_baseline_freeze.json` (Baseline, V2-Predictions, Records, Scorer,
Metrikmodul, Validator, v23-Skript).

**273 gegen 280 aufgeklaert.** Die Feldzaehlung ueber alle Records ergibt 280
False Positives; der Scorer meldet 273. Die Differenz sind **7 Zellen in 5
Records ohne bewertbares Gold**: Der Scorer fuehrt sie als `zellen_ohne_gold`
separat und zaehlt sie nicht als FP. Es ist kein Rundungsfehler. Die
Formulierung „+ Rundung" im Bericht zu Experiment 15 ist damit ersetzt.

## Phase 2 - Outcome-Filter auf der vollen Baseline

| Stand | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| Baseline | 1127 | 273 | 344 | 0,8050 | 0,7661 | 0,7851 |
| + V2.1-Filter | 1127 | 265 | 344 | 0,8096 | 0,7661 | **0,7873** |

- Entfernt: **10 Zellen** in 5 Records, alle `mean` bei `outcome_type =
  binary`; **0 davon waren TP**.
- 8 der 10 waren FP im Scorer; 2 liegen in goldfreien Records und wurden dort
  ohnehin nicht als FP gezaehlt. Daher ΔFP = −8, nicht −10.
- Tor **PASS**: kein TP-Verlust, F1 steigt. Einzeln protokolliert in
  `e17_filter_log.jsonl` (Record, Feld, Arm, Wert, Outcome-Typ, war_tp, Gold).

Entscheidung: **uebernehmen** (opt-in bleibt bestehen). Das ist der einzige in
diesem Experiment belegte Nettogewinn.

## Phase 3 - Diagnosefehler und neue Kandidatenbasis

### Regex

`v23_bericht.im_text` verlangte rechts nur „keine Ziffer", nicht „kein
Dezimaltrenner". `2` traf damit `2.05`, `17` traf `17.8`. Behoben; die Grenze
ist jetzt `(?<![\d.,])Form(?![\d]|[.,]\d)`. Selbsttest im Skript:
`2` in `2.05` falsch, `2` in `2` richtig, `17` in `17.8` falsch, `17` in
`n = 17 patients` richtig.

Wirkung auf die gespeicherten Aussagen: ueber **alle 344 FN genau 1 Wechsel**
(`context_missing`, Markdown-Beleg True → False), ueber die 169 **0 Wechsel**
(148 Belege vorher und nachher). Der Fehler war real, aber die Falschtreffer
waren durch die Groessenmerkmals-Regel (`treffer_stark`) fast vollstaendig
abgefangen. Die Diagnosezahlen aus Experiment 13 bleiben damit im Kern gueltig;
die eine Zelle ist korrigiert.

### Klassifikation der 169 (goldfrei, JATS-XML)

| Klasse | Bedeutung | Zellen |
|---|---|---:|
| A | gebundene Alternative (Arm, Outcome, Messgroesse, Zeitpunkt belegt) | 26 |
| B | Zeitpunkt offen | 0 |
| C | Niveau gegen Veraenderung | 0 |
| D | nur anderer Arm gebunden | 5 |
| E | kein struktureller Beleg | 138 |

Die vorgeschlagene Fuenferteilung traegt auf diesen Daten **nicht**: B und C
treten null Mal auf. Der Ausfall ist nicht Zeitpunkt oder Change, sondern
**Arm-/Messgroessenbindung**. Von den 138 E-Zellen steht der Goldwert bei
**86** in irgendeiner XML-Tabellenzelle, bei 52 nirgends. Die Zellen sind also
im Dokument, aber mit den vorhandenen Regeln keinem Feld zuzuordnen.

Freeze: `kandidaten_e17_frozen.json`, `sha256 85d17a9928025ee9e3fa0a18dd5eb0a600a5ed7d3e561169930213abe55ad7e2`
(goldfrei, je Zelle Tabelle, Zeile, Spalte, Kopf, Zeilenlabel, Zelltext).

## Phase 4 - Coverage-Pass offline

### Kandidatenrecall (Gold erst nach dem Einfrieren gelesen)

| Generator | Zellen mit Kandidat | Gold im Angebot | Quote | Obergrenze F1 |
|---|---:|---:|---:|---:|
| strenger Binder (Exp 15) | 31 | 22 | 13,0 % | 0,8004 |
| breiter Generator (Zeile x Armspalte) | 35 | 29 | 17,2 % | 0,8053 |
| breit ohne Armfilter | - | 44 | 26,0 % | 0,8158 |
| Goldwert in irgendeiner Tabellenzelle | - | 103 | 60,9 % | 0,8572 |

Nach Feldfamilie (breiter Generator): `mean` 12 von 60, `group_size` 17 von
68, `standard_deviation` **0 von 35**, `events` **0 von 6**. Die
Standardabweichungen sind der blinde Fleck: Der Wert steht in Klammern, aber
die Spalte ist selten als SD beschriftet.

### Deterministische Ersetzung und Ranking

- Eindeutige A-Kandidaten: **4** Ersetzungen, davon **3 richtig, 1 falsch**
  (yun2024:346/347 `group_size` 22 richtig; yun2024:99 `group_size` richtig;
  yun2024:512 `group_size` 121 falsch). F1 0,7851 → 0,7872.
- Regelbasiertes Top-1 auf der strengen Menge: 5 richtig, 7 falsch,
  19 mehrdeutig. Auf der breiten Menge: 2 falsch, 33 mehrdeutig. Das Ranking
  ist **nicht** entscheidungsreif; die Kandidatenmengen sind mit bis zu 43
  Werten zu breit und zu oft gleich bewertet.
- Kombination Filter + deterministische Coverage: TP 1130 / FP 262 / FN 341,
  **F1 0,7894**.

### Warum 22 nicht reichen

Die Obergrenze 0,8004 ist ein Orakel ueber 22 von 169 Zellen, also 13 %. Sie
liegt exakt auf der Zielgrenze und hat keinen Sicherheitsabstand; jeder
Fehlgriff im Entscheidungsmodell kostet sofort. Fuer 0,815 braeuchte es
mindestens **43** richtige Ersetzungen - mehr, als der beste Generator
ueberhaupt an Goldwerten anbietet (29 mit Arm, 44 ohne).

## Phase 5 - Kennzahlen je Stand

| Stand | TP | FP | FN | P | R | F1 | geaenderte Zellen | zerstoerte TP | neue TP | Aufrufe | Tokens |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Baseline | 1127 | 273 | 344 | 0,8050 | 0,7661 | 0,7851 | 0 | 0 | 0 | - | - |
| + Filter | 1127 | 265 | 344 | 0,8096 | 0,7661 | 0,7873 | 10 entfernt | 0 | 0 | 0 | 0 |
| + Coverage deterministisch | 1130 | 270 | 341 | 0,8071 | 0,7682 | 0,7872 | 4 | 0 | 3 | 0 | 0 |
| Filter + Coverage | 1130 | 262 | 341 | 0,8118 | 0,7682 | 0,7894 | 14 | 0 | 3 | 0 | 0 |

Feld-, Arm- und Dokument-F1 fuer alle vier Staende stehen in
`e17_kennzahlen.json` (Summen exakt 1127/273/344, 1127/265/344,
1130/270/341, 1130/262/341). Die Zellbilanz je Kandidat steht in
`kandidaten_e17_bewertung.jsonl`.

## Go/No-Go

| Kriterium | Befund |
|---|---|
| Reproduzierbare Verbesserung | ja, aber nur Filter (+0,0022) |
| Mindestens 22 zusaetzliche richtige Ersetzungen | **nein**: 3 deterministisch, Obergrenze 22 nur als Orakel |
| Keine Aenderung an Gold oder Scorer | eingehalten |
| Keine Regression bestehender TP | eingehalten (0 zerstoerte TP) |
| Verbesserung nur durch Goldkenntnis | nein, Auswahl goldfrei; Gold nur in der Bewertung |
| Nicht belegte Werte | keine: jede Ersetzung hat Tabellenherkunft |

**NO-GO fuer den Coverage-Pass in der geplanten Form.** Er kann mit der
heutigen Kandidatengenerierung die 0,815 nicht liefern, und selbst 0,80 nur,
wenn das Entscheidungsmodell auf 22 von 22 angebotenen Goldwerten richtig
tippt - bei 82 % Nicht-Treffern im Angebot ist das nicht plausibel.
**GO fuer den Filter** als bankfaehige Verbesserung.

## Empfehlung fuer Experiment 18

Nicht den Entscheider bauen, sondern die Bindung. Der gemessene Engpass ist
die Zuordnung Tabellenspalte -> Arm und Kopf -> Messgroesse, nicht die
Zeitpunkt- oder Change-Semantik:

1. **SD-Bindung (35 Zellen, 0 erreicht).** Spalten mit `±`, Klammerwerten und
   "SD"/"SE" auch ohne ausgeschriebenes Label als SD-Kandidaten fuehren.
   Potenzial: bis zu 35 Zellen, davon ein Teil im Gold.
2. **Armbindung ueber Kopf- und Zeilenachse.** 86 E-Zellen stehen in einer
   Tabelle, aber keine Armspalte wird erkannt; ohne Armfilter steigt der
   Recall von 29 auf 44. Eine verbesserte Armzuordnung ist damit der groesste
   einzelne Hebel, groesser als jede Ranking-Regel.
3. **Erst danach** ein Modell auf die so verengten Kandidaten (Ziel: 3-8
   belegte Alternativen je Zelle statt bis zu 43).

Kosten: Punkt 1 und 2 sind offline und deterministisch messbar, ohne
Modellaufruf. Ein Netzlauf ist fuer Experiment 18 nicht noetig; erst
Experiment 19 (Modellentscheidung) braucht eine Freigabe.

## Dateien

| Datei | Inhalt |
|---|---|
| `e17_exp17.py` | Phasen 1-4 (Freeze, Filter, Klassifikation, Coverage) |
| `e17_breit.py` | breiter Kandidatengenerator und Recall-Messung |
| `e17_baseline_freeze.json` | Hashes und Kennzahlen |
| `e17_filter.json`, `e17_filter_log.jsonl` | Filterbilanz und entfernte Zellen |
| `predictions_e17_filter.jsonl` | Baseline nach Filter (neue Datei) |
| `kandidaten_e17_frozen.json` | goldfreie Kandidatenbasis der 169 |
| `kandidaten_e17_bewertung.jsonl` | dieselben Zellen mit Gold (nur Bewertung) |
| `e17_coverage.json`, `predictions_e17_coverage.jsonl` | deterministische Coverage |
| `predictions_e17_kombi.jsonl`, `e17_kennzahlen.json` | Filter + Coverage, Feld-/Arm-/Dokument-F1 |
| `kandidaten_e17_breit.jsonl`, `e17_breit.json` | breiter Generator, Recall |

Reproduktion:

```
PYTHONIOENCODING=utf-8 python analysis/regression_v2_b6g_20261124/v31_exp17/e17_exp17.py
PYTHONIOENCODING=utf-8 python analysis/regression_v2_b6g_20261124/v31_exp17/e17_breit.py
PYTHONIOENCODING=utf-8 python analysis/regression_v2_b6g_20261124/v31_exp17/e17_kennzahlen.py
PYTHONIOENCODING=utf-8 python analysis/regression_v2_b6g_20261124/pruefe_baseline.py
```

## Grenzen

- Alles Dev379, in-sample. Kein Validation-/Testsplit, keine
  Generalisierungsaussage.
- Die Klassifikation ist eine Regel, kein Beweis: `ueberlappung` und
  `ArmLexikon` koennen Zellen falsch zuordnen. Die Klassen sind deshalb
  Diagnose, nicht Wahrheit.
- Der breite Generator wurde nur auf den 169 gemessen, nicht auf allen 2092
  anwendbaren Feldern; Uebertragbarkeit auf andere FN ist offen.
- Der Regex-Fix aendert die gespeicherten Zahlen von Experiment 13 nicht
  messbar (1 von 344). Ein erneuter v27-Lauf wurde nicht gefahren.
