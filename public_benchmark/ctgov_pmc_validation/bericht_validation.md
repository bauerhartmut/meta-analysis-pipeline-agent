# CT.gov/PMC-Validierungsbenchmark: Bericht Phase 1–4

Stand: 27.11.2026. **Kein Modelllauf durchgeführt.** Dieses Dokument ist die
Freigabegrundlage für Phase 5.

## 1. Auftrag und Grundsatz

Der Benchmark sollte unabhängig von der erwarteten Modellleistung konstruiert
werden. Deshalb gilt: Der Kandidatenpool wird nur strukturell gefiltert, die
Lösbarkeit wird danach zellweise auditiert, und die Obergrenze wird vor dem
Modelllauf mit dem echten Scorer simuliert. Die fünf Pilotstudien zählen nicht
als unabhängige Stichprobe und sind aus der Ziehung ausgeschlossen.

## 2. Architektur (Phase 1)

Vollständig in `architektur.md`. Kurzfassung des Datenflusses:

CT.gov `resultsSection` → Goldzellen → PMID der RESULT-Referenz → Europe PMC
`OPEN_ACCESS:Y` → PMCID → `fullTextXML` → `_xml_to_text` (Tabellen als
Pipe-Zeilen) → `build_prompt(v2_timepoint, 45.000 Zeichen)` → Modell →
`parse_cells` → `evaluate_numeric` (Feld + Arm, |Δ| ≤ 1e-6).

Sechs Stellen, an denen Fehler entstehen: Referenzwahl (erste RESULT-Referenz),
Armabbildung bei mehr als zwei Gruppen, Populationszuschnitt (ITT/PP/Micro-ITT),
Rundung zwischen Register und Paper, Goldprüfung per Teilstring, und das
45.000-Zeichen-Fenster. Der Tabellenparser `parse_jats` ist im v2-Prompt nicht
wirksam, verliert aber nachweislich Tabellen.

## 3. Kandidatenpool (Phase 2)

| Kennzahl | Wert |
|---|---|
| CT.gov-Studien geladen (12 Seiten à 100, Query `HasResults` + `INTERVENTIONAL` + `RESULT`) | 1.200 |
| strukturell geeignet | 28 |
| ausgeschlossen | 1.172 |
| davon dichotom / kontinuierlich | 4 / 24 |
| Stichprobe | 23 (Seed 20261127) |

Ausschlussgründe (Mehrfachzählung je Studie unmöglich, je Studie ein Grund):
277 kein primäres Outcome mit zwei Armen und maschinenlesbaren Werten, 245 eine
Armgruppe, 139 drei Armgruppen, 87 nur EXPERIMENTAL ohne Vergleichsarm, 78 vier
Armgruppen, 47/36 Armtypen ohne passenden Vergleich, 44 keine RESULT-Referenz
mit PMID, 24/21/11/8/… fünf und mehr Arme, 107 kein Open-Access-PMCID.
Die Summe der Gründe ist 1.172 und deckt sich mit der Zahl der ausgeschlossenen
Studien.

Die Stichprobe umfasst **alle 23** Kandidaten, die nach Ausschluss der
Pilotstudien übrig blieben. Der Seed ist gesetzt und dokumentiert, hatte aber
keinen Auswahlhebel — das ist eine Einschränkung der Repräsentativität, keine
Zufallsstichprobe im engeren Sinn.

Struktur des Pools: `pool_alle.jsonl` (alle 1.200 mit Status und Grund),
`pool_kandidaten.jsonl` (28), `stichprobe.json` (Seed, Verfahren, Liste),
`pool_meta.json` (Zählung, Gründe).

## 4. Goldstandard und Lösbarkeit (Phase 3)

`solvability_audit.csv` enthält **130 Goldzellen** aus 23 Studien mit Status,
Belegstelle, Populations- und Zeitpunktprüfung.

| Status | Zellen | Anteil |
|---|---|---|
| R1 direkt lösbar | 18 | 13,8 % |
| R2 rekonstruierbar | 4 | 3,1 % |
| U1 mehrdeutig | 16 | 12,3 % |
| U2 Quellenkonflikt | 8 | 6,2 % |
| U3 nicht bestimmbar | 84 | 64,6 % |
| **lösbar (R1+R2)** | **22** | **16,9 %** |

Von den 84 U3-Zellen stehen 20 im Volltext nur in anderer Stellenzahl
(`nur_gerundet = ja`), sind also bei Toleranz 1e-6 nicht treffbar, obwohl die
Größe berichtet wird. Die übrigen 64 fehlen in der gedruckten Form ganz.

### Zellstatus je Studie

| NCT | PMCID | Zellen | R1 | R2 | U1 | U2 | U3 | Outcome |
|---|---|---|---|---|---|---|---|---|
| NCT00139997 | PMC1971065 | 6 | 4 | 2 | 0 | 0 | 0 | SIGH-SAD, Woche 4 |
| NCT00982228 | PMC3752969 | 6 | 0 | 0 | 0 | 0 | 6 | HbA1c-Änderung, Woche 52 |
| NCT01532986 | PMC4681014 | 6 | 0 | 0 | 0 | 0 | 6 | Leitlinien-Adhärenz, 18 Monate |
| NCT01617434 | PMC5054929 | 6 | 0 | 0 | 0 | 0 | 6 | HbA1c-Änderung, Woche 26 |
| NCT01816061 | PMC4675019 | 6 | 0 | 0 | 0 | 0 | 6 | Community Reintegration, 2 Monate |
| NCT02145949 | PMC6145559 | 6 | 0 | 0 | 6 | 0 | 0 | MRI Quadrizeps, 6 Wochen |
| NCT02207946 | PMC7766785 | 6 | 0 | 0 | 0 | 0 | 6 | Tremoramplitude, Woche 4 |
| NCT02384993 | PMC6971821 | 4 | 0 | 0 | 0 | 4 | 0 | Abschlussquote |
| NCT02963935 | PMC7065111 | 6 | 0 | 0 | 0 | 0 | 6 | Gewichtsänderung, Woche 56 |
| NCT03028896 | PMC6555754 | 4 | 4 | 0 | 0 | 0 | 0 | Erster Intubationsversuch |
| NCT03047629 | PMC8288812 | 4 | 0 | 0 | 4 | 0 | 0 | Unerwünschte Ereignisse |
| NCT03161314 | PMC2547889 | 6 | 0 | 0 | 0 | 0 | 6 | Worst Pain |
| NCT03569202 | PMC7216857 | 6 | 0 | 0 | 0 | 0 | 6 | OSDI-Änderung, Tag 30 |
| NCT03646487 | PMC9966742 | 6 | 6 | 0 | 0 | 0 | 0 | Supplement-Adhärenz |
| NCT03689374 | PMC9545869 | 6 | 0 | 0 | 0 | 0 | 6 | HbA1c-Änderung, Woche 52 |
| NCT03887936 | PMC7933702 | 6 | 0 | 0 | 0 | 0 | 6 | Knochenfestigkeit |
| NCT04179149 | PMC9846621 | 6 | 0 | 0 | 6 | 0 | 0 | Schmerzwahrnehmung |
| NCT04817176 | PMC10223314 | 6 | 4 | 2 | 0 | 0 | 0 | Akzeptanz, 6 Wochen |
| NCT05367674 | PMC13292121 | 6 | 0 | 0 | 0 | 0 | 6 | Obstkonsum, 10 Wochen |
| NCT05708976 | PMC12553885 | 6 | 0 | 0 | 0 | 0 | 6 | Net Promoter Score |
| NCT05780424 | PMC8700279 | 4 | 0 | 0 | 0 | 4 | 0 | Ordinales Outcome, Tag 5 |
| NCT05965713 | PMC13549587 | 6 | 0 | 0 | 0 | 0 | 6 | UEFM |
| NCT06606587 | PMC8638438 | 6 | 0 | 0 | 0 | 0 | 6 | Wong-Baker-Schmerzskala |

Vier Studien tragen alle lösbaren Zellen: NCT00139997, NCT03028896,
NCT03646487, NCT04817176.

### Belegstellen der lösbaren Zellen

* **NCT00139997** (PMC1971065), SIGH-SAD Woche 4, ITT-LOCF:
  „Mean %SIGH-SAD scores … 34,5 % ± 30,47 % versus 60,4 % ± 23,61 %, p = 0,028".
  Mittelwerte und SD im Satz (R1); Armgrößen 15/11 nur über den Studienfluss (R2).
* **NCT03028896** (PMC6555754), erster Intubationsversuch:
  Kopfzeile „Standard (n = 63) | Rotation (n = 66)", Zeile
  „First attempt | 59 (93,7) | 65 (98,5)". Alle vier Zellen R1.
* **NCT03646487** (PMC9966742), Adhärenz:
  Kopfzeile „Probiotic (n = 11) | Placebo (n = 8)", Zeile
  „LP299V/placebo | 67 (29,1) | 80 (25,3)". Alle sechs Zellen R1.
* **NCT04817176** (PMC10223314), Akzeptanz:
  „MKNA arm … (M = 3,65, SD = 0,57) … MKNE group … (M = 3,6, SD = 0,50)".
  Werte R1, Armgrößen 26/24 nur aus dem Studienfluss (R2).

### Unabhängige Prüfung — Einschränkung

Es gab **keine zweite unabhängige Prüfung**. Alle 130 Zellen wurden von einem
Prüfer (dem ausführenden Agenten) bewertet; `reviewer_2` und `adjudication`
sind im CSV leer. Damit ist **keine Zelle als vollständig doppelt auditiert
ausgewiesen**. Für eine belastbare Fassung ist eine zweite, modellblinde
Prüfung nötig; die Belegstellen und Zitate im CSV sind so abgelegt, dass das
ohne Neuberechnung möglich ist. Keine Zelle wurde nachträglich anhand einer
Modellantwort eingestuft; es liegt noch keine Antwort vor.

## 5. Einfrieren und theoretische Obergrenze (Phase 4)

Eingefroren: `pool_alle.jsonl`, `pool_kandidaten.jsonl`, `pool_meta.json`,
`stichprobe.json`, `audit_status.json`, `solvability_audit.csv`,
`records_validation.jsonl`, 23 Dokumenttexte, `architektur.md`. SHA-256 je
Datei in `freeze.json` (31 Dateien).

Die Obergrenze wurde mit dem unveränderten Scorer simuliert
(`evaluate_numeric`, |Δ| ≤ 1e-6), nicht per Formel. Orakel: alle R1/R2-Zellen
exakt, alle U-Zellen unbeantwortet.

| Variante | TP | FP | FN | Precision | Recall | F1 | Records exakt |
|---|---|---|---|---|---|---|---|
| Gold enthält U-Zellen (Register-Gold, wie eingefroren) | 22 | 0 | 108 | 1,00 | 0,169 | **0,290** | 4/23 |
| Gold nur lösbare Zellen ("Answerable") | 22 | 0 | 0 | 1,00 | 1,00 | **1,00** | 23/23* |

\* Bei der zweiten Variante haben 19 Records nach dem Filter kein Gold mehr und
zählen dadurch als exakt; die Zahl ist deshalb nicht als Leistungsmaß zu lesen.
Aussagekräftig ist sie nur für die vier Records mit lösbaren Zellen.

**Kernbefund:** Mit Register-Gold ist die Obergrenze 0,29. Kein Modell kann auf
diesem Benchmark 95 % erreichen, unabhängig von seiner Extraktionsfähigkeit.
Der Engpass ist nicht das Modell, sondern die Goldkonstruktion.

## 6. Bewertung der Zusammensetzung (vor dem Freeze)

Der Benchmark in dieser Form ist **nicht geeignet**, die angestrebte
Extraktionsleistung zu messen:

1. **16,9 % lösbare Zellen.** 84 Zellen sind U3, 20 davon nur wegen anderer
   Stellenzahl. Ein Recall von 1,0 auf allen lösbaren Zellen ergibt F1 0,29.
2. **Vier Studien tragen die Messung.** Alle 22 lösbaren Zellen stammen aus vier
   Studien; 19 der 23 Studien tragen nichts bei. Die effektive Stichprobe ist
   damit vier Studien groß.
3. **Das Gold stammt aus dem Register, nicht aus dem Paper.** Genau deshalb
   entstehen U2 und U3: das Register rundet anders, zählt andere Populationen
   und meldet gelegentlich andere Werte (NCT05780424: 177 vs. 178;
   NCT02384993: 12 vs. 11). Die Publikation ist die Quelle, aus der das Modell
   liest — das Gold muss aus derselben Quelle stammen.
4. **Toleranz 1e-6 bestraft Rundung als Fehler.** 20 Zellen sind gedruckt, aber
   nicht exakt. Mit dem unveränderten Scorer sind sie nicht lösbar; ob das
   gewollt ist, ist eine Benchmark-Entscheidung, keine Modellfrage.

## 7. Empfehlung: GO/NO-GO

**NO-GO für Phase 5 auf diesem Freeze.** Ein Modelllauf würde bei perfekter
Extraktion höchstens F1 0,29 liefern und wäre als Aussage über den Agenten
wertlos bis irreführend.

**GO für einen Umbau des Goldes, weiterhin ohne Modelllauf:**

1. Gold **paper-anchored** konstruieren: CT.gov nur zur Studien- und
   Armauswahl sowie für den Zielzeitpunkt nutzen; die Zahlen aus der
   Ergebniszeile der Publikation lesen und mit Belegstelle eintragen.
2. Rundungspolitik explizit entscheiden: entweder Gold exakt wie gedruckt
   (dann ist jedes Paper lösbar) oder dokumentierte Toleranz im Scoring. Die
   Toleranz ist Teil des Benchmarks und darf nicht stillschweigend geändert
   werden.
3. Zweite, modellblinde Prüfung der Zellen organisieren; bis dahin bleibt der
   Vermerk „einfach geprüft" bestehen.
4. Stichprobe vergrößern: der Pool von 28 Kandidaten aus 1.200 Studien ist
   durch die Zwei-Arm-Bedingung stark eingeengt. Für 30–50 auditierbare
   Studien sind mehr CT.gov-Seiten oder eine gelockerte Armregel nötig
   (dann aber mit dokumentierter Armauswahl).

Erst wenn ein paper-anchored Freeze vorliegt und die Obergrenze bei ≥ 0,95
liegt, ist ein Modelllauf sinnvoll.

## 8. Abschlusskontrolle (Phase 8, soweit ohne Modelllauf möglich)

* Skripte laufen deterministisch; `audit_csv.py` und `freeze.py` wurden nach
  jeder Änderung erneut ausgeführt, Zählungen stimmen mit `freeze.json` überein
  (130 Zellen, 22 lösbar).
* Hashes: 31 Dateien in `freeze.json`; `freeze.py` ist wiederholbar, die Hashes
  ändern sich nur mit den Inhalten.
* Manuelle Kontrolle: die vier lösbaren Studien wurden Zeile für Zeile gegen
  den Volltext geprüft (Zitate oben), inklusive Kopfzeile für die Armgrößen.
* Reproduzierbarkeit der Auswahl: `stichprobe.json` nennt Seed, Verfahren und
  Poolgröße; die Abweichung „Pool = Stichprobe" ist dokumentiert.
* Scoring unabhängig gegengeprüft: die Obergrenze kommt aus dem echten Scorer,
  nicht aus einer Näherungsformel.

## Dateien

`architektur.md` · `baue_pool.py` · `pool_alle.jsonl` · `pool_kandidaten.jsonl`
· `pool_meta.json` · `stichprobe.json` · `audit_vorschau.py` ·
`audit_status.json` · `audit_csv.py` · `solvability_audit.csv` · `freeze.py` ·
`freeze.json` · `records_validation.jsonl` · `documents/`
