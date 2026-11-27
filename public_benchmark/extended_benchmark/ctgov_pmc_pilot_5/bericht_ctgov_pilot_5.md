# CT.gov + Europe PMC: 5-Studien-Pilot mit unverändertem Harness

**Modell:** `gwdg/glm-5.3` über `tudagpt2` · **Prompt:** `v2_timepoint`, 45.000 Zeichen · **Scorer, Matching (1e-6) und Prompt-Logik unverändert**

## 1. Aufbau

- **Gold:** ClinicalTrials.gov API v2 (`resultsSection`), Studien mit `hasResults`, genau zwei Armgruppen, primäres Outcome, dichotome (`COUNT_OF_PARTICIPANTS`) oder kontinuierliche Werte (`MEAN` + `SD`), Referenz `type == "RESULT"` mit PMID.
- **Volltext:** Europe PMC `fullTextXML` über `EXT_ID:<PMID> AND OPEN_ACCESS:Y`.
- **Dokumenttext:** `research_agent.coverage.manager._xml_to_text` — derselbe JATS-Renderer wie im Harness (Tabellen als Pipe-Zeilen).
- **Gate je Record:** genau zwei CT.gov-Arme · alle Goldwerte exakt (ohne Rundung) im 45k-Fenster · beide Armnamen wörtlich im Dokument und nicht beide generisch · **eine** Ergebniszeile bzw. ein Satz mit allen Wertfeldern (Mittelwerte + SDs bzw. beide Ereigniszahlen), Armgrößen in derselben Tabellenkopfzeile.
- **Auswahl:** die ersten fünf aufnahmefähigen Kandidaten, keine Mischungs-Optimierung.

**Trichter:** 45 CT.gov-Seiten (≈ 4.500 Studien) → 41 Kandidaten mit maschinenlesbarem Gold → 11 bestehen alle Gates → 5 ausgewertet.

Ausschlussgründe (Mehrfachnennungen): 15× keine Ergebniszeile mit allen Werten, 13× nicht genau zwei CT.gov-Arme, 7× Armname nicht im Dokument, 5× Gold nicht vollständig im 45k-Fenster, 2× beide Armnamen generisch, 1× manuell (siehe Abschnitt 6).

## 2. Die fünf Studien

| NCT | PMCID | Outcome | Typ | Gold | TP | FP | FN | F1 |
|---|---|---|---|---|---|---|---|---|
| NCT00940589 | PMC4069047 | Change from Baseline (ADAS-cog, 24 Wochen) | kontinuierlich | 6 | 6 | 0 | 0 | 1,00 |
| NCT02391584 | PMC6075883 | Change in ETDQ-7 (6 Wochen) | kontinuierlich | 6 | 6 | 0 | 0 | 1,00 |
| NCT03006978 | PMC5903489 | Change in Tear Breakup Time (1 Monat) | kontinuierlich | 6 | 6 | 0 | 0 | 1,00 |
| NCT03217136 | PMC10259210 | Teilnehmer mit ≥ 1 AE | dichotom | 4 | 4 | 0 | 0 | 1,00 |
| NCT03476460 | PMC10141633 | Akute Nierenschädigung ≤ 48 h | dichotom | 4 | 4 | 0 | 0 | 1,00 |

### Belegstellen im JATS-XML

**NCT00940589 (PMC4069047), Circadin 29 vs. Placebo 26, ADAS-cog Änderung**
Tabellenzeile, Tabelle „Changes from baseline in cognitive outcome, as assessed by ADAS-Cog, IADL, and MMSE after 24 weeks of treatment“:

> `|Changes 24 weeks|29|0.45±5.00|−2.0|0.670|26|0.19±6.28|0.5|0.877|0.448`

**NCT02391584 (PMC6075883), XprESS 28 vs. Continuing Medical Management 27, ETDQ-7**
Fließtext (`<p>`):

> The mean (SD) change in overall ETDQ-7 score is –2.9 (1.4) for balloon dilation compared with –0.6 (1.0) for control …

**NCT03006978 (PMC5903489), TearCare 12 vs. Warm Compress 12, TBUT**
Fließtext (`<p>`):

> At the 1-month follow-up, TearCare subjects demonstrated an improvement from baseline in mean (±SD) TBUT of 11.7±2.6 seconds compared with an average worsening of −0.3±1.1 seconds for subjects in the WC group …

**NCT03217136 (PMC10259210), Ceftolozane/Tazobactam 70 vs. Meropenem 21, ≥ 1 AE**
Tabellenzeile:

> `|≥1 AE|56 (80.0)|13 (61.9)|18.1 (−2.6 to 41.1)`

**NCT03476460 (PMC10141633), orale 123 vs. intravenöse Hydratation 129, CA-AKI**
Fließtext (`<p>`):

> The primary outcome … occurred in 9 (3.6%) of 252 patients in the PP population: 5/123 (4.1%) in the oral-hydration group vs. 4/129 (3.1%) in the intravenous-hydration group.

Der automatische Zeilenabgleich hatte für diesen Record zunächst die Demografiezeile „Cancer 68 (55.3%) 59 (45.7%)“ als Treffer gemeldet — ein Fehlalarm der Teilstring-Suche bei den Ziffern „5“ und „4“. Der Beleg ist der zitierte Satz, nicht die Zeile.

## 3. Ergebnis des unveränderten Harness

| Kennzahl | Wert |
|---|---|
| Goldzellen | 26 |
| vom Modell gelieferte Zellen | 26 |
| TP / FP / FN | 26 / 0 / 0 |
| Precision / Recall / F1 | 1,00 / 1,00 / **1,00** |
| Records exakt korrekt | 5 / 5 |
| Kosten | 52.141 Prompt- + 3.456 Completion-Tokens, 5/5 HTTP 200 |

Es gibt in diesem Lauf **keinen FP und keinen FN**, also auch keine Fehlerursache nach der bisherigen Taxonomie (a) Arm-/Zeilenbindung, (b) Mehrdeutigkeit, (c) Informationsverlust im XML-Parser.

## 4. Roh-XML vs. Harness-Input

`pruefe_parser.py` vergleicht drei Stufen derselben Quelle (`parser_diff.json`):

| Stufe | Ergebnis |
|---|---|
| Goldwerte im rohen JATS-XML | **26 / 26** |
| Goldwerte im Harness-Dokumenttext (`_xml_to_text`) | **26 / 26** |
| Goldwerte im 45k-Promptfenster | **26 / 26** |
| Goldwerte in Zellen von `harness_v3.parse_jats` | **18 / 26** |
| Tabellen mit `<table>` im XML | 27 |
| von `parse_jats` erkannte Tabellen | 23 |

Befund: Der Pfad, den der Prompt tatsächlich nutzt (XML → `_xml_to_text` → 45k-Fenster), ist für diese fünf Studien **verlustfrei**; alle 26 Goldwerte stehen im Prompt. Der separate Tabellenparser `harness_v3.parse_jats` verliert dagegen 4 von 27 Tabellen und 8 von 26 Goldzellen. Für den `v2_timepoint`-Lauf ist das folgenlos, für jede Pipeline, die auf `parse_jats`-Zellen statt auf dem Dokumenttext aufsetzt, wäre es der entscheidende Engpass.

## 5. Vergleich mit dem vorherigen, unbereinigten 5er-Lauf

Gleicher Harness, gleiches Modell, andere Goldprüfung (nur „Wert kommt irgendwo im XML vor“, inklusive gerundeter Varianten).

| Lauf | Gold | Zellen | TP | FP | FN | F1 |
|---|---|---|---|---|---|---|
| vorher (unbereinigt) | 26 | 16 | 6 | 10 | 20 | **0,286** |
| jetzt (zeilenverifiziert) | 26 | 26 | 26 | 0 | 0 | **1,00** |

Vorher je Record: NCT01059799 0,00 · NCT02784704 0,50 · NCT03309020 0,40 · NCT03461276 0,00 · NCT02788188 0,50. FN-Klassen damals: 8× falscher Wert, 12× keine Zelle, 0× Parser/Fenster.

Warum Register und Paper abwichen — die fünf Fälle im Einzelnen:

| Record | Register (CT.gov) | Publikation | Art der Abweichung |
|---|---|---|---|
| NCT02784704 | 11/11 Ereignisse bei 195/205 | 177/195 vs. 187/205 | Registerwert gehört nicht zu diesem Endpunkt; „11“ stammt aus einer Demografietabelle. Die Modellantwort 177/187 war richtig, das Gold falsch. |
| NCT02788188 | 2 Teilnehmer, 1 Ereignis | 28 vs. 10 Teilnehmer | Das Register führt sieben Kohorten; die Extraktion nahm Kohorte 1 (n = 2) als „Interventionsarm“. Kein Publikationsfehler, ein Verknüpfungsfehler. |
| NCT03309020 | 0,64 ± 0,66 vs. 0,67 ± 0,49 | 0,66 kommt im Text nicht vor | Andere Rundung/Schreibweise; die „0,66“ war nur über die gerundete Variante „1“ auffindbar — also gar nicht. |
| NCT05780437 (Kandidat) | 617 vs. 594 | 617 vs. 595 | Andere Analysepopulation (eine Person). |
| NCT01059799 | 289/146 | Zeile nicht wörtlich | Goldwerte stehen nicht in der Ergebniszeile; das Gate meldet jetzt „4/6 im Fenster“. |

Der Unterschied zwischen 0,286 und 1,00 ist damit **kein Modellfortschritt**, sondern der Austausch eines fehlerhaften Goldstandards. Die Fehler des ersten Laufs waren überwiegend Goldfehler, nicht Extraktionsfehler.

## 6. Grenzen

- **Selektionsbias:** Die fünf Studien sind genau die Teilmenge, in der Register und Publikation identisch sind und alle Werte in einer Zeile bzw. einem Satz stehen. F1 = 1,00 ist eine **Obergrenze** für diesen Datentyp, keine Feldleistung. Bei 26/26 Zellen liegt das 95%-Konfidenzintervall (Wilson) bei etwa 87–100 %.
- **Stichprobe:** 5 Studien, 4 verschiedene Journale, zwei Outcome-Typen, ein Modell. Keine Aussage über andere Modelle oder Fachgebiete.
- **Gate-Reichweite:** 30 von 41 Kandidaten fielen durch, meist weil Register- und Publikationswerte nicht wörtlich übereinstimmen. Der Datensatz ist damit kein Zufallssample der Realität, sondern ein verifiziertes.
- **Kein Beleg für Parser-Robustheit:** Die 4 verlorenen Tabellen und 8 verlorenen Zellen in `parse_jats` sind in diesem Lauf nicht wirksam geworden, weil der Prompt den Dokumenttext nutzt.

## 7. Empfehlung für den nächsten Schritt

Eine **Zufallsstichprobe von 25–30 CT.gov/PMC-Paaren** mit manuell verifizierter Zeile ziehen und darauf denselben Harness laufen lassen. Begründung: Nur so lässt sich der Selektionsbias dieses 5er-Sets beziffern; der Aufwand ist überwiegend Goldprüfung (etwa 1–2 Minuten pro Studie), der Modelllauf kostet bei diesem Tempo unter 5 Minuten und rund 55k Tokens.

## Dateien

- `testset_ctgov_5.jsonl`, `testset_meta.json` — Testset und Auswahlprotokoll
- `belege.md`, `parser_check.json`, `parser_diff.json` — Belege und Parser-Vergleich
- `glm_predictions.jsonl`, `ergebnis.json` — Modellantworten und Auswertung
- `suche_kandidaten.py`, `baue_testset.py`, `run_glm_pilot.py`, `evaluate_pilot.py`, `pruefe_parser.py`, `pruefe_goldzeilen.py`, `sammle_belege.py` — Werkzeuge
