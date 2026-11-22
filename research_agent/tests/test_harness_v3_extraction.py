"""Harness v3 - Stufe 4-7: Retrieval, Kandidaten, Semantik, Verifikation."""

from __future__ import annotations

import pytest

from research_agent.harness_v3.candidates import (
    DuplicateCandidateId,
    NullCandidateExtractor,
    arm_from_header,
    assert_unique_candidate_ids,
    classify_column_kind,
    table_candidates,
    extract_candidates,
)
from research_agent.harness_v3.evidence_index import EvidenceIndex
from research_agent.harness_v3.parsing import parse_markdown
from research_agent.harness_v3.retrieval import build_queries, retrieve, retrieve_record
from research_agent.harness_v3.schema import (
    Candidate,
    CandidateState,
    RetrievalQuery,
    VerificationOutcome,
)
from research_agent.harness_v3.semantic import (
    classify_design,
    classify_statistic,
    detect_design,
    normalize_unit,
)
from research_agent.harness_v3.verification import verify, verify_all

from .harness_v3_data import (
    BINARY_MD,
    CROSSOVER_MD,
    IQR_MD,
    MAIN_MD,
    MULTIARM_MD,
    index_for,
    record,
)


def _extract(text: str, **kwargs):
    rec = record(**kwargs)
    index = index_for(text, rec["document"]["id"])
    candidates, stats = extract_candidates(index, rec, document_id=rec["document"]["id"])
    return rec, index, candidates, stats


def _find(candidates, field_name):
    return [c for c in candidates if c.field == field_name]


TWO_TABLES_MD = """
## Table 1

| Outcome | Intervention | Control |
|---|---|---|
| Weight | 1.0 (0.5) | 2.0 (0.6) |

## Table 2

| Outcome | Intervention | Control |
|---|---|---|
| Weight | 3.0 (0.7) | 4.0 (0.8) |
"""


def test_candidate_ids_sind_je_record_eindeutig():
    """Zwei Tabellen desselben Records duerfen keine ID doppelt vergeben."""
    _, _, candidates, _ = _extract(TWO_TABLES_MD)
    ids = [c.candidate_id for c in candidates]
    assert len(ids) == len(set(ids))
    means = [c.candidate_id for c in _find(candidates, "intervention_mean")]
    assert len(means) == len(set(means)) == 2


def test_doppelte_candidate_id_bricht_ab():
    first = Candidate(
        candidate_id="R:intervention_mean:001", document_id="PMC1",
        field="intervention_mean", arm="intervention",
    )
    second = Candidate(
        candidate_id="R:intervention_mean:001", document_id="PMC1",
        field="intervention_mean", arm="comparator",
    )
    assert_unique_candidate_ids([first], record_id="R")
    with pytest.raises(DuplicateCandidateId):
        assert_unique_candidate_ids([first, second], record_id="R")


def test_continuous_table_yields_mean_and_sd_per_arm():
    _, _, candidates, stats = _extract(MAIN_MD)
    means = _find(candidates, "intervention_mean")
    assert {round(c.value, 4) for c in means if c.value} == {128.4, 56.2}
    sds = [c for c in _find(candidates, "intervention_standard_deviation") if c.value]
    assert {round(c.value, 4) for c in sds} == {12.1, 8.1}
    comp = [c for c in _find(candidates, "comparator_mean") if c.value]
    assert 134.2 in {round(c.value, 4) for c in comp}
    assert all(c.raw_value for c in means), "Rohwert muss woertlich erhalten bleiben"
    assert stats.tables_seen == 1


def test_group_size_row_is_detected():
    _, _, candidates, _ = _extract(MAIN_MD)
    sizes = [c for c in _find(candidates, "intervention_group_size") if c.value]
    assert sizes and round(sizes[0].value, 4) == 120.0
    assert sizes[0].statistic == "count"


def test_binary_table_reads_event_counts_not_means():
    _, _, candidates, _ = _extract(
        BINARY_MD,
        intervention="drug",
        comparator="control",
        outcome="responders",
        outcome_type="binary",
    )
    events = [c for c in _find(candidates, "intervention_events") if c.value]
    assert events and round(events[0].value, 4) == 42.0
    assert events[0].statistic == "event_count"
    assert not [c for c in _find(candidates, "intervention_mean") if c.value]


def test_missing_fields_are_not_found_not_null():
    _, _, candidates, stats = _extract(MAIN_MD)
    missing = [c for c in candidates if c.state is CandidateState.NOT_FOUND]
    assert {c.field for c in missing} == {"intervention_events", "comparator_events"}
    assert all(c.value is None for c in missing)
    assert stats.not_found == 2


def test_header_statistic_se_and_iqr_are_recognised():
    assert classify_statistic("Mean (SD)") == "standard_deviation"
    assert classify_statistic("Median (IQR)") == "iqr"
    assert classify_statistic("Mean (SE)") == "standard_error"
    assert classify_statistic("Score") == "unknown"


def test_unit_scaling_only_with_documented_rule():
    unit, factor, rule = normalize_unit("Values are ×10³ cells/L")
    assert (unit, factor) == ("x1000", 1000.0)
    assert rule == "RULE-SCALE-1000"
    unit, factor, rule = normalize_unit("Age in years")
    assert (unit, factor, rule) == ("", 1.0, "")


def test_gold_agnostic_query_rejects_unknown_field():
    with pytest.raises(ValueError):
        RetrievalQuery(field="intervention_median_iqr")
    with pytest.raises(ValueError):
        RetrievalQuery(field="intervention_mean", arm="third_arm")


def test_queries_never_touch_gold():
    rec = record(gold=[{"field": "intervention_mean", "arm": "intervention", "value": 128.4}])
    queries = build_queries(rec)
    assert len(queries) == 8
    assert all("value" not in q.to_dict() for q in queries)
    assert all("gold" not in str(q.to_dict()).lower() for q in queries)


def test_retrieval_prefers_table_cells_for_a_field():
    rec = record()
    index = index_for(MAIN_MD)
    results = retrieve_record(index, rec)
    hits = results["intervention_mean"].hits
    assert hits, "es muss Fundstellen geben"
    assert any("_cell_" in hit.evidence_id for hit in hits)


def test_verification_requires_verbatim_evidence():
    rec, index, candidates, _ = _extract(MAIN_MD)
    good = next(c for c in candidates if c.field == "intervention_mean" and c.value and abs(c.value - 128.4) < 1e-9)
    result = verify(good, index, context=rec["context"])
    assert result.outcome is VerificationOutcome.VERIFIED
    assert "woertlich" in result.reasons

    forged = Candidate(
        candidate_id="forged", document_id=good.document_id, raw_value="777.7",
        value=777.7, field="intervention_mean", arm="intervention",
        evidence_ids=good.evidence_ids,
    )
    assert verify(forged, index, context=rec["context"]).outcome is VerificationOutcome.REJECTED


def test_verification_rejects_wrong_arm_column():
    rec = record(intervention="amlodipine", comparator="placebo")
    index = index_for(MAIN_MD)
    cell_id = next(
        eid for eid, unit in index.units.items()
        if unit.kind.value == "table_cell" and unit.header == "Placebo" and unit.text == "134.2 (13.5)"
    )
    wrong = Candidate(
        candidate_id="wrong-arm", document_id="PMC9000001", raw_value="134.2",
        value=134.2, field="intervention_mean", arm="intervention",
        evidence_ids=[cell_id],
    )
    result = verify(wrong, index, context=rec["context"])
    assert result.outcome is VerificationOutcome.REJECTED
    assert "falscher_arm" in result.checks["arm"]


def test_verification_rejects_baseline_row():
    rec, index, candidates, _ = _extract(MAIN_MD)
    age = next(c for c in candidates if c.field == "intervention_mean" and c.value and abs(c.value - 56.2) < 1e-9)
    result = verify(age, index, context=rec["context"])
    assert result.outcome is VerificationOutcome.REJECTED
    assert "zeile_beschreibt_baseline_eigenschaft" in result.reasons
    assert result.checks["baseline"] == "baseline_eigenschaft"


def test_verification_rejects_statistic_mismatch():
    text = (
        "**Table 1.** Scores\n\n"
        "| Variables | Mean (SE) |\n|---|---|\n| Score | 5.1 (0.4) |\n"
    )
    index = EvidenceIndex.from_parsed(parse_markdown(text, "PMCSE"))
    cell_id = next(
        eid for eid, unit in index.units.items()
        if unit.kind.value == "table_cell" and unit.text == "5.1 (0.4)"
    )
    candidate = Candidate(
        candidate_id="se-as-sd", document_id="PMCSE", raw_value="0.4", value=0.4,
        field="intervention_standard_deviation", arm="intervention",
        statistic="standard_deviation", evidence_ids=[cell_id],
    )
    result = verify(candidate, index, context={"intervention": "drug"})
    assert result.outcome is VerificationOutcome.REJECTED
    assert "kopf_nennt_standard_error_statt_sd" in result.reasons


def test_median_iqr_table_keeps_statistic_visible():
    _, index, candidates, _ = _extract(
        IQR_MD, outcome="pain score", intervention="intervention", comparator="control"
    )
    sds = [c for c in _find(candidates, "intervention_standard_deviation") if c.value]
    assert sds and sds[0].statistic == "iqr"


def test_crossover_design_is_detected_and_flagged():
    context = detect_design(parse_markdown(CROSSOVER_MD, "PMCX").text)
    assert context.design == "crossover"
    rec, index, candidates, _ = _extract(
        CROSSOVER_MD, intervention="intervention", comparator="control", outcome="pain score"
    )
    sd = next(c for c in candidates if c.field == "intervention_standard_deviation" and c.value)
    from research_agent.harness_v3.semantic import semantic_findings

    findings = semantic_findings(
        sd.field, sd.arm, sd.statistic, sd.unit_normalized,
        index.get(sd.evidence_ids[0]).header, index.get(sd.evidence_ids[0]).row_label,
        sd.evidence_ids, context=context,
    )
    assert any(f.rule_id == "H3-SEM-007" for f in findings)


def test_multi_arm_table_does_not_force_unclear_arm():
    _rec, _index, candidates, _stats = _extract(
        MULTIARM_MD, intervention="drug a", comparator="placebo", outcome="hba1c"
    )
    values = {round(c.value, 4) for c in candidates if c.value}
    assert 7.1 in values and 7.9 in values
    assert 7.4 not in values, "der dritte Arm ist keinem Zielarm zugeordnet"


def test_arm_from_header_generic_terms():
    context = {"intervention": "amlodipine", "comparator": "placebo"}
    assert arm_from_header("Intervention", "", context) == "intervention"
    assert arm_from_header("Control", "", context) == "comparator"
    assert arm_from_header("P value", "", context) == ""
    assert classify_column_kind("Intervention", "N") == "group_size"


def test_null_extractor_returns_nothing():
    rec = record()
    index = index_for(MAIN_MD)
    assert NullCandidateExtractor().extract(rec, "intervention_mean", [], index) == []


REGION_MD = """
**Table 1.** Myocardial infarctions by region.

| Clinical scenario | Eastern Europe / (n = 24) | Latin America / (n = 8) |
| --- | --- | --- |
| Percutaneous coronary intervention related | 0 (0) | 1 (12.5) |
| Peri-death infarction | 6 (25) | 2 (25) |
"""


def test_regionstabelle_liefert_weder_arm_noch_gruppengroesse():
    """Regionale Untergruppen sind keine Studienarme (Befund aus yun2024).

    Der Kopf nennt ``n =`` je Region, das Zeilenschild enthaelt das Wort
    "intervention" als Teil des Eingriffsnamens. Beides darf keine Zelle des
    Interventionsarms erzeugen - der Arm steht in dieser Tabelle nirgends.
    """
    doc = parse_markdown(REGION_MD, document_id="PMC57750")
    context = {"intervention": "eptifibatide", "comparator": "placebo",
               "outcome_type": "binary"}
    assert arm_from_header("Eastern Europe / (n = 24)",
                           "Percutaneous coronary intervention related",
                           context) == ""
    assert table_candidates(doc.tables[0], document_id="PMC57750",
                            record_id="yun2024:1", context=context) == []


def test_paarwert_ist_keine_gruppengroesse():
    md = """
**Table 2.** Events per arm.

| Event | Eptifibatide (n = 40) | Placebo (n = 41) |
| --- | --- | --- |
| Death or MI | 0 (0) | 6 (14.6) |
"""
    doc = parse_markdown(md, document_id="PMC2")
    context = {"intervention": "eptifibatide", "comparator": "placebo",
               "outcome_type": "binary"}
    candidates = table_candidates(doc.tables[0], document_id="PMC2",
                                  record_id="r2", context=context)
    pairs = {(c.field, c.value) for c in candidates}
    assert ("intervention_events", 0.0) in pairs
    assert ("comparator_events", 6.0) in pairs
    # "0 (0)" und "6 (14.6)" sind Ereigniszahl plus Prozent, keine Groesse.
    assert not [c for c in candidates
                if c.field.endswith("group_size") and c.value in (0.0, 6.0)]
