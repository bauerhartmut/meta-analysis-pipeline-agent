"""Metriken der semantischen Rekonstruktion (Phase 4).

Gemessen wird nur, was yun699 annotiert: Feld, Arm, Wert. Zeitpunkt,
Population und Statistik sind dort **nicht messbar** und werden als
Abdeckung ausgewiesen, nicht als Genauigkeit geschaetzt.

- ``key_recall``: Goldzelle mit einer **entschiedenen** Zuordnung
  (``resolved``), deren Feld und Wert stimmen.
- ``key_recall_ambiguous``: Obergrenze, wenn mehrdeutige Zuordnungen
  mitzaehlen, die das richtige Feld nennen.
- ``precision``: unter den entschiedenen Zuordnungen mit werttreffendem
  Kandidaten der Anteil mit richtigem Feld (und Arm).
- ``endpoint_match_share``: Anteil der entschiedenen Zuordnungen, deren
  Endpunktbegriff im Kontext steht - Diagnose, kein Goldvergleich.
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


def semantic_metrics(
    records: Sequence[Dict[str, Any]],
    assignments_by_record: Dict[str, Sequence[Any]],
) -> Dict[str, Any]:
    gold_total = 0
    resolved_hits = 0
    ambiguous_hits = 0
    status_counts = {"resolved": 0, "ambiguous": 0, "unresolved": 0}
    resolved_endpoint = 0
    resolved_timepoint = 0
    resolved_population = 0
    value_matching_resolved = 0
    correct_resolved = 0
    reasons: Dict[str, int] = {}
    per_field: Dict[str, Dict[str, int]] = {}

    for record in records:
        record_id = str(record.get("record_id") or "")
        assignments = list(assignments_by_record.get(record_id, []))
        gold = list(_gold_cells(record))
        gold_total += len(gold)
        by_value: Dict[float, Set[str]] = {}
        for cell in gold:
            by_value.setdefault(float(cell["value"]), set()).add(str(cell.get("field") or ""))

        for cell in gold:
            value = float(cell["value"])
            field = str(cell.get("field") or "")
            resolved = [
                assignment for assignment in assignments
                if assignment.status == "resolved" and _same(assignment.value, value)
            ]
            if any(assignment.field == field for assignment in resolved):
                resolved_hits += 1
            ambiguous = [
                assignment for assignment in assignments
                if assignment.status == "ambiguous" and _same(assignment.value, value)
                and field in assignment.alternatives
            ]
            if ambiguous:
                ambiguous_hits += 1
            row = per_field.setdefault(field, {"gold": 0, "resolved": 0, "ambiguous": 0})
            row["gold"] += 1
            if any(assignment.field == field for assignment in resolved):
                row["resolved"] += 1
            if ambiguous:
                row["ambiguous"] += 1

        for assignment in assignments:
            status_counts[assignment.status] = status_counts.get(assignment.status, 0) + 1
            if assignment.status != "resolved":
                continue
            if assignment.endpoint_match:
                resolved_endpoint += 1
            if assignment.timepoint:
                resolved_timepoint += 1
            if assignment.population:
                resolved_population += 1
            if not any(_same(assignment.value, value) for value in by_value):
                continue
            value_matching_resolved += 1
            if any(
                _same(assignment.value, value) and assignment.field in fields
                for value, fields in by_value.items()
            ):
                correct_resolved += 1
            for reason in filter(None, assignment.reason.split(",")):
                reasons[reason] = reasons.get(reason, 0) + 1

    def share(hit: int, total: int) -> Any:
        return round(hit / total, 6) if total else None

    return {
        "gold_cells": gold_total,
        "key_recall": {"hits": resolved_hits, "share": share(resolved_hits, gold_total)},
        "key_recall_ambiguous": {
            "hits": resolved_hits + ambiguous_hits,
            "share": share(resolved_hits + ambiguous_hits, gold_total),
        },
        "precision": {
            "hits": correct_resolved,
            "total": value_matching_resolved,
            "share": share(correct_resolved, value_matching_resolved),
        },
        "precision_note": (
            "Nenner sind alle entschiedenen Zuordnungen mit einem Wert, der auch "
            "als Goldwert vorkommt. Zahlenkoinzidenzen (dieselbe Zahl an anderer "
            "Stelle) druecken die Quote - sie ist eine untere Schranke, keine "
            "reine Bindungsguete."
        ),
        "assignments": status_counts,
        "resolved_endpoint_match_share": share(resolved_endpoint, status_counts["resolved"]),
        "resolved_timepoint_share": share(resolved_timepoint, status_counts["resolved"]),
        "resolved_population_share": share(resolved_population, status_counts["resolved"]),
        "not_measurable": ["timepoint", "population", "statistic", "unit", "endpoint"],
        "reasons": dict(sorted(reasons.items(), key=lambda item: -item[1])),
        "per_field": per_field,
    }
