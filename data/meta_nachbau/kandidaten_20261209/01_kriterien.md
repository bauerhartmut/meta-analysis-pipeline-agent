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

## 5. Zweite Runde: nur arXiv-Primaerstudien (Phase 1c)

Entscheidung nach Abschnitt 4: Das Gate bleibt bei 100 %, aber der Suchraum
wird auf Metaanalysen verengt, deren Primaerstudien arXiv-Papiere sind.
`scripts/suche_arxiv_volltexte.py` hat deshalb die 397 arXiv-Treffer
nachgeladen und im Volltext geprueft (PDF, `pdftotext -layout`).

| Schritt | Ergebnis |
|---|---:|
| arXiv-Treffer mit Meta-/Review-Charakter | 258 |
| PDF mit lesbarem Textlayer | 256 |
| davon `k` im Fenster 4..12, `I^2` und Intervall gedruckt | **12** |
| davon mit arXiv-Referenzen `>= k` | 4 |

Die vier naechsten Kandidaten und ihr Verwurfgrund:

| arXiv-ID | k | Verwurf |
|---|---|---|
| `2605.04779` GenAI, Produktivitaet und Lernen | 10 (23 gesamt) | Primaerstudien aus ACM, Scopus, Web of Science, SSRN; nicht offen |
| `2205.05126` XAI-Nutzen | 9 Artikel / 44 Studien | Analyseeinheit sind 44 Studien, nicht 9; Primaertexte Zeitschriften |
| `2109.04661` Phishing-User-Studies | 82 | `k` ausserhalb des Fensters |
| `2403.08944` Language-based game theory | 4 | Review mit eigener LLM-Replikation; Effekte sind nicht in den Primaertexten gedruckt |

Damit faellt auch die arXiv-Runde aus: Die verfuegbaren Metaanalysen sind
gross, oder ihre Primaerstudien stammen aus Verlagen. Eine Metaanalyse auf
arXiv mit `k = 4..12`, **ausschliesslich** arXiv-Primaertexten und gedruckten
Einzelwerten gibt es im geprueften Fenster nicht.

## 6. Gewaehlter Kandidat und sein gemessener Zugang (Phase 1d)

Entscheidung: `2605.04779` *A meta-analysis of the effect of generative AI on
productivity and learning* (arXiv, Mai 2026). Read-only geprueft mit
`scripts/pruefe_2605_primaerzugang.py` (arXiv-Titelsuche je Primaerstudie).

**Gedruckte Referenz des Kandidaten**

| Outcome | Effekte | Studien | g | 95 %-KI | I^2 | tau^2 | Modell |
|---|---:|---:|---|---:|---:|---:|---|
| Produktivitaet | 16 | 14 | 0.33 | [0.09; 0.58] | 99 % | 0.22 | Random Effects (REML) |
| Lernen | - | 10 | 0.14 | [-0.18; 0.47] | - | - | Random Effects |

Die Einzelwerte stehen im **Forest Plot (Fig. 3)**, nicht in einer Tabelle.
Der Textlayer traegt dort nur die Studien-IDs (`P006_R001` ...), die Gewichte
und den Poolwert (`Hedges' g = 0.3315`); die Effektschätzer selbst sind
Grafikmarken ohne Text. Damit sind die Einzelwerte **nicht maschinell lesbar**
und G4 ist nicht erfuellt - weder als Tabelle noch als Text.

**Zugang der Primaerstudien**

| Gruppe | Studien | mit arXiv-Fassung | Anteil |
|---|---:|---:|---:|
| Produktivitaet | 14 | 6 | 43 % |
| Lernen | 10 | 1 | 10 % |

Offen (arXiv): Yeverechyahu 2409.08379, Paradis 2410.12944, Kazemitabaar
2302.07427, Nam 2307.08177, Becker 2507.09089, Xu 2510.10165. Nicht offen:
Weber (PACM HCI), Shihab (ICER), Piscitelli (ICETC), Cui (SSRN), Kosar,
Choi & Kim, Sun, Abdulla, Johnson, Yang, Suh, Fan, Tang.

**Damit ist der Kandidat kein vollstaendiger Nachbau.** Er traegt drei
Abstriche, alle gemessen:

1. G1: die Produktivitaetsanalyse hat 14 Studien, nicht 4..12. Der offene
   Teil hat 6 - das liegt im Fenster, ist aber eine Teilstichprobe.
2. G2: 6 von 14 (43 %) offen, nicht 100 %.
3. G4: Einzelwerte nur im Forest Plot, nicht in einer Tabelle.

Die Lernen-Analyse hat `k = 10` (im Fenster), aber nur **eine** offene
Primaerstudie - damit ist kein Pool moeglich.

**Folge fuer den Lauf:** Ohne gedruckte Einzelwerte gibt es keine
studienweise Vergleichsbasis. Ein Lauf auf den 6 offenen Studien koennte nur
einen eigenen Poolwert liefern, der mit `g = 0.33` aus 14 Studien nicht
vergleichbar ist - das waere eine neue Synthese, kein Nachbau.

Damit ist der Kandidat als Reproduktionsziel **nicht geeignet**, und die
Entscheidung "bester Kandidat mit dokumentierten Ausschluessen" traegt hier
nicht: es fehlt nicht nur der Zugang, sondern auch der Vergleichsmassstab.

## 7. Was das Gate oeffnen wuerde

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
