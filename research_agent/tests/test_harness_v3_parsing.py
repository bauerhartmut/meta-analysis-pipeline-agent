"""Harness v3 - Stufe 1-3: Ingestion, Parsing, Evidence Index (Auftrag §4-§6)."""

from __future__ import annotations

import pytest

from research_agent.harness_v3.evidence_index import EvidenceIndex
from research_agent.harness_v3.ingestion import document_id_for, duplicate_report, ingest
from research_agent.harness_v3.parsing import (
    merge_continued_tables,
    parse_jats,
    parse_markdown,
)
from research_agent.harness_v3.schema import DocumentStatus, UnitKind

from .harness_v3_data import (
    BINARY_MD,
    CONTINUED_MD,
    MAIN_MD,
    MULTIARM_MD,
    REGION_MD,
    index_for,
    record,
)


def test_two_level_header_keeps_region_and_n():
    parsed = parse_markdown(REGION_MD, "PMC1")
    assert len(parsed.tables) == 1
    table = parsed.tables[0]
    assert table.label == "1"
    assert len(table.header_rows) == 2
    header = table.header
    assert header[1] == "Eastern Europe / (n = 24)"
    assert header[4] == "Overall / (n = 167)"
    assert len(table.rows) == 2


def test_prose_table_reference_is_not_a_table():
    text = "Table 1 shows the results of the sensitivity analysis."
    parsed = parse_markdown(text, "PMC2")
    assert parsed.tables == []


def test_footnote_is_linked_to_the_table():
    parsed = parse_markdown(MAIN_MD, "PMC3")
    table = parsed.tables[0]
    assert table.footnotes, "Fussnote 'Values are mean (SD)' muss an der Tabelle haengen"
    assert table.footnotes[0].footnote_id.startswith(table.table_id)


def test_row_group_for_indented_rows():
    text = (
        "**Table 1.** Demographics\n\n"
        "| Variables | Drug | Placebo |\n|---|---|---|\n"
        "| Gender |  |  |\n"
        "| Female | 13 (33) | 15 (38) |\n"
    )
    table = parse_markdown(text, "PMC4").tables[0]
    labels = [row[0].row_group for row in table.rows]
    assert labels[0] == "Gender"
    assert labels[1] == "Female"


def test_continued_table_is_merged():
    parsed = parse_markdown(CONTINUED_MD, "PMC5")
    assert len(parsed.tables) == 1, "Table 3 (continued) gehoert zur vorigen Tabelle"
    labels = [r[0].text for r in parsed.tables[0].rows]
    assert labels == ["Headache", "Nausea"]


def test_merge_continued_requires_same_label():
    first = parse_markdown(
        "**Table 1.** A\n\n| x | Drug |\n|---|---|\n| y | 1 |\n", "PMC6"
    ).tables[0]
    second = parse_markdown(
        "**Table 2 (continued).** B\n\n| x | Drug |\n|---|---|\n| z | 2 |\n", "PMC7"
    ).tables[0]
    assert len(merge_continued_tables([first, second])) == 2


def test_evidence_ids_positions_and_hashes():
    index = index_for(MAIN_MD)
    summary = index.summary()
    assert summary["tables"] == 1
    cell_id = f"{index.table_objects[next(iter(index.table_objects))].table_id}_cell_00_01"
    unit = index.get(cell_id)
    assert unit is not None
    assert unit.kind is UnitKind.TABLE_CELL
    assert len(unit.content_hash) == 64
    assert unit.start >= 0 and index.text[unit.start:unit.end] == "128.4 (12.1)"
    ok, position = index.verbatim_ok(cell_id, "128.4")
    assert ok and position >= 0
    ok, _ = index.verbatim_ok(cell_id, "999.9")
    assert not ok


def test_lexical_and_structural_search_are_deterministic():
    index = index_for(BINARY_MD)
    first = index.lexical_search("responders control")
    second = index.lexical_search("responders control")
    assert first == second
    assert first, "lexikalische Suche muss Treffer liefern"


def test_jats_table_is_parsed():
    xml = (
        "<article><body><table-wrap><label>Table 1</label>"
        "<caption><p>Blood pressure</p></caption><table>"
        "<tr><th>Variable</th><th>Drug</th></tr>"
        "<tr><td>SPB</td><td>128.4 (12.1)</td></tr></table>"
        "<table-wrap-foot><p>Values are mean (SD).</p></table-wrap-foot>"
        "</table-wrap></body></article>"
    )
    parsed = parse_jats(xml, "PMC7900")
    assert len(parsed.tables) == 1
    table = parsed.tables[0]
    assert table.parser_source == "jats"
    assert table.label == "Table 1"
    assert table.header == ["Variable", "Drug"]
    assert table.footnotes and "mean" in table.footnotes[0].text


def test_ingestion_hashes_and_identity_status(tmp_path):
    document = tmp_path / "PMC1.md"
    document.write_text(MAIN_MD, encoding="utf-8")
    records = [
        record(document_id="PMC1", path=str(document), record_id="r1"),
        record(document_id="PMC1", path=str(document), record_id="r2"),
        {
            "record_id": "r3",
            "document": {"id": "", "path": ""},
            "context": {},
        },
    ]
    documents, notes = ingest(records, repo_root=tmp_path)
    by_id = {d.document_id: d for d in documents}
    assert by_id["PMC1"].record_ids == ["r1", "r2"]
    assert len(by_id["PMC1"].file_hash) == 64
    unresolved = [d for d in documents if d.status is DocumentStatus.IDENTITY_UNRESOLVED]
    assert len(unresolved) == 1 and unresolved[0].unresolved_reason
    report = duplicate_report(documents)
    assert report["documents"] == 2
    assert report["records"] == 3
    assert notes == []


def test_document_id_prefers_pmc_then_doi():
    assert document_id_for({"document": {"id": "PMC123"}}) == "PMC123"
    assert document_id_for({"document": {"doi": "https://doi.org/10.1/ABC"}}) == "doi:10.1/abc"
    assert document_id_for({"document": {}}) == ""
