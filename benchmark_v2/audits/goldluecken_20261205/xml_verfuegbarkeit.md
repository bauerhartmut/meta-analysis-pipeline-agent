# Teil C — JATS-XML-Verfuegbarkeit der Benchmark-Studien

Snapshot `2026-12-05_2134`: 25 Studien mit PMCID, davon 19 mit Records im v7/v8-Arm.
Quellen: Europe PMC REST (`search`, `fullTextXML`) und PMC-OA-Service. Read-only, keine Modellaufrufe.

Fuer die beiden Prompt-Arme zaehlen die 19 Studien mit v8-Records; 73 der 95 v8-Records liegen in einer Studie mit abrufbarem XML.

## Klassen

| Klasse | Studien | Bedeutung |
| --- | ---: | --- |
| `xml_mit_tabellen` | 18 | Volltext-XML abrufbar, enthaelt `<table-wrap>` |
| `xml_ohne_tabellen` | 0 | Volltext-XML abrufbar, ohne Tabellen |
| `nur_abstract` | 0 | in Europe PMC gefuehrt, kein Volltext-XML |
| `nur_pdf` | 7 | PDF vorhanden, kein Volltext-XML |
| `kein_zugang` | 0 | weder XML noch PDF |

## Je Studie

| PMCID | Records (v8) | Klasse | XML-Status | table-wrap | OA | hasPDF | NCBI-OA |
| --- | ---: | --- | ---: | ---: | --- | --- | --- |
| `PMC10097606` | 3 (1) | xml_mit_tabellen | 200 | 13 | Y | Y | 404 |
| `PMC10653654` | 1 (0) | nur_pdf | 500 | 0 | N | Y | 404 |
| `PMC10752368` | 2 (2) | nur_pdf | 500 | 0 | N | Y | 404 |
| `PMC10827276` | 15 (0) | xml_mit_tabellen | 200 | 12 | Y | Y | 404 |
| `PMC11380641` | 1 (0) | xml_mit_tabellen | 200 | 10 | Y | Y | 404 |
| `PMC12455392` | 7 (2) | xml_mit_tabellen | 200 | 6 | Y | Y | 404 |
| `PMC12622771` | 1 (1) | nur_pdf | 500 | 0 | N | Y | 404 |
| `PMC12676363` | 2 (0) | xml_mit_tabellen | 200 | 4 | Y | N | 404 |
| `PMC3543828` | 3 (2) | nur_pdf | 500 | 0 | N | Y | 404 |
| `PMC3606881` | 1 (1) | nur_pdf | 500 | 0 | N | Y | 404 |
| `PMC4300953` | 15 (14) | nur_pdf | 500 | 0 | N | Y | 404 |
| `PMC4322191` | 6 (4) | xml_mit_tabellen | 200 | 6 | Y | Y | 404 |
| `PMC5113250` | 23 (10) | xml_mit_tabellen | 200 | 8 | Y | Y | 404 |
| `PMC5433345` | 26 (16) | xml_mit_tabellen | 200 | 6 | Y | Y | 404 |
| `PMC6133042` | 21 (21) | xml_mit_tabellen | 200 | 6 | Y | N | 404 |
| `PMC6242015` | 1 (1) | xml_mit_tabellen | 200 | 4 | Y | Y | 404 |
| `PMC6324503` | 1 (1) | xml_mit_tabellen | 200 | 6 | Y | N | 404 |
| `PMC6585712` | 28 (11) | xml_mit_tabellen | 200 | 4 | Y | Y | 404 |
| `PMC6611587` | 2 (1) | xml_mit_tabellen | 200 | 8 | Y | Y | 404 |
| `PMC6888880` | 3 (0) | xml_mit_tabellen | 200 | 79 | Y | Y | 404 |
| `PMC7473960` | 1 (1) | xml_mit_tabellen | 200 | 11 | Y | Y | 404 |
| `PMC8186294` | 2 (2) | nur_pdf | 500 | 0 | N | Y | 404 |
| `PMC8547103` | 1 (0) | xml_mit_tabellen | 200 | 8 | Y | Y | 404 |
| `PMC9237801` | 1 (1) | xml_mit_tabellen | 200 | 6 | Y | N | 404 |
| `PMC9617838` | 42 (3) | xml_mit_tabellen | 200 | 4 | Y | Y | 404 |

## Grenzen

- HTTP 200 auf `fullTextXML` belegt abrufbaren JATS-Volltext, nicht die
  Vollstaendigkeit oder korrekte Auszeichnung der Tabellen.
- `<table-wrap>` zaehlt Tabellenobjekte; Supplement-Tabellen fehlen haeufig.
- `nur_abstract` heisst: Europe PMC hat den Datensatz, aber keinen Volltext.
  Ein Abruf ueber Verlagslizenzen ist damit nicht ausgeschlossen.
- Die Spalte `NCBI-OA` ist fuer alle Zeilen 404: der Endpunkt
  `pmc/utils/oa/oa.fcgi` antwortet von diesem Rechner aus nicht. Das ist ein
  Hinweis auf die Abfrage, **nicht** auf fehlende OA-Pakete.
- `nur_pdf` beruht auf `hasPDF = Y` in den Metadaten; ob das PDF abrufbar ist,
  wurde nicht geprueft.
- Keine Aussage darueber, ob der Produkt-Agent die Volltexte bereits aufloest.

