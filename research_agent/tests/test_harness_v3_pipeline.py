"""Harness v3 - Pipeline, Checkpoint, Goldluecken (Auftrag §17, §19, §23)."""

from __future__ import annotations

from pathlib import Path

import pytest

from research_agent.harness_v3.checkpoint import (
    Checkpoint,
    CheckpointMismatch,
    write_results,
)
from research_agent.harness_v3.evaluation import load_jsonl
from research_agent.harness_v3.goldgaps import classify_missing
from research_agent.harness_v3.pipeline import pipeline_summary, process_record
from research_agent.harness_v3.rules import RuleSet
from research_agent.harness_v3.schema import CandidateState, VerificationOutcome

from .harness_v3_data import MAIN_MD, record

RECORDS_699 = Path("public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl")


def _run(text: str = MAIN_MD, **kwargs):
    rec = record(**kwargs)
    return process_record(
        rec, text_override=(text, f"{rec['document']['id']}|markdown")
    )


def test_pipeline_outputs_evidence_bound_cells_only():
    result = _run()
    assert result.state == CandidateState.FOUND.value
    by_field = {cell.field: cell for cell in result.cells}
    mean = by_field["intervention_mean"]
    assert mean.state == CandidateState.FOUND.value
    assert mean.value == pytest.approx(128.4)
    assert mean.verification == VerificationOutcome.VERIFIED.value
    assert mean.evidence_ids, "jede FOUND-Zelle braucht einen Beleg"
    assert by_field["comparator_mean"].value == pytest.approx(134.2)
    assert by_field["intervention_group_size"].value == pytest.approx(120.0)
    assert by_field["intervention_events"].state == CandidateState.NOT_FOUND.value
    assert by_field["intervention_events"].value is None
    summary = pipeline_summary([result])
    assert summary["dod"]["every_cell_has_evidence"] is True
    assert summary["dod"]["no_missing_value_as_null"] is True


def test_baseline_row_is_not_emitted_as_found():
    result = _run()
    for cell in result.cells:
        if cell.state == CandidateState.FOUND.value:
            assert cell.value not in (56.2, 8.1, 55.8, 7.9)


def test_hard_rules_can_remove_a_cell():
    text = (
        "**Table 1.** Events\n\n"
        "| Outcomes | Intervention | Control |\n|---|---|---|\n"
        "| Events | 500 | 12 |\n"
        "| N | 120 | 118 |\n"
    )
    rec = record(
        intervention="intervention", comparator="control",
        outcome="events", outcome_type="binary",
    )
    result = process_record(
        rec, text_override=(text, "PMC9000001|markdown"), rule_set=RuleSet.hard()
    )
    events = next(c for c in result.cells if c.field == "intervention_events")
    assert events.state == CandidateState.INSUFFICIENT_EVIDENCE.value
    assert events.note.startswith("regel:H3-EVT-001")


def test_graph_is_attached_and_valid():
    result = _run()
    assert result.graph["nodes"]
    assert result.graph["checks"]["valid"] is True


def test_budget_is_recorded():
    result = _run()
    assert result.budget["max_model_calls"] >= 1
    assert result.difficulty in {"einfach", "mittel", "schwierig", "konfliktfall"}


def test_checkpoint_is_idempotent_and_bound_to_config(tmp_path):
    journal = tmp_path / "lens.jsonl"
    checkpoint = Checkpoint(path=journal, config={"version": "harness-v3/1", "rules": ["H3-EVT-001"]})
    records = [record(record_id="r1"), record(record_id="r2")]
    assert [r["record_id"] for r in checkpoint.pending(records)] == ["r1", "r2"]
    checkpoint.record("r1", {"state": "FOUND", "cells": [{"field": "x"}]})
    assert [r["record_id"] for r in checkpoint.pending(records)] == ["r2"]
    # Zweiter Lauf mit derselben Konfiguration setzt fort.
    again = Checkpoint(path=journal, config={"version": "harness-v3/1", "rules": ["H3-EVT-001"]})
    assert [r["record_id"] for r in again.pending(records)] == ["r2"]
    # Anderer Stand darf nicht stillschweigend weiterlaufen.
    with pytest.raises(CheckpointMismatch):
        Checkpoint(path=journal, config={"version": "harness-v3/1", "rules": ["H3-EVT-001", "H3-SD-002"]})


def test_write_results_never_overwrites(tmp_path):
    first, _ = write_results([{"record_id": "r1"}], tmp_path)
    second, _ = write_results([{"record_id": "r2"}], tmp_path)
    assert first.exists() and second.exists() and first != second


def test_gold_gap_classification_without_gold_change(tmp_path):
    document = tmp_path / "PMC9000001.md"
    document.write_text(MAIN_MD, encoding="utf-8")
    rec = record(
        path="PMC9000001.md",
        gold=[
            {"field": "intervention_mean", "arm": "intervention", "value": 128.4},
            {"field": "comparator_mean", "arm": "comparator", "value": 999.9},
        ],
    )
    report = classify_missing([rec], {}, repo_root=tmp_path)
    assert report["gold_changed"] is False
    assert report["gaps"] == 2
    assert report["counts"]["wert_im_volltext"] == 1
    assert report["counts"]["nur_indirekt_ableitbar"] == 1


def test_gold_gap_marks_missing_document(tmp_path):
    rec = record(path="fehlt.md", gold=[{"field": "intervention_mean", "arm": "intervention", "value": 1.0}])
    report = classify_missing([rec], {}, repo_root=tmp_path)
    assert report["counts"]["dokument_fehlt"] == 1


@pytest.mark.skipif(not RECORDS_699.exists(), reason="699er-Records fehlen lokal")
def test_pipeline_runs_on_real_corpus():
    records = load_jsonl(RECORDS_699)[:3]
    for rec in records:
        result = process_record(rec)
        assert result.record_id == rec["record_id"]
        assert result.state in {state.value for state in CandidateState}
        for cell in result.cells:
            if cell.state == CandidateState.FOUND.value:
                assert cell.evidence_ids
