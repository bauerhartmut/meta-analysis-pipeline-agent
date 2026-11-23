"""Eine Zelle je Feld - mit belegter Entscheidung.

Regeln, alle nachvollziehbar im ``Conflict``:

1. **Evidenzklasse** entscheidet: E1 (Zellstruktur) vor E2 (Satz) vor E3
   (Zusammensetzung aus Definition). E3 ist schwaecher, weil der Arm aus einer
   anderen Stelle kommt.
2. **Kopfangabe** schlaegt Zeilen: Eine im Tabellenkopf ausgewiesene
   Gruppengroesse (``N = 40``) ist die Groesse der Gruppe, nicht eine Zahl
   aus einer beliebigen Datenzeile.
3. **Endpunktzeile** schlaegt Zeilen ohne Bezug; **Endpunktbezug** und
   **Tabellenherkunft** folgen.
4. **Unterstuetzung** entscheidet bei sonst gleichem Rang: mehrere Quellen mit
   demselben Wert schlagen eine einzelne.
5. **Plausibilitaet** schliesst unmoegliche Werte aus.
6. **Belegschwelle**: ohne Endpunktzeile (mindestens die Haelfte der
   Endpunktbegriffe) wird nicht entschieden - ausser bei einer Kopfangabe mit
   E1-Beleg.
7. **Gleichstand wird nicht aufgeloest.** Zwei gleich starke Werte ergeben
   ``conflicting``; der Konflikt bleibt sichtbar, statt zu raten.
"""

from __future__ import annotations

from typing import Any, Dict, List, Sequence, Tuple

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


def _support(assignment: Any, group: Sequence[Any]) -> int:
    refs = set()
    for other in group:
        if abs(other.value - assignment.value) <= max(1e-6, abs(assignment.value) * 1e-6):
            refs.update(other.source_refs or [])
    return len(refs)


def _score(assignment: Any, evidence_class: str, group: Sequence[Any]) -> Dict[str, Any]:
    return {
        "rank": EVIDENCE_RANK.get(evidence_class, 1),
        "declared": 1 if getattr(assignment, "declared", "") == "group_size" else 0,
        "row": int(getattr(assignment, "outcome_overlap", 0)),
        "endpoint": 1 if assignment.endpoint_match else 0,
        "table": 1 if "table" in (assignment.generation_paths or []) else 0,
        "support": min(_support(assignment, group), 3),
        "assignment": assignment,
        "evidence_class": evidence_class,
    }


def _key(score: Dict[str, Any]) -> Tuple[int, int, int, int, int, int]:
    return (
        score["rank"], score["declared"], score["row"],
        score["endpoint"], score["table"], score["support"],
    )


def _competing(scored: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [
        {
            "candidate_id": item["assignment"].candidate_id,
            "value": item["assignment"].value,
            "evidence_class": item["evidence_class"],
            "source_refs": list(item["assignment"].source_refs),
        }
        for item in scored
    ]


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

        scored = [
            _score(
                assignment,
                evidence.get(assignment.candidate_id).evidence_class
                if evidence.get(assignment.candidate_id) else "E3",
                group,
            )
            for assignment in group
        ]
        scored.sort(key=_key, reverse=True)
        top = scored[0]
        tied = [
            item for item in scored
            if _key(item) == _key(top)
            and abs(item["assignment"].value - top["assignment"].value) > 1e-6
        ]

        terms_count = int(getattr(top["assignment"], "outcome_terms_count", 0) or 0)
        required = max(1, (terms_count + 1) // 2) if terms_count else 1
        header_declared = top["declared"] == 1 and top["evidence_class"] == "E1"
        weak_evidence = (
            top["row"] < required
            and not header_declared
            and not (top["evidence_class"] == "E1" and top["support"] >= 3)
        )
        if not tied and weak_evidence:
            cells.append(ResolvedCell(
                record_id=record_id, field=field_name, status="conflicting",
                evidence_class=top["evidence_class"], support=top["support"],
                reason="zu_schwach_belegt",
                alternatives=sorted({round(item["assignment"].value, 6) for item in scored}),
                source_refs=list(top["assignment"].source_refs),
            ))
            conflicts.append(Conflict(
                conflict_id=f"{record_id}|{field_name}",
                record_id=record_id,
                field=field_name,
                cause="zu_schwach_belegt",
                competing=_competing(scored),
                resolved=False,
                reason="kein_endpunktbezug",
                source_refs=list(top["assignment"].source_refs),
            ))
            continue

        if tied:
            values = sorted({
                round(item["assignment"].value, 6) for item in [top] + tied
            })
            conflicts.append(Conflict(
                conflict_id=f"{record_id}|{field_name}",
                record_id=record_id,
                field=field_name,
                cause="gleichstand_gleicher_evidenz",
                competing=_competing([top] + tied),
                resolved=False,
                reason=(
                    f"gleichstand_auf_stufe_{top['rank']}"
                    f"_zeile_{top['row']}_kopf_{top['declared']}"
                ),
                source_refs=list(top["assignment"].source_refs),
            ))
            cells.append(ResolvedCell(
                record_id=record_id, field=field_name, status="conflicting",
                evidence_class=top["evidence_class"], support=top["support"],
                reason="gleichstand_gleicher_evidenz",
                alternatives=values,
                source_refs=list(top["assignment"].source_refs),
            ))
            continue

        assignment = top["assignment"]
        timepoint_kind = str(
            getattr(top["assignment"], "timepoint_kind", "") or ""
        )
        reason = (
            f"evidenz_{top['evidence_class']}_kopf_{top['declared']}"
            f"_zeile_{top['row']}_zeitpunkt_{timepoint_kind or 'unbekannt'}"
            f"_endpunkt_{top['endpoint']}"
            f"_tabelle_{top['table']}_unterstuetzung_{top['support']}"
        )
        cells.append(ResolvedCell(
            record_id=record_id,
            field=field_name,
            status="resolved",
            value=assignment.value,
            candidate_id=assignment.candidate_id,
            evidence_class=top["evidence_class"],
            support=top["support"],
            reason=reason,
            timepoint=assignment.timepoint,
            timepoint_kind=timepoint_kind,
            source_refs=list(assignment.source_refs),
        ))
        if len(group) > 1:
            conflicts.append(Conflict(
                conflict_id=f"{record_id}|{field_name}",
                record_id=record_id,
                field=field_name,
                cause="mehrere_werte",
                competing=_competing(scored),
                resolved=True,
                chosen_candidate_id=assignment.candidate_id,
                reason=reason,
                source_refs=list(assignment.source_refs),
            ))
    return cells, conflicts
