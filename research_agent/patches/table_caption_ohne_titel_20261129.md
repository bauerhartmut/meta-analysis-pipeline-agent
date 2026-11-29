# table_extractor.py: Caption ohne Titel (2026-11-29)

**Entscheidung:** `research_agent/research/table_extractor.py` bleibt
gitignored. Der Patch wandert nicht ins Repo; dokumentiert und pruefbar ist
seine Wirkung.

## Anlass

Phase 2D, Schritt 1. Der Layoutadapter (`pdf_page_blocks`) lieferte fuer S004
**0 Bloecke**, obwohl `pypdf` im Layoutmodus die Spalten sauber rekonstruiert
(`Transportation  3.6 (0.64)  3.32 (0.78)  13.42*** ...`) und Seite 7 die
Caption `Table 2` traegt.

Ursache: `_caption_re` verlangte nach der Nummer zwingend einen Titel
(`(?P<title>\S.*)$`). Die Zeile `Table 2` allein - Titel auf der Folgezeile,
in diesem Paper die Regel - war damit keine Caption, und der Blockscan, der
an einer Caption oeffnet, uebersprang die Tabelle vollstaendig. Nach der
Korrektur: 1 Block.

## Ankerpunkt

`research_agent/research/table_extractor.py`:

1. `_caption_re`: `(?P<title>\S.*)$` -> `(?P<title>\S.*)?$`, mit Kommentar
   "Titel optional".
2. `find_table_blocks`: `title = m.group("title").strip()` ->
   `title = (m.group("title") or "").strip()`.
3. `_layout_page_blocks`, Caption-Aufbau: `m.group('title').strip()` ->
   `(m.group('title') or '').strip()`.

Die Nummer bleibt Pflicht, der Titel optional - "Table 2. Group means" und
"Table 2" oeffnen beide einen Block.

## Wirkung

* Layouttabellen mit reiner Nummern-Caption werden gefunden (S004: 0 -> 1).
* Der Text-Pfad bleibt unveraendert: Prosa wie "Table 2 reports the means."
  oeffnet weiterhin einen Block, der an der Prosa scheitert - wie vorher.
* Kein Block ohne Inhalt: die Mindestbedingung (`table_rows >= 3`,
  `len(body) >= 2`) ist unangetastet.

## Pruefung

1. `python scripts/pruefe_report_patch.py` - Exit 0, Marker "Titel optional".
2. `python -m pytest research_agent/tests/test_table_extractor.py -q` -
   21 Tests gruen, davon drei neu (`CaptionOhneTitelTest`).
3. Messung: `scripts/phase2d_s004_layout.py` - Layoutbloecke 0 -> 1.

## Lokale Sicherung

`local_patches/table_extractor_20261129_caption.py`, Arbeitsstand 2026-11-29.

## Grenze

Der Block bleibt ohne Zellen (0 Effektzellen): `_parse_layout_row` verlangt
ein `95% CI a to b`, `_parse_effect_line` ein Effektkeyword. Eine
ANOVA-Tabelle mit `M (SD)` hat beides nicht. Der Patch macht die Tabelle
sichtbar, nicht auswertbar - dafuer fehlt der M/SD-Zellparser.
