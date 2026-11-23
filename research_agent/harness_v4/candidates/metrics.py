"""Candidate Recall und pfadweise Ablation.

Candidate Recall ist absichtlich zweistufig:

- ``value_covered``: irgendein Kandidat traegt den Goldwert. Obergrenze.
- ``key_covered``: zusaetzlich nennt eine Hypothese Feld und Arm. Das ist die
  Zahl, die Phase 4 erreichen muss; alles andere waere Selbstbetrug.

Die Ablation zaehlt jeden Pfad allein und die Vereinigung. Gold wird nur hier
gelesen, nie in einem Generator.
"""

from __future__ import annotations

from typing import Any, Dict, Iterable, List, Sequence, Set

from ...harness_v3.schema import FIELD_KIND
from .union import PATHS

VALUE_TOLERANCE = 1e-6


def _same_value(left: float, right: float) -> bool:
    return abs(left - right) <= max(VALUE_TOLERANCE, abs(right) * VALUE_TOLERANCE)


def _gold_cells(record: Dict[str, Any]) -> Iterable[Dict[str, Any]]:
    for cell in (record.get("gold") or {}).get("cells") or []:
        try:
            float(cell.get("value"))
        except (TypeError, ValueError):
            continue
        yield cell


def _covers(candidate_value: float, candidate_fields: Set[str], cell: Dict[str, Any]) -> bool:
    if not _same_value(candidate_value, float(cell["value"])):
        return False
    return cell.get("field", "") in candidate_fields


def _candidate_kinds(candidate) -> Set[str]:
    kinds: Set[str] = set()
    for hypothesis in candidate.hypotheses:
        if hypothesis.field:
            kind = FIELD_KIND.get(hypothesis.field, "")
            if kind:
                kinds.add(kind)
        elif hypothesis.statistic:
            kinds.add(hypothesis.statistic)
    return kinds


def _covers_kind(candidate_value: float, candidate_kinds: Set[str], cell: Dict[str, Any]) -> bool:
    """Wert plus richtige Groessenart, Arm noch offen."""
    if not _same_value(candidate_value, float(cell["value"])):
        return False
    return FIELD_KIND.get(cell.get("field", "")) in candidate_kinds


def _candidate_fields(candidate) -> Set[str]:
    return {hypothesis.field for hypothesis in candidate.hypotheses if hypothesis.field}


def candidate_recall(
    records: Sequence[Dict[str, Any]],
    candidates_by_record: Dict[str, Sequence[Any]],
) -> Dict[str, Any]:
    totals = {"gold": 0, "value": 0, "kind": 0, "key": 0}
    per_path = {
        path: {"gold": 0, "value": 0, "kind": 0, "key": 0} for path in PATHS
    }
    per_path["union"] = {"gold": 0, "value": 0, "kind": 0, "key": 0}
    only_one_path = 0
    none = 0

    for record in records:
        record_id = str(record.get("record_id") or "")
        candidates = list(candidates_by_record.get(record_id, []))
        for cell in _gold_cells(record):
            value = float(cell["value"])
            totals["gold"] += 1
            per_path["union"]["gold"] += 1
            covering_paths = set()
            value_hit = False
            for path in PATHS:
                scoped = [
                    candidate for candidate in candidates
                    if path in (candidate.generation_paths or [candidate.generation_path])
                ]
                if not scoped:
                    continue
                per_path[path]["gold"] += 1
                if any(_same_value(candidate.value_normalized, value) for candidate in scoped):
                    per_path[path]["value"] += 1
                if any(
                    _covers_kind(candidate.value_normalized, _candidate_kinds(candidate), cell)
                    for candidate in scoped
                ):
                    per_path[path]["kind"] += 1
                if any(
                    _covers(candidate.value_normalized, _candidate_fields(candidate), cell)
                    for candidate in scoped
                ):
                    per_path[path]["key"] += 1
                    covering_paths.add(path)

            if any(_same_value(candidate.value_normalized, value) for candidate in candidates):
                totals["value"] += 1
                per_path["union"]["value"] += 1
                value_hit = True
            if any(
                _covers_kind(candidate.value_normalized, _candidate_kinds(candidate), cell)
                for candidate in candidates
            ):
                totals["kind"] += 1
                per_path["union"]["kind"] += 1
            if any(
                _covers(candidate.value_normalized, _candidate_fields(candidate), cell)
                for candidate in candidates
            ):
                totals["key"] += 1
                per_path["union"]["key"] += 1
            if not value_hit:
                none += 1
            elif len(covering_paths) == 1:
                only_one_path += 1

    def block(hit: int, gold: int) -> Dict[str, Any]:
        return {"hits": hit, "gold": gold, "share": round(hit / gold, 6) if gold else None}

    return {
        "gold_cells": totals["gold"],
        "value_recall": block(totals["value"], totals["gold"]),
        "kind_recall": block(totals["kind"], totals["gold"]),
        "key_recall": block(totals["key"], totals["gold"]),
        "covered_by_exactly_one_path": only_one_path,
        "covered_by_no_path": none,
        "per_path": {
            path: {
                "value_recall": block(row["value"], row["gold"]),
                "kind_recall": block(row["kind"], row["gold"]),
                "key_recall": block(row["key"], row["gold"]),
            }
            for path, row in per_path.items()
        },
    }
