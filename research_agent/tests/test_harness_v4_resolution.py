"""Tests der Konfliktaufloesung (Stufe 6)."""

from __future__ import annotations

import pytest

from research_agent.harness_v4.evidence import EvidenceVerdict
from research_agent.harness_v4.resolution import Conflict, ResolvedCell, resolution_metrics, resolve_record
from research_agent.harness_v4.semantics import Assignment

RECORD = {
    "record_id": "test:6",
    "context": {"outcome": "score", "intervention": "cooling", "comparator": "normothermia"},
    "gold": {"cells": [
        {"field": "intervention_mean", "arm": "intervention", "value": 12.4},
        {"field": "comparator_mean", "arm": "comparator", "value": 8.2},
    ]},
}


def assignment(cid, field, value, refs, *, timepoint="", timepoint_kind="", declared=""):
    return Assignment(
        candidate_id=cid, document_id="PMC_R", record_id="test:6",
        value=value, field=field, arm=field.split("_")[0],
        status="resolved", timepoint=timepoint, timepoint_kind=timepoint_kind,
        source_refs=list(refs),
        endpoint_match=True, outcome_overlap=1, outcome_terms_count=1,
        declared=declared,
    )


def verdict(cid, evidence_class):
    return EvidenceVerdict(
        candidate_id=cid, evidence_class=evidence_class,
        status="verified" if evidence_class == "E1" else "verified_with_context",
    )


def test_hoehere_evidenzklasse_gewinnt():
    cells, conflicts = resolve_record(
        RECORD,
        [
            assignment("a", "intervention_mean", 12.4, ["cell/1"]),
            assignment("b", "intervention_mean", 9.9, ["section/1"]),
        ],
        [verdict("a", "E1"), verdict("b", "E3")],
    )
    cell = next(item for item in cells if item.field == "intervention_mean")
    assert cell.status == "resolved"
    assert cell.value == 12.4
    assert cell.evidence_class == "E1"
    conflict = next(item for item in conflicts if item.field == "intervention_mean")
    assert conflict.cause == "mehrere_werte"
    assert conflict.resolved is True
    assert conflict.chosen_candidate_id == "a"


def test_gleichstand_wird_nicht_aufgeloest():
    cells, conflicts = resolve_record(
        RECORD,
        [
            assignment("a", "intervention_mean", 12.4, ["cell/1"]),
            assignment("b", "intervention_mean", 9.9, ["cell/2"]),
        ],
        [verdict("a", "E1"), verdict("b", "E1")],
    )
    cell = next(item for item in cells if item.field == "intervention_mean")
    assert cell.status == "conflicting"
    assert cell.value is None
    assert set(cell.alternatives) == {9.9, 12.4}
    conflict = next(item for item in conflicts if item.field == "intervention_mean")
    assert conflict.resolved is False


def test_mehrere_quellen_stuetzen_denselben_wert():
    cells, conflicts = resolve_record(
        RECORD,
        [
            assignment("a", "intervention_mean", 9.9, ["cell/1", "section/1"]),
            assignment("b", "intervention_mean", 12.4, ["cell/2"]),
        ],
        [verdict("a", "E3"), verdict("b", "E3")],
    )
    cell = next(item for item in cells if item.field == "intervention_mean")
    assert cell.status == "resolved"
    assert cell.value == 9.9
    assert cell.support == 2
    assert conflicts[0].reason.startswith("evidenz_E3")


def test_baseline_und_follow_up_bleiben_offen():
    cells, conflicts = resolve_record(
        RECORD,
        [
            assignment("base", "intervention_mean", 10.0, ["row/1"],
                       timepoint="baseline", timepoint_kind="baseline"),
            assignment("follow", "intervention_mean", 12.4, ["row/2"],
                       timepoint="week 12", timepoint_kind="follow_up"),
        ],
        [verdict("base", "E1"), verdict("follow", "E1")],
    )
    cell = next(item for item in cells if item.field == "intervention_mean")
    assert cell.status == "conflicting"
    assert cell.alternatives == [10.0, 12.4]
    assert any(conflict.cause == "gleichstand_gleicher_evidenz" for conflict in conflicts)


def test_zeitpunktart_wird_an_der_zelle_ausgewiesen():
    cells, _ = resolve_record(
        RECORD,
        [assignment("follow", "intervention_mean", 12.4, ["row/2"],
                    timepoint="week 12", timepoint_kind="follow_up")],
        [verdict("follow", "E1")],
    )
    cell = next(item for item in cells if item.field == "intervention_mean")
    assert cell.status == "resolved"
    assert cell.timepoint == "week 12"
    assert cell.timepoint_kind == "follow_up"
    assert "zeitpunkt_follow_up" in cell.reason


def test_baseline_und_change_bleiben_getrennt():
    cells, conflicts = resolve_record(
        RECORD,
        [
            assignment("base", "intervention_mean", 10.0, ["row/1"],
                       timepoint="baseline", timepoint_kind="baseline"),
            assignment("change", "intervention_mean", 2.4, ["row/2"],
                       timepoint="mean change", timepoint_kind="change"),
        ],
        [verdict("base", "E1"), verdict("change", "E1")],
    )
    cell = next(item for item in cells if item.field == "intervention_mean")
    assert cell.status == "conflicting"
    assert any(conflict.cause == "gleichstand_gleicher_evidenz" for conflict in conflicts)


def test_gleicher_wert_ueber_zeitpunkte_bleibt_entschieden():
    cells, _ = resolve_record(
        RECORD,
        [
            assignment("base", "intervention_mean", 12.4, ["row/1"],
                       timepoint="baseline", timepoint_kind="baseline"),
            assignment("follow", "intervention_mean", 12.4, ["row/2"],
                       timepoint="week 12", timepoint_kind="follow_up"),
        ],
        [verdict("base", "E1"), verdict("follow", "E1")],
    )
    cell = next(item for item in cells if item.field == "intervention_mean")
    assert cell.status == "resolved"
    assert cell.value == 12.4


def test_kopfangabe_schlaegt_datenzelle():
    cells, conflicts = resolve_record(
        RECORD,
        [
            assignment("kopf", "intervention_group_size", 40.0, ["table/header:r01c02"],
                       declared="group_size"),
            assignment("zelle", "intervention_group_size", 5.0, ["table/row:03"]),
        ],
        [verdict("kopf", "E1"), verdict("zelle", "E1")],
    )
    cell = next(item for item in cells if item.field == "intervention_group_size")
    assert cell.status == "resolved"
    assert cell.value == 40.0
    assert cell.candidate_id == "kopf"
    assert "kopf_1" in cell.reason


def test_kopfangabe_ohne_endpunktzeile_bleibt_entschieden():
    header_only = assignment(
        "kopf", "intervention_group_size", 40.0, ["table/header:r01c02"],
        declared="group_size",
    )
    header_only.outcome_overlap = 0
    cells, _ = resolve_record(
        RECORD, [header_only], [verdict("kopf", "E1")],
    )
    cell = next(item for item in cells if item.field == "intervention_group_size")
    assert cell.status == "resolved"
    assert cell.value == 40.0


def test_unplausible_gruppengroesse_wird_ausgeschlossen():
    cells, _ = resolve_record(
        RECORD,
        [assignment("a", "intervention_group_size", 3.4, ["cell/1"])],
        [verdict("a", "E1")],
    )
    cell = next(item for item in cells if item.field == "intervention_group_size")
    assert cell.status == "not_found"


def test_zellmetrik_trennt_recall_und_precision():
    cells = [
        ResolvedCell(record_id="test:6", field="intervention_mean", status="resolved",
                     value=12.4, candidate_id="a"),
        ResolvedCell(record_id="test:6", field="comparator_mean", status="resolved",
                     value=9.9, candidate_id="b"),
        ResolvedCell(record_id="test:6", field="comparator_standard_deviation", status="not_found"),
    ]
    metrics = resolution_metrics([RECORD], {"test:6": cells}, {"test:6": []})
    assert metrics["gold_cells"] == 2
    assert metrics["recall"]["hits"] == 1
    assert metrics["precision"]["hits"] == 1
    assert metrics["precision"]["total"] == 2
    assert metrics["cells"]["resolved"] == 2
    assert metrics["cells"]["not_found"] == 1


def test_status_conflicting_zaehlt_als_entscheidung_ohne_wert():
    cells = [ResolvedCell(record_id="test:6", field="intervention_mean",
                          status="conflicting", alternatives=[9.9, 12.4])]
    metrics = resolution_metrics([RECORD], {"test:6": cells}, {"test:6": []})
    assert metrics["cells"]["conflicting"] == 1
    assert metrics["precision"]["total"] == 0
    assert metrics["recall"]["hits"] == 0
