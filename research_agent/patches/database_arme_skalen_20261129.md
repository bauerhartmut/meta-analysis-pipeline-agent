# database.py: additive Migration fuer Arm-Level und Rohskala (2026-11-29)

**Entscheidung:** `research_agent/database.py` bleibt gitignored. Der Patch
wandert nicht ins Repo; dokumentiert und pruefbar ist seine Wirkung.

## Anlass

Phase 2C, Schritt 2: `StudyEffect` traegt fuenf neue Felder
(`n_treatment`, `n_control`, `raw_value`, `raw_unit`, `transformation`).
`save_study_effect` schreibt das Zeilen-Dict unveraendert per `_insert`, ein
fehlendes Spaltenziel laesst den Insert scheitern. Bestehende Datenbanken
brauchen die Spalten also additiv, ohne Neuaufbau.

## Ankerpunkt

`research_agent/database.py`, Migrationsblock "additive effect-row fields"
(Arbeitsstand: die Schleife ueber `(col, ddl)`-Paare, die `study_id`,
`adjusted`, `time_point`, `instrument` ergaenzt). Dort fuenf weitere Paare:

    ("n_treatment", "INTEGER"), ("n_control", "INTEGER"),
    ("raw_value", "TEXT DEFAULT ''"), ("raw_unit", "TEXT DEFAULT ''"),
    ("transformation", "TEXT DEFAULT ''")

## Wirkung

* Alte Datenbanken bekommen die Spalten beim naechsten Oeffnen; alte Zeilen
  tragen `NULL` bzw. `''` und verhalten sich wie vorher.
* Kein Datenverlust, keine Umschreibung bestehender Werte, keine Aenderung an
  Abfragen oder Indizes.
* Ohne die Migration schlaegt jeder Insert mit den neuen Feldern fehl - der
  Fehler ist laut, nicht still.

## Pruefung

1. `python scripts/pruefe_report_patch.py` - Exit 0, Marker `n_treatment`
   und `raw_unit` in `database.py` vorhanden.
2. Smoke auf frischer DB: `StudyEffect(... n_treatment=50, n_control=51,
   raw_value='+81.2', raw_unit='percent_odds_change',
   transformation='OR=1+p/100')` speichern und zuruecklesen - alle fuenf
   Spalten kommen mit den gesetzten Werten zurueck.
3. Migration auf der bestehenden Lauf-DB: `Database(...)` oeffnen, danach
   Spalten per `PRAGMA table_info(study_effects)` sichtbar.

## Lokale Sicherung

`local_patches/database_20261129_arme.py`, Arbeitsstand vom 2026-11-29.

## Grenze

Die Spalten sind absichtlich ohne Constraint und ohne Default-Wert fuer die
beiden Integer: "nicht berichtet" ist `NULL`, nicht `0`. Wer `0` als
Abwesenheit liest, rechnet falsch - die Konversion prueft deshalb auf
`None`.
