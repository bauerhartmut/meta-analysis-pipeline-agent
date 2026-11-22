"""Harness v3 - Regeln, Konflikte, Graph, Budgets, Error Learning."""

from __future__ import annotations

import pytest

from research_agent.harness_v3.budgets import BUDGET_TABLE, assess
from research_agent.harness_v3.conflicts import resolve, resolve_all
from research_agent.harness_v3.errors import (
    GOLD_UNCHANGED,
    Observation,
    classify,
    cluster,
    learning_report,
    propose,
)
from research_agent.harness_v3.evidence_index import EvidenceIndex
from research_agent.harness_v3.graph import build_record_graph
from research_agent.harness_v3.rules import (
    RULES,
    RuleSet,
    apply_rules,
    rule_catalog,
    validate_candidates,
)
from research_agent.harness_v3.schema import (
    Candidate,
    CandidateState,
    ConflictCause,
    DifficultyClass,
    ErrorClass,
    FinalCell,
    Severity,
    VerificationOutcome,
    VerificationResult,
)

from .harness_v3_data import CROSSOVER_MD, IQR_MD, MAIN_MD, index_for, record


def _candidate(field, arm, value, raw=None, evidence=None, statistic="arithmetic_mean"):
    return Candidate(
        candidate_id=f"c:{field}:{arm}:{value}",
        document_id="PMC9000001",
        record_id="r1",
        raw_value=raw or f"{value:g}",
        value=value,
        field=field,
        arm=arm,
        statistic=statistic,
        evidence_ids=list(evidence or []),
    )


def test_rule_catalog_is_complete():
    catalog = rule_catalog()
    assert len(catalog) == len(RULES) >= 10
    for entry in catalog:
        assert entry["rule_id"].startswith("H3-")
        assert entry["severity"] in {s.value for s in Severity}
        assert entry["description"] and entry["decision"] and entry["rationale"]


def test_rule_sets_are_explicit():
    assert RuleSet.inactive().enabled == set()
    hard = RuleSet.hard()
    assert "H3-EVT-001" in hard.enabled
    assert "H3-PCT-006" not in hard.enabled
    assert RuleSet.all().enabled == set(RULES)
    with pytest.raises(ValueError):
        RuleSet().only("H3-NOPE")


def test_events_above_group_size_is_hard_error():
    candidates = [
        _candidate("intervention_events", "intervention", 500, statistic="event_count"),
        _candidate("intervention_group_size", "intervention", 120, statistic="count"),
    ]
    index = EvidenceIndex(document_id="PMC9000001", text="")
    findings = validate_candidates(candidates, index, RuleSet.hard())
    assert any(f.rule_id == "H3-EVT-001" and f.severity is Severity.HARD_ERROR for f in findings)
    blocked = apply_rules(findings, RuleSet.hard())
    assert blocked


def test_negative_value_is_hard_error():
    candidates = [_candidate("intervention_standard_deviation", "intervention", -2.0)]
    findings = validate_candidates(
        candidates, EvidenceIndex(document_id="X", text=""), RuleSet.hard()
    )
    assert any(f.rule_id == "H3-NEG-003" for f in findings)


def test_iqr_as_sd_is_proven_structurally():
    rec = record()
    index = index_for(IQR_MD)
    cell = next(
        eid for eid, unit in index.units.items()
        if unit.kind.value == "table_cell" and unit.text == "4 (3)"
    )
    candidate = _candidate(
        "intervention_standard_deviation", "intervention", 3.0, raw="3",
        evidence=[cell], statistic="iqr",
    )
    findings = validate_candidates([candidate], index, RuleSet.hard())
    assert any(f.rule_id == "H3-SD-002" for f in findings)


def test_duplicate_is_warning_not_blocker():
    candidates = [
        _candidate("intervention_mean", "intervention", 128.4, evidence=["e1"]),
        _candidate("intervention_mean", "intervention", 56.2, evidence=["e2"]),
    ]
    findings = validate_candidates(
        candidates, EvidenceIndex(document_id="X", text=""), RuleSet.all()
    )
    dup = [f for f in findings if f.rule_id == "H3-DUP-005"]
    assert dup and dup[0].severity is Severity.WARNING
    assert not apply_rules(findings, RuleSet.all())


def test_percent_as_count_is_review_only():
    candidates = [
        _candidate("intervention_mean", "intervention", 34.7, evidence=["e1"]),
        _candidate("intervention_events", "intervention", 42, evidence=["e2"],
                   statistic="event_count"),
        _candidate("intervention_group_size", "intervention", 121, evidence=["e3"],
                   statistic="count"),
    ]
    findings = validate_candidates(
        candidates, EvidenceIndex(document_id="X", text=""), RuleSet.all()
    )
    pct = [f for f in findings if f.rule_id == "H3-PCT-006"]
    assert pct and pct[0].severity is Severity.REVIEW
    assert not apply_rules(findings, RuleSet.all())


def test_conflict_is_not_resolved_by_order_or_probability():
    index = EvidenceIndex(document_id="X", text="")
    candidates = [
        _candidate("intervention_mean", "intervention", 128.4, evidence=["e1"]),
        _candidate("intervention_mean", "intervention", 130.1, evidence=["e2"]),
    ]
    verifications = [
        VerificationResult(VerificationOutcome.VERIFIED, c.candidate_id, ["ok"], list(c.evidence_ids))
        for c in candidates
    ]
    resolution = resolve("intervention_mean", "intervention", candidates, verifications, index)
    assert resolution.state is CandidateState.CONFLICTING_EVIDENCE
    assert resolution.value is None
    assert resolution.cause is ConflictCause.UNKNOWN
    assert len(resolution.competing) == 2


def test_identical_values_are_merged_with_all_evidence_ids():
    index = EvidenceIndex(document_id="X", text="")
    candidates = [
        _candidate("intervention_mean", "intervention", 128.4, evidence=["e1"]),
        _candidate("intervention_mean", "intervention", 128.4, evidence=["e2"]),
    ]
    verifications = [
        VerificationResult(VerificationOutcome.VERIFIED, c.candidate_id, ["ok"], list(c.evidence_ids))
        for c in candidates
    ]
    resolution = resolve("intervention_mean", "intervention", candidates, verifications, index)
    assert resolution.state is CandidateState.FOUND
    assert resolution.value == 128.4
    assert resolution.evidence_ids == ["e1", "e2"]
    assert resolution.cause is ConflictCause.IDENTICAL


def test_all_rejected_candidates_become_insufficient():
    index = EvidenceIndex(document_id="X", text="")
    candidates = [_candidate("intervention_mean", "intervention", 999.0, evidence=["e1"])]
    verifications = [
        VerificationResult(VerificationOutcome.REJECTED, candidates[0].candidate_id, ["no"], ["e1"])
    ]
    resolution = resolve("intervention_mean", "intervention", candidates, verifications, index)
    assert resolution.state is CandidateState.INSUFFICIENT_EVIDENCE


def test_missing_field_is_not_found():
    index = EvidenceIndex(document_id="X", text="")
    resolution = resolve("intervention_events", "intervention", [], [], index)
    assert resolution.state is CandidateState.NOT_FOUND
    assert resolution.value is None


def test_graph_has_no_dangling_edges():
    index = index_for(MAIN_MD)
    cell = FinalCell(
        field="intervention_mean", arm="intervention", value=128.4, raw_value="128.4",
        state="FOUND", verification="VERIFIED",
        evidence_ids=[next(eid for eid, u in index.units.items()
                           if u.kind.value == "table_cell" and u.text == "128.4 (12.1)")],
        statistic="arithmetic_mean",
    )
    graph = build_record_graph("r1", "PMC9000001", [cell], [], [], index,
                               context={"outcome": "blood pressure"})
    assert graph.validate() == []
    data = graph.to_dict()
    kinds = {node["kind"] for node in data["nodes"]}
    assert {"document", "study", "arm", "statistic", "value", "evidence"} <= kinds


def test_budgets_use_measurable_features():
    index = index_for(MAIN_MD)
    budget = assess(record(), index, candidate_count=6, conflict_count=0, not_found_count=2)
    assert budget.difficulty is DifficultyClass.EASY
    assert budget.max_model_calls == BUDGET_TABLE[DifficultyClass.EASY]["max_model_calls"]

    crossover = assess(record(), index_for(CROSSOVER_MD))
    assert crossover.difficulty is DifficultyClass.HARD
    assert crossover.adversarial is True

    empty = assess(record(), EvidenceIndex(document_id="X", text=""))
    assert empty.difficulty is DifficultyClass.UNRESOLVABLE
    assert empty.action == "HUMAN_REVIEW_REQUIRED"
    assert empty.max_model_calls == 0


def test_error_classification_chain():
    assert classify(Observation("r1", "f", has_evidence=False)) is ErrorClass.FEHLENDE_EVIDENZ
    assert classify(Observation("r1", "f", key_in_gold=False)) is ErrorClass.SCHLUESSEL_OHNE_GOLD
    assert classify(Observation("r1", "f", duplicate_key=True)) is ErrorClass.DUBLETTE
    assert classify(Observation("r1", "f", value=5.0, other_arm_value=5.0)) is ErrorClass.FALSCHER_ARM
    assert classify(Observation("r1", "f", value=0.46, expected=46.0,
                                scale_hint=100.0)) is ErrorClass.SKALIERUNG
    assert classify(Observation("r1", "f", value=5.0, in_document=False)) is ErrorClass.UNBEKANNT


def test_error_learning_proposals_are_not_applied():
    observations = [
        Observation("r1", "intervention_mean", has_evidence=False),
        Observation("r2", "intervention_mean", has_evidence=False),
        Observation("r3", "f", value=5.0, other_arm_value=5.0),
    ]
    clusters = cluster(observations)
    assert clusters[0].count == 2
    assert sum(c.count for c in clusters) == 3
    proposals = propose(clusters)
    assert proposals and all(p.status == "proposed" for p in proposals)
    assert all(p.gold_changed is False for p in proposals)
    report = learning_report(observations)
    assert report["gold_changed"] is False
    assert GOLD_UNCHANGED is True
