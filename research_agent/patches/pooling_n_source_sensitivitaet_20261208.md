# pooling: Herkunft der Armzahl und Sensitivitaets-Gate (2026-12-08)

## Anlass

Teil C der Metaanalyse-Pipeline. Die Fallzahl je Arm bekommt dieselbe
Behandlung wie die Praezisionsherkunft (`se_source`): sie traegt ihre Herkunft
im Datensatz, statt dass der Leser sie annimmt. Neu ist der dritte Fall -
Arme, die aus einem gedruckten Gesamt-N und einer gedruckten Gruppenzahl
abgeleitet sind (`derived_equal_split`). Diese Ableitung ist eine Annahme ueber
die Aufteilung und darf nicht unbemerkt in denselben Pool wie eine gedruckte
Armzahl geraten.

Der Anlass ist messbar: S002 druckt in Tabelle A.2/A.3 vier Bedingungen
(1272/1250/1305/1323 und 836/837/839/900), der Fliesstext nennt nur
Gesamtzahlen. Ohne getrennte Herkunft waeren "gedruckte Arme" und
"N/4 gerechnet" im Bericht nicht unterscheidbar.

## Betroffene Datei

`research_agent/meta/pooling.py` (gitignored, Abschnitt "Kernbausteine").

## Ankerpunkt

1. `def standardize(row: Dict, sensitivitaet: bool = False)` - der Parameter
   ist neu und hat einen Default, damit alle bestehenden Aufrufer unveraendert
   weiterlaufen.
2. Direkt hinter den beiden Pruefungen `kein Effektwert` / `kein Effekttyp`,
   also **vor** der Skalenkonvertierung, steht der Herkunftsblock: er liest
   `row["n_source"]` und verweigert `derived_equal_split`, solange
   `sensitivitaet` nicht gesetzt ist; ein unbekannter Wert wird ebenfalls
   verweigert. Der gespeicherte Wert wird nie umgeschrieben.
3. `def build_analysis(rows, outcomes=None, targets=None,
   sensitivitaet: bool = False)` reicht das Flag an `standardize` weiter.
4. Im Datensatz der standardisierten Zeile steht `"n_source"` neben
   `quote_start`: die Herkunft reist in den Bericht, statt nur im Lauf zu
   existieren.

## Wirkung

* `reported` und `table_reported` werden konvertiert und gepoolt wie bisher.
* `derived_equal_split` landet im Hauptlauf mit Grund
  "abgeleitete Armzahl (N/k) statt gedruckter Armzeile - nur in der
  Sensitivitaet" in `excluded`; erst `sensitivitaet=True` laesst die Zeile
  durch.
* Ein unbekannter `n_source`-Wert wird nicht gepoolt (Grund nennt den Wert).
* Zeilen ohne `n_source` verhalten sich exakt wie vorher: das Feld ist additiv.

## Pruefung

* `python -m pytest research_agent/tests/test_meta_table_arms.py` - 12 Tests,
  darunter `test_abgeleitete_arme_nur_in_der_sensitivitaet` und
  `test_gedruckte_herkunft_wird_regulaer_gepoolt`.
* `python scripts/pruefe_report_patch.py` - Exit 0 mit den neuen Markern
  `sensitivitaet: bool = False`, `abgeleitete Armzahl (N/k)` und
  `"n_source": str(row.get("n_source")`.
* `python scripts/repro_e2e_2512_tabellen_arme.py` - Offline-Lauf auf der
  Kopie von `lauf.db`: 8 S002-Zeilen erben Tabellen-Arme, 6 davon stehen
  danach auf `hedges_g`; die zwei uebrigen sind als Doppel-Extraktion
  widerspruechlich markiert und bleiben draussen (bestehendes Gate).

## Lokale Sicherung

`local_patches/pooling_20261208_n_source.py` - Stand der Datei nach dem Patch.
