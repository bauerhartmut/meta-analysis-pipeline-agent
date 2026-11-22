"""Harness v3 - Stufe 11: Metriken, Varianten, Splits (Auftrag §16, §18)."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

import pytest

from research_agent.harness_v3.evaluation import (
    HoldoutViolation,
    SelftestFailure,
    V2_EXPECTED,
    VARIANTS,
    aggregate_metrics,
    assert_development,
    assert_holdout_clearance,
    attribute_accuracy,
    cost_metrics,
    document_split,
    evidence_metrics,
    load_jsonl,
    merge_predictions,
    run_variant,
    score_cells,
    selftest,
    split_report,
)

RECORDS = Path("public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl")
PREDICTIONS = Path(
    "public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/predictions_nachzug_20261122.jsonl"
)


def _record(record_id: str, document_id: str, gold: List[Dict[str, Any]]) -> Dict[str, Any]:
    return {
        "record_id": record_id,
        "document": {"id": document_id, "path": ""},
        "context": {"outcome": "blood pressure", "outcome_type": "continuous"},
        "gold": {"cells": gold},
    }


def _prediction(cells: List[Dict[str, Any]]) -> Dict[str, Any]:
    return {"predicted": {"cells": cells}}


def _cell(field: str, arm: str, value: float) -> Dict[str, Any]:
    return {"field": field, "arm": arm, "value": value}


def test_scoring_semantics_follow_v2_definition():
    records = [
        _record("r1", "PMC1", [_cell("intervention_mean", "intervention", 10.0)]),
        _record("r2", "PMC2", []),
        _record("r3", "PMC3", [
            _cell("intervention_mean", "intervention", 5.0),
            _cell("comparator_mean", "comparator", 6.0),
        ]),
    ]
    predictions = {
        "r1": _prediction([
            _cell("intervention_mean", "intervention", 10.0),
            _cell("intervention_mean", "intervention", 11.0),
        ]),
        "r2": _prediction([_cell("comparator_mean", "comparator", 5.0)]),
    }
    metrics = score_cells(records, predictions)
    assert metrics["end_to_end"]["tp"] == 1
    assert metrics["end_to_end"]["fp"] == 1, "Dublette ist FP"
    assert metrics["end_to_end"]["fn"] == 2, "r3 traegt zwei Goldzellen ohne Vorhersage"
    assert metrics["fn_ohne_vorhersage"] == 2
    assert metrics["zellen_ohne_gold"] == 1, "Record ohne Gold erzeugt keinen FP"
    assert metrics["conditional"] == {"tp": 1, "fp": 1, "fn": 0,
                                      "precision": 0.5, "recall": 1.0, "f1": 0.666667}
    assert metrics["records_bewertet"] == 1
    assert metrics["coverage"]["record_coverage"] == pytest.approx(1 / 3, rel=1e-6)


def test_wrong_arm_costs_both_precision_and_recall():
    records = [_record("r1", "PMC1", [_cell("intervention_mean", "intervention", 10.0)])]
    predictions = {"r1": _prediction([_cell("intervention_mean", "comparator", 10.0)])}
    metrics = score_cells(records, predictions)["end_to_end"]
    assert (metrics["tp"], metrics["fp"], metrics["fn"]) == (0, 1, 1)


def test_variant_a_and_b_differ_only_by_the_filter():
    records = [
        _record("r1", "PMC1", [
            _cell("intervention_events", "intervention", 500.0),
            _cell("intervention_group_size", "intervention", 120.0),
        ]),
        _record("r2", "PMC2", [
            _cell("intervention_events", "intervention", 40.0),
            _cell("intervention_group_size", "intervention", 120.0),
        ]),
    ]
    predictions = {
        "r1": _prediction([
            _cell("intervention_events", "intervention", 500.0),
            _cell("intervention_group_size", "intervention", 120.0),
        ]),
        "r2": _prediction([
            _cell("intervention_events", "intervention", 500.0),
            _cell("intervention_group_size", "intervention", 120.0),
        ]),
    }
    a = run_variant("A", records, predictions)
    b = run_variant("B", records, predictions)
    assert a["status"] == b["status"] == "measured"
    # A: r1 traegt zwei Goldzellen und trifft beide; in r2 ist der
    # Ereigniswert falsch (FP) und die Gruppengroesse richtig.
    assert (a["metrics"]["end_to_end"]["tp"], a["metrics"]["end_to_end"]["fp"],
            a["metrics"]["end_to_end"]["fn"]) == (3, 1, 1)
    assert (b["metrics"]["end_to_end"]["tp"], b["metrics"]["end_to_end"]["fp"],
            b["metrics"]["end_to_end"]["fn"]) == (2, 0, 2)
    assert b["filter"]["hits"] == {"tp": 1, "fp": 1}, "Filter zeigt Kosten und Nutzen"
    assert b["filter"]["per_rule"]["H3-EVT-001"] == {"tp": 1, "fp": 1}


def test_conditional_population_comes_from_the_reference_run():
    records = [_record("r1", "PMC1", [
        _cell("intervention_events", "intervention", 500.0),
        _cell("intervention_group_size", "intervention", 120.0),
    ])]
    predictions = {"r1": _prediction([
        _cell("intervention_events", "intervention", 500.0),
        _cell("intervention_group_size", "intervention", 120.0),
    ])}
    b = run_variant("B", records, predictions)
    assert b["metrics"]["conditional"]["fn"] == 1, (
        "der Record bleibt in der Conditional-Grundmenge, auch wenn der Filter alles entfernt"
    )


def test_variants_c_d_e_are_not_estimated_offline():
    for name in ("C", "D", "E"):
        result = run_variant(name, [], {})
        assert result["status"] == "requires_run"
        assert "metrics" not in result
        assert VARIANTS[name].components


def test_selftest_fails_loudly_on_wrong_basis():
    with pytest.raises(SelftestFailure):
        selftest([], {})


def test_split_is_document_level_and_deterministic():
    records = [
        _record("r1", "PMC1", []),
        _record("r2", "PMC1", []),
        _record("r3", "PMC2", []),
        _record("r4", "PMC3", []),
    ]
    first = document_split(records)
    second = document_split(records)
    assert first == second
    assert first["PMC1"] == first["PMC1"]
    assert set(first.values()) <= {"dev", "validation", "holdout"}
    report = split_report(records, first)
    assert sum(report["documents"][name]["records"] for name in report["documents"]) == 4


def test_holdout_guard_raises():
    split = {f"PMC{i}": "holdout" for i in range(10)}
    with pytest.raises(HoldoutViolation):
        assert_development(["PMC1"], split)
    assert_development(["PMC99"], split)


def test_holdout_lauf_verlangt_freigabe():
    assert_holdout_clearance("dev", False)
    assert_holdout_clearance("validation", False)
    with pytest.raises(HoldoutViolation):
        assert_holdout_clearance("holdout", False)
    with pytest.raises(HoldoutViolation):
        assert_holdout_clearance("all", False)
    assert_holdout_clearance("holdout", True)
    assert_holdout_clearance("all", True)


def test_cli_verweigert_holdout_ohne_freigabe(tmp_path, capsys):
    from research_agent.harness_v3.cli import main as cli_main

    records = tmp_path / "records.jsonl"
    records.write_text("", encoding="utf-8")
    code = cli_main([
        "model-run", "--records", str(records), "--out", str(tmp_path / "run"),
        "--split", "holdout",
    ])
    assert code == 2
    assert "Holdout-Sperre" in capsys.readouterr().err
    code = cli_main([
        "model-eval", "--records", str(records),
        "--answers", str(tmp_path / "answers.jsonl"), "--split", "all",
    ])
    assert code == 2
    assert "Holdout-Sperre" in capsys.readouterr().err


def test_evidence_and_cost_metrics_do_not_invent_values():
    records = [_record("r1", "PMC1", [_cell("intervention_mean", "intervention", 1.0)])]
    predictions = {"r1": {**_prediction([_cell("intervention_mean", "intervention", 1.0)]),
                          "completion_tokens": 100, "elapsed_s": 2.0}}
    evidence = evidence_metrics(records, predictions)
    assert evidence["evidence_coverage"] == 0.0
    assert evidence["verified_share"] is None
    assert evidence["reason"]
    cost = cost_metrics(predictions)
    assert cost["tokens_per_record"] == 100.0
    assert cost["seconds_per_record"] == 2.0
    attributes = attribute_accuracy(records, predictions)
    assert attributes["field_accuracy"] == 1.0
    assert attributes["timepoint_accuracy"] is None


def test_merge_predictions_prefers_last_row_with_cells():
    rows = [
        {"record_id": "r1", "predicted": {"cells": []}},
        {"record_id": "r1", "predicted": {"cells": [_cell("intervention_mean", "intervention", 1.0)]}},
        {"record_id": "r2", "predicted": {"cells": []}},
    ]
    merged = merge_predictions(rows)
    assert merged["r1"]["predicted"]["cells"]
    assert merged["r2"]["predicted"]["cells"] == []


def test_aggregate_contains_all_required_blocks():
    records = [_record("r1", "PMC1", [_cell("intervention_mean", "intervention", 1.0)])]
    predictions = {"r1": _prediction([_cell("intervention_mean", "intervention", 1.0)])}
    data = aggregate_metrics(records, predictions, variants=("A", "B", "C"))
    for key in ("variants", "table", "evidence", "cost", "attributes", "errors"):
        assert key in data
    assert any(v["status"] == "requires_run" for v in data["variants"])


@pytest.mark.skipif(
    not (RECORDS.exists() and PREDICTIONS.exists()),
    reason="v2-Rohdaten liegen lokal nicht vor",
)
def test_v2_reference_bilanz_is_reproduced():
    records = load_jsonl(RECORDS)
    predictions = merge_predictions(load_jsonl(PREDICTIONS))
    result = selftest(records, predictions)
    assert result["ok"] is True
    assert result["metrics"]["end_to_end"]["tp"] == V2_EXPECTED["end_to_end"]["tp"]
    assert result["metrics"]["end_to_end"]["f1"] == pytest.approx(0.7633, abs=5e-5)
