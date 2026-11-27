# Phase C — Kandidatenvorauswahl und OA-Zugangsprüfung

**Auftrag:** Nach dem Scheitern von META-REBUILD-01 (Wu et al. 2019, 6/10
automatisiert) einen neuen Kandidaten systematisch suchen, mehrere Kandidaten
vergleichen und die vollständige Zugangsprüfung nur für den aussichtsreichsten
durchführen.
**Stand:** 2026-11-27. **Werkzeuge:** `scripts/audit_meta_nachbau_phase_c.py`,
`scripts/pruefe_iolite_identitaet.py`.
**Grenzen eingehalten:** keine Ergebnisextraktion, keine Statistik, keine
Modellaufrufe, keine Paywall-Umgehung, kein Konto, keine Anmeldung. Phase 0,
Phase A und Phase B sind unverändert (per `git status` geprüft); alle neuen
Dateien liegen in `data/meta_nachbau/phase_c_kandidaten/`.

## 0 Kurzfassung

| Frage | Antwort |
|---|---|
| Kandidaten geprüft | **38** (24 allgemein, 14 Digital Health) |
| Kandidaten mit erfüllten Gates | **0** |
| Beste gemessene OA-Quote (Metadaten) | **70 %** (hollands2016, 14/20) |
| Beste gemessene OA-Quote (echter Abruf) | **65 %** (13/20, derselbe Fall) |
| 90-%-Anforderung erreicht | **nein**, in keinem geprüften Fall |
| Wu 2019 zum Vergleich | 60 % automatisiert, 80 % dokumentiert (8/10) |
| IOLITE-Doppelzählung | **ausgeschlossen** (zwei verschiedene Studien) |
| Empfehlung | **Kriterium korrigieren, nicht Kandidat wechseln** |

Der Kandidatenwechsel löst das Problem nicht: In der geprüften Stichprobe ist
der Volltextzugang **nicht besser** als beim bisherigen Fall, sondern eher
schlechter. Die bindende Grenze ist die Verfügbarkeit der Primärliteratur,
nicht die Wahl der Metaanalyse.

## 1 Suchstrategie

Zwei bewusst getrennte Stufen, damit keine Netzabrufe an untauglichen
Kandidaten verbrannt werden.

**Stufe 1a — billige Vorauswahl (Metadaten).** Europe PMC, Query:
`TITLE:"meta-analysis" AND PUB_TYPE:"Meta-Analysis" AND OPEN_ACCESS:Y AND
SRC:MED AND ABSTRACT:"randomized controlled trial(s)"`, Fenster 2015–2024,
sortiert nach Zitierungen, 200 Treffer, lokal gefiltert (kein Abstract,
Review-Typen wie Netzwerk-Metaanalyse, Umbrella, Diagnostik, Prävalenz, sowie
zurückgezogene Arbeiten ausgeschlossen).

**Stufe 1b — Studienzahl und OA-Quote je Kandidat.** Aus dem OA-Volltext des
Kandidaten werden die zitierten Arbeiten aufgelöst (Europe-PMC-Referenz-
endpunkt, Fallback JATS-Referenzliste) und in Blöcken à 40 gegen
`PUB_TYPE:"Randomized Controlled Trial"` geprüft. Ergebnis: Zahl der zitierten
RCTs und wie viele davon eine PMCID haben.

> **Methodische Einschränkung, offen benannt.** Die Referenzliste enthält auch
> Hintergrundzitate und gelegentlich Studienprotokolle. Die Zahl der „erkannten
> RCTs" ist deshalb eine **Obergrenze** der eingeschlossenen Studien; die
> OA-Quote ist entsprechend eher zu niedrig. Bei hollands2016 (20 erkannte RCTs
> gegen 18 berichtete) ist die Abweichung klein.

**Stufe 2 — vollständige Zugangsprüfung** wie Phase B (Europe PMC core,
Volltextabruf mit Signatur- und Strukturprüfung, Supplement-ZIP, OpenAlex,
Semantic Scholar als dritte Meinung, PDF-Fallback), aber nur für den
bestplatzierten Kandidaten.

Harte Gates aus der Freigabe: 10–20 Studien, ≥ 90 % automatisiert zugängliche
Volltexte, ≥ 3 Endpunkte mit Konfidenzintervall, ≥ 90 % der Zitate mit
DOI/PMID, keine Netzwerk-Metaanalyse.

## 2 Ergebnis der Vorauswahl

Vollständige Tabellen: `phase_c_vorauswahl.csv` (24 Kandidaten) und
`phase_c_vorauswahl_digital.csv` (14 Kandidaten). Auszug der Spitzenplätze:

| Rang | Kandidat | k | RCTs | mit PMCID | OA-Quote | Endpunkte | Gates |
|---:|---|---:|---:|---:|---:|---:|---|
| 1 | hollands2016-26979548 | 18 | 20 | 14 | **70 %** | 3 | Studienzahl ja, OA nein |
| 2 | shen2018-30201790 | 10 | 10 | 7 | 70 % | 1 | OA nein, Endpunkte nein |
| 3 | sherifali2018-29970358 (digital) | 13 | 13 | 8 | 62 % | 5 | Studienzahl ja, OA nein |
| 4 | leng2020-32902388 (digital) | 19 | 19 | 10 | 53 % | 5 | **zurückgezogen** |
| 5 | cui2016-27861583 (digital) | 13 | 16 | 7 | 44 % | 4 | OA nein |
| 6 | joyce2018-29903782 | 11 | 13 | 3 | 23 % | 1 | OA nein |
| 7 | machado2015-25828856 | 13 | 14 | 3 | 21 % | 3 | OA nein |

Verteilung über alle 38 geprüften Kandidaten: Median rund 30 %, Spannweite
0–70 %. Kein einziger Kandidat erreicht 90 %, keiner erreicht 80 %.

Zwei Beobachtungen, die für die Bewertung wichtig sind:

1. **Digital Health hilft nicht.** Die Erwartung war, dass dort mehr Trials in
   OA-Journalen erscheinen. Gemessen: 21–62 %, also derselbe Bereich.
2. **Ein Treffer war zurückgezogen** (`leng2020`, Titel beginnt mit
   „Retracted:"). Der Retraktionsfilter wurde daraufhin fest eingebaut; er
   greift erst ab dem nächsten Suchlauf, der Treffer ist hier dokumentiert.

## 3 Vollprüfung des besten Kandidaten

**hollands2016-26979548** — „The impact of communicating genetic risks of
disease on risk-reducing health behaviour: systematic review with
meta-analysis", BMJ 2016, DOI `10.1136/bmj.i1102`, PMC `PMC4793156`, Lizenz
CC BY, 370 Zitierungen, Supplement vorhanden.

| Kennzahl | Wert |
|---|---:|
| erkannte Primärstudien | 20 |
| **Volltext automatisiert abrufbar** | **13/20 = 65 %** |
| davon mit Tabellen | 12 |
| Supplemente automatisiert | 1 |
| nicht abrufbar | 7 |

**Fehlende Studien und Grund**

| Studie | PMCID | Grund |
|---|---|---|
| Chao 2008 | PMC2483341 | Europe PMC HTTP 500; NCBI efetch liefert nur Abstract |
| Komiya 2006 | — | kein PMCID, nicht OA |
| Lerman 1997 | — | kein PMCID, nicht OA |
| Marteau 2004 | — | kein PMCID, nicht OA |
| McBride 2002 | — | kein PMCID, nicht OA, keine DOI im Zitat |
| Audrain 1997 | — | kein PMCID; ScienceDirect-PDF HTTP 403 |
| Hietaranta-Luoma 2014 | — | kein PMCID; OpenAlex meldet „gold", liefert aber keine URL |

**Wichtige Korrektur im laufenden Verfahren.** Der erste Durchlauf meldete
9/20. Vier der elf Fehlschläge waren **HTTP 500 des Europe-PMC-XML-Endpunkts**,
obwohl die Arbeiten in PMC liegen — ein Abruffehler, keine Paywall. Nach
Einbau eines zweiten legalen XML-Wegs (NCBI E-utilities, `db=pmc`) stieg der
Wert auf 13/20. Der Fehler ist hier dokumentiert, weil er die Zahl verändert
hat; das Kriterium wurde nicht gelockert, sondern korrekt angewendet.

Damit ist auch eine methodische Lehre belegt: **eine vorhandene PMCID ist
kein Zugangsnachweis.** Die Metadaten-Schätzung (14/20 = 70 %) lag über dem
tatsächlich abgerufenen Wert (13/20 = 65 %).

## 4 Der zentrale Befund: die 90-%-Hürde ist nicht erreichbar

Die Anforderung „mindestens 90 % automatisiert zugängliche Volltexte" setzt
voraus, dass die Primärstudien einer Metaanalyse überwiegend in OA-Journalen
erschienen sind. Für Metaanalysen über 10–20 MEDLINE-registrierte RCTs ist das
die Ausnahme, nicht die Regel:

| Fall | automatisiert | dokumentiert |
|---|---:|---:|
| Wu 2019 (bisheriger Kandidat) | 6/10 = 60 % | 8/10 = 80 % |
| hollands2016 (bester neuer Kandidat) | 13/20 = 65 % | ca. 14/20 = 70 % |

Der Wechsel bringt also **keinen** Zugangsgewinn. Zusätzlich ist hollands2016
fachlich schwächer als Ziel für eine Reproduktion: Die 18 Trials verteilen
sich auf vier verschiedene Verhaltensbereiche (Rauchen, Ernährung, Bewegung,
Teilnahme an Screening), es gibt also **keinen gemeinsamen Endpunkt über alle
Studien** — genau das Kriterium „Endpunkte ausreichend gemeinsam", das die
Freigabe verlangt.

## 5 IOLITE: Doppelzählung ausgeschlossen (offline geklärt)

Die in Phase B offen gebliebene Frage ist mit den beiden lokal gespeicherten
Volltexten entschieden — ohne Netzzugriff, ohne Ergebnisextraktion. Details in
`rebuild01_iolite_pruefung.md`.

| Merkmal | NI 2016 | HI 2016 |
|---|---|---|
| DOI | 10.1186/s12933-016-0407-4 | 10.1111/dom.12745 |
| Erstautor | Inagaki N | Ishihara H |
| dominierender Wirkstoff | **Canagliflozin** (86 Nennungen, 0 × Ipragliflozin) | **Ipragliflozin** (84 Nennungen) |
| Arme | Placebo n = 70, Canagliflozin 100 mg n = 76 | Placebo n = 87, Ipragliflozin n = 175 |
| Register | keine Nummer im Text | NCT02175784 |
| „IOLITE" im Text | 0 × | 2 × |
| Textüberlappung (8-Wort-Shingles) | Jaccard 0,007 | — |

**Befund: zwei verschiedene Studien, keine Doppelzählung.**

Daraus folgt eine Korrektur an unserem eigenen Schritt A: In
`studien_v2.json` trägt NI 2016 den Titel der Ipragliflozin-IOLITE-Studie,
obwohl DOI und PMID auf die Canagliflozin-Studie zeigen. Die **Titelzuordnung
ist falsch**, nicht die Zuordnung der Studie. Die in Schritt A als Widerspruch
markierte Zelle in Tabelle 1 von Wu et al. („Canagliflozin 100 mg") ist damit
**korrekt** — der Widerspruch war ein Artefakt unserer eigenen Dokumentation.

`studien_v2.json` bleibt als Phase-A-Artefakt unverändert; die Korrektur ist
hier festgehalten und bei einer späteren Konsolidierung nachzuziehen.

## 6 Die drei offenen Kritikpunkte aus der Freigabe

**Bibliothekszugang (BN 2015, EA 2016).** Nicht prüfbar: Für einen Zugang über
TU Darmstadt, EZproxy oder Fernleihe wären institutionelle Zugangsdaten
nötig; die Umgebung enthält keine, und es wurde kein Konto benutzt. Der Punkt
ist damit **offen, aber nicht entscheidungserheblich**: Die Regel greift
bereits bei 6/10 automatisiert, unabhängig davon, ob zwei weitere Studien per
Bibliothek beschaffbar wären. Falls der Fall später doch verwendet wird, ist
die Bibliotheksrecherche ein manueller Schritt mit Nachweis (Signatur,
Ausleihdatum).

**Vollständigkeit der Supplemente.** Die vier automatisch geladenen
Supplement-ZIPs aus Phase B wurden **nicht inhaltlich** geprüft (welche
Tabellen, welche Zahlen). Das war in Phase B nicht beauftragt und gehört zur
Extraktion. Es bleibt ein offener Prüfpunkt, falls der Fall weiterverwendet
wird — insbesondere bei den beiden `.doc`-Altformaten (JPW 2009, YT 2017).

**Archivierung von JPW 2014 und JR 2014.** Nicht erfolgt. Beide sind nur im
Browser frei lesbar; ein Skriptabruf scheitert an Bot-Schutz (HTTP 403), und
ein automatisiertes Herunterladen über den Browser hätte eine manuelle
Interaktion im laufenden Betrieb erfordert. Da der Kandidat verworfen wird,
wurden sie nicht archiviert. **Falls der Fall doch weiterverwendet wird:**
beide Dateien manuell speichern, SHA-256 bilden und in `phase_b_zugang.json`
nachtragen — sonst ist die Reproduzierbarkeit dieser zwei Studien nicht belegt.

## 7 Regelanwendung und Empfehlung

Die Entscheidungsregel der Freigabe, angewendet auf die geprüfte Stichprobe:

- Kein Kandidat erreicht 90 % automatisiert, keiner erreicht 80 %.
- Der beste gemessene Kandidat liegt bei 65 % automatisiert und 70 %
  dokumentiert — **unter** dem bisherigen Fall (80 % dokumentiert).
- Zusätzlich fehlt hollands2016 der gemeinsame Endpunkt über alle Studien.

**Empfehlung: den Kandidaten nicht auf Zugangsgründen wechseln, sondern das
Kriterium korrigieren.** Der Wechsel wäre eine Verschlechterung, die als
Verbesserung deklariert würde — genau der Fall, den die Freigabe ausschließen
wollte („Ein Kandidat darf nicht allein deshalb gewinnen, weil seine Volltexte
leicht zugänglich sind").

Konkret vorgeschlagenes Kriterium, dreistufig statt binär:

| Stufe | Definition | Nachweis |
|---|---|---|
| A | automatisierter Volltextabruf (XML/PDF) | Datei + SHA-256 + Strukturprüfung |
| B | frei lesbar, aber ohne Automat | dokumentierte Browser-Prüfung + Datei + SHA-256 |
| C | nur über Kauf, Bibliothek, Fernleihe | nicht als Zugang gezählt |

Anforderung: **mindestens 8 von 10 in A+B, davon mindestens 6 in A**, plus
gemeinsamer Endpunkt über alle Studien. Unter dieser Regel erfüllt Wu 2019 das
Kriterium (6 A + 2 B = 8), hollands2016 nicht (13 A von 20 = 65 %).

Wenn die 90-%-Hürde politisch bestehen bleibt, ist die einzige erfolgversprechende
Richtung eine **domainenspezifische Suche** in Literatur, die vollständig in
OA-Journalen erscheint (JMIR, PLOS, BMC) bei k ≈ 10. Auch dort lag der
gemessene Bestwert aber bei 62 % — die Hürde würde also voraussichtlich
weiterhin verfehlt, nur mit anderer fachlicher Frage.

**Zwei Erfolgskennzahlen bleiben getrennt zu führen:** Die *Extraktionsqualität*
(wie gut werden Studienwerte aus Volltexten gewonnen) ist mit 65–80 % Zugang
messbar; die *Reproduktionsqualität* (stimmen gepoolte Effekte, KI und I²)
setzt vollständigen Zugang voraus und ist mit den geprüften Kandidaten nicht
sauber messbar.

## 8 Artefakte

| Datei | Inhalt |
|---|---|
| `scripts/audit_meta_nachbau_phase_c.py` | Suche, Vorauswahl, Vollprüfung; `--stufe`, `--domaene`, `--anzahl`, `--slug`, `--ohne-download` |
| `scripts/pruefe_iolite_identitaet.py` | Offline-Identitätsprüfung NI/HI |
| `phase_c_suche.json` | Rohbefund und Filterstufen der Suche |
| `phase_c_kandidaten.json` | alle geprüften Kandidaten mit Studienlisten |
| `phase_c_vorauswahl.csv` / `.md` | Vergleichstabelle (allgemein) |
| `phase_c_vorauswahl_digital.csv` / `.md` | Vergleichstabelle (Digital Health) |
| `vollpruefung_hollands2016-26979548/phase_c_zugang.csv` / `.json` | acht Pflichtfelder je Primärstudie, Pfade, SHA-256 |
| `rebuild01_iolite_pruefung.json` / `.md` | IOLITE-Befund mit Prüfsummen der beiden Quellen |

Heruntergeladene Volltexte und der Such-Cache sind gitignoriert
(`sr_cache/`, `vollpruefung_*/quellen/`, `vollpruefung_*/volltexte/*`); die
Prüfprotokolle mit den SHA-256-Summen sind versioniert.

Gemessene Netzanfragen: 84 (erste Vollprüfung), 53 (zweite Vollprüfung nach
dem efetch-Einbau). Die Suchläufe selbst sind über die Protokolle
nachvollziehbar.

## 9 Stopppunkt

Phase C endet hier. Keine Ergebnisextraktion, keine Statistik, keine
Modellaufrufe, keine Freigabe der nächsten Stufe.

**Nächster Schritt (zur Entscheidung):** Kriterium dreistufig fassen und Wu
2019 als Fall behalten (dann Phase B mit 8/10 dokumentiertem Zugang
abschließen), **oder** die 90-%-Hürde beibehalten und die Suche auf
OA-Trial-Literatur ausweiten (Risiko: kein Kandidat, kleinere fachliche
Frage). Die erste Variante ist nach der Datenlage die belastbarere.
