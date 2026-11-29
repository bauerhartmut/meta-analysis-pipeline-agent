# extraction.py: deterministische Zweitlesung neben dem Modellpfad (2026-11-29)

**Entscheidung:** `research_agent/meta/extraction.py` bleibt gitignored. Der
Patch wandert nicht ins Repo; dokumentiert und pruefbar ist seine Wirkung.

## Anlass

Phase 5: Zwei Faelle sind keine Sprachaufgabe. Der Modellpfad liest aus der
ANOVA-Tabelle von S004 bei 24.000 und bei 60.000 Zeichen null Zeilen, waehrend
der Content-Stream dieselbe Tabelle Zelle fuer Zelle liest. Umgekehrt fehlt
dem Modell die Regressionstabelle mit benannten Spalten (S002, `Scale DVs
-0.059 0.025`). Beides soll ohne Modellaufruf in dieselbe Tabelle, aber als
eigene Zeilen mit eigener Herkunft.

## Ankerpunkt

`research_agent/meta/extraction.py`, Klasse `EffectExtractor`:

* die bisherige `extract(...)`-Methode heisst jetzt `_extract_llm(...)` und
  ist unveraendert;
* davor steht eine neue `extract(..., pdf_pfad: str = "")`, die den
  Modellpfad aufruft und - nur wenn `pdf_pfad` gesetzt ist - die
  deterministischen Zeilen aus `meta/deterministic.py` anhaengt;
* `_store_deterministic(...)` speichert diese Zeilen ueber
  `db.save_study_effects`, mit `extraction_kind='deterministic'`, eigener
  `extractor`-Kennung (`meta-deterministic/1`) und `confidence`.

## Wirkung

* Ohne `pdf_pfad` ist das Verhalten bitgleich zum Stand davor: ein Aufruf,
  keine zusaetzlichen Zeilen, keine zusaetzlichen Speichervorgaenge.
* Mit `pdf_pfad` entstehen zusaetzliche Zeilen, die weder die Modellzeilen
  ersetzen noch mit ihnen vermischt werden. Ein Armwert ist eine gelesene
  Zahl; `effect` bleibt `None`, wo die Fallzahl fehlt.
* Der Modellpfad, die Plausibilitaetspruefung, die Zitatpruefung, die
  Doppellesung und die Ablehnungsgruende sind unberuehrt.

## Pruefung

1. `python scripts/pruefe_report_patch.py` - Exit 0 (Marker `MAX_OUTPUT_TOKENS`,
   `last_failure`, `n_treatment`, `raw_unit` weiterhin vorhanden).
2. `pytest research_agent/tests/test_meta_deterministic.py -q` - 11 passed,
   darunter der Aufbau ohne PDF (`rows_for_document("", ...)`) und das echte
   S004-PDF.
3. `pytest research_agent/tests -k "meta or determin"` - 307 passed; darunter
   `test_meta_extraction.py`, das den Modellpfad ohne `pdf_pfad` prueft.

## Offen

`research_agent/orchestrator.py` (ebenfalls geschuetzt) ruft `extract` noch
ohne `pdf_pfad` auf. Bis zu diesem zweiten Patch ist die deterministische
Lesung in der Pipeline (`scripts/phase5_pipeline_lauf.py`) aktiv, nicht im
Standardlauf. Der Patch ist bewusst nicht mitgeliefert worden, weil er ohne
eigenen Pruefschritt nicht belegbar waere.

## Lokale Sicherung

`local_patches/extraction_20261129_deterministisch.py` (gitignored).
