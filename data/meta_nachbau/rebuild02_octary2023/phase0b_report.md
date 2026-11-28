# Phase 0B — Volltextbeschaffung Octary 2023

Fall: Octary et al. 2023, Ann Geriatr Med Res 27(3):192–203, DOI `10.4235/agmr.23.0047`.
Gegenstand: die acht Studien des Fraktur-Pools (Fig. 3).

Stand: 2026-11-28. Ein Sammellauf, keine Modellaufrufe, keine Extraktion, keine
Änderung an Meta-Analyse, Goldstandard oder bereits archivierten Dateien.

## 1. Vorgehen

Je DOI wurden drei unabhängige Quellen abgefragt:

| Quelle | Zweck | Ergebnis im Fall |
|---|---|---|
| Europe PMC (`resultType=core`) | OA-Status, PMCID, Lizenz | 0/7 offen |
| Unpaywall (`oa_status`, `oa_locations`) | Verlags- und Repositoriumskopien | 2 bronze, 1 green, 4 closed |
| OpenAlex (`locations`, `open_access`) | unabhängige Zweitmeinung | deckungsgleich mit Unpaywall |
| Semantic Scholar (`openAccessPdf`) | dritte Meinung, Repositorien | dieselben 3 Treffer, keine neuen |
| figshare-API des Newcastle-Records | Dateiliste der grünen Kopie | `files: []` — leer |

Rechtsgrundlage ist die Policy aus `FULLTEXT_ACQUISITION.md`: automatisch erlaubt
sind PMC/Europe-PMC-Volltexte und Repositorien mit anerkannter CC-Lizenz;
**verlagsgehostete Kopien werden nicht automatisch abgerufen**, auch wenn sie
öffentlich erreichbar sind. Es wurden keine universitären Zugänge, keine
Botwall-Umgehung und keine Zugangsdaten verwendet.

## 2. Zugangsmatrix (vollständig, 8/8)

| # | Studie | DOI | Europe PMC | Unpaywall | OpenAlex | Fundstelle | Lizenz / Bedingung | Stufe | Datei / SHA-256 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Flicker 2005 | 10.1111/j.1532-5415.2005.00468.x | closed | closed | closed | — | — | **Paywall** | — |
| 2 | Law 2006 | 10.1093/ageing/afj080 | closed | closed | closed | — | — | **Paywall** | — |
| 3 | Smith 2007 | 10.1093/rheumatology/kem240 | closed | bronze | bronze | OUP-PDF | Verlag, frei lesbar, kein Automatikabruf | **manuell frei** | — |
| 4 | Grant 2005 | 10.1016/S0140-6736(05)63013-9 | closed | green | green | `10.25405/ncl.34656222` | Repositorium Newcastle, **ohne Dateien** | **nicht beschaffbar** | — |
| 5 | Pfeifer 2009 | 10.1007/s00198-008-0662-7 | closed | closed | closed | — | — | **Paywall** | — |
| 6 | Sanders 2010 | 10.1001/jama.2010.594 | closed | bronze | bronze | JAMA-PDF | Verlag, frei lesbar, kein Automatikabruf | **manuell frei** | — |
| 7 | Glendenning 2012 | 10.1002/jbmr.524 | closed | closed | closed | — | — | **Paywall** | — |
| 8 | Hin 2017 | 10.1007/s00198-016-3833-y | **OA** | — | — | PMC5306173 | CC (PMC-OA-Subset) | **maschinell frei** | `quellen/PMC5306173.xml`, SHA-256 `185c2883…adabb` |

Bilanz: **maschinell frei 1/8 · manuell frei 2/8 · Paywall 4/8 · nicht beschaffbar 1/8.**
Neue Downloads in diesem Schritt: **keine** — es gab keine erlaubte Fundstelle mit
einer tatsächlich vorhandenen Datei. Folglich sind auch keine neuen SHA-256-Werte
zu verzeichnen (die bestehende `quellen/SHA256SUMS` bleibt unverändert).

## 3. Zwei Befunde, die man leicht falsch liest

1. **„green" heißt nicht „vorhanden".** Grant 2005 ist bei Unpaywall und OpenAlex
   grün, die Fundstelle ist aber ein Metadatensatz des Newcastle-Repositoriums
   (`10.25405/ncl.34656222`), dessen Dateiliste leer ist (`files: []`). Eine
   automatische Beschaffung würde hier scheitern, obwohl die Quellen „OA" melden —
   der klassische Fall, in dem OA-Status und Dateiverfügbarkeit auseinanderfallen.
2. **„bronze" heißt „rechtlich frei, aber nicht automatisierbar".** Smith 2007 und
   Sanders 2010 sind beim Verlag offen lesbar. Die Policy des Projekts erlaubt
   keinen automatischen Abruf beim Verlag; ein Mensch kann beide PDFs in wenigen
   Minuten manuell holen. Für einen *automatisierten* Benchmark zählen sie deshalb
   nicht, für eine manuelle Vorstufe schon.

## 4. Entscheidung nach den vereinbarten Kriterien

| Schwelle | Ist | Folge |
|---|---|---|
| 8/8 frei → Extraktionsbenchmark freigeben | 1/8 | nicht erreicht |
| 5–7/8 → institutionelle Beschaffung prüfen | 1/8 maschinell, 3/8 mit manueller Hilfe | nicht erreicht |
| < 5/8 → als Zugangsbenchmark behalten, Alternativen suchen | **zutreffend** | **empfohlen** |

**Urteil: Kandidat bleibt Zugangsbenchmark.** Er ist dafür inzwischen gut
dokumentiert: die Meta-Analyse ist frei, die acht Studien sind eindeutig
identifiziert, die Originalanalyse ist exakt nachrechenbar, und die
Zugangslage ist je Studie belegt. Als Extraktionsbenchmark ist er ungeeignet,
weil 5 von 8 Volltexten ohne Bibliothek nicht zu bekommen sind — und ein
Benchmark, der zur Hälfte aus Fernleihe besteht, misst die Bibliothek, nicht
den Agenten.

Nebenbefund für die Fehlererkennung: Die Originalarbeit enthält mit Fig. 5
(Sturzahlen als „Fraktur nach Dosis") und der armweisen RECORD-Erfassung zwei
belegbare Fehler. Beide bleiben als Testfälle wertvoll, auch wenn der Fall
nicht als Extraktionsbenchmark freigegeben wird.

## 5. Reproduktion

```
python scripts/octary2023_phase0b.py --laden     # Sammellauf (Netz, 21 Anfragen)
python scripts/octary2023_phase0b.py --aus-json  # Klassifikation ohne Netzanfrage
```

Artefakte: `zugangsmatrix.csv` (je Studie eine Zeile), `fundstellen.csv` (jede
geprüfte URL mit Host, Host-Typ, Lizenz und Policy-Entscheid), `zugangsstufen.csv`
(Kurzfassung), `phase0b.json` (Rohbefund inkl. Fehlermeldungen).

Grenzen:
- Nicht geprüft wurden CORE und BASE (API-Schlüssel bzw. Registrierung nötig) und
  der Fernleihbestand der TU. Beides kann die Zahl der manuell zugänglichen
  Studien erhöhen, nicht die der maschinell verfügbaren.
- Die Verlags-PDFs wurden bewusst **nicht** angetestet; ihre technische
  Erreichbarkeit ist keine Aussage über die Erlaubnis.
- Semantic Scholar lief ohne API-Schlüssel (Rate-Limit), Antworten waren für alle
  sieben DOIs vollständig.
