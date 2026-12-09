# extraction: Armwerte (M/SD je Bedingung) lesen (2026-12-09)

## Anlass

S006 druckt die berichteten Mittelwerte nur als Tabelle (`Msg. Eff. 3.59 0.87
... 3.42 1.01`), nicht als Differenz. Der Extraktor hatte fuer so eine Zeile
kein Feld: `effect` blieb leer, `check_plausibility` verwarf die Zeile mit
`kein Effektwert gelesen`, und `standardize` konnte sie auch in der
Sensitivitaet nicht umrechnen. Im Fensterlauf (2 Aufrufe) hat das Modell die
Tabelle deshalb nur als Fliesstext-`t`-Test gelesen.

Die Datenbank traegt die Armfelder seit dem Patch `database_armwerte_20261129.md`
(`arm1_label`, `arm1_mean`, `arm1_sd`, `arm2_*`). Sie wurden bisher nur vom
deterministischen PDF-Leser gefuellt.

## Betroffene Datei

`research_agent/meta/extraction.py` (gitignored, Sektion "Kernbausteine").

## Ankerpunkt

1. Prompt-Feldliste in `EffectExtractor._messages` (beide Reihenfolgen
   `effect_first` / `precision_first`): `arm1_label, arm1_mean, arm1_sd,
   arm2_label, arm2_mean, arm2_sd` stehen hinter `raw_value, raw_unit`.
2. Regel im Systemtext direkt nach dem `raw_value`-Punkt: eine Tabelle mit
   `M`/`SD` je Bedingung fuellt die Armfelder, `effect` bleibt leer, die
   Mittelwerte werden **nicht** subtrahiert.
3. `EffectExtractor._normalize`: die sechs Felder werden mitgelesen
   (`number()` fuer die Zahlen).
4. `EffectExtractor._store`: die sechs Felder gehen an `StudyEffect`.
5. `check_plausibility`: `kein Effektwert gelesen` und
   `unbekannter Effekttyp '(leer)'` greifen nicht mehr, wenn
   `convert.arm_werte(row)` alle vier Zahlen belegt.
6. Der Beispielsatz fuer "eine Zeile je Messmethode" nennt kein Instrument
   mehr (`by sleep diaries ... and actigraphy`); das Modell hatte den
   Beispieltext in ein `comparison` kopiert.

## Wirkung

* Eine gedruckte M/SD-Tabelle wird als Zeile mit Armwerten gespeichert, mit
  verifiziertem Zitat-Span. Ohne Fallzahl je Arm bleibt sie nicht poolbar -
  `standardize` meldet dann `Armwerte ohne Fallzahl je Arm - kein g aus M/SD`.
* Zeilen ohne Armwerte verhalten sich wie bisher: gleiche Gruende, gleiche
  Ablehnungen.

## Pruefung

* `python -m pytest research_agent/tests -q -k "meta or ..."`: 745 gruen.
* `python scripts/pruefe_report_patch.py`: Exit 0, Marker in `extraction.py`
  vollstaendig.
* S006-Fensterlauf: 8 Armzeilen, davon 5 mit vollem Paar; keine Zeile trifft
  die Spalte `None` (Spaltenfehler, siehe `11_s006_fensterlauf.md`). Die
  Sensitivitaet nutzt daher `reading.msd_paare`.
