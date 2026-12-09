# Patch: `save_source_text` setzt den Pfad auch bei vorhandener Hash-Datei

**Datum:** 2026-12-09
**Datei:** `research_agent/database.py` (gitignored, Zeile 70 in `.gitignore`)
**Anlass:** Lauf `data/meta_nachbau/eigene_meta_20261209/`

## Befund

`save_source_text` schrieb in die Spalte `path` nur dann `fulltext/<sha>.txt`,
wenn die Datei **neu** angelegt wurde. Lag die Datei aus einem frueheren Lauf
schon im `fulltext/`-Ordner, blieb `path` leer. `read_source_text` liest genau
diesen Pfad und gab deshalb `""` zurueck. Folge im Lauf:

- `validation.run_validation` meldete den Blocker `poolable_quote_text_missing`,
  weil der Zitatspan gegen einen leeren Text geprueft wurde.
- Jede poolbare Zeile der betroffenen Quelle galt als unbelegt, obwohl Zitat
  und Zeichenbereich in der DB standen.

## Ankerpunkt

```
stored_path = ""
...
    stored_path = f"fulltext/{sha}.txt"
...
"path": stored_path,
```

Der Pfad wird jetzt auch dann gesetzt, wenn `ziel.exists()` bereits wahr ist -
die Hash-Datei ist in beiden Faellen dieselbe Datei, der Pfad ist also
unabhaengig vom Schreibvorgang gueltig.

## Wirkung

- `read_source_text` liefert den gespeicherten Text auch fuer Quellen, deren
  Volltext aus einem frueheren Lauf stammt.
- Kein Sicherheits- oder Abstinenz-Gate wurde gelockert: die Pruefung
  `fulltext[start:end] == quote` laeuft unveraendert, sie hat jetzt nur den
  Text, gegen den sie pruefen soll.

## Pruefung

```
PYTHONIOENCODING=utf-8 .venv/bin/python -m pytest \
    research_agent/tests/test_fulltext.py \
    research_agent/tests/test_fulltext_recovery.py \
    research_agent/tests/test_meta_extraction.py -q
```
Ergebnis: 85 passed. Im Lauf selbst: 0 Blocker nach dem Fix.

## Sicherung

`local_patches/database_20261209_source_text.py` ist die vollstaendige Kopie
des gepatchten Moduls.
