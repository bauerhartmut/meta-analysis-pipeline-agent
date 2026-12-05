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

## Benchmark-Lauf

Drei Schritte bauen aus dem eingefrorenen Gold einen ausfuehrbaren Lauf:

```bash
PYTHONIOENCODING=utf-8 .venv/bin/python benchmark_v2/scripts/10_benchmark_records.py --run-id <lauf>
PYTHONIOENCODING=utf-8 .venv/bin/python benchmark_v2/scripts/11_run_benchmark.py --run-id <lauf> --workers 3
PYTHONIOENCODING=utf-8 .venv/bin/python benchmark_v2/scripts/12_evaluate_benchmark.py --run-id <lauf>
```

Bei Wiederholungen `--cache-buster` setzen: das Gateway liefert fuer einen
identischen Prompt die gecachte Antwort zurueck, auch wenn sie leer oder
kaputt war. Der Session-Tag ist eine Zeile `Session tag: <12 Hexzeichen>`, die
**nach** dem Instruktionsblock angehaengt wird; er enthaelt keine Anweisung
und aendert nur den Cache-Schluessel. Der Instruktionstext selbst bleibt
byteweise unveraendert. Gespeichert wird der Tag je Zeile in `cache_buster`
und als `_cb` im Versionslabel; damit ist der Cache-Buster Teil der
dokumentierten Laufkonfiguration. Fuer einen neuen Lauf immer einen neuen Tag
verwenden (Standard), sonst greift wieder der Cache.

Jede Zeile in `predictions.jsonl` traegt die Metadaten der Antwort:
`request_id` (Kennung des Gateways, leer wenn nicht geliefert),
`cache_buster`, `response_time_s`, `finish_reason`, `response_empty`,
`json_valid`, `attempt` und `http_status`. Damit sind Gateway-Ausfaelle
(429, 503), abgeschnittene (`finish_reason=length`), leere und nicht lesbare
Antworten unterscheidbar.

`10` legt je Goldzeile einen Record an und schreibt den JATS-Volltext nach
`runs/<lauf>/texts/` (nicht versioniert). `11` ruft das Modell auf und
schreibt `run_config.json` mit Modell-ID, Prompt-Version, Datensatzversion,
Pruefsummen und Commit-Hash, danach `predictions.jsonl`. `12` schreibt
`metrics.json` und `auswertung.md`.

Metriken (Zelle und Zeile getrennt):

- **Zelle**: Identitaet ist (Feld, Arm), Treffer nur bei exaktem Wert
  (Toleranz 1e-6 absolut).
- **Zeile exakt**: alle Goldzellen getroffen und keine zusaetzliche Zelle.
  Zeilen-Precision = exakte Zeilen / Zeilen mit Vorhersage, Zeilen-Recall =
  exakte Zeilen / Goldzeilen.
- **Coverage**: Anteil der Goldzellen bzw. Goldzeilen mit irgendeiner
  Vorhersage am selben Feld und Arm, unabhaengig vom Wert.
- Goldzeilen ohne Vorhersage bleiben im Nenner; sie zaehlen als Fehlzeile.

Der Test-Split wird nur ausgewertet, nie zur Promptwahl benutzt.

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
