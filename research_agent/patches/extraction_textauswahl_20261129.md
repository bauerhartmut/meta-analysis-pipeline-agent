# extraction.py: ergebnispriorisierte Textauswahl verdrahten (2026-11-29)

**Entscheidung:** `research_agent/meta/extraction.py` bleibt gitignored. Der
Patch wandert nicht ins Repo; dokumentiert und pruefbar ist seine Wirkung.

## Anlass

Phase-2B-Lauf auf arXiv 2512.01431: S001 lieferte bei 24.000 Zeichen Budget
**0 Zeilen**, obwohl der Volltext die berichteten Werte enthaelt. Die
Diagnose (`data/meta_nachbau/arxiv_2512.01431/daten/textauswahl_diagnose.json`)
zeigte, dass `select_text` das Budget mit Prosa-Absaetzen fuellt, die
Themenbegriffe wiederholen, und den numerischen Ergebnisabsatz nie erreicht
(Zielabsatz 3,0 Punkte, bestbewerteter Absatz 101,0). Zusaetzlich lagen die
von `augment_document_text` angehaengten Tabellenbloecke hinter dem Ende der
Abschnittskarte und wurden nie bewertet.

## Ankerpunkt

`research_agent/meta/extraction.py`, zwei Stellen:

1. Importblock aus `..research.fulltext` (Arbeitsstand: Zeile 23 bis 26) -
   `select_text` wird durch `select_text_for_effects` ersetzt. `select_text`
   wird in dieser Datei sonst nicht verwendet.
2. `EffectExtractor._messages`, der Zweig
   `if len(body) > self.TEXT_BUDGET:` (Arbeitsstand: Zeile 407 bis 416) -
   der Aufruf geht an `select_text_for_effects`, mit denselben Argumenten
   (Text, Themenbegriffe, `self.TEXT_BUDGET`, Abschnitte).

## Wirkung

- Die Auswahl bevorzugt Absaetze mit berichteter Schaetzung (KI, p, t/F,
  M/SD, OR/HR, Effektgroesse) und ignoriert Stoppwoerter bei den
  Themen-Treffern; angehaengte Tabellenbloecke werden mitbewertet.
- **Unveraendert:** `TEXT_BUDGET` (24.000), der Prompt-Wortlaut, das
  Feldschema, die Feldreihenfolge, die Doppelpass-Logik, die
  Plausibilitaetspruefung und die Zitatpruefung gegen den Volltext.
- `select_text` selbst bleibt unangetastet; die Fakten-Extraktion
  (`memory/store.py`) arbeitet unveraendert weiter damit.
- Ohne die neue Funktion in `fulltext.py` scheitert der Import - der Patch
  ist nicht still wirksam, sondern laut.

## Pruefung

1. `python scripts/pruefe_report_patch.py` - Exit 0, Marker
   `select_text_for_effects` vorhanden.
2. `python -m pytest research_agent/tests/test_fulltext.py -q` - 43 Tests,
   davon vier neue in `TestSelectTextForEffects`.
3. A/B auf S001 (`scripts/phase2b_2512_textauswahl_s001.py`): alter Arm
   0 Zeilen, neuer Arm 15 Zeilen mit 15/15 im Prompt belegten Zitaten und
   den Werten `7.61 [4.66; 10.56]`, `t(695) = 5.06`. Beleg:
   `daten/pipeline_s001_textauswahl.json`, Bericht
   `data/meta_nachbau/arxiv_2512.01431/textauswahl_report.md`.

## Lokale Sicherung

`local_patches/extraction_20261129.py`, Arbeitsstand vom 2026-11-29.
Wiederherstellung durch Zurueckkopieren nach
`research_agent/meta/extraction.py`.

## Grenze

Bei einem frischen Klon fehlt die Verdrahtung, weil die Datei fehlt; die neue
Funktion in `research_agent/research/fulltext.py` ist committet und getestet,
aber ohne Aufrufer. Das Pruefskript meldet das als Exit 1 statt als stillen
Ausfall.
