# META-REBUILD-01 — Schritt A: Netzabruf, Literaturverzeichnis, Studienidentität

**Fall:** Wu et al., Journal of Diabetes Investigation, DOI `10.1111/jdi.12876`,
PMC `PMC6400156`.
**Stand:** 2026-11-27. **Modus:** genau zwei HTTP-Anfragen, kein Modellaufruf,
keine Änderung an Benchmark, Goldwerten oder bestehenden Piloten.
**Freigabe:** „Schritt A ist freigegeben" — ausschließlich die beiden
vorgesehenen Anfragen.

## 1. Der Abruf

Ausgeführt mit `python scripts/audit_meta_nachbau_phase0.py --netz --sichern
--suffix _schrittA`. Der Namenszusatz `_schrittA` sorgt dafür, dass die
Phase-0-Tabellen unverändert bleiben und der Netz-Lauf eigene Dateien schreibt.

| # | Anfrage | Ergebnis |
|---:|---|---|
| 1 | `GET https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=DOI:"10.1111/jdi.12876"&format=json&resultType=core&pageSize=1` | HTTP 200; OA = Y, in PMC = Y, PMCID `PMC6400156`, PMID `29923322`, Lizenz `cc by-nc` |
| 2 | `GET https://www.ebi.ac.uk/europepmc/webservices/rest/PMC6400156/fullTextXML` | HTTP 200, **96.183 Bytes**, Wurzelelement `article`, sha256 `50bfafc2909961beaacfab8d4eab782dbc4690552eeb5a30cf4c6507191e6ec2` |

Ablage: `quellen/PMC6400156.xml` (gitignoriert, bleibt lokal).
Keine weiteren Anfragen, kein Crossref-Aufruf, keine Verlagsseite, keine
Paywall, keine Umgehung. `--netz` hat die zehn Primärstudien **nicht** berührt:
deren DOI-Felder waren zu diesem Zeitpunkt leer, das Skript hat für sie keine
Anfrage gestellt.

Zwei Anfragen waren ausreichend; die eingebaute Wiederholungslogik wurde nicht
ausgelöst.

## 2. Was der Artikel ist — und wo die Auftragsangaben abweichen

Der abgerufene Artikel ist:

> Wu B, Zheng H, Gu J, Guo Y, Liu Y, Wang Y, Chen F, Yang A, Wang J, Wang H,
> Liu Y, Wang D. *Effects of sodium–glucose cotransporter 2 inhibitors in
> addition to insulin therapy on cardiovascular risk factors in type 2 diabetes
> patients: A meta-analysis of randomized controlled trials.*
> J Diabetes Investig. DOI 10.1111/jdi.12876. PMID 29923322.

Abweichungen und Präzisierungen gegenüber dem Eingangsmanifest
(`studien.json`):

1. **Titel war unvollständig.** Das Manifest führte den Titel ohne den Zusatz
   „: A meta-analysis of randomized controlled trials". Kein Fehler in der
   Sache, aber der Titel im Manifest ist damit kein wörtliches Zitat.
2. **Jahr 2019 ist das Heftjahr, nicht das XML-Datum.** Das XML trägt
   `pub-date` 2018 (Online-first), Band 10, Heft 2, erste Seite 446. Die
   Zitation „2019" ist für das Heft korrekt; die Endseite steht nicht im XML
   und wurde nicht ergänzt.
3. **Das Manifest nennt keinen PMID.** Der PMID ist `29923322` (Europe PMC);
   die Nachbarfelder sind jetzt belegt statt leer.

## 3. Literaturverzeichnis

32 Referenzen; 31 mit DOI, 11 mit PMCID. Vollständig extrahiert nach
`schritt_a_referenzen.json` (strukturiert) und `schritt_a_referenzen.md`
(lesbar), erzeugt von `scripts/extrahiere_wu2019_referenzen.py`.

Aufbau:

| Referenzen | Rolle |
|---|---|
| 1–10 | Hintergrund (SGLT2-Biologie, kardiovaskuläre Studien, Leitlinien) |
| 11–13 | Methodik (PRISMA, Cochrane-Risiko-für-Verzerrung, Higgins I²) |
| **14–23** | **die zehn eingeschlossenen Primärstudien** |
| 24–32 | Diskussion (Diabetesprävalenz, Harnsäure, Blutdruckmechanismen) |

Bemerkenswert: Referenz 20 (Ishihara) ist im Literaturverzeichnis mit dem
Titel der IOLITE-Studie geführt, und Referenz 18 (Inagaki) trägt denselben
Trial-Namen. Details im Verknüpfungs-Audit.

## 4. Studienidentität: 10 von 10

Die Kürzel in Tabelle 1 sind mit hochgestellten Referenznummern versehen
(`JPW 200914`, `JPW 201415`, …). Damit ist jede der zehn Studien eindeutig
einer Publikation zuzuordnen — mit DOI, PMID und, soweit vorhanden, PMCID.

| Kürzel | Publikation | DOI | PMID | PMCID |
|---|---|---|---|---|
| JPW 2009 | Wilding, Diabetes Care 2009;32:1656–1662 | 10.2337/dc09-0517 | 19528367 | PMC2732143 |
| JPW 2014 | Wilding, Diabetes Obes Metab 2014;16:124–136 | 10.1111/dom.12187 | 23911013 | — |
| JR 2014 | Rosenstock, Diabetes Care 2014;37:1815–1823 | 10.2337/dc13-3055 | 24929430 | — |
| JR 2015 | Rosenstock, Diabetes Obes Metab 2015;17:936–948 | 10.1111/dom.12503 | 26040302 | PMC5034797 |
| BN 2015 | Neal, Diabetes Care 2015;38:403–411 | 10.2337/dc14-1237 | 25468945 | — |
| NI 2016 | Inagaki, Cardiovasc Diabetol 2016;15:89 | 10.1186/s12933-016-0407-4 | 27316668 | PMC4912792 |
| HI 2016 | Ishihara, Diabetes Obes Metab 2016;18:1207–1226 | 10.1111/dom.12745 | 27436788 | PMC5484364 |
| EA 2016 | Araki, Diabetes Obes Metab 2017;19:562–570 | 10.1111/dom.12853 | 27987240 | — |
| KS 2016 | Suzuki, J Clin Med Res 2016;8:805–814 | 10.14740/jocmr2741w | 27738482 | PMC5047019 |
| YT 2017 | Terauchi, Diabetes Obes Metab 2017;19:1397–1407 | 10.1111/dom.12957 | 28371205 | PMC5637911 |

Maschinell geprüft (`scripts/pruefe_wu2019_verknuepfung.py`, Exit 0):
Referenznummer vorhanden, DOI/PMID/PMCID zeichengenau identisch mit der
jeweiligen Referenz, Tabellenmarke vorhanden. 10/10 bestanden, keine
Abweichung. Tabelle: `study_linkage_schrittA.csv`, strukturiert:
`studien_v2.json` (die Phase-0-Datei `studien.json` bleibt unverändert).

NCT-IDs: **keine**. Der Artikel nennt an keiner Stelle eine NCT-Nummer
(0 Treffer für `NCT[0-9]+`). Es wurde nichts recherchiert, was nicht im
Artikel steht.

## 5. Stimmen die genannten Referenzergebnisse und die Zahl der RCTs?

**Ja, vollständig.** Jeder der sechs Werte steht wörtlich im Artikel, mit
denselben Konfidenzintervallen. Zusätzlich bestätigt: **k = 10, n = 5.159**.

| Outcome | Auftragsangabe | Artikel | Befund |
|---|---|---|---|
| HbA1c | −0,49 Prozentpunkte | −0,49 % (95 % CI −0,71 bis −0,28; I² = 92 %) | bestätigt |
| Nüchternblutzucker | −1,1 mmol/L | −1,10 mmol/L (95 % CI −1,69 bis −0,51; I² = 84 %) | bestätigt |
| Systolischer Blutdruck | −3,17 mmHg | −3,17 mmHg (95 % CI −4,53 bis −1,80; I² = 0 %) | bestätigt |
| Körpergewicht | −2,13 kg | −2,13 kg (95 % CI −2,66 bis −1,60; I² = 83 %) | bestätigt |
| Hypoglykämie | RR 1,09 | RR 1,09 (95 % CI 1,02 bis 1,17) | bestätigt |
| Genitalinfektionen | RR 5,25 | RR 5,25 (95 % CI 3,55 bis 7,74) | bestätigt |

Belegstellen wörtlich: „A total of 10 randomized controlled trials
(n = 5,159) were eligible." — damit sind k und N aus dem Abstract belegt, nicht
aus einer Sekundärquelle.

Der Artikel berichtet über die sechs genannten Werte hinaus: diastolischer
Blutdruck −1,60 mmHg, postprandialer Blutzucker −3,63 mmol/L, tägliche
Insulindosis −5,42 IU/Tag, Harnsäure −26,16 µmol/L, Harnwegsinfektionen
RR 1,29. Der Nachbau hat damit **neun** potenzielle Zielgrößen, nicht sechs.

Der Recherchefluss bestätigt die Zahl der eingeschlossenen Studien: nach
Dublettenbereinigung 676 Treffer, 21 Volltexte geprüft, 11 ausgeschlossen,
**10 eingeschlossen**, publiziert zwischen 2009 und 2017.

Einschränkung, die bleiben muss: Ein `I² = 0 %` bei gleichzeitig
`I² = 92 %` für HbA1c im selben Datensatz ist ein Hinweis auf sehr
unterschiedliche Studienbesätze je Endpunkt — belegen lässt sich das nur über
die Forest-Plots (Abbildungen 1–8), deren Zahlen im XML nicht enthalten sind.
Die Zahl der Studien je Endpunkt ist im Text **nicht** angegeben.

## 6. Der Verknüpfungs-Audit in einem Absatz

Vollständig in `verknuepfungs_audit.md`. Kurzfassung: JPW 2009/2014 und
JR 2014/2015 sind **keine** Doppelzählungen — unterschiedliche Laufzeiten,
Dosisarme und Baseline-Werte belegen vier getrennte Trias. Der eigentliche
Doppelzählungsverdacht liegt woanders: **NI 2016 (Inagaki) und HI 2016
(Ishihara)** tragen beide den Trial-Namen **IOLITE**, haben beide 16 Wochen
Laufzeit und praktisch identische Titel. Zusätzlich nennt Tabelle 1 für
NI 2016 die Substanz „Canagliflozin", während die zitierte Referenz 18 eine
Ipragliflozin-Arbeit ist. Wenn beide dieselbe Kohorte beschreiben, beruht die
Meta-Analyse auf **neun** unabhängigen Kohorten statt zehn.

Zweiter, unabhängiger Mechanismus: Bei sechs der zehn Studien stehen mehrere
Dosisarme gegen **eine** Kontrollzeile (bei KS 2016 sogar zwei
Interventionszeilen studienintern). Wie die Autoren das behandelt haben, steht
nicht im Text.

## 7. Volltextlage — die Entscheidungsgrundlage für Schritt B

| Kennung | Anzahl |
|---|---:|
| DOI vorhanden | 10/10 |
| PMID vorhanden | 10/10 |
| **PMCID vorhanden** | **6/10** |
| ohne PMCID | 4/10 (JPW 2014, JR 2014, BN 2015, EA 2016) |
| Volltextzugriff verifiziert | **0/10** |

Wichtig: Eine PMCID ist kein Zugriffsbeleg. Im 93-DOI-Prototyp des Repositors
hatten 22 von 93 DOIs eine PMCID, aber keine abrufbare OA-XML. Mit anderen
Worten: Von den sechs PMC-Kandidaten werden voraussichtlich nicht alle sechs
tatsächlich abrufbar sein, und die vier ohne PMCID brauchen einen
Repositorien- oder Bibliotheksweg.

Das trifft genau die Vorbedingung aus dem Auftrag: „Falls vier der zehn
Primärstudien nicht legal als Volltext verfügbar sind, sollten wir lieber einen
anderen Kandidaten suchen." Die Zahl vier ist hier bereits durch die fehlenden
PMCIDs erreicht — ob sie sich durch Repositorienkopien verringert, ist offen.
**Entschieden wird das erst nach Schritt B**, nicht vorher.

## 8. Was in diesem Schritt nicht passiert ist

- Keine Primärvolltexte heruntergeladen.
- Keine NCT-Recherche (nicht im Artikel, also nicht recherchiert).
- Keine Modellaufrufe.
- Keine Änderung an `public_benchmark/`, Yun-Benchmark, Goldwerten oder den
  Piloten `pilot_cbti` / `pilot_dcbti`.
- Keine Überschreibung der Phase-0-Artefakte: `source_inventory.csv`,
  `study_linkage.csv`, `fulltext_availability.csv`,
  `extractability_audit.csv`, `phase0_report.md`, `studien.json` sind
  unverändert; der Netz-Lauf schreibt `*_schrittA.csv` und
  `audit_schrittA.json`.
- `meta_analysis_methodology.md` wurde **nicht** ergänzt. Die Methodikfelder
  (Random-Effects-Schätzer, Software, Armbehandlung, Effektskala) sind jetzt
  zwar im Text auffindbar, gehören aber in einen eigenen, protokollierten
  Schritt — sonst vermischen sich Quellenprüfung und Methodikrekonstruktion.

## 9. Gate-Status

| Gate | Voraussetzung | Stand |
|---|---|---|
| **G0** | 10/10 Primärstudien identifiziert und verifiziert zugreifbar | **nicht bestanden**: Identität 10/10, Zugriff 0/10, Kohortenfrage bei 2/10 offen |
| G1–G5 | — | gesperrt |

## 10. Stopppunkt

Hier endet Schritt A wie vereinbart. Kein Volltextabruf der zehn Studien, keine
Extrahierbarkeitsprüfung, keine Methodikrekonstruktion, bevor die identifizierten
Studien und der Verknüpfungs-Audit geprüft sind.
