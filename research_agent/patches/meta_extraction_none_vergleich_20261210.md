# Patch: `check_plausibility` vergleicht `effect` ohne `None`-Pruefung

**Datum:** 2026-12-10
**Datei:** `research_agent/meta/extraction.py` (gitignored, Zeile 75 in `.gitignore`)
**Anlass:** autonomer Lauf `data/meta_nachbau/autonom_e2e_20261210/`

## Befund

`check_plausibility` prueft den Effektwert erst gegen die Grenzen, dann gegen
den Typ. Eine Zeile kann aber einen Typ **ohne** Effektwert tragen: das ist
die Armzeile (M und SD je Bedingung), fuer die `arm_werte(row)` wahr ist und
die den frueheren Rueckgabepfad "kein Effektwert gelesen" ueberspringt. Der
Typ-Check lief dann in einen Vergleich mit `None`:

```
TypeError: '<=' not supported between instances of 'float' and 'NoneType'
```

Im Lauf `autonom_e2e_20261210` traf das PMC10337741: die Extraktion brach mit
diesem Fehler ab, die Quelle lieferte 0 Zeilen, und der Schritt wurde
umsonst wiederholt (4 Modellaufrufe ohne Ergebnis).

## Ankerpunkt

```python
    if kind == "r" and effect is not None and not -1.0 <= effect <= 1.0:
        return "r liegt außerhalb von [-1, 1]"
    if kind in ("or", "rr", "hr") and effect is not None and effect <= 0:
        return f"{kind} muss positiv sein"
```

Vorher standen dort `kind == "r" and not -1.0 <= effect <= 1.0` und
`kind in ("or", "rr", "hr") and effect <= 0`.

## Wirkung

- Eine Armzeile mit gesetztem Typ wird nicht mehr als Absturz gelesen; sie
  laeuft durch die uebrigen Pruefungen und bleibt als Armzeile nutzbar.
- Kein Gate wurde gelockert: die Grenzpruefung gilt unveraendert fuer jeden
  gesetzten Effektwert. Eine Zeile **ohne** Wert wird weiterhin abgelehnt,
  sobald sie keine Armwerte traegt.

## Pruefung

```
PYTHONIOENCODING=utf-8 .venv/bin/python -m pytest \
    research_agent/tests/test_meta_extraction.py -q
PYTHONIOENCODING=utf-8 .venv/bin/python scripts/pruefe_report_patch.py
```

## Sicherung

`local_patches/meta_extraction_20261210.py` ist die vollstaendige Kopie des
gepatchten Moduls.
