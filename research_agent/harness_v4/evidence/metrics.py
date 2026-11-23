"""Metriken der Evidenzpruefung (Phase 5).

- ``repair_success``: Anteil der Reparaturversuche, die einen Kandidaten von
  ``ambiguous``/``unresolved`` auf ``resolved`` gehoben haben.
- ``evidence_accuracy``: unter den akzeptierten Kandidaten (verified oder
  verified_with_context) der Anteil mit richtigem Feld und Wert. yun699
  annotiert keinen Kontext, deshalb ist die Zuordnung der Pruefstein.
- ``by_class``: akzeptierte Kandidaten je Evidenzklasse E1/E2/E3.
"""

from __future__ import annotations

from typing import Any, Dict, Iterable, List, Sequence, Set

VALUE_TOLERANCE = 1e-6


def _same(left: float, right: float) -> bool:
    return abs(left - right) <= max(VALUE_TOLERANCE, abs(right) * VALUE_TOLERANCE)


def _gold_cells(record: Dict[str, Any]) -> Iterable[Dict[str, Any]]:
    for cell in (record.get("gold") or {}).get("cells") or []:
        try:
            float(cell.get("value"))
        except (TypeError, ValueError):
            continue
        yield cell


def evidence_metrics(
    records: Sequence[Dict[str, Any]],
    assignments_by_record: Dict[str, Sequence[Any]],
    verdicts_by_record: Dict[str, Sequence[Any]],
) -> Dict[str, Any]:
    accepted = 0
    accepted_value_matching = 0
    accepted_correct = 0
    by_class = {"E1": 0, "E2": 0, "E3": 0}
    statuses = {"verified": 0, "verified_with_context": 0,
                "ambiguous": 0, "unsupported": 0}
    attempted = 0
    succeeded = 0
    actions_by_step: Dict[int, Dict[str, int]] = {}

    for record in records:
        record_id = str(record.get("record_id") or "")
        assignments = list(assignments_by_record.get(record_id, []))
        by_value: Dict[float, Set[str]] = {}
        for cell in _gold_cells(record):
            by_value.setdefault(float(cell["value"]), set()).add(str(cell.get("field") or ""))
        for assignment in assignments:
            if assignment.status != "resolved":
                continue
            accepted += 1
            if not any(_same(assignment.value, value) for value in by_value):
                continue
            accepted_value_matching += 1
            if any(
                _same(assignment.value, value) and assignment.field in fields
                for value, fields in by_value.items()
            ):
                accepted_correct += 1

        for verdict in verdicts_by_record.get(record_id, []):
            statuses[verdict.status] = statuses.get(verdict.status, 0) + 1
            if verdict.status in ("verified", "verified_with_context"):
                by_class[verdict.evidence_class] = by_class.get(verdict.evidence_class, 0) + 1
            for action in verdict.repair_actions:
                if action.step in (3, 5, 7):
                    attempted += 1
                    row = actions_by_step.setdefault(action.step, {"versuche": 0, "erfolge": 0})
                    row["versuche"] += 1
                    if action.found and action.semantic_ok:
                        succeeded += 1
                        row["erfolge"] += 1

    def share(hit: int, total: int) -> Any:
        return round(hit / total, 6) if total else None

    return {
        "accepted": accepted,
        "accepted_value_matching": accepted_value_matching,
        "evidence_accuracy": {
            "hits": accepted_correct,
            "total": accepted_value_matching,
            "share": share(accepted_correct, accepted_value_matching),
        },
        "by_class": by_class,
        "statuses": statuses,
        "repair_success": {
            "hits": succeeded,
            "total": attempted,
            "share": share(succeeded, attempted),
        },
        "repair_steps": {
            str(step): row for step, row in sorted(actions_by_step.items())
        },
        "note": (
            "Evidence Accuracy prueft Feld und Wert, weil yun699 keinen "
            "Kontext annotiert; sie ist keine reine Belegquote."
        ),
    }
