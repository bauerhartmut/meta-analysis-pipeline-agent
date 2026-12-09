# pooling: Armzeilen ohne Effektwert umrechnen (2026-12-09)

## Anlass

Eine Zeile, die `M` und `SD` je Bedingung traegt, nennt keinen Effekt und
keinen Effekttyp. `standardize` brach bei `effect is None` mit
`kein Effektwert` ab, bevor die Armumrechnung (`g_from_means`) ueberhaupt
erreicht war. Damit war jede gedruckte Mittelwerttabelle aussichtslos - auch
mit Fallzahl je Arm.

## Betroffene Datei

`research_agent/meta/pooling.py` (gitignored, Sektion "Kernbausteine").

## Ankerpunkt

1. In `standardize` direkt vor den beiden Pruefungen `kein Effektwert` /
   `kein Effekttyp`: `from .convert import arm_werte`, dann `arme =
   arm_werte(row)`. Beide Pruefungen greifen nur noch, wenn die Zeile **keine**
   vier Armwerte traegt.
2. Direkt nach dem Block der Skalenkonvertierung, vor dem `r`-Zweig: traegt
   eine Zeile Armwerte, aber die Umrechnung ging nicht auf (keine Fallzahl je
   Arm), lautet der Grund `Armwerte ohne Fallzahl je Arm - kein g aus M/SD`.
3. Der Herkunftsblock (`n_source`, `derived_equal_split`) bleibt **hinter**
   beiden Stellen: eine Armzeile mit abgeleiteter Armzahl wird weiterhin nur in
   der Sensitivitaet konvertiert.

## Wirkung

* Armzeile + gedruckte Fallzahl je Arm -> `hedges_g` (bisher: `kein
  Effektwert`).
* Armzeile + abgeleitete Armzahl -> nur `sensitivitaet=True` (unveraendert).
* Armzeile ohne Fallzahl -> eigener, benannter Grund statt `kein Effektwert`.
* Alle anderen Zeilen unveraendert.

## Pruefung

* `python -m pytest research_agent/tests -q -k "meta or ..."`: 745 gruen,
  darunter `test_vererbung_macht_die_zeile_konvertierbar`.
* `python scripts/pruefe_report_patch.py`: Exit 0 (14 Marker in `pooling.py`).
* S006: Armzeile mit 187/187 ergibt `g = 0.1953151`, identisch mit der
  Rechnung aus den gedruckten Tabellenwerten.
