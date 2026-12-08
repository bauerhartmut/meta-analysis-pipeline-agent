# database.py: Praezisionsherkunft und 2x2-Kontrollarm (2026-12-08)

**Entscheidung:** `research_agent/database.py` bleibt gitignored. Der Patch
wandert nicht ins Repo; dokumentiert und pruefbar ist seine Wirkung.

## Anlass

Zwei Felder fehlten im Schema, und beide sind Nachweise, nicht Komfort:

* `se_source` - ohne die Herkunft ist ein gedruckter Standardfehler nicht von
  einem aus gerundeten Intervallgrenzen gerechneten zu unterscheiden. Genau
  daraus entstand die scheinbare Formelabweichung von 2e-4 bei S007
  (`berichte/04_verifikation.md`, Abschnitt 3).
* `events_control` - der 2x2-Pfad in `pooling._convert_to_g` liest die
  Ereigniszahl des Kontrollarms, die Spalte gab es aber nicht. Die Tafel war
  damit nur im Speicher vollstaendig: nach dem Schreiben und Lesen fehlte die
  zweite Zelle, und der OR-Weg verlor seinen zweiten Arm.

## Ankerpunkt

`research_agent/database.py`:

1. `CREATE TABLE IF NOT EXISTS study_effects` - `se_source TEXT DEFAULT ''`
   nach `ci_level`, `events_control INTEGER` nach `events`. Neue Datenbanken
   bekommen die Spalten sofort.
2. Neuer Migrationsblock direkt nach den "additive effect-row fields":

       for col, ddl in (("se_source", "TEXT DEFAULT ''"),
                        ("events_control", "INTEGER")):

   Ein `try` je Spalte, `sqlite3.OperationalError` ist der Normalfall auf
   bestehenden Datenbanken.

## Wirkung

* Alte Datenbanken bekommen die Spalten beim naechsten Oeffnen; alte Zeilen
  tragen `''` bzw. `NULL` und lesen sich wie vorher ("keine Aussage",
  "nicht berichtet").
* Keine Abfrage, kein Index, kein `POOLABLE`-Ausdruck geaendert: eine Zeile
  ohne `se_source` ist weiterhin poolbar, wenn sie einen SE oder ein
  Intervall traegt.
* `models.StudyEffect` fuehrt beide Felder als Dataclass-Feld; `_insert`
  schreibt sie ohne weitere Mapper-Aenderung mit.

## Pruefung

1. `pytest research_agent/tests/test_meta_se_source.py -q` - der Roundtrip
   `save_study_effect` -> `get_study_effects` -> `standardize` liefert fuer
   eine 2x2-Tafel dasselbe g wie `convert.g_from_2x2` (Abweichung < 1e-12).
2. `python scripts/repro_e2e_2512_verifikation.py` - die Lauf-DB wird beim
   Oeffnen migriert, der Bericht liest `se_source` je Effekt.
3. `python scripts/pruefe_report_patch.py` - Exit 0, Marker `se_source` und
   `events_control` in `database.py`.

## Lokale Sicherung

`local_patches/database_20261208_se_source.py`.

## Grenze

Die Migration erfindet keine Werte. Sie schafft zwei Spalten; welche Zahl
hineingehoert, entscheidet der Leser (`meta/extraction.py`,
`meta/effect_columns.py`, `meta/arm_level.py`, `meta/deterministic.py`).
