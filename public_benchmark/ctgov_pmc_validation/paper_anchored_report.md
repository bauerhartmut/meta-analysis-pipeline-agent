# Paper-Anchored Gold Reconstruction (PAGR-01)

Stand: 27.11.2026. Basis: Commit `534dc01`, 23 Studien, 130 Register-Goldzellen,
23 lokale Volltexte. **Kein Modellaufruf. Keine Promptaenderung. Keine
Parseroptimierung. Keine Aenderung am Produktions-Harness. Der alte Benchmark
ist unveraendert.**

## 1. Unveraenderliche Referenz

Die neue Version liegt vollstaendig in `pagr01/`. Der alte Stand wurde nicht
ueberschrieben: `solvability_audit.csv`, `freeze.json`, `records_validation.jsonl`,
`audit_status.json`, `documents/` und alle Original-Goldwerte sind unangetastet.
`pagr01/pagr_freeze.py` rechnet jede im alten `freeze.json` verzeichnete Datei
gegen ihren dort festgehaltenen SHA-256 und bricht ab, wenn eine Datei abweicht.
Ergebnis: **31 von 31 Dateien unveraendert** (siehe `pagr01/pagr_manifest.json`,
Abschnitt `alter_freeze`).

Das neue Gold ist eine eigene Datei (`pagr01/pagr_gold.csv`), das neue Audit eine
eigene Datei (`pagr01/pagr_audit.csv`). Beide tragen den Registerwert in einer
separaten Spalte `register_value`; der Paper-Wert steht in `paper_value`. Damit
ist jeder Unterschied nachvollziehbar, ohne den alten Stand zu editieren.

## 2. Paper-Anchored Gold-Builder

`pagr01/baue_pagr_gold.py` trennt die Rollen strikt:

| Groesse | Quelle |
|---|---|
| Studie, Interventionsarm, Vergleichsarm, Outcome, Zielzeitpunkt | CT.gov (`pool_kandidaten.jsonl`) |
| Numerischer Wert, Einheit, Population, Zeitpunkt der Messung, Stelle | Publikation (`documents/<PMCID>.md`) |

Die Zuordnung Wert → Arm → Zeitpunkt ist **manuell** und steht mit Begruendung in
`pagr01/pagr_zellen.json`. Der Builder entscheidet nichts; er prueft und rendert.
Sechs harte Gates, jeder Verstoss bricht mit Fehlercode ab:

1. jede der 130 Zellen hat eine Entscheidung,
2. kein Feld in der Spezifikation ohne Register-Pendant,
3. jede R1/R2-Zelle hat Wert, gedruckte Form, Stelle und Zuordnung,
4. die Belegstelle steht **wortgleich** im eingefrorenen Volltext,
5. die gedruckte Zahl steht in der Belegstelle,
6. `paper_value` entspricht der gedruckten Zahl (Ausnahme: dokumentierte
   Vorzeichen-Rekonstruktion, siehe unten).

Gate 4 und 5 sind der Schutz gegen erfundene Werte: ohne Textstelle kein Gold.
Numerische Naehe wird nirgends als Zuordnungsgrund verwendet; die Belegsuche
(`pagr_kontext.py`, `pagr_kontext2.py`, `pagr_lookup.py`) liefert nur Fundstellen,
die Entscheidung faellt am Text.

Je Goldzelle sind erfasst: Originalwert, gedruckte Form, Einheit, Arm, Population,
Zeitpunkt, Outcome, XML-Belegstelle, Tabellen-/Textreferenz, Originalpraezision
(Dezimalstellen) und Zuordnungsbegruendung.

## 3. Rundungspolitik

Drei Varianten, alle in `pagr01/pagr_scoring.py` implementiert. Der bestehende
Scorer wurde **nicht** angefasst.

| Variante | Regel |
|---|---|
| A `publikation` | `round(vorhersage, gedruckte Dezimalstellen) == gedruckter Wert`; Armgroessen und Ereignisse exakt |
| B `toleranz` | `|delta| <= max(1e-3, 1e-3 * |gold|)`; Armgroessen und Ereignisse exakt |
| C `historisch` | `|delta| <= 1e-6` — unveraenderte Produktionsregel, nur als Referenz |

Konsistenzpruefung: Variante C wird gegen `evaluate_extended.evaluate_numeric`
gerechnet; beide ergeben fuer das Orakel F1 1,00 (44/44). Das Skript bricht ab,
wenn die Werte auseinanderlaufen — die historische Regel ist damit nachweislich
nicht still veraendert.

Die Varianten unterscheiden sich in 5 von 44 Zellen. Ein Antwortgeber, der die
**Registerwerte** liefert (kein Modell, reine Konstruktionspruefung), wird
akzeptiert:

| Variante | akzeptierte Zellen | Precision | Recall | F1 |
|---|---|---|---|---|
| A `publikation` | 41/44 | 0,93 | 0,93 | 0,93 |
| B `toleranz` | 37/44 | 0,84 | 0,84 | 0,84 |
| C `historisch` | 36/44 | 0,82 | 0,82 | 0,82 |

Der Unterschied ist genau die Rundung: A akzeptiert 24,64 fuer den gedruckten
Wert 24,6, B und C nicht. A ist die sachgerechte Variante fuer die Frage
"liest das Modell die Publikation richtig"; B bestraft zusaetzlich
Uebergenauigkeit; C bestraft jede Abweichung von der Registerzahl.

**Vorzeichen-Rekonstruktion.** NCT03689374 druckt den Rueckgang als Betrag
("decreased from randomization to EOT by 1.5% points"). Der Wert ist gedruckt,
das negative Vorzeichen folgt aus dem Verb. Diese zwei Zellen sind deshalb R2,
nicht R1, und in der CSV mit `vorzeichen_rekonstruiert = ja` markiert.

## 4. Loesbarkeits-Audit

Alle 130 Zellen wurden erneut bewertet, mit denselben Kategorien. Definition:

| Status | Bedeutung |
|---|---|
| R1 | Wert in der Publikation direkt und armzuordenbar gedruckt |
| R2 | Wert gedruckt, aber nur durch Kombination zweier Stellen (oder ueber ein Richtungswort) armzuordenbar |
| U1 | mehrdeutig: mehrere Populationen/Zeitpunkte, Zielzelle nicht eindeutig |
| U2 | Quellenkonflikt: Publikation und Register drucken unvereinbare Werte |
| U3 | nicht bestimmbar: Wert nicht extrahierbar (fehlt, nur Abbildung, andere Statistik, falsche Quelle) |

| Status | Zellen | Anteil |
|---|---|---|
| R1 | 42 | 32,3 % |
| R2 | 2 | 1,5 % |
| U1 | 10 | 7,7 % |
| U2 | 0 | 0,0 % |
| U3 | 76 | 58,5 % |
| **loesbar (R1+R2)** | **44** | **33,8 %** |

Regeln, die durchgehalten wurden: keine Zusammenfuehrung unterschiedlicher
Populationen (NCT02963935: Completer-Werte bleiben U1, weil das Register FAS
verlangt), keine Ersetzung durch eine andere Statistik (NCT06606587: Median
[IQR] statt Mittelwert bleibt U3), keine Zelle R ohne eigene Textpruefung.

**U3 nach Ursache** (76 Zellen):

| Ursache | Studien | Zellen |
|---|---|---|
| falsche Quelle: verknuepfter Volltext ist ein anderer Artikel | NCT03161314, NCT05367674 | 12 |
| Protokoll-/Design- oder Uebersichtsarbeit ohne Ergebnisse | NCT01532986, NCT01816061, NCT03887936 | 18 |
| Wert nur in einer Abbildung | NCT02207946, NCT05965713 | 12 |
| andere Statistik (Median, Responderquote) statt Mittelwert/Anzahl | NCT06606587, NCT04179149 | 10 |
| Zielwert fuer diese Population/Zeitpunkt nicht gedruckt | NCT00982228, NCT01617434, NCT02384993, NCT02963935, NCT03047629, NCT03689374, NCT04817176, NCT05708976 | 24 |

Zwei der drei als "falsche Quelle" gefuehrten Faelle sind eindeutig falsch
verknuepft: PMC2547889 ist eine Praevalenzstudie zu Fusschmerzen
("Prevalence and correlates of foot pain … North West Adelaide health study"),
PMC13292121 eine metaproteomische Methodenstudie zur Proteinextraktion aus
Stuhlproben. Diese Zuordnung stammt aus dem Pool-Schritt (erste RESULT-Referenz
→ PMID → Europe PMC) und ist ein Defekt der Datenerhebung, nicht der
Goldkonstruktion. Er wurde hier **nicht** repariert, weil das den eingefrorenen
Pool veraendern wuerde.

U2 ist null, weil jeder Konflikt, bei dem beide Quellen einen Wert drucken,
zugunsten der Publikation aufgeloest werden konnte — die Registerabweichung ist
in jedem Fall auf eine andere Tabellenzeile, eine andere Population oder eine
andere Stellenzahl zurueckfuehrbar. Es bleibt kein unaufloesbarer Widerspruch.

## 5. Vergleich der Goldstandards

| Kennzahl | Register-Gold | Paper-Anchored-Gold |
|---|---|---|
| Studien | 23 | 11 (mit Gold) |
| Zellen insgesamt | 130 | 130 |
| Zellen im Gold | 130 | 44 |
| loesbar (R1+R2) | 22 | 44 |
| Loesbarkeitsquote | 16,9 % | 33,8 % |

| Kennzahl | Anzahl |
|---|---|
| identische Werte | 36 |
| korrigierte Werte | 8 |
| neue Goldzellen ohne Register-Pendant | 0 |
| aufgeloeste Konflikte (zugunsten der Publikation) | 8 |
| unaufgeloeste Konflikte (U2) | 0 |
| weiterhin nicht loesbare Zellen | 86 |
| Zellen, die loesbar bleiben (R→R) | 20 |
| Zellen, die neu loesbar werden (U→R) | 24 |
| Zellen, die nicht mehr loesbar sind (R→U) | 2 |

Neue Goldzellen ohne Register-Pendant gibt es nicht: das Register berichtet je
Outcome bereits alle Felder. Der Zugewinn entsteht dadurch, dass vorhandene
Zellen mit einem belegten Paper-Wert gefuellt werden.

### Jede Korrektur mit Beleg

| Zelle | Register | Paper | Belegstelle | Warum |
|---|---|---|---|---|
| NCT01617434:comparator_mean | −0,11 | **−0,1** | "[−1.3% (−14.2 mmol/mol) vs −0.1% (−1.2 mmol/mol)]" | Publikation weist eine Dezimalstelle aus |
| NCT02145949:intervention_standard_deviation | 12,08 | **2,93** | "Involved leg\|44.81 ± 3.09\|38.31 ± 2.39\|48.66 ± 3.45\|43.87 ± 2.93" | 12,08 gehoert zur Zeile "Contralateral leg" (Placebo Baseline 108,29 ± 12,08) |
| NCT02145949:comparator_standard_deviation | 10,69 | **2,39** | dieselbe Zeile | 10,69 steht in der Zeile "Involved leg" nicht |
| NCT03569202:intervention_mean | −24,64 | **−24,6** | "OSDI sum score (scale 0–100)\|ITT\|−24.6 ± 16.2 …" | gedruckte Stellenzahl |
| NCT03569202:intervention_standard_deviation | 16,186 | **16,2** | dieselbe Zeile | gedruckte Stellenzahl |
| NCT03569202:comparator_mean | −26,53 | **−26,5** | dieselbe Zeile | gedruckte Stellenzahl |
| NCT03569202:comparator_standard_deviation | 14,62 | **14,6** | dieselbe Zeile | gedruckte Stellenzahl |
| NCT05780424:comparator_group_size | 177 | **178** | "Placebo group (n=178) \*" und Nenner 40/178 | Register 177 ist im Paper nicht belegt |

Die zwei Zellen, die **nicht mehr** loesbar sind, sind `NCT04817176:1` und `:2`
(Armgroessen 26/24): die Publikation nennt nur N = 58 gesamt und
outcomespezifische n (25/24, 26/23), aber keine Armgroesse. Der alte Status
beruhte auf einer Zuordnung, die der Text nicht traegt.

## 6. Unabhaengige Kontrolle

`pagr01/pagr_pruefpaket.py` erzeugt ein Blindpaket:

* `pruefpaket/pruefblatt_gold.csv` — 44 Zellen mit behauptetem Wert und Beleg,
* `pruefpaket/pruefblatt_nicht_gold.csv` — 86 Zellen ohne Paper-Wert mit der
  Begruendung des Erstpruefers,
* `pruefpaket/ANLEITUNG.md` — Vorgehen und Statusdefinitionen.

Das Paket enthaelt **keine** Registerwerte, **keine** PAGR-Status, **keine**
Zuordnungsbegruendung des Erstpruefers und **keine** Modellantwort (es gibt
keine). Blinde IDs (P001…, N001…) verhindern, dass die Reihenfolge des alten
Audits wiedererkannt wird. `pagr01/pagr_adjudication.py` sammelt die
Rueckmeldung und weist Uebereinstimmung, Abweichung und offene Zellen aus.

**Status der Unabhaengigkeit: keine zweite Pruefung erfolgt.** Alle 44
Goldzellen sind einfach geprueft (Reviewer 1). `reviewer_2` und `adjudication`
sind im Audit leer, `pagr_adjudication.json` meldet `offen: 130`. Die 44 Zellen
sind damit **nicht** als doppelt auditiert ausgewiesen.

## 7. Auswertung

| Kennzahl | Wert |
|---|---|
| Studien insgesamt | 23 |
| Studien mit mindestens einer Goldzelle | 11 |
| Goldzellen insgesamt | 44 |
| R1 / R2 | 42 / 2 |
| U1 / U2 / U3 | 10 / 0 / 76 |
| tatsaechlich neu loesbare Zellen (U→R) | 24 |
| Loesbarkeitsquote | 33,8 % (vorher 16,9 %) |
| Zellen mit vollstaendigen Belegen | 44/44 = 100 % der Goldzellen (33,8 % aller Zellen) |
| Zellen mit Wertcharakter (Mittelwert, SD, Ereignis) | 28 |
| reine Arm-/Nennergroessen | 16 |

Zusammensetzung der 44 Goldzellen: NCT00139997 6, NCT02145949 6, NCT03569202 6,
NCT03646487 6, NCT03028896 4, NCT04817176 4, NCT05780424 4, NCT00982228 2,
NCT01617434 2, NCT02963935 2, NCT03689374 2. Die vier groessten Studien tragen
24 von 44 Zellen (54,5 %).

**Obergrenze.** Ein Orakel, das exakt mit dem Paper-Gold antwortet, erreicht in
allen drei Varianten TP 44, FP 0, FN 0, F1 1,00. Das ist kein Messergebnis,
sondern eine Konstruktionseigenschaft: das Gold enthaelt nur noch Zellen mit
belegtem Paper-Wert. Die alte Obergrenze von 0,29 ist damit behoben — der
Engpass war tatsaechlich die Goldkonstruktion, nicht das Modell.

**Unterschiede zwischen den Scoring-Varianten.** 5 von 44 Zellen werden
unterschiedlich bewertet; die akzeptierte Menge an Registerantworten faellt von
41 (A) ueber 37 (B) auf 36 (C). A belohnt korrektes Ablesen der gedruckten
Zahl, B und C verlangen zusaetzlich, dass keine Uebergenauigkeit geliefert wird.

**Verbleibende methodische Risiken.**

1. **Einfachpruefung.** Ohne zweiten Pruefer ist keine Zelle doppelt gesichert;
   die armbezogene Spaltenzuordnung ist die wahrscheinlichste Fehlerquelle.
2. **Kleine, konzentrierte Zellbasis.** 44 Zellen aus 11 Studien, davon 24 aus
   vier Studien. Ein Unterschied von zwei Zellen verschiebt den Recall um rund
   4,5 Prozentpunkte; studienbezogene Aussagen sind nicht moeglich.
3. **Deckung.** 86 von 130 Registerzellen bleiben ohne Paper-Wert. Der Benchmark
   misst also ein Drittel des urspruenglich adressierten Zielsatzes, und die
   Auswahl dieser Drittel-Menge ist durch die Publikationsgewohnheiten bestimmt
   (Tabellen mit Mittelwert und SD), nicht durch Zufall.
4. **Quellendefekte im Pool.** Zwei Studien sind mit einem sachfremden Artikel
   verknuepft, drei weitere mit Protokoll- oder Uebersichtsarbeiten. Das ist ein
   Fehler der Datenerhebung und verzerrt die Ausfallquote nach oben.
5. **Praezisionspolitik.** Variante A akzeptiert Uebergenauigkeit (24,64 fuer
   24,6). Das ist fuer die Frage "wurde der Wert richtig abgelesen" gewollt, muss
   aber im Benchmark dokumentiert bleiben, weil es die Fehlertoleranz erhoeht.
6. **Vorzeichen-Rekonstruktion.** Zwei Zellen (NCT03689374) beruhen auf einem
   Richtungswort. Sie sind als R2 markiert; wer nur R1 als Gold zulaesst, verliert
   zwei Zellen.

## 8. Harte Grenzen — Einhaltung

| Vorgabe | Status |
|---|---|
| kein Modellaufruf | eingehalten (kein Netzwerk, kein API-Aufruf in `pagr01/`) |
| keine Promptaenderung | eingehalten (Promptcode nicht beruehrt) |
| keine Parseroptimierung | eingehalten (`parse_jats`/`_xml_to_text` unveraendert) |
| keine Aenderung am Produktions-Harness | eingehalten |
| keine Veraenderung des historischen Benchmarks | eingehalten, per Hash geprueft (31/31) |
| keine Auswahl nach erwarteter Modellleistung | eingehalten (keine Modellantwort vorhanden) |
| keine erfundenen Goldwerte | eingehalten, per Gate 4/5 geprueft (Beleg muss wortgleich im Volltext stehen) |

## 9. Entscheidung

**GO fuer die unabhaengige Zweitpruefung.** Das Paket ist vollstaendig, blind
und ohne Modellbezug. Die 44 Goldzellen sind belegt, die Zuordnung ist je Zelle
begruendet, und die Pruefung kann ohne Neuberechnung erfolgen.

**NO-GO fuer Phase 5 (Modelllauf) in dieser Zusammensetzung.** Die Obergrenze ist
zwar nicht mehr der Blocker (F1 1,00 statt 0,29), aber drei Voraussetzungen
fehlen:

1. keine zweite unabhaengige Pruefung,
2. zu kleine und zu konzentrierte Zellbasis (44 Zellen, 54,5 % aus vier Studien),
3. Pool-Defekte: zwei sachfremde Volltexte, drei Protokoll-/Uebersichtsarbeiten,
   ausserdem eine Studie, deren Ergebnisse nur in einer Abbildung stehen.

Empfohlene Reihenfolge vor einem Modelllauf:

1. Zweitpruefung mit `pruefpaket/` durchfuehren, Abweichungen adjudizieren.
2. PMID→PMCID-Verknuepfung fuer die betroffenen Studien korrigieren
   (NCT03161314, NCT05367674) und als Pool-Korrektur versionieren, nicht als
   Goldkorrektur.
3. Pool verbreitern (mehr CT.gov-Seiten), Ziel: 30–50 Studien mit Gold und keine
   Studie mit mehr als rund 10 % der Goldzellen.
4. Erst danach neuen Freeze erzeugen und die Obergrenze mit Variante A und B
   erneut simulieren; Modelllauf nur nach ausdruecklicher Freigabe.

## Dateien dieser Version

`pagr01/pagr_zellen.json` (Entscheidungen mit Beleg) ·
`pagr01/baue_pagr_gold.py` · `pagr01/pagr_gold.csv` (44 Zellen) ·
`pagr01/pagr_audit.csv` (130 Zellen) · `pagr01/records_pagr.jsonl` ·
`pagr01/pagr_summary.json` · `pagr01/pagr_scoring.py` ·
`pagr01/pagr_scoring.md` · `pagr01/pagr_scoring.json` ·
`pagr01/pagr_vergleich.py` · `pagr01/pagr_vergleich.md` ·
`pagr01/pagr_vergleich.json` · `pagr01/pagr_pruefpaket.py` ·
`pagr01/pruefpaket/` · `pagr01/pagr_adjudication.py` ·
`pagr01/pagr_freeze.py` · `pagr01/pagr_manifest.json` ·
`pagr01/pagr_kontext.py` · `pagr01/pagr_kontext2.py` ·
`pagr01/pagr_lookup.py` (Belegsuche, rein lesend)

## Nachtrag PAGR-02 (27.11.2026)

Bericht: `pagr02/pagr02_report.md`. Ergebnis: 23 CT.gov/PMC-Verknuepfungen
klassifiziert (15 sauber, 4 eingeschraenkt, 4 unbrauchbar), 44 Goldzellen blind
zweitgelesen (0 Wertdissens, aber ohne personelle Unabhaengigkeit),
Kandidatenpool lokal erschoepft (23/23 verwendet). Die Goldwerte sind
unveraendert; 6 Zellen stammen aus Aggregat-/Plattformpublikationen.
Entscheidung unveraendert: **NO-GO fuer Phase 5**, GO fuer externe
Zweitpruefung und Pool-Erweiterung.
