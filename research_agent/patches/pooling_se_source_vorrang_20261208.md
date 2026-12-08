# pooling.py: gedruckter Standardfehler vor CI-Rundung (2026-12-08)

**Entscheidung:** `pooling.py` bleibt gitignored (Kerndatei). Lokal ist nur
eine Vorrangregel, kein neuer Rechenweg: die Formel liegt unveraendert in
`meta/convert.py`.

## Anlass

Der Offline-Lauf `scripts/repro_e2e_2512_verifikation.py` traf fuenf der sechs
publizierten Effekte auf 1e-10 genau und blieb bei S007 bei 2,4e-5 und 2,1e-4
stehen. Die Trennrechnung zeigte: dieselbe Formel mit dem **gedruckten**
Standardfehler trifft 2e-9. Die Abweichung war also keine Formelungenauigkeit,
sondern eine ungenauere Eingabe - ein aus gerundeten Intervallgrenzen
gerechneter SE (S007: 0.948997 statt gedruckt 0.95).

Im Bestand war das nicht unterscheidbar: `se` traegt die Zahl, aber nicht ihre
Herkunft. Damit ist auch nicht pruefbar, ob eine Zeile ihre Praezision aus dem
Text oder aus einer Ableitung hat.

## Ankerpunkt

`research_agent/meta/pooling.py`:

- In `_convert_to_g` unmittelbar nach dem `from .convert import`-Block: steht
  `se_source == "reported"` und ist `se` gesetzt, werden `low`/`high` auf
  `None` gesetzt. Damit geht der gedruckte Standardfehler der aus Grenzen
  gerechneten Streuung vor (betrifft den Verhaeltnismass-Zweig, wo `g_from_or`
  sonst das Intervall bevorzugt).
- `se_source` selbst wird **nicht** umgeschrieben: die Herkunft bleibt, wie sie
  gelesen wurde. Die Regel aendert nur, welche der beiden vorliegenden Zahlen
  in die Konvertierung geht.

## Wirkung

- Zeilen ohne `se_source` (alle bestehenden) verhalten sich exakt wie bisher:
  kein Test aendert sich.
- Neu gelesene Zeilen tragen ihre Herkunft: `reported` (gedruckt),
  `derived_from_ci` (aus Grenzen), `derived_from_means` (aus Armstreuungen),
  `derived_from_p` (aus einem p-Wert). Die Menge steht im Docstring von
  `models.StudyEffect.se_source`.
- Bei `mean_diff`/`beta` ist der Vorrang wirkungslos, weil dort ohnehin nur
  `se` in `g_from_difference` geht - die Herkunft ist dann reine
  Dokumentation, und genau dort liegt der S007-Fall.

## Pruefung

1. `pytest research_agent/tests/test_meta_se_source.py -q` - Roundtrip,
   Vorrang, Herkunft.
2. Meta-Suite: `pytest research_agent/tests -k "meta or determin or pooling
   or verif" -q`.
3. `python scripts/repro_e2e_2512_verifikation.py` - der Bericht weist je
   Effekt `se_source` und die Praezisionsquelle aus.
4. `python scripts/pruefe_report_patch.py` - Exit 0.

## Lokale Sicherung

`local_patches/pooling_20261208_konvertierung.py` (Stand nach dieser Aenderung
neu gezogen) plus `local_patches/pooling_20261208_se_source.py`.

## Grenze

Die Regel behebt keine fehlende Zutat. Sie macht nur sichtbar und wirksam,
welche Praezision berichtet wurde. Fehlt der gedruckte SE, bleibt es bei der
Ableitung - das steht dann als `derived_from_ci` in der Zeile.
