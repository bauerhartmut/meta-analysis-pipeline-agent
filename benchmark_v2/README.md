# Benchmark v2: Effektgroessenextraktion aus RCTs

Ein kontrollierter Benchmark fuer die Extraktion numerischer Arm-Level-
Ergebnisse aus randomisierten kontrollierten Studien. Gold ist die
strukturierte `resultsSection` von ClinicalTrials.gov; Extraktionsinput ist
der PMC-JATS-Volltext der zugehoerigen Publikation.

Status: erster Datensatz, eingefroren am 2026-12-04.

| Kennzahl | Wert |
| --- | ---: |
| Studien | 77 |
| Effektzeilen | 967 |
| Clean Gold (Studien / Zeilen) | 9 / 35 |
| Challenge Set (Studien / Zeilen) | 75 / 932 |
| Quarantaene (Studien) | 666 |

Die Zielverteilung 70/30 ist nicht erreicht. Clean Gold ist bewusst streng:
exakte Registry-Publikations-Gleichheit, Tabellenzeile mit Armbezug,
Gruppengroesse und Outcome-Anker in der Publikation. Die Gruende und der
naechste Hebel stehen in `reports/datenbericht.md`.

## Struktur

```
benchmark_v2/
  sources/            Abrufmanifeste, Pruefsummen, Registry-Rohrecords
  candidate_studies/  bewertete Kandidaten und Entscheidungen
  clean_gold/         Clean-Gold-Zeilen, Studien, Quarantaene
  challenge_set/      Challenge-Zeilen und Studien
  schemas/            JSON-Schema und Datenwoerterbuch
  scripts/            reproduzierbare Pipeline
  splits/             studienbasierte Train/Dev/Test-Aufteilung
  audits/             Validierung, 10-%-Stichprobe, Diskordanzen
  reports/            Quellen-, Daten- und Abdeckungsbericht
```

## Schnellstart

```bash
cd /d/daswu/AIResearch
PYTHONIOENCODING=utf-8 .venv/bin/python benchmark_v2/scripts/05_validate.py
PYTHONIOENCODING=utf-8 .venv/bin/python benchmark_v2/scripts/08_audit.py
```

Die Validierung braucht die Registry-Rohrecords in `sources/ctgov/raw/` und
die PMC-XML in `sources/pmc/fulltext/`. Letztere sind aus
Lizenzgruenden nicht versioniert; sie werden mit
`scripts/03_fetch_publications.py` reproduceiert.

Vollstaendiger Lauf:

```bash
PYTHONIOENCODING=utf-8 .venv/bin/python benchmark_v2/scripts/01_fetch_candidates.py
PYTHONIOENCODING=utf-8 .venv/bin/python benchmark_v2/scripts/02_fetch_records.py
PYTHONIOENCODING=utf-8 .venv/bin/python benchmark_v2/scripts/03_fetch_publications.py
PYTHONIOENCODING=utf-8 .venv/bin/python benchmark_v2/scripts/04_build_gold.py
PYTHONIOENCODING=utf-8 .venv/bin/python benchmark_v2/scripts/05_validate.py
PYTHONIOENCODING=utf-8 .venv/bin/python benchmark_v2/scripts/06_coverage.py
PYTHONIOENCODING=utf-8 .venv/bin/python benchmark_v2/scripts/07_splits.py
PYTHONIOENCODING=utf-8 .venv/bin/python benchmark_v2/scripts/08_audit.py
```

## Goldregel in einem Satz

Der Goldwert ist der Registry-Wert; die Publikation muss ihn in einer
Tabellenzeile (oder einem Satz) drucken, die Armidentitaet erkennen lassen und
die Gruppengroesse enthalten. Keine Aehnlichkeitsheuristik, keine gerundeten
Werte, kein stilles Harmonieren von Diskordanzen.

## Daten- und Lizenzpolitik

- Registry-Rohrecords der tragenden Studien sind versioniert; CT.gov verlangt
  Quellenangabe, Datenstand und Kennzeichnung von Aenderungen.
- PMC-XML bleibt lokal und gitignoriert. Versioniert werden Manifest,
  SHA-256, PMCID/PMID und Lizenzklasse.
- 223 PMC-Artikel ohne klare Lizenz wurden nicht verwendet.
- Die Goldzeilen enthalten abgeleitete Fakten und kurze Fundstellen, keine
  Volltexte.

## Dokumente

- `reports/quellenbericht.md`: Quellenvergleich und Trichter.
- `reports/datenbericht.md`: Ergebnis, Grenzen, naechste Schritte.
- `reports/abdeckung.md`: Abdeckungsmatrix.
- `audits/audit_bericht.md`: 10-%-Stichprobe und manuelle Befunde.
- `schemas/README.md`: Datenwoerterbuch.
