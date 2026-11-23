"""Eine Zelle je Feld - mit belegter Entscheidung.

Regeln, alle nachvollziehbar im ``Conflict``:

1. **Evidenzklasse** entscheidet: E1 (Zellstruktur) und E2 (Satz mit Endpunkt,
   Arm, Zeitpunkt) vor E3 (Zusammensetzung aus Definition). E3 ist schwächer,
   weil der Arm aus einer anderen Stelle kommt.
2. **Unterstuetzung** entscheidet bei gleicher Klasse: Mehrere unabhaengige
   Quellen mit demselben Wert schlagen eine einzelne.
3. **Plausibilitaet** schliesst unmoegliche Werte aus: Gruppengroesse und
   Ereignisse muessen ganzzahlig und nicht negativ sein, Streuung nicht
   negativ.
4. **Gleichstand wird nicht aufgeloest.** Zwei gleich starke Werte ergeben
   ``conflicting``; der Konflikt bleibt sichtbar, statt zu raten.
"""

from __future__ import annotations

import re
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from ...harness_v3.schema import FIELDS
from .models import Conflict, ResolvedCell

EVIDENCE_RANK = {"E1": 3, "E2": 2, "E3": 1}
INTEGER_FIELDS = {"group_size", "events"}


def _field_kind(field: str) -> str:
    return field.split("_", 1)[1] if "_" in field else field


def _plausible(field: str, value: float) -> bool:
    kind = _field_kind(field)
    if kind in INTEGER_FIELDS:
        return value >= 0 and abs(value - round(value)) < 1e-9
    if kind in ("standard_deviation", "sd"):
        return value >= 0
    return True


def _support(
    assignment: Any, group: Sequence[Any]
) -> int:
    refs = set()
    for other in group:
        if abs(other.value - assignment.value) <= max(1e-6, abs(assignment.value) * 1e-6):
            refs.update(other.source_refs or [])
    return len(refs)


def resolve_record(
    record: Dict[str, Any],
    assignments: Sequence[Any],
    verdicts: Sequence[Any],
) -> Tuple[List[ResolvedCell], List[Conflict]]:
    record_id = str(record.get("record_id") or "")
    evidence = {
        verdict.candidate_id: verdict
        for verdict in verdicts
        if verdict.status in ("verified", "verified_with_context")
    }
    by_field: Dict[str, List[Any]] = {}
    for assignment in assignments:
        if assignment.status != "resolved" or not assignment.field:
            continue
        if not _plausible(assignment.field, assignment.value):
            continue
        by_field.setdefault(assignment.field, []).append(assignment)

    cells: List[ResolvedCell] = []
    conflicts: List[Conflict] = []
    for field_name in FIELDS:
        group = by_field.get(field_name, [])
        if not group:
            cells.append(ResolvedCell(
                record_id=record_id, field=field_name, status="not_found",
                reason="keine_entschiedene_zuordnung",
            ))
            continue

        scored = []
        for assignment in group:
            verdict = evidence.get(assignment.candidate_id)
            evidence_class = verdict.evidence_class if verdict else "E3"
            # Haeufigkeit ist kein Beleg: eine Zahl, die oft im Dokument steht,
            # ist nicht deshalb richtig. Rangfolge: Evidenzklasse, dann
            # Endpunktbezug, dann Tabellenherkunft, erst dann Unterstuetzung.
            endpoint_bonus = 1 if assignment.endpoint_match else 0
            table_bonus = 1 if "table" in (assignment.generation_paths or []) else 0
            support = min(_support(assignment, group), 3)
            scored.append((
                EVIDENCE_RANK.get(evidence_class, 1),
                int(getattr(assignment, "outcome_overlap", 0)),
                endpoint_bonus,
                table_bonus,
                support,
                assignment,
                evidence_class,
            ))
        scored.sort(key=lambda item: item[:5], reverse=True)
        top_rank, top_row, top_endpoint, top_table, top_support, top, top_class = scored[0]
        tied = [
            item for item in scored
            if item[:5] == scored[0][:5]
            and abs(item[5].value - top.value) > 1e-6
        ]

        # Belegschwelle: die Zeile muss den Endpunkt zur Haelfte nennen.
        # Sonst bleibt der Konflikt offen, statt eine falsche Zahl zu waehlen.
        terms_count = int(getattr(top, "outcome_terms_count", 0) or 0)
        required = max(1, (terms_count + 1) // 2) if terms_count else 1
        weak_evidence = (
            top_row < required
            and not (top_class == "E1" and top_support >= 3)
        )
        if not tied and weak_evidence:
            cells.append(ResolvedCell(
                record_id=record_id, field=field_name, status="conflicting",
                evidence_class=top_class, support=top_support,
                reason="zu_schwach_belegt",
                alternatives=sorted({round(item[5].value, 6) for item in scored}),
                source_refs=list(top.source_refs),
            ))
            conflicts.append(Conflict(
                conflict_id=f"{record_id}|{field_name}",
                record_id=record_id,
                field=field_name,
                cause="zu_schwach_belegt",
                competing=[
                    {
                        "candidate_id": item[5].candidate_id,
                        "value": item[5].value,
                        "evidence_class": item[6],
                        "source_refs": list(item[5].source_refs),
                    }
                    for item in scored
                ],
                resolved=False,
                reason="kein_endpunktbezug",
                source_refs=list(top.source_refs),
            ))
            continue

        if tied:
            values = sorted({round(item[5].value, 6) for item in [scored[0]] + tied})
            conflicts.append(Conflict(
                conflict_id=f"{record_id}|{field_name}",
                record_id=record_id,
                field=field_name,
                cause="gleichstand_gleicher_evidenz",
                competing=[
                    {
                        "candidate_id": item[5].candidate_id,
                        "value": item[5].value,
                        "evidence_class": item[6],
                        "source_refs": list(item[5].source_refs),
                    }
                    for item in [scored[0]] + tied
                ],
                resolved=False,
                reason=f"gleichstand_auf_stufe_{top_rank}_zeile_{top_row}",
                source_refs=list(top.source_refs),
            ))
            cells.append(ResolvedCell(
                record_id=record_id, field=field_name, status="conflicting",
                evidence_class=top_class, support=top_support,
                reason="gleichstand_gleicher_evidenz",
                alternatives=values,
                source_refs=list(top.source_refs),
            ))
            continue

        cells.append(ResolvedCell(
            record_id=record_id,
            field=field_name,
            status="resolved",
            value=top.value,
            candidate_id=top.candidate_id,
            evidence_class=top_class,
            support=top_support,
            reason=f"evidenz_{top_class}_zeile_{top_row}_endpunkt_{top_endpoint}_tabelle_{top_table}_unterstuetzung_{top_support}",
            timepoint=top.timepoint,
            source_refs=list(top.source_refs),
        ))
        if len(group) > 1:
            conflicts.append(Conflict(
                conflict_id=f"{record_id}|{field_name}",
                record_id=record_id,
                field=field_name,
                cause="mehrere_werte",
                competing=[
                    {
                        "candidate_id": item[5].candidate_id,
                        "value": item[5].value,
                        "evidence_class": item[6],
                        "source_refs": list(item[5].source_refs),
                    }
                    for item in scored
                ],
                resolved=True,
                chosen_candidate_id=top.candidate_id,
                reason=f"evidenz_{top_class}_zeile_{top_row}_endpunkt_{top_endpoint}_tabelle_{top_table}_unterstuetzung_{top_support}",
                source_refs=list(top.source_refs),
            ))
    return cells, conflicts
