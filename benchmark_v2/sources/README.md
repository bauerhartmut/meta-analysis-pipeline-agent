# Quellen und Provenienz

## ClinicalTrials.gov

- Abruf ueber `https://clinicaltrials.gov/api/v2/studies`, API 2.0.5.
- `ctgov/version.json`: `dataTimestamp` des eingefrorenen Laufs.
- `ctgov/search/*.json.gz`: die 20 Suchseiten (erste Ergebnisseite je
  klinischem Bereich), mit `abruf_manifest.jsonl`.
- `ctgov/raw/*.json.gz`: Vollrecords der Studien, die Goldzeilen tragen.
  Jede Datei ist gzip-komprimiert; der SHA-256 des unkomprimierten JSON steht
  in `auswahl_manifest.jsonl`.
- `ctgov/cache/`: alle 743 geladenen Records. Lokal, gitignoriert.
- `ctgov/record_manifest.jsonl`: URL, Abrufzeit, HTTP-Status, SHA-256 und
  Groesse jedes Records.

Nutzung: ClinicalTrials.gov verlangt Quellenangabe, Anzeige des Datenstands
und Kennzeichnung von Aenderungen. Die abgeleiteten Goldzeilen sind keine
Wiedergabe der Datenbank.

## PubMed Central

- Abruf ueber NCBI `efetch` (`db=pmc`, `retmode=xml`), gebuendelt zu 25 IDs.
- `pmc/abruf_manifest.jsonl`: PMCID, PMID, URL, Abrufzeit, SHA-256,
  Lizenzklasse, Tabellenzahl, Body-Flag.
- `pmc/fulltext/*.xml.gz`: JATS-Rohdateien. Lokal, gitignoriert.
- `pmc/auswahl_beste.json`: je Studie die Publikation, die die meisten
  belastbaren Zeilen liefert.

Lizenzklassen:

| Klasse | Bedeutung | Verwendung |
| --- | --- | --- |
| `cc` | Creative-Commons-Lizenz (CC BY, CC BY-NC, ...) | verwendet |
| `pmc_text_mining` | PMC-Text-Mining-Erlaubnis ohne CC | verwendet, mit Kennzeichnung |
| `unknown` | keine klare Lizenz | nicht verwendet |

223 der 1.258 gelieferten Artikel hatten keine klare Lizenz und wurden
ausgeschlossen. Die XML-Dateien werden nicht versioniert, weil die Rechte je
Artikel unterschiedlich sind; die Manifeste erlauben einen erneuten Abruf.

## Reproduzierbarkeit

Die Registry ist tagesaktuell; ein neuer Abruf kann andere Werte liefern.
Deshalb sind `retrieved_at`, `dataTimestamp` und SHA-256 festgehalten. Die
eingefrorene Fassung ist der Commit, nicht der Live-Endpunkt.
