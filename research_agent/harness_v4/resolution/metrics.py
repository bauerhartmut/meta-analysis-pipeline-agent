"""Zellmetriken der Konfliktaufloesung (Stufe 6).

Erstmals wird **eine Zelle je Feld** gegen Gold gemessen - nicht ein
Kandidat. Das ist die Zahl, die eine spaetere Ausgabe erreichen muss.

- ``recall``: Goldzellen mit einer entschiedenen Zelle gleichen Feldes und
  Wertes.
- ``precision``: entschiedene Zellen mit Goldtreffer / alle entschiedenen
  Zellen.
- ``conflicts``: offene und aufgeloeste Konflikte getrennt.
"""

from __future__ import annotations

from typing import Any, Dict, Iterable, List, Sequence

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


def resolution_metrics(
    records: Sequence[Dict[str, Any]],
    cells_by_record: Dict[str, Sequence[Any]],
    conflicts_by_record: Dict[str, Sequence[Any]],
) -> Dict[str, Any]:
    gold_total = 0
    recall_hits = 0
    resolved_total = 0
    resolved_correct = 0
    statuses = {"resolved": 0, "conflicting": 0, "not_found": 0}
    conflicts_resolved = 0
    conflicts_open = 0
    per_field: Dict[str, Dict[str, int]] = {}

    for record in records:
        record_id = str(record.get("record_id") or "")
        cells = list(cells_by_record.get(record_id, []))
        gold = list(_gold_cells(record))
        gold_total += len(gold)
        for cell in cells:
            statuses[cell.status] = statuses.get(cell.status, 0) + 1
        for cell in gold:
            field = str(cell.get("field") or "")
            value = float(cell["value"])
            row = per_field.setdefault(field, {"gold": 0, "recall": 0, "resolved": 0, "correct": 0})
            row["gold"] += 1
            match = next(
                (item for item in cells
                 if item.status == "resolved" and item.field == field
                 and item.value is not None and _same(item.value, value)),
                None,
            )
            if match:
                recall_hits += 1
                row["recall"] += 1
            chosen = next((item for item in cells if item.field == field), None)
            if chosen is not None and chosen.status == "resolved":
                row["resolved"] += 1

        for cell in cells:
            if cell.status != "resolved" or cell.value is None:
                continue
            resolved_total += 1
            hit = any(
                str(gold_cell.get("field") or "") == cell.field
                and _same(cell.value, float(gold_cell["value"]))
                for gold_cell in gold
            )
            if hit:
                resolved_correct += 1
                per_field.setdefault(cell.field, {"gold": 0, "recall": 0, "resolved": 0, "correct": 0})["correct"] += 1

        for conflict in conflicts_by_record.get(record_id, []):
            if conflict.resolved:
                conflicts_resolved += 1
            else:
                conflicts_open += 1

    def share(hit: int, total: int) -> Any:
        return round(hit / total, 6) if total else None

    return {
        "gold_cells": gold_total,
        "recall": {"hits": recall_hits, "share": share(recall_hits, gold_total)},
        "precision": {
            "hits": resolved_correct,
            "total": resolved_total,
            "share": share(resolved_correct, resolved_total),
        },
        "cells": statuses,
        "conflicts": {"aufgeloest": conflicts_resolved, "offen": conflicts_open},
        "per_field": per_field,
    }
