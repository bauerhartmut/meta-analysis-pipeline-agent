"""Tests der Phase-3-Kandidatenpfade."""

from __future__ import annotations

from research_agent.harness_v4.candidates import (
    Candidate,
    CandidateFactory,
    DuplicateCandidateId,
    SemanticHypothesis,
    assert_unique_candidate_ids,
    audit,
    candidate_recall,
    generate_endpoint,
    generate_prose,
    generate_table,
    merge_paths,
)
from research_agent.harness_v4.document import build_document

DOCUMENT = """# Results

Table 1. Outcomes.

| Group | n | Mean | SD |
|---|---|---|---|
| Treatment | 20 | 12.4 | 3.1 |
| Placebo | 19 | 8.2 | 2.9 |

The mean score was 12.4 (SD 3.1) in the treatment group.
"""

RECORD = {
    "record_id": "test:1",
    "context": {"outcome": "score", "intervention": "treatment", "comparator": "placebo"},
    "gold": {"cells": [
        {"field": "comparator_mean", "arm": "comparator", "value": 8.2},
        {"field": "intervention_mean", "arm": "intervention", "value": 12.4},
        {"field": "intervention_events", "arm": "intervention", "value": 99},
    ]},
}


def _document():
    return build_document(DOCUMENT, "PMC_TEST")


def _run(record=RECORD):
    document = _document()
    factory = CandidateFactory(document.document_id, record["record_id"])
    paths = {
        "table": generate_table(document, record, factory),
        "prose": generate_prose(document, record, factory),
        "endpoint": generate_endpoint(document, record, factory),
    }
    merged = merge_paths(paths)
    return document, paths, merged


def test_tabellenpfad_zaehlt_jede_numerische_zelle_auf():
    document, paths, merged = _run()
    table = paths["table"]
    # 2 Zeilen x 4 Spalten, davon 6 numerische Zellen (n, Mean, SD je Zeile).
    assert len(table) == 6
    means = [c for c in table if "Mean" in c.context["header"]]
    assert {c.value_normalized for c in means} == {12.4, 8.2}
    treatment = next(c for c in means if c.value_normalized == 12.4)
    assert {h.field for h in treatment.hypotheses} == {"intervention_mean"}
    placebo = next(c for c in means if c.value_normalized == 8.2)
    assert {h.field for h in placebo.hypotheses} == {"comparator_mean"}
    # Eine reine SD-Spalte traegt den Mittelwert als zweite Lesart.
    sd = next(c for c in table if c.value_normalized == 3.1)
    assert {"intervention_mean", "intervention_standard_deviation"} <= {
        h.field for h in sd.hypotheses
    }
    assert all(c.source_refs for c in merged.candidates)


def test_tabellenkandidat_traegt_zeilen_und_segment_id():
    document = _document()
    factory = CandidateFactory(document.document_id, RECORD["record_id"])
    candidates = generate_table(document, RECORD, factory)
    table = document.tables[0]
    cell = table.rows[0][2]
    candidate = next(
        item for item in candidates
        if cell.cell_id in item.source_refs and item.value_normalized == 12.4
    )
    assert candidate.context["row_id"] == cell.row_id
    assert candidate.context["segment_id"] == cell.segment_id
    assert candidate.context["row_id"] == f"{table.table_id}/row:00"
    assert candidate.context["segment_id"] in document.sources


def test_ereignis_n_ueber_n_wird_zaehler_und_prozent_getrennt():
    document = build_document(
        """# Results

Table 1. Response.

| Group | Intervention (N = 23) n/N (%) | P value |
|---|---|---|
| Response | 17/23 (73.9) | 0.03 |
| No response | 6/23 (26.1) | 0.04 |
""",
        "PMC_EVENT",
    )
    factory = CandidateFactory(document.document_id, RECORD["record_id"])
    candidates = generate_table(document, RECORD, factory)
    numerator = next(c for c in candidates if c.value_normalized == 17.0)
    assert numerator.context["value_type"] == "n_over_N"
    assert numerator.context["denominator"] == "23"
    assert numerator.context["calculation"] == "17/23"
    assert {h.field for h in numerator.hypotheses} == {"intervention_events"}
    percentage = next(c for c in candidates if c.value_normalized == 73.9)
    assert percentage.context["value_type"] == "percentage"
    assert not any(h.statistic == "events" for h in percentage.hypotheses)


def test_abgeleiteter_zaehler_nur_mit_nenner():
    with_denominator = build_document(
        """# Results

| Group | Intervention (N = 40) % | P value |
|---|---|---|
| Response | 25.0% | 0.03 |
| No response | 75.0% | 0.04 |
""",
        "PMC_DERIVED",
    )
    factory = CandidateFactory(with_denominator.document_id, RECORD["record_id"])
    candidates = generate_table(with_denominator, RECORD, factory)
    derived = next(c for c in candidates if c.context.get("value_type") == "derived_count")
    assert derived.value_normalized == 10.0
    assert derived.context["denominator"] == "40"
    assert "25.0% * 40 / 100" in derived.context["calculation"]
    assert {h.field for h in derived.hypotheses} == {"intervention_events"}

    without = build_document(
        """# Results

| Group | Intervention % | P value |
|---|---|---|
| Response | 25.0% | 0.03 |
| No response | 75.0% | 0.04 |
""",
        "PMC_NODENOM",
    )
    factory = CandidateFactory(without.document_id, RECORD["record_id"])
    plain = generate_table(without, RECORD, factory)
    assert not any(
        c.context.get("value_type") == "derived_count" for c in plain
    )
    assert not any(h.statistic == "events" for c in plain for h in c.hypotheses)


def test_prosa_gruppengroesse_nur_an_der_zahl_selbst():
    document = build_document(
        """# Methods

In total 1400 participants were randomized into 5 groups; the treatment arm had n=456 participants.
""",
        "PMC_PROSE_N",
    )
    factory = CandidateFactory(document.document_id, RECORD["record_id"])
    candidates = generate_prose(document, RECORD, factory)
    by_value = {c.value_normalized: c for c in candidates}
    assert any(h.statistic == "group_size" for h in by_value[456.0].hypotheses)
    assert not any(h.statistic == "group_size" for h in by_value[1400.0].hypotheses)
    assert not any(h.statistic == "group_size" for h in by_value[5.0].hypotheses)


def test_kopfangabe_wird_eigener_kandidat_mit_kopf_source_id():
    document = build_document(
        """# Results

Table 1. Groups.

| Group | Intervention (N = 40) | Control (N = 37) |
|---|---|---|
| Mean | 12.4 | 8.2 |
""",
        "PMC_HEADER",
    )
    factory = CandidateFactory(document.document_id, RECORD["record_id"])
    candidates = generate_table(document, RECORD, factory)
    declared = [c for c in candidates if c.context.get("declared") == "group_size"]
    assert {c.value_normalized for c in declared} == {40.0, 37.0}
    assert {h.field for c in declared for h in c.hypotheses} == {
        "intervention_group_size", "comparator_group_size",
    }
    header_ids = {c.source_refs[0] for c in declared}
    assert all("/header:r01c" in source_id for source_id in header_ids)
    assert all(source_id in document.sources for source_id in header_ids)


def test_prosapfad_liest_zahl_und_streuung_aus_dem_satz():
    _, paths, _ = _run()
    prose = paths["prose"]
    mean = next(c for c in prose if c.value_normalized == 12.4)
    assert {h.field for h in mean.hypotheses} == {"intervention_mean"}
    sd = next(c for c in prose if c.value_normalized == 3.1)
    assert {h.field for h in sd.hypotheses} == {"intervention_standard_deviation"}
    # Der Prosa-Pfad liest keine Tabellenzelle.
    assert all(c.context.get("section") is not None for c in prose)


def test_endpunktpfad_liefert_die_ganze_spalte_nicht_top_k():
    _, paths, _ = _run()
    endpoint = paths["endpoint"]
    comparator_means = [
        c for c in endpoint
        if any(h.field == "comparator_mean" for h in c.hypotheses)
    ]
    # Beide Mittelwerte der Spalte, obwohl der Kopf den Arm nicht nennt.
    assert {c.value_normalized for c in comparator_means} == {12.4, 8.2}
    assert all(c.status == "ambiguous" for c in comparator_means)


def test_audit_benennt_nicht_abgedeckte_numerische_stellen():
    document, paths, merged = _run()
    report = audit(document, merged.candidates)
    assert report.numeric_cells == 6
    assert report.covered_cells == 6
    assert report.numeric_prose_sections >= 1
    # Nur der Prosaabschnitt fehlt, wenn man die Prosa-Kandidaten entfernt.
    without_prose = paths["table"] + paths["endpoint"]
    partial = audit(document, without_prose)
    assert partial.covered_cells == 6
    assert partial.covered_prose_sections == 0
    assert any(entry["kind"] == "prose" for entry in partial.uncovered)


def test_vereinigung_fuehrt_nur_exakte_dubletten_zusammen():
    hypothesis = SemanticHypothesis(field="intervention_mean", arm="intervention")
    base = dict(
        document_id="PMC_X", record_id="r", value_raw="5", value_normalized=5.0,
        source_refs=["cell/1"], hypotheses=[hypothesis],
    )
    left = Candidate(candidate_id="PMC_X|table|00001", generation_path="table",
                     generation_paths=["table"], **base)
    right = Candidate(candidate_id="PMC_X|endpoint|00001", generation_path="endpoint",
                      generation_paths=["endpoint"], **base)
    other_value = Candidate(candidate_id="PMC_X|endpoint|00002", generation_path="endpoint",
                            generation_paths=["endpoint"], **{**base, "value_raw": "6",
                                                              "value_normalized": 6.0})
    other_hypothesis = Candidate(
        candidate_id="PMC_X|endpoint|00003", generation_path="endpoint",
        generation_paths=["endpoint"],
        **{**base, "hypotheses": [SemanticHypothesis(field="comparator_mean", arm="comparator")]},
    )
    merged = merge_paths({"table": [left], "prose": [], "endpoint": [right, other_value, other_hypothesis]})
    assert merged.merged == 1
    assert len(merged.candidates) == 3
    merged_candidate = next(c for c in merged.candidates if c.value_normalized == 5.0
                            and {h.field for h in c.hypotheses} == {"intervention_mean"})
    assert sorted(merged_candidate.generation_paths) == ["endpoint", "table"]
    # Andere Werte und andere Hypothesen bleiben erhalten.
    assert {c.value_normalized for c in merged.candidates} == {5.0, 6.0}


def test_doppelte_kandidaten_id_bricht_ab():
    candidate = Candidate(
        candidate_id="PMC_X|table|00001", document_id="PMC_X", record_id="r",
        value_raw="1", value_normalized=1.0, generation_path="table",
    )
    try:
        assert_unique_candidate_ids([candidate, candidate])
    except DuplicateCandidateId:
        pass
    else:  # pragma: no cover
        raise AssertionError("doppelte ID wurde nicht erkannt")


def test_candidate_recall_trennt_wert_und_schluessel():
    document, _, merged = _run()
    metrics = candidate_recall([RECORD], {RECORD["record_id"]: merged.candidates})
    assert metrics["gold_cells"] == 3
    assert metrics["value_recall"]["hits"] == 2
    assert metrics["key_recall"]["hits"] == 2
    assert metrics["covered_by_no_path"] == 1
    # Pfadweise Ablation: Prosa kennt keinen 8.2-Mittelwert, Endpunkt beide.
    assert metrics["per_path"]["prose"]["key_recall"]["hits"] == 1
    assert metrics["per_path"]["endpoint"]["key_recall"]["hits"] == 2
    assert metrics["per_path"]["union"]["key_recall"]["hits"] == 2
