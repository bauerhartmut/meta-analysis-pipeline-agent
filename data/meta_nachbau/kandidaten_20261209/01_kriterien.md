# Phase 1: Kandidatensuche und Vorab-Pruefung (09.12.2026)

Ziel: eine offene Metaanalyse mit `k = 4..12`, deren Primaerstudien **zu 100 %**
als Volltext vorliegen und die fuer die Effektstaerken-Umrechnung noetigen
Zahlen (Mittelwert + SD + Arm-Fallzahlen, 2x2-Ereignisse oder `r` + `N`)
**gedruckt** enthalten.

Kein Modellaufruf. Alle Zahlen stammen aus den Rohantworten unter `rohdaten/`.

## 1. Die Gates

| Gate | Anforderung | Verwurf, sobald |
|---|---|---|
| G1 Korpus | `k = 4..12` Primaerstudien | k ausserhalb oder nicht gedruckt |
| G2 Zugang | 100 % der eingeschlossenen Studien als Volltext ueber arXiv / Europe PMC / PMC OA / Unpaywall | eine Studie nur als Abstract oder gar nicht |
| G3 Tabellen | das Volltext-XML traegt `<table-wrap>`, wenn die Studie Tabellen nennt | Tabellen fehlen im Roh-Ingest |
| G4 Reproduzierbarkeit | gepoolter Wert + KI + `I^2`/`tau^2` + Modelltyp + Tabelle je Studie | eines fehlt |
| G5 Gedruckte Eingangsdaten | die Umrechnungsparameter stehen im Primaertext, nicht nur in den Rohdaten der Autoren | eine Studie druckt sie nicht |

G5 ist die Lehre aus `2512.01431`: dort standen fuer S002 und S003 keine
Armzahlen im Text, und die Reproduktion blieb bei `k = 0` auf der g-Skala.

## 2. Suche

`scripts/suche_meta_kandidaten.py`: arXiv-API (cs.CL, cs.LG, cs.AI, cs.HC,
cs.SE, cs.IR, stat.ML) plus Europe PMC (`OPEN_ACCESS:Y`,
`PUB_TYPE:"Meta-Analysis"`), je 100 Treffer, sortiert nach Relevanz. Die
Studienzahl wird aus dem Abstract gelesen; nur 4..12 bleibt stehen.

| Quelle | Rohtreffer | Kandidaten mit k = 4..12 |
|---|---:|---:|
| arXiv (7 Kategorien) | 397 | 0 |
| Europe PMC | 100 | 6 |
| **Summe** | **497** | **6** |

Zusatzabfragen bei arXiv (`abs:"five studies" OR ...`, `abs:"studies" AND
cat:cs.CL`) brachten keine zusaetzlichen Kandidaten im Fenster: die Treffer
sind entweder alte Bekannte (`2306.15369`, `k = 5`, 2/5 offen) oder grosse
Uebersichten (`k = 20` und mehr).

## 3. Zugangspruefung (`scripts/pruefe_kandidaten_zugang.py`)

Europe PMC `fullTextXML` liefert fuer diese PMC-IDs **HTTP 500** (66 s,
HTML-Fehlerseite), der PMC-OA-Endpunkt **HTTP 404**. Der Volltext kommt
deshalb ueber NCBI `efetch` (JATS-XML, geprueft). Die offene Quote zaehlt
Referenzen mit PMID, deren Europe-PMC-Datensatz `isOpenAccess = Y` traegt.

| Kandidat | k | XML | `<table-wrap>` | PMIDs | offen (OA) | Quote |
|---|---:|---:|---:|---:|---:|---:|
| `PMC13747248` Skeletal Effects of Slow Maxillary Expansion | 7 | 198.963 | 7 | 49 | 8 | 16 % |
| `PMC13812393` Prediction models, Crohn's disease | 9 | 291.220 | 3 | 74 | 37 | 50 % |
| `PMC13753880` Efgartigimod, Myasthenia Gravis | 11 | 163.710 | 5 | 41 | 16 | 39 % |
| `PMC13793648` Anti-Mueller-Hormone, PCOS | 11 | 196.801 | 2 | 95 | 29 | 31 % |
| `PMC13811278` HIPEC, anastomotic leakage | 11 | 129.747 | 2 | 47 | 18 | 38 % |
| `PMC13747444` Dokha use in Arabian countries | 12 | 84.390 | 1 | 34 | 23 | 68 % |

Die Quote ist eine **Obergrenze**: sie zaehlt alle Referenzen, auch
Hintergrundzitate. Die eingeschlossene Studienliste ist kleiner, die Quote
damit eher zu hoch. Gate G2 verlangt 100 % der eingeschlossenen Studien.

## 4. Befund

**Kein Kandidat besteht Gate G2.** Der beste gemessene Wert ist 68 % auf der
Referenzliste, also deutlich unter 100 % auf der Studienliste. Fuenf der sechs
Kandidaten liegen unter 51 %.

Das ist kein Ausreisser dieser Suche: die Vorauswahl vom 27.11.2026
(`data/meta_nachbau/phase_c_kandidaten/phase_c_report.md`) hat 38 Kandidaten
geprueft und **keinen** ueber 70 % gemessen. Die bindende Grenze ist die
Verfuegbarkeit der Primaerliteratur, nicht die Wahl der Metaanalyse.

Damit endet Phase 1 ohne Auswahl. Phase 2 bis 4 (isolierter Lauf,
LLM-Extraktion, Audit) sind ohne Kandidaten nicht startbar; ein Lauf auf einem
Kandidaten, der G2 verletzt, waere genau der Fehler aus `2512.01431`.

## 5. Was das Gate oeffnen wuerde

Drei Wege, jeder mit anderem Preis:

1. **Nur arXiv-Primaerstudien zulassen.** Dann ist der Zugang von Bauart wegen
   100 %. Es braucht eine laengere Suche (Volltext statt Abstract, PDF-Prüfung)
   und eine Metaanalyse, die ihre Einzelwerte je Studie druckt.
2. **Zugang auf "Volltext vorhanden, auch Verlags-PDF" erweitern.** Dann
   steigt die Quote, aber die Roh-Ingest-Pruefung wird aufwaendiger und die
   Reproduzierbarkeit haengt am PDF-Textlayer.
3. **Quote senken (z. B. 80 %) und die fehlenden Studien als Ausschluss mit
   Grund ausweisen.** Dann ist der Nachbau kein vollstaendiger Nachbau der
   Metaanalyse mehr, sondern eine Teilstichprobe.

Empfehlung: Weg 1. Er ist der einzige, bei dem "100 % offen" ohne Ausnahme
gilt, und er passt zu unserer Faehigkeit, arXiv-PDFs deterministisch zu lesen.
