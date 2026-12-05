# Benchmark v2: Effektgroessenextraktion aus RCTs

Ein kontrollierter Benchmark fuer die Extraktion numerischer Arm-Level-
Ergebnisse aus randomisierten kontrollierten Studien. Gold ist die
strukturierte `resultsSection` von ClinicalTrials.gov; Extraktionsinput ist
der PMC-JATS-Volltext der zugehoerigen Publikation.

Status: Datensatz nach PMC-Linker, eingefroren am 2026-12-04, Version 2.1.0.

| Kennzahl | Wert |
| --- | ---: |
| Gold-Studien (Clean + Challenge) | 25 |
| Gold-Zeilen | 209 |
| Clean Gold (Studien / Zeilen) | 8 / 33 |
| Challenge Set (Studien / Zeilen) | 20 / 176 |
| Studien in beiden Datensaetzen | 3 |
| Studien mit mindestens einer dokumentierten Zeile | 116 |
| Wertezeilen ohne vollstaendige Bindung (`values_only`) | 1441 |
| Quarantaene (Studien) | 627 |

**Die 50-Studien-Zielmarke ist unter der strengen Bindungsregel nicht
erreicht: 25 Studien, 25 fehlen. Die 70/30-Verteilung ist mit 33/209 = 15,8 %
Clean und 84,2 % Challenge invertiert.** Der PMC-Linker hat 7 Gold-Studien
und 75 Gold-Zeilen hinzugefuegt, ohne eine Zeile zu verlieren; Reviews,
Protokolle, gepoolte/Sekundaeranalysen und Armzeilen ohne belegte
Arm-zu-Zeile-Identitaet sind ausgeschlossen. 1.441 Zeilen mit Werten, aber
ohne belegte Armidentitaet, Gruppengroesse oder Zeitpunkt, sind als
`values_only` aus dem Gold geschlossen. Die Gruende und der naechste Hebel
stehen in `reports/linker_bericht.md` und `reports/datenbericht.md`.

## Struktur

```
benchmark_v2/
  sources/            Abrufmanifeste, Pruefsummen, Registry-Rohrecords
  candidate_studies/  bewertete Kandidaten und Entscheidungen
  clean_gold/         Clean-Gold-Zeilen, Studien, Quarantaene
  challenge_set/      Challenge-Zeilen, Studien, values_only
  schemas/            JSON-Schema und Datenwoerterbuch
  scripts/            reproduzierbare Pipeline
  splits/             studienbasierte Train/Dev/Test-Aufteilung
  audits/             Validierung, 10-%-Stichprobe, Diskordanzen
  reports/            Quellen-, Daten- und Abdeckungsbericht
  dataset_manifest.json  Version, Pruefsummen, Studien-IDs
```

## Schnellstart

```bash
cd /d/daswu/AIResearch
PYTHONIOENCODING=utf-8 .venv/bin/python benchmark_v2/scripts/05_validate.py
PYTHONIOENCODING=utf-8 .venv/bin/python benchmark_v2/scripts/08_audit.py
```

Die Validierung braucht die Registry-Rohrecords in `sources/ctgov/raw/` und
die PMC-XML in `sources/pmc/fulltext/`. Letztere sind aus Lizenzgruenden
nicht versioniert; sie werden mit `scripts/03_fetch_publications.py`
reproduziert.

Vollstaendiger Lauf (Reihenfolge wichtig: Splits vor Validierung):

```bash
PYTHONIOENCODING=utf-8 .venv/bin/python benchmark_v2/scripts/01_fetch_candidates.py
PYTHONIOENCODING=utf-8 .venv/bin/python benchmark_v2/scripts/02_fetch_records.py
PYTHONIOENCODING=utf-8 .venv/bin/python benchmark_v2/scripts/03b_link_pmc.py --search
PYTHONIOENCODING=utf-8 .venv/bin/python benchmark_v2/scripts/03_fetch_publications.py
PYTHONIOENCODING=utf-8 .venv/bin/python benchmark_v2/scripts/03b_link_pmc.py --classify
PYTHONIOENCODING=utf-8 .venv/bin/python benchmark_v2/scripts/04_build_gold.py
PYTHONIOENCODING=utf-8 .venv/bin/python benchmark_v2/scripts/07_splits.py
PYTHONIOENCODING=utf-8 .venv/bin/python benchmark_v2/scripts/06_coverage.py
PYTHONIOENCODING=utf-8 .venv/bin/python benchmark_v2/scripts/05_validate.py
PYTHONIOENCODING=utf-8 .venv/bin/python benchmark_v2/scripts/08_audit.py
PYTHONIOENCODING=utf-8 .venv/bin/python benchmark_v2/scripts/09_manifest.py
PYTHONIOENCODING=utf-8 .venv/bin/python benchmark_v2/scripts/09b_linker_report.py
```

## Goldregel in einem Satz

Der Goldwert ist der Registry-Wert; die Publikation muss ihn in einer
Tabellenzeile drucken, die Armidentitaet in Tabelle oder Text erkennen lassen,
die Gruppengroesse enthalten und den Zeitpunkt in Zeile oder Header belegen.
Text-only-Zeilen sind kein Gold. Keine Aehnlichkeitsheuristik, keine
gerundeten Werte, kein stilles Harmonieren von Diskordanzen.

## Daten- und Lizenzpolitik

- Registry-Rohrecords der tragenden Studien sind versioniert; CT.gov verlangt
  Quellenangabe, Datenstand und Kennzeichnung von Aenderungen.
- PMC-XML bleibt lokal und gitignoriert. Versioniert werden Manifest,
  SHA-256, PMCID/PMID und Lizenzklasse.
- 867 PMC-Artikel ohne klare Lizenz wurden nicht verwendet; 747 Artikel mit
  PMC-Text-Mining-Erlaubnis und 3.903 mit CC-Lizenz wurden verwendet und
  gekennzeichnet. 4.163 Artikel haben Volltext, Tabelle und Lizenz.
- Die Goldzeilen enthalten abgeleitete Fakten und kurze Fundstellen, keine
  Volltexte.

## Dokumente

- `reports/quellenbericht.md`: Quellenvergleich und Trichter.
- `reports/datenbericht.md`: Ergebnis, Grenzen, naechste Schritte.
- `reports/abdeckung.md`: Abdeckungsmatrix.
- `audits/audit_bericht.md`: 10-%-Stichprobe und manuelle Befunde.
- `schemas/README.md`: Datenwoerterbuch.
- `dataset_manifest.json`: Version 2.1.0 mit SHA-256 je Datendatei.
