# Phase 1 — Automatisiertes Screening nach Volltextzugang

Ziel: Meta-Analysen mit 6–10 Primärstudien finden, deren Volltexte **alle**
legal und automatisiert beschafft und als Datei validiert werden können.
Kein OA-Etikett zählt, nur eine vorhandene, lesbare Datei.

Stand: 2026-11-28. Keine Modellaufrufe, keine Extraktion, keine Änderung an
Phase-0-Artefakten oder Benchmarks.

## 1. Ergebnis in einem Satz

**Kein Kandidat hat das Gate bestanden.** Zwei Kandidaten wurden vollständig
verifiziert, beide erreichen 4 validierte Volltexte (4/8 bzw. 4/10); ein
Kandidat mit 6–10 Studien im Pool wurde im gescreenten Feld nicht gefunden.

## 2. Vorgehen

```
scripts/phase1_screening.py --entdecken        # Kandidaten aus Europe PMC
scripts/phase1_screening.py --pruefen <DOI>    # Volltexte je Kandidat
```

Entdeckung: Europe PMC (`OPEN_ACCESS:y`, `PUB_TYPE:"review"`, 2015–2026) in
fünf Themen, danach JATS-Volltext je Kandidat, Studienzahl aus dem Fließtext
(„N RCTs were included") und Abgleich mit der Referenzliste.
Prüfung: je Primärstudie Europe PMC, Unpaywall, OpenAlex; Download nur bei
Policy-konformer Fundstelle (PMC/`ebi.ac.uk`/Repositorium mit CC-Lizenz,
**kein** Verlags-Host); Validierung über Dateisignatur, SHA-256, Erkennung von
Supplementen im XML.

Zwei Raten, getrennt ausgewiesen:

* **automatisch** — eine policy-konforme Fundstelle war vorhanden,
* **verifiziert** — die Datei liegt lokal, ist als PDF/XML erkannt und gehasht.

## 3. Zwei Fehler im eigenen Werkzeug (transparent)

1. Die Europe-PMC-URL läuft über `www.ebi.ac.uk` und stand nicht in der
   Host-Liste. Folge: Der Volltext wurde **nie versucht**, alle Studien galten
   als „fehlgeschlagen". Erste Messung: 5/8 automatisch, **1/8** verifiziert.
2. Es wurde nur die erste erlaubte Fundstelle probiert. Eine vorhandene PMCID
   heißt aber nicht, dass der Artikel im OA-Subset liegt — dann muss die nächste
   Quelle versucht werden.

Nach beiden Korrekturen: 5/8 automatisch, **4/8** verifiziert. Die Differenz
zwischen erster und zweiter Zahl war ein Werkzeugfehler, kein Befund — genau
deshalb wird jede Rate aus Dateien belegt und nicht geschätzt.

## 4. Gemessene Kandidaten

| Kandidat (DOI) | Journal | k im Pool | automatisch | verifiziert | Supplemente | Bewertung |
|---|---|---|---|---|---|---|
| `10.1371/journal.pone.0358881` Fear of hypoglycaemia | PLoS One 2026 | 11 | 5/8 | **4/8** | 1 Studie mit Supplement | k außerhalb 6–10, Gate verfehlt |
| `10.3390/nu18203312` GLP-1 und Kognition | Nutrients 2026 | ca. 10 | 5/10 | **4/10** | 2 Studien mit Supplement | Gate verfehlt |

Beide liegen bei rund 50 % verifiziertem Zugang. Die Lücke entsteht nicht durch
die Policy, sondern durch die Quellen: Die fehlenden Primärstudien liegen in
`Diabetes Care`, `Lancet`, `Lancet Neurology`, `Diabetic Medicine`, `J Psychosom
Res` — geschlossene Verlagsangebote ohne Repository-Kopie. Bei einer Studie
antwortete Europe PMC mit HTTP 500 (Serverfehler, kein Lizenzproblem).

Dateien und Hashes: `pruefung_10.1371_journal.pone.0358881.json`,
`pruefung_10.3390_nu18203312.json`; die Volltexte selbst liegen unter
`primaerstudien/` (gitignoriert, 1,6 MB).

## 5. Screening-Feld und warum es nicht reicht

13 Kandidaten wurden vollständig durchgerechnet (Laufzeitlimit: drei von fünf
Themen). Studienzahlen im Fließtext: 3, 11, 21, 25, 27 — **keine zwischen 6 und
10**. Bei 8 von 13 Kandidaten war die Studienzahl gar nicht parsebar (0), weil
der Satz anders formuliert ist („a total of 18 randomized controlled trials met
the inclusion criteria" wird erkannt, „Fourteen trials were eligible" nicht).

Damit ist die Engstelle klar: Nicht der Zugang ist zuerst das Problem, sondern
die **Kandidatenauswahl**. Reviews mit k = 6–10 und ausschließlich offenen
Primärstudien entstehen nicht dort, wo große klinische Themen gepoolt werden.

## 6. Grenzen

* Das Screening umfasst 13 von 75 möglichen Kandidaten (Zeitlimit), drei von
  fünf Themen. Die Aussage „kein Kandidat mit k 6–10" gilt für dieses Feld,
  nicht für die Literatur insgesamt.
* Die Referenzliste ist ein Filter, kein Beweis: Sie kann Hintergrundstudien
  enthalten und eingeplottete Studien ohne DOI verfehlen. Die Studienzahl wird
  deshalb aus dem Fließtext gelesen und muss am Forest Plot bestätigt werden.
* Supplemente sind nur bei XML-Volltexten automatisch zählbar; bei PDFs bleibt
  das offen.
* Ein DOI-Feld aus dem XML enthielt ein Artefakt (`…090015-`), das die
  Auflösung dieser einen Studie verhindert.

## 7. Reproduktion

```
python scripts/phase1_screening.py --entdecken --pro-thema 6
python scripts/phase1_screening.py --pruefen 10.1371/journal.pone.0358881
python scripts/phase1_screening.py --pruefen 10.3390/nu18203312
```

Artefakte: `kandidaten.json` (Feld), `pruefung_*.json` (je Kandidat alle
Fundstellen, Entscheidungen, Hashes), `primaerstudien/` (Dateien, gitignoriert).
