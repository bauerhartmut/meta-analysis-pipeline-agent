# PAGR-02: Unabhaengige Goldpruefung und Korpusvalidierung

Abschlussbericht. Stand 27.11.2026. Basis: PAGR-01 (Commit `8c18617`),
23 verknuepfte Studien, 130 Registerzellen, 44 paper-anchored Goldzellen.

**Entscheidung: NO-GO fuer Phase 5 (Modelllauf).**
GO fuer eine externe Zweitpruefung und fuer die Pool-Erweiterung.

---

## 1. Ergebnis in Kuerze

| Kennzahl | Wert |
|---|---|
| geprueften CT.gov/PMC-Verknuepfungen | 23 |
| sauber verknuepft (A/B) | 15 |
| eingeschraenkt verknuepft (C) | 4 |
| unbrauchbar fuer die Extraktion (D/E) | 4 |
| Goldzellen blind zweitgelesen | 44 von 44 |
| Wertdissens | 0 |
| Statusdissens | 0 |
| methodische Befunde ohne Wertdissens | 15 |
| personell unabhaengige Zweitpruefung | **nein** |
| Goldzellen aus sauber verknuepften Publikationen | 38 von 44 (86 %) |
| Studien mit Gold | 11 von 23 |
| groesste Studie | 6 Zellen = 13,6 % |
| Pool lokal erschoepft | ja (23/23 Nicht-Pilot-Kandidaten verwendet) |

Die Goldwerte selbst haben sich nicht geaendert: 0 Goldaenderungen, 0 Dissens.
Was sich geaendert hat, ist das Wissen darueber, **worauf** die Goldwerte
beruhen: 6 Zellen stammen aus Aggregat- oder Plattformpublikationen, und die
Zweitpruefung ist nicht unabhaengig.

---

## 2. Aufgabe 1: Blindpruefung der 44 Goldzellen

### 2.1 Das alte Paket war nicht blind

`pagr01/pruefpaket/pruefblatt_gold.csv` enthaelt die Spalten
`behaupteter_wert`, `gedruckt` und `beleg`. Ein Zweitpruefer sieht damit die
Erstentscheidung und die Belegstelle, bevor er selbst gesucht hat. Das ist
genau die Verankerung, die eine unabhaengige Pruefung ausschliessen soll.
Zusaetzlich ordnete `pagr_adjudication.py` die Blaetter den Zellen **nach
Position** zu; jede Zeilenverschiebung haette die Auswertung falsch gepaart.

Konsequenz: `pagr02/pruefpaket_v2/` mit 44 + 86 Zeilen, ohne Wert, ohne
Belegstelle, ohne Status, ohne Begruendung. Die Zuordnung `blind_id -> cell_id`
liegt getrennt in `blind_zuordnung.csv` und wird erst nach der Rueckgabe
benutzt. Das Paket ist damit fuer einen externen Pruefer geeignet.

### 2.2 Durchfuehrung und Gates

44 Zellen wurden gegen den lokalen Volltext neu gelesen: eigener Wert, eigene
Stelle, eigener Status. Drei Gates sind maschinell erzwungen und brechen das
Skript bei Verstoss ab:

1. das Zitat steht woertlich im Volltext (Unicode-Normalisierung von
   Minuszeichen, Leerzeichen und Pipe-Raendern),
2. die gedruckte Zahl steht in diesem Zitat,
3. ein negatives Vorzeichen ist gedruckt oder durch `decreased`/`reduced` belegt.

Zusaetzlich wurde die Spaltenzuordnung ueber die **vorangehenden Tabellenkopf-
zeilen** geprueft (`tabellen_kontext.py`). Das ist der Punkt, den die
technische Belegpruefung aus PAGR-01 nicht abdeckt: ein Zitat kann richtig
sein und trotzdem die falsche Spalte treffen.

### 2.3 Ergebnis

* Wert uebereinstimmend: 44/44
* Status uebereinstimmend: 44/44 (R1 42, R2 2)
* Dissensliste: leer (`dissens.csv` enthaelt nur den Kopf)
* Adjudikation: 29 `bestaetigt`, 15 `bestaetigt_mit_anmerkung`, 0 `abweichend`

Die 15 Anmerkungen sind keine Wertkorrekturen, sondern Praezisierungen:

* **NCT05780424** mischt Populationsdefinitionen: 173 ist die Tag-5-
  Analysepopulation der BRII-Spalte, 178 die mITT-Zahl der Placebo-Spalte; die
  Kopfzeile nennt 176 randomisiert. Die Goldzelle folgt dem Register (173), das
  Paper druckt beide Zahlen.
* **NCT02145949** und **NCT03646487** verwenden Analysepopulationen (19/20 bzw.
  11/8), nicht randomisierte Zahlen. Das entspricht der Registerangabe, muss
  aber in der Zellbeschreibung stehen.
* **NCT00982228** liest die Gruppengroessen aus der Trial-Tabelle einer
  Meta-Analyse, nicht aus dem Studienbericht.
* **NCT03689374** bleibt R2: das Paper druckt den Rueckgang als Betrag, die
  Richtung nur als Wort.

### 2.4 Einschraenkung: keine Unabhaengigkeit

Reviewer 2 ist dieselbe Agenteninstanz wie Reviewer 1. Das blinde Paket
verhindert Verankerung ueber die Vorlage, nicht ueber das Gedaechtnis. Die
44/44-Uebereinstimmung ist deshalb **kein** Unabhaengigkeitsnachweis, sondern
nur ein Reproduzierbarkeitsbefund. Ein unabhaengiger Agent stand nicht zur
Verfuegung; ein externer menschlicher Pruefer wurde nicht durchgefuehrt.

Damit ist das Gate "alle bewerteten Goldzellen unabhaengig geprueft"
**nicht erfuellt**. Es fehlt genau ein Schritt: `pruefblatt_gold_blind.csv` von
einer Person ausserhalb dieser Instanz ausfuellen lassen und die Rueckgabe mit
`pruefer2.py`-Logik bzw. `adjudiziere.py` vergleichen.

Nicht geprueft wurden die 86 Nicht-Gold-Zellen. Ihr Blindblatt liegt vor; die
Frage, ob einzelne U3-Zellen in Wahrheit loesbar sind, ist offen.

---

## 3. Aufgabe 2: CT.gov/PMC-Verknuepfungen

Alle 23 Verknuepfungen wurden geprueft, jede Klasse ist an ein woertliches
Zitat gebunden (`verknuepfung_bewertung.py` bricht ohne Beleg ab).

### 3.1 Verteilung

| Klasse | Bedeutung | Studien | Goldzellen |
|---|---|---|---|
| A | eigene NCT im Text, Ergebnispublikation | 12 | 34 |
| B | NCT nicht gedruckt, Identitaet ueber Titel/Arme/Population | 3 | 4 |
| C | Aggregat-, Plattform- oder Nebenpublikation | 4 | 6 |
| D | sachfremder Artikel | 1 | 0 |
| E | Protokoll/Design ohne Ergebniswerte | 3 | 0 |

### 3.2 Die fuenf in PAGR-01 auffaelligen Faelle

| NCT | PAGR-01 | PAGR-02 |
|---|---|---|
| NCT03161314 | sachfremd | bestaetigt: Praevalenzstudie Fusschmerzen statt Intervention |
| NCT05367674 | sachfremd | **korrigiert**: der Artikel nennt NCT05367674 selbst, ist aber eine Nebenpublikation zur Stuhlproben-Methodik ohne Ergebniswerte -> C |
| NCT01532986 | Protokoll | bestaetigt: CHAPS-Protokoll |
| NCT01816061 | Protokoll | bestaetigt und praezisiert: Design-/Rekrutierungsbericht ("20 % des Ziels rekrutiert") |
| NCT03887936 | Protokoll | bestaetigt: "Study design and protocol" |

### 3.3 Neue Befunde

* **NCT00982228** ist mit einer vorgeplanten Meta-Analyse ueber sieben
  Phase-3-Studien verknuepft. Trial 3583 steht dort als Zeile (472/157); die
  HbA1c-Zielwerte der Studie nicht. Zwei Goldzellen beruhen damit auf einer
  Aggregatpublikation.
* **NCT05780424** ist die TICO-Plattformpublikation (NCT04501978). Die vier
  Goldzellen stehen in der BRII-Spalte; die eigene NCT ist nicht gedruckt.
* **NCT06606587** verweist auf einen Artikel, der NCT04653974 (retrospektiv) und
  NCT04682080 als Registrierungen nennt. Inhaltlich passend, Identifier-Konflikt,
  keine Goldzelle betroffen.
* **NCT05708976** nennt zwei Registrierungen derselben Studie (NCT05041361 und
  NCT05708976). Kein Defekt, aber ein Fall fuer die Dokumentidentifikation.

### 3.4 Ursache und Konsequenz

Die Kette ist `NCT -> PMID der CT.gov-RESULT-Referenz -> PMCID (Europe PMC)`.
Sie wird nirgends gegen die Identitaet geprueft: kein Titelvergleich, kein
NCT-Abgleich, keine Publikationsart. Vier Fehlerklassen folgen daraus:

1. eine Protokoll- oder Designarbeit wird als RESULT-Referenz eingetragen (3),
2. eine Neben- oder Aggregatpublikation tritt an die Stelle des Studienberichts (3),
3. eine fremde Arbeit wird zitiert (1),
4. eine Plattformregistrierung vertritt die Substudie (1).

Fuer die Extraktion sind die C-Faelle brauchbar, solange die Publikationsart
dokumentiert ist. Fuer die Dokumentidentifikation sind sie Fehlfaelle. Das ist
der sachliche Grund fuer zwei getrennte Benchmarks (Abschnitt 8).

---

## 4. Aufgabe 3: Kandidatenpool

Der lokale Pool ist erschoepft:

* 1200 CT.gov-Studien geladen, 28 strukturell geeignete Kandidaten,
* 5 davon sind Pilotstudien (Entwicklungsmaterial),
* die verbleibenden 23 sind **alle** im Validierungsbenchmark verwendet,
* nach der Verknuepfungspruefung bleiben 15 saubere Studien (A/B).

Das Ziel "mindestens 30 unabhaengige, korrekt verknuepfte Studien" ist mit dem
vorhandenen Material nicht erreichbar. Es fehlen mindestens 15 saubere
Verknuepfungen. Bei der bisherigen Ausbeute (15 saubere aus 1200 CT.gov-
Datensaetzen) waeren dafuer grob 2400 Datensaetze, also rund 24 Seiten noetig
(**Extrapolation, keine Messung**).

`pagr02/erweitere_pool.py` ist die vorbereitete, begrenzte Erweiterung. Sie

* nutzt dieselbe Query und dieselbe strukturelle Pruefung wie `baue_pool.py`,
* verwirft bekannte NCTs und bekannte PMIDs,
* markiert PMID-Kollisionen (der Fall NCT00982228/NCT01059799),
* schreibt nur nach `pagr02/` und ueberschreibt keine eingefrorene Pool-Datei,
* laedt keine Volltexte und baut kein Gold.

**Der Lauf braucht Netz und wurde nicht gestartet.** Projektregel: hoechstens
2-3 Netzlaeufe pro Frage und kein Lauf ohne ausdrueckliche Freigabe. Der
Aufruf steht in der Datei; die Auswahl erfolgt ueber CT.gov-Seiten und Seed,
nicht ueber erwartete Modellleistung (es gibt keine Modellantwort).

---

## 5. Aufgabe 4: Zusammensetzung

| Kennzahl | Wert |
|---|---|
| verknuepfte Studien | 23 |
| Studien mit Gold | 11 |
| Registerzellen | 130 |
| Goldzellen | 44 (33,8 %) |
| Goldzellen aus A/B-Verknuepfungen | 38 aus 84 Zellen (45,2 %) |
| Goldzellen aus C-Verknuepfungen | 6 aus 22 Zellen (27,3 %) |
| groesste Studie | 6 Zellen (13,6 %) |
| vier groesste Studien | 24 Zellen (54,5 %) |
| Belegtypen | 30 Tabellenzellen, 14 Fliesstextzellen |
| Status | R1 42, R2 2 |

Die 10-%-Dominanzgrenze ist **nicht** eingehalten: bei 44 Zellen und
strukturell hoechstens sechs Zellen je Studie (zwei Arme x [n, Mittelwert, SD])
entfallen zwangslaeufig mindestens 13,6 % auf eine Studie. Eine 10-%-Grenze
verlangt mindestens 60 Goldzellen oder eine Kappung je Studie.

Die Outcome-Typen sind unausgewogen: 19 Studien mit kontinuierlichem, 4 mit
binaerem primaerem Outcome. Von den 44 Goldzellen stammen 36 aus kontinuierlichen
und 8 aus binaeren Outcomes. Die Vielfalt bei Phase (14 ohne Phase, 5 Phase 3,
2 Phase 2, 1 Phase 1/2, 1 Phase 4) und Maskierung (5 vierfach, 5 dreifach,
4 einfach, 3 doppelt, 6 offen) ist dagegen brauchbar.

---

## 6. Aufgabe 5: Qualitaetskontrolle

| Gate | Status | Nachweis |
|---|---|---|
| alle Goldzellen unabhaengig geprueft | **NEIN** | 44/44 blind zweitgelesen, aber gleiche Instanz (`zweitpruefung.json`, `unabhaengigkeit: false`) |
| alle Goldkonflikte adjudiziert | JA (trivial) | 0 Konflikte, 44 adjudiziert (`adjudication.csv`) |
| jede PMC-Verknuepfung verifiziert | JA | 23/23 mit Klasse und Belegzitat (`verknuepfung.csv`) |
| Scoring-Regeln eingefroren | JA | PAGR-01 unveraendert; 1e-6 nur historische Referenz; Variante A/B dokumentiert |
| Hash-Manifest vollstaendig | JA | `pagr02_manifest.json`, alter Freeze 31/31 unveraendert |
| kein Modelllauf | JA | kein Modellaufruf, kein Benchmarklauf |
| alte Benchmark unveraendert | JA | Hash-Pruefung gegen `freeze.json` |

Der Benchmark ist damit **pruefbar, aber nicht freigegeben**.

---

## 7. Grenzen — Einhaltung

| Vorgabe | Status |
|---|---|
| kein Modelllauf | eingehalten |
| keine Aenderung am Produktions-Harness | eingehalten |
| keine Promptoptimierung | eingehalten |
| keine Veraenderung des historischen Yun-Benchmarks | eingehalten (31/31 Hashes) |
| keine stillen Goldkorrekturen | eingehalten (0 Goldaenderungen) |
| jede Aenderung nachvollziehbar | eingehalten (Skripte, Belege, Manifest) |
| kein Netzlauf ohne Freigabe | eingehalten (Erweiterung vorbereitet, nicht gestartet) |

---

## 8. Zwei Benchmarks (Vorschlag)

Die Befunde trennen zwei Faehigkeiten, die PAGR-01 vermischt hat:

**Benchmark A - Extraktion.** Nur A/B-verknuepfte Publikationen.
Gold = 38 Zellen aus 9 Studien (C-Zellen ausgeschlossen oder als eigene
Teilmenge gefuehrt). Misst: Wert, Arm, Population, Zeitpunkt aus einem
korrekten Dokument lesen.

**Benchmark B - End-to-End.** Alle 23 Verknuepfungen, inklusive D/E.
Der Agent muss die richtige Publikation identifizieren, die Studie erkennen und
unloesbare Faelle als solche melden. Misst: Dokumentidentifikation plus
Extraktion plus Kalibrierung der Enthaltung.

Benchmark B ist der belastbare Test des Research Agents; Benchmark A ist
die diagnosefaehige Teilmetrik. Ohne diese Trennung bestraft B den Agenten fuer
einen Datenfehler, und A belohnt ihn fuer eine Publikation, die nicht die
Studie ist.

---

## 9. Entscheidung

**NO-GO fuer Phase 5.** Drei Gruende, in dieser Reihenfolge:

1. **Unabhaengigkeit fehlt.** Die 44 Zellen sind blind zweitgelesen, aber nicht
   von einer unabhaengigen Instanz. 44/44 Uebereinstimmung belegt
   Reproduzierbarkeit, nicht Korrektheit.
2. **Stichprobe zu klein.** 11 Studien mit Gold, vier davon mit 54,5 % der
   Zellen. Ein Modellvergleich auf dieser Basis misst Publikationsgewohnheiten
   mit.
3. **Verknuepfungsqualitaet.** 4 von 23 Verknuepfungen sind unbrauchbar, 4
   eingeschraenkt; 6 Goldzellen beruhen auf Aggregat-/Plattformpublikationen.
   Fuer einen End-to-End-Test ist das ein Feature, fuer die Extraktionsmetrik
   ein Stoerfaktor - aber nur, wenn es getrennt ausgewiesen wird.

**GO fuer die externe Zweitpruefung.** Das Paket ist dafuer geeignet und
braucht keinen Modellaufruf.

**GO fuer die Pool-Erweiterung**, sobald der Netzlauf freigegeben ist.

### Freigabebedingungen fuer Phase 5

1. 44 Zellen von einem Pruefer ausserhalb dieser Instanz begutachtet,
   Dissense adjudiziert, Ergebnis in `adjudication.csv`.
2. Mindestens 30 A/B-verknuepfte Studien mit Gold **oder** eine dokumentierte
   Kappung, die die 10-%-Dominanzgrenze einhaelt.
3. Entscheidung ueber die 6 C-Goldzellen: ausschliessen oder als
   Benchmark-B-Faelle fuehren.
4. Neuer Freeze und erneute Obergrenzen-Simulation mit Variante A und B.

---

## 10. Dateien

`pagr02/baue_pruefpaket_v2.py` · `pagr02/pruefpaket_v2/` (blindes Paket) ·
`pagr02/pruefer2.py` · `pagr02/pruefer2.csv` · `pagr02/dissens.csv` ·
`pagr02/zweitpruefung.json` · `pagr02/zweitpruefung.md` ·
`pagr02/adjudiziere.py` · `pagr02/adjudication.csv` · `pagr02/adjudication.json` ·
`pagr02/pruefe_verknuepfung.py` · `pagr02/verknuepfung_roh.csv` ·
`pagr02/verknuepfung_bewertung.py` · `pagr02/verknuepfung.csv` ·
`pagr02/verknuepfung.json` · `pagr02/verknuepfung.md` ·
`pagr02/zusammensetzung.py` · `pagr02/zusammensetzung.json` ·
`pagr02/zusammensetzung.md` · `pagr02/tabellen_kontext.py` ·
`pagr02/kontext_nct.py` · `pagr02/zeige_roh.py` · `pagr02/zeige_gruppen.py` ·
`pagr02/erweitere_pool.py` (vorbereitet, nicht gestartet) ·
`pagr02/pagr02_freeze.py` · `pagr02/pagr02_manifest.json`

Unveraendert: `pagr01/`, `documents/`, `records_validation.jsonl`,
`solvability_audit.csv`, `freeze.json`, `extended_benchmark/`.

---

## 11. Empfehlung fuer den naechsten Schritt

**Externe Zweitpruefung von `pruefpaket_v2/pruefblatt_gold_blind.csv`.**

Begruendung: hoechster Hebel pro Aufwand. 44 Zellen, ein Pruefer, keine
Netz- und Modellkosten; das Ergebnis entscheidet, ob die 44 Goldzellen
tragfaehig sind, bevor weiteres Material erschlossen wird. Scheitert die
Pruefung, waere jede Pool-Erweiterung auf diesem Gold aufgebaut.

Danach, in dieser Reihenfolge: Netzlauf fuer 6 zusaetzliche CT.gov-Seiten
(vorbereitet, freigabepflichtig), dann neuer Freeze und Obergrenzen-Simulation.
Der Modelllauf bleibt bis dahin gesperrt.
