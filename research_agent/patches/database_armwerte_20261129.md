# database.py: additive Migration fuer Armwerte und Herkunft (2026-11-29)

**Entscheidung:** `research_agent/database.py` bleibt gitignored. Der Patch
wandert nicht ins Repo; dokumentiert und pruefbar ist seine Wirkung.

## Anlass

Phase 5: `StudyEffect` traegt zehn neue Felder - Armwerte je Gruppe
(`arm1_label`, `arm1_n`, `arm1_mean`, `arm1_sd`, `arm2_*`) sowie Herkunft und
Sicherheit (`extraction_kind`, Default `llm`, und `confidence`). Zuvor
transportierte die Tabelle nur Fallzahlen je Arm, keine Mittelwerte und
Streuungen; damit war ein standardisierter Mittelwertsunterschied aus
gespeicherten Zeilen nicht rechenbar.

## Ankerpunkt

`research_agent/database.py`, Migrationsbereich von `study_effects`. Der neue
Block steht unmittelbar vor dem Block "Migration (Sprint 30): Evidenzart fuer
den Verbatim-Vertrag" und fuehrt eine Schleife ueber zehn `(col, ddl)`-Paare
aus, im selben Muster wie die vorhandenen Migrationen (`ALTER TABLE ... ADD
COLUMN`, `except sqlite3.OperationalError: pass`).

## Wirkung

* Alte Datenbanken bekommen die Spalten beim naechsten Oeffnen; alte Zeilen
  tragen `NULL`, `''` bzw. `'llm'` und verhalten sich wie vorher.
* Kein Datenverlust, keine Umschreibung, keine Aenderung an Indizes oder
  bestehenden Abfragen. `get_study_effects` liefert die neuen Spalten
  zusaetzlich, bestehende Leser ignorieren sie.
* Ohne die Migration schlaegt der Insert einer deterministischen Zeile fehl -
  der Fehler ist laut, nicht still.

## Pruefung

1. `python scripts/pruefe_report_patch.py` - Exit 0 (Marker `n_treatment` und
   `raw_unit` weiterhin vorhanden).
2. `pytest research_agent/tests/test_meta_deterministic.py -q` - enthaelt den
   Test `test_migration_und_rueckgabe`: frische DB, Zeile mit Armwerten
   speichern, mit `arm1_mean`, `arm1_sd` und `extraction_kind` zuruecklesen.
3. `pytest research_agent/tests -k "meta or determin"` - 307 passed, keine
   Regression in den bestehenden Meta-Tests.

## Lokale Sicherung

`local_patches/database_20261129_armwerte.py` (gitignored).
