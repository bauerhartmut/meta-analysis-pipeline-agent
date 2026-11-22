# Harness v3 — Phase 0: Repository-Audit

Stand: 22.11.2026. Grundlage: Auftrag „Harness v3“ (Punkte 2, 3, 24). Dieses
Dokument hält fest, was tatsächlich im Repository liegt, wie der v2-Lauf
gerechnet wird und welche Lücken v3 schließen muss. Es beschreibt **keine
Wunscharchitektur**, sondern den vorgefundenen Bestand.

## 1. Datenfluss des v2-Volltextlaufs

```
records/yun699_volltext_v2.jsonl       699 Records (record_id, context, gold.cells,
   │                                   document.path -> markdown_v2/PMC*.md)
   ├─ document.path ──> Volltext-Markdown (120 Dateien, Pipe-Tabellen, Captions)
   └─ context ────────> intervention / comparator / outcome / outcome_type
                              │
run_extended_extraction.py ────┤ ein Prompt je Record, ein JSON-Objekt,
   │                           │ Felder: {arm}_{group_size|events|mean|standard_deviation}
   │                           │ Antwort: {"timepoint", "cells":[...], "fallback"}
   └─> runs/<run_id>/predictions.jsonl   (eine Zeile je Record und Modell)
                              │
analyse/benchmark_recovery_20261121/
   ├─ metriken_20261121.py     Goldzellen, Toleranz 1e-6, Schluessel (Feld, Arm)
   ├─ fp_zerlegung_20261121.py index_zusammengefuehrt: letzte Zeile mit Zellen
   ├─ konsistenzfilter_20261121.py  4 Konsistenzregeln, Scope hart/weit
   └─ gesamtbilanz_v2_20261121.py   veroeffentlichte Bilanz
```

Verbindliche Bewertungsdefinition (aus `metriken_20261121.py`, dort
dokumentiert und durch `public_benchmark/tests/test_benchmark_recovery_20261121.py`
gepinnt):

- **TP**: Goldzelle, für die eine noch freie Vorhersagezelle mit gleichem
  Schlüssel `(field, arm)` und `|ist − soll| ≤ 1e-6` existiert.
- **FP**: jede Vorhersagezelle mit Zahl, die nicht als TP verbraucht wurde.
- **FN**: Goldzelle ohne solche Vorhersagezelle.
- **Records ohne numerisches Gold**: Vorhersagezellen zählen nicht als FP.
- **End-to-End**: alle 699 Records; fehlende Antworten tragen ihre Goldzellen
  als FN.
- **Conditional**: nur Records mit mindestens einer Vorhersagezelle.

Diese Definition ist unverändert und wird von v3 **nicht** angefasst.

## 2. Reproduzierbarer v2-Referenzstand

| Kennzahl | Wert |
|---|---|
| Records | 699 (737 Rohzeilen, je Record letzte Zeile mit Zellen) |
| TP / FP / FN (End-to-End) | 2 027 / 511 / 746 |
| End-to-End-F1 | 0,7633 |
| Conditional TP / FP / FN | 2 027 / 511 / 630 |
| Conditional-F1 | 0,7804 (Grundmenge 631 Records) |
| Precision / Recall (E2E) | 0,7987 / 0,7310 |
| Harter Konsistenzfilter (Variante B) | 2 027 / 491 / 630 → F1 0,7834 |

Quelle: `analysis/benchmark_recovery_20261121/gesamtbilanz_v2_20261121.json`
und `konsistenzfilter_20261121.md`. Der Selbsttest in
`harness_v3/evaluation.py` prüft diese Zahlen gegen die Rohdateien, bevor
irgendeine Variante gemessen wird.

## 3. Vorhandene Bausteine, die v3 wiederverwendet

| Baustein | Datei | Rolle in v3 |
|---|---|---|
| JATS-Tabellenleser | `research_agent/research/jats_tables.py` | Vorbild/Ergänzung für XML-Pfad; v3 parst Markdown und JATS in **ein** Schema |
| Tabellen-Effektzellen | `research_agent/research/table_extractor.py` | Formatwissen (HR/OR/CI), geschützt — nur gelesen, nicht verändert |
| Designs | `research_agent/meta/designs.py` | Designbegriffe (Crossover/Cluster/Parallel) als Wortlisten-Vorbild |
| Evidenz-Kategorien | `research_agent/meta/evidence.py` | Prinzip „Kategorie deterministisch aus Zeilen“ |
| Zellmetriken v2 | `analysis/benchmark_recovery_20261121/metriken_20261121.py` | 1:1 portiert nach `harness_v3/evaluation.py` |
| Konsistenzregeln | `konsistenzfilter_20261121.py` | 4 Regeln portiert nach `harness_v3/rules.py` |
| Job-Journal/Sperre | `extended_benchmark/yun_full/jobs.py` | Vorbild für Checkpointing (`harness_v3/checkpoint.py`) |
| Retry/Backoff | `extended_benchmark/yun_full/retry_manager.py` | bleibt für Netzläufe zuständig; v3 ruft kein Netz |

## 4. Befund: Wo die Fehler entstehen (aus den vorhandenen Analysen)

1. **Semantische Fehlzuordnung ist der Hauptposten.** Die FP-Zerlegung
   (`fp_zerlegung_20261121.md`) ordnet die zusätzlichen FP des v2-Laufs
   überwiegend `schluessel_ohne_gold`, `dublette` und
   `wert_anderer_schluessel` zu — also Arm-/Zeitpunkt-/Zeilenbindung, nicht
   Lesefehler.
2. **Der Prompt ist die falsche Ebene.** `run_extended_extraction.py` liest
   das ganze Dokument in einem Aufruf; es gibt keine Stelle, an der eine
   Zahl gegen die konkrete Quelle geprüft wird. `timepoint` ist eine
   Antwort-Eigenschaft, keine Evidenz-Eigenschaft.
3. **Tabellen sind im Markdown als Pipe-Blöcke vorhanden**, werden aber im
   Prompt zu Fließtext. 120 Dokumente, mehrzeilige Kopfzeilen
   (`PMC57750.md` Zeile 67–69), Fußnoten (`Characteristicsa`), verschachtelte
   Zeilengruppen (leere erste Zelle) — genau die Fälle aus Auftrag §5.
4. **Konsistenzregeln greifen, aber nur nachträglich.** Der harte Scope
   entfernt 20 FP ohne TP-Verlust; die drei offenen Zellen sind semantisch
   falsch (Abbruchzahl, Prozentwert, Teilgruppe) und brauchen Evidenzbindung.
5. **Kein Evidenzobjekt.** Die Vorhersagezeile trägt `content`, aber keine
   Zell-ID, keine Zeilen-/Spaltenposition, keine Fußnotenreferenz. Ohne das
   ist „verified“ nicht definierbar.
6. **Kein Holdout auf Dokumentebene.** Die 20 Referenz-Records sind
   Entwicklungsmaterial; `document.split` im Record ist „dev“ und nicht
   hashbasiert dokumentiert.

## 5. Lücken gegenüber dem v3-Auftrag

| § | Anforderung | Bestand | Lücke |
|---|---|---|---|
| 4 | Ingestion, Hash, Supplemente, `IDENTITY_UNRESOLVED` | Record trägt `document.id`/`path` | kein Hash, keine Duplikaterkennung, kein Status |
| 5 | strukturiertes Parsing, Captions, Fußnoten, XML+Markdown+PDF | Pipe-Blöcke im Markdown; JATS-Leser im Meta-Pfad | kein gemeinsames Schema, keine Fußnotenverknüpfung |
| 6 | Evidence Index mit IDs und Position | keine | komplett |
| 7 | gold-agnostisches Retrieval | keine (ein Prompt) | komplett |
| 8 | Kandidaten mit Zuständen | Zellen ohne Status | komplett |
| 9 | Evidence Verification | nur Zitat-Span im Meta-Pfad | für Zellen nicht vorhanden |
| 10/11 | semantische + deterministische Prüfung | 4 Konsistenzregeln | keine Regel-IDs/Schweregrade, keine Semantik |
| 12 | Evidence Graph | keiner | komplett |
| 13 | Conflict Resolution | keine | komplett |
| 14 | adaptive Budgets | globales Tokenlimit | komplett |
| 15 | Error Learning Loop | Analyseskripte, manuell | keine Cluster/Proposals als Modul |
| 16 | Varianten A–E, Ablationen, Pflichtmetriken | v2/Bilanz, Konsistenzfilter | kein gemeinsamer Runner |
| 17 | 164 fehlende Goldwerte klassifizieren | Einzelsichtung in `f1_offensive` | kein Modul/Statusmodell |
| 18 | Dev/Validation/Holdout auf Dokumentebene | `split` im Record | keine Hashdokumentation, kein Guard |

## 6. Regeln, die v3 einhält

- Gold und Matchingregeln bleiben unverändert; `evaluation.py` ist ein
  Port, kein Umbau. Der Selbsttest bricht bei Abweichung ab.
- Keine geschützte Datei wird verändert. v3 ist rein additiv
  (`research_agent/harness_v3/`), deshalb ist kein Patch-Eintrag nötig.
- Kein Netzlauf, kein Modellaufruf während der Entwicklung. Die
  Modell-Schnittstellen sind Protokolle; der Offline-Pfad ist
  deterministisch und testbar.
- Fehlende Werte werden nie `null`, sondern `NOT_FOUND`/
  `INSUFFICIENT_EVIDENCE`.
