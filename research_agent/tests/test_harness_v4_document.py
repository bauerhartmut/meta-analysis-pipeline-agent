"""Phase 1: Dokument- und Quellenmodell (v4).

Die Fixtures bilden die Fehlerklassen aus Phase 0 nach: zusammengefasste
Spanner-Kopfzeilen (17 Armfaelle), Tabellenfortsetzung, Fussnotenbindung und
stabile Source-IDs. Ein Test auf dem echten Korpus prueft die Woertlichkeit
der Zellpositionen.
"""

from __future__ import annotations

import json
from pathlib import Path

from research_agent.harness_v4.document import build_document, header_paths

REPO = Path(__file__).resolve().parents[2]
RECORDS = REPO / "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl"

SPANNER = """# Results

Table 1. Scores by group.

| | Intervention | | | Comparator | | |
|---|---|---|---|---|---|---|
| | n | Mean | SD | n | Mean | SD |
|---|---|---|---|---|---|---|---|
| Score | 12 | 5.1 | 1.2 | 10 | 4.8 | 1.0 |

Values are mean (SD).
"""

CONTINUED = """# Results

Table 2. Outcomes.

| Group | n | Mean |
|---|---|---|
| A | 5 | 1.2 |

Table 2 (continued).

| Group | n | Mean |
|---|---|---|
| B | 6 | 1.4 |
"""

FOOTNOTE = """# Results

Table 3. Adverse events.

| Group | n | Events |
|---|---|---|
| A | 5 | 2* |

* Adjusted for age.
"""


def test_spanner_kopf_wird_je_spalte_vererbt():
    document = build_document(SPANNER, "PMC_TEST")
    table = document.tables[0]
    # Der Spanner steht in der Kopfzeile, nicht als Datenzeile.
    assert len(table.rows) == 1
    paths = table.header_paths
    assert paths[1] == ["Intervention", "n"]
    assert paths[2] == ["Intervention", "Mean"]
    assert paths[4] == ["Comparator", "n"]
    assert paths[5] == ["Comparator", "Mean"]
    # Die Zelle kennt ihren Weg, nicht nur den Spaltenindex.
    assert table.rows[0][2].header_path == ["Intervention", "Mean"]


def test_header_paths_vererbt_nur_zwischen_belegten_zellen():
    paths = header_paths([["", "A", "", "B", ""]], 5)
    assert paths[0] == []
    assert paths[1] == ["A"]
    assert paths[2] == ["A"]
    assert paths[3] == ["B"]
    assert paths[4] == ["B"]


def test_fortsetzung_bleibt_verknuepft():
    document = build_document(CONTINUED, "PMC_CONT")
    assert len(document.tables) == 1
    table = document.tables[0]
    assert [row[0].text for row in table.rows] == ["A", "B"]
    assert table.segments and table.segments[0]["row_start"] == 1
    assert table.segments[0]["kind"] == "continuation"
    assert table.segments[0]["source_table_id"]
    # Der Kopf der Fortsetzung wurde nicht als Datenzeile gezaehlt.
    assert table.header_paths[0] == ["Group"]
    assert table.header_paths[1] == ["n"]


def test_zeilen_und_segmente_haben_eigene_source_ids():
    document = build_document(CONTINUED, "PMC_SEG")
    table = document.tables[0]
    first, second = table.rows[0][0], table.rows[1][0]
    assert first.row_id == f"{table.table_id}/row:00"
    assert second.row_id == f"{table.table_id}/row:01"
    assert first.row_id in document.sources
    assert second.row_id in document.sources
    # Die Fortsetzung beginnt ein neues Segment; beide Zellen verweisen darauf.
    assert first.segment_id != second.segment_id
    assert first.segment_id in document.sources
    assert second.segment_id in document.sources
    assert second.segment_id == table.segments[0]["segment_id"]
    segment_ref = document.sources[second.segment_id]
    assert segment_ref.kind.value == "table_segment"
    assert segment_ref.locator == "rows:1-2"


def test_fussnote_wird_an_zelle_gebunden():
    document = build_document(FOOTNOTE, "PMC_NOTE")
    table = document.tables[0]
    cell = table.rows[0][2]
    assert cell.footnote_ids, "Zelle mit Marker muss die Fussnote tragen"
    note = table.footnotes[0]
    assert note.footnote_id == cell.footnote_ids[0]
    assert document.source(note.source_id).text.startswith("* Adjusted")


def test_source_ids_sind_stabil_und_aufloesbar():
    first = build_document(SPANNER, "PMC_TEST")
    second = build_document(SPANNER, "PMC_TEST")
    assert list(first.sources) == list(second.sources)
    for table in first.tables:
        for cell in table.cells():
            ref = first.source(cell.source_id)
            assert ref is not None
            assert ref.text == cell.text
            if cell.char_start >= 0:
                assert first.text[cell.char_start:cell.char_end] == cell.text
    assert first.verify()["ok"], first.verify()["problems"]


def test_keine_strukturverluste():
    document = build_document(SPANNER, "PMC_TEST")
    report = document.structure_report()
    assert report["cells"] == 7  # 1 Datenzeile x 7 Spalten
    assert report["multi_level_headers"] == 1
    assert document.verify()["ok"]


def test_echter_korpus_ist_verbatim():
    if not RECORDS.exists():
        return
    record = next(
        json.loads(line) for line in RECORDS.read_text(encoding="utf-8").splitlines()
        if line.strip() and json.loads(line).get("record_id") == "yun2024:1"
    )
    path = REPO / record["document"]["path"]
    if not path.exists():
        return
    document = build_document(
        path.read_text(encoding="utf-8", errors="replace"),
        record["document"]["id"],
        path=str(path),
    )
    report = document.verify()
    assert report["ok"], report["problems"]
    assert document.structure_report()["tables"] >= 1
