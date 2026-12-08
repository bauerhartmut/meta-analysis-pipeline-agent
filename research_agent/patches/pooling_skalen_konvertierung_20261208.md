# pooling.py: Rohwerte nach Hedges' g konvertieren (2026-12-08)

**Entscheidung:** `pooling.py` bleibt gitignored (Kerndatei). Die Mathematik
liegt committet in `research_agent/meta/convert.py`, lokal ist nur die
Entscheidung, wann konvertiert werden darf. Derselbe Schnitt wie bei
`pool_gates.py` und `rve_weights.py`.

## Anlass

Der Reproduktionslauf zu arXiv 2512.01431 (`scripts/repro_e2e_2512.py`,
Befund in `berichte/03_abgleich_audit.md`) ergab **0 von 12** publizierten
Effekten auf der Hedges'-g-Skala. Fuenf Effekte hatte der Harness als
gedruckten Rohwert richtig gelesen - `b = -0.059`, `OR 1.812`, `M_diff 0.26` -
aber `standardize` gab jedem Wert seine eigene Einheit
(`raw:beta`, `log_ratio`, `raw:mean_diff`). Ein Pool ueber solche Zeilen mischt
Regressionskoeffizienten und Log-Odds und ist mit dem veroeffentlichten
Ergebnis nicht vergleichbar (Harness 0,5638 gegen Original 0,0226).

## Ankerpunkt

`research_agent/meta/pooling.py`:

- Neuer Helfer `_convert_to_g(row, kind, effect, se, low, high, level, n1, n2)`
  direkt vor `standardize`.
- Aufruf in `standardize` unmittelbar nach dem `if not kind:`-Riegel und
  **vor** den alten Skalenzweigen (`r` -> Fisher-z, `log_ratio`, `raw:<typ>`).
  Trifft der Helfer zu, ist die Zeile `hedges_g`.
- Der Helfer entscheidet nur ueber die Zutaten, gerechnet wird in
  `meta/convert.py`. Reihenfolge: 2x2-Tafel (beide Ereigniszahlen + beide
  Armzaehler) -> zwei Arme mit M/SD/n (`arm1_*`, `arm2_*` oder
  `n_treatment`/`n_control`) -> `mean_diff`/`beta` mit SE und beiden
  Armzahlen -> Verhaeltnismass (`_LOG_TYPES`) mit Intervall oder SE -> ein
  berichtetes `d` mit J-Korrektur.
- Kein neues Feld, keine Schema-Migration: `events_control` wird optional aus
  dem Zeilen-Dict gelesen.

## Wirkung

- Zeilen **mit** den Zutaten wandern auf `hedges_g`; Zeilen ohne sie bleiben
  exakt wie bisher. Das ist die Bedingung dafuer, dass die bestehenden
  Pooling-Tests unveraendert gruen bleiben: 431 passed, 0 geaendert.
- Keine Schaetzung: fehlt die Fallzahl je Arm, fehlt die Streuung oder fehlt
  das Intervall, wird **nicht** konvertiert. Die Zeile behaelt ihre Rohskala
  und ihren Grund - `standardize` erfindet keine Zutat.
- `r` bleibt der bestehende Fisher-z-Pfad. `convert.g_from_r` existiert und ist
  getestet, wird aber nicht automatisch angewandt: Fisher-z ist die exakte
  Transformation mit bekanntem Standardfehler, `2r/sqrt(1-r^2)` eine
  Approximation, die ohne J-Korrektur nicht besser ist.

## Pruefung

1. `PYTHONIOENCODING=utf-8 .venv/bin/python -m pytest
   research_agent/tests/test_meta_convert.py
   research_agent/tests/test_meta_deterministic_span.py -q` - 48 passed.
   Darin: die acht konvertierbaren Effekte gegen die Autorenwerte
   (`effect_size_reconstruction.json`), Toleranz 1e-6.
2. `pytest research_agent/tests -k "meta or determin or pooling or verif" -q`
   - 431 passed, 1459 deselected.
3. `python scripts/repro_e2e_2512_verifikation.py` - Offline-Lauf auf
   `repro_e2e_20261208/lauf.db`, Ergebnis in `berichte/04_verifikation.md`:
   fuenf der sechs Rohwerte konvertiert, drei unter 1e-6, die beiden
   S007-Effekte bei 2,4e-5 und 2,1e-4 (Standardfehler aus dem Intervall
   abgeleitet, nicht gedruckt) - dieselbe Formel mit dem gedruckten SE trifft
   1e-9.
4. `python scripts/pruefe_report_patch.py` - Exit 0; die Marker in `CHECKS`
   sind um `def _convert_to_g` und den Aufruf erweitert.

## Lokale Sicherung

`local_patches/pooling_20261208_konvertierung.py`.

## Grenze

Die sechs woertlich gelesenen Rohwerte tragen im Lauf **keine** Fallzahl je
Arm - der Harness hat sie nicht gelesen. Die Konvertierung greift dort
deshalb erst, wenn die Extraktion die Armzahlen mitliefert; im Offline-Lauf
stammen sie aus der Autorentabelle und sind als solche ausgewiesen. Das ist
der Unterschied zwischen "Formel belegt" und "Extraktion vollstaendig".
