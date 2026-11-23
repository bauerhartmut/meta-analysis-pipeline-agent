"""Phase A: Zeilenbindung diagnostizieren (Harness v4).

Erzeugt fuer jede Dev-Goldzelle einen nachvollziehbaren Datensatz:

- Record, Feld, Goldwert (Gold nur lesend),
- Dokument-, Tabellen-, Segment-, Zeilen- und Zell-Source-IDs samt
  vollstaendigem ``header_path``, Caption, Kopfzeilen, Zeilentext, Fussnoten,
- alle Kandidaten mit Rohwert, normalisiertem Wert, Einheit,
  Erzeugungspfad und Source-ID,
- die gebundene Semantik (Endpunkt, Arm, Zeitpunkt, Population, Statistik)
  mit Herkunft,
- warum der Goldkandidat verworfen, falsch gebunden oder nicht gefunden
  wurde, und die Fehlerklasse.

Kein Modellaufruf, kein Netzzugang, keine Aenderung an Gold, Matching,
Metrikdefinitionen oder Splits. Der Lauf ist reine Diagnose.

    python scripts/v4_phaseA_fehlerdiagnose.py --split dev --limit 0 \\
        --out data/harness_v4/phaseA_diagnose
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from research_agent.harness_v3.evaluation import assert_holdout_clearance, load_jsonl
from research_agent.harness_v4.cli import _candidates_for, _select
from research_agent.harness_v4.document import build_document
from research_agent.harness_v4.evidence import repair
from research_agent.harness_v4.resolution import resolution_metrics, resolve_record
from research_agent.harness_v4.semantics import bind_candidates, semantic_metrics

TOLERANCE = 1e-6
CLASS_ORDER = [
    "falsche_zeile",
    "falscher_arm",
    "falscher_endpunkt",
    "falscher_zeitpunkt",
    "falsche_statistik",
    "falscher_wert",
    "konflikt",
    "unzureichende_evidenz",
    "unzureichende_bindung",
    "fehlender_kandidat",
]
ERROR_LABELS = {
    "falsche_zeile": "richtiger Kandidat vorhanden, aber andere Tabellenzeile gewaehlt",
    "falscher_arm": "Wert dem falschen Arm zugeordnet",
    "falscher_endpunkt": "Wert ohne bzw. mit falschem Endpunktbezug gewaehlt",
    "falscher_zeitpunkt": "Wert dem falschen Zeitpunkt zugeordnet",
    "falsche_statistik": "Statistikart verwechselt (Mean/SD/SE/CI/p/N)",
    "falscher_wert": "anderer Zahlenwert gewaehlt",
    "konflikt": "Goldkandidat vorhanden, Feld blieb offen (conflicting)",
    "unzureichende_evidenz": "Goldkandidat vorhanden, Feld nicht entschieden",
    "unzureichende_bindung": "Wert vorhanden, aber kein Kandidat mit Goldfeld",
    "fehlender_kandidat": "Goldwert in keinem Kandidaten enthalten",
}
ROW_RE = re.compile(r"/row:(\d+)")
COL_RE = re.compile(r"/col:(\d+)")


def _same(left: float, right: float) -> bool:
    return abs(left - right) <= max(TOLERANCE, abs(right) * TOLERANCE)


def _gold_cells(record: Dict[str, Any]) -> Iterable[Dict[str, Any]]:
    for cell in (record.get("gold") or {}).get("cells") or []:
        try:
            float(cell.get("value"))
        except (TypeError, ValueError):
            continue
        yield cell


def _table_id(candidate: Any) -> str:
    for ref in candidate.source_refs or []:
        if "#table:" in ref:
            return ref.split("/", 1)[0]
    return ""


def _position(candidate: Any) -> Tuple[str, Optional[int], Optional[int]]:
    table = _table_id(candidate)
    row = col = None
    for ref in candidate.source_refs or []:
        if table and not ref.startswith(table):
            continue
        row_match = ROW_RE.search(ref)
        col_match = COL_RE.search(ref)
        if row_match and row is None:
            row = int(row_match.group(1))
        if col_match and col is None:
            col = int(col_match.group(1))
    return table, row, col


def _row_of(table: Any, row_index: Optional[int]) -> Dict[str, Any]:
    if table is None or row_index is None or row_index >= len(table.rows):
        return {"row_index": row_index, "row_source_id": "", "row_label": "", "cells": []}
    row = table.rows[row_index]
    return {
        "row_index": row_index,
        "row_source_id": f"{table.table_id}/row:{row_index:02d}",
        "row_label": " / ".join(cell.text for cell in row if cell.text.strip()),
        "cells": [cell.text for cell in row],
    }


def _segment_of(table: Any, row_index: Optional[int]) -> Dict[str, Any]:
    if table is None or row_index is None:
        return {"index": None, "source_id": "", "row_start": None, "rows": None, "abgeleitet": True}
    for index, segment in enumerate(table.segments or [], start=1):
        start = int(segment.get("row_start") or 0)
        count = int(segment.get("rows") or 0)
        if start <= row_index < start + count:
            return {
                "index": index,
                "source_id": f"{table.table_id}/segment:{index:02d}",
                "row_start": start,
                "rows": count,
                "abgeleitet": True,
            }
    return {"index": None, "source_id": "", "row_start": None, "rows": None, "abgeleitet": True}


def _prose_snippet(document: Any, raw: str) -> str:
    if not raw:
        return ""
    needle = raw.replace(",", ".")
    for section in document.sections:
        text = section.text or ""
        position = text.find(needle)
        if position < 0 and needle != raw:
            position = text.find(raw)
        if position >= 0:
            start = max(0, position - 120)
            end = min(len(text), position + 160)
            return text[start:end].replace("\n", " ").strip()
    return ""


def _value_in_text(document: Any, raw: str) -> bool:
    if not raw:
        return False
    text = document.text or ""
    return raw in text or raw.replace(".", ",") in text


def _candidate_brief(candidate: Any, assignment: Any, verdict: Any) -> Dict[str, Any]:
    table = _table_id(candidate)
    return {
        "candidate_id": candidate.candidate_id,
        "value_raw": candidate.value_raw,
        "value_normalized": candidate.value_normalized,
        "unit_raw": candidate.unit_raw,
        "generation_paths": list(candidate.generation_paths or [candidate.generation_path]),
        "source_refs": list(candidate.source_refs),
        "table_id": table,
        "context": dict(candidate.context),
        "hypotheses": [hypothesis.to_dict() for hypothesis in candidate.hypotheses],
        "assignment": assignment.to_dict() if assignment is not None else None,
        "verdict": verdict.to_dict() if verdict is not None else None,
    }


def _classify(
    gold_field: str,
    gold_value: float,
    cells: Dict[str, Any],
    key_assignment: Any,
    key_candidate: Any,
    chosen_assignment: Any,
    value_candidates: Sequence[Any],
) -> Tuple[str, str]:
    """Fehlerklasse und Begruendung fuer eine nicht korrekte Goldzelle."""
    chosen = cells.get(gold_field)
    if key_assignment is not None and key_assignment.status == "resolved":
        if chosen is not None and chosen.status == "resolved" and chosen.value is not None:
            chosen_candidate = chosen.candidate_id
            chosen_table, chosen_row, chosen_col = _position_of_id(chosen_candidate, value_candidates)
            key_table, key_row, key_col = _position(key_candidate)
            if chosen_table and chosen_table == key_table and chosen_row != key_row:
                if chosen_col is not None and key_col is not None and chosen_col == key_col:
                    return (
                        "falsche_zeile",
                        f"gleiche Tabelle {chosen_table}, gleiche Spalte {chosen_col}, "
                        f"aber Zeile {chosen_row} statt {key_row} gewaehlt",
                    )
                return (
                    "falsche_zeile",
                    f"gleiche Tabelle {chosen_table}, aber Zeile {chosen_row} "
                    f"statt {key_row} gewaehlt",
                )
            chosen_arm = chosen_assignment.arm if chosen_assignment is not None else ""
            chosen_timepoint = (
                chosen_assignment.timepoint if chosen_assignment is not None
                else (chosen.timepoint or "")
            )
            if key_assignment.arm and chosen_arm != key_assignment.arm:
                return (
                    "falscher_arm",
                    f"gewaehlt {chosen_arm!r}, Goldkandidat {key_assignment.arm!r}",
                )
            if key_assignment.timepoint != (chosen_timepoint or ""):
                return (
                    "falscher_zeitpunkt",
                    f"gewaehlt {chosen_timepoint!r}, Goldkandidat "
                    f"{key_assignment.timepoint!r}",
                )
            if key_assignment.endpoint_match and not (
                chosen_assignment is not None and chosen_assignment.endpoint_match
            ):
                return (
                    "falscher_endpunkt",
                    "Goldkandidat nennt den Endpunkt, gewaehlte Zelle nicht",
                )
            if key_assignment.statistic and chosen.reason and "statistik" in chosen.reason:
                return ("falsche_statistik", "Statistikart der gewaehlten Zelle weicht ab")
            return (
                "falscher_wert",
                f"gewaehlt {chosen.value}, Gold {gold_value}",
            )
        reason = chosen.reason if chosen is not None else "keine Zelle"
        status = chosen.status if chosen is not None else "not_found"
        if status == "conflicting":
            return ("konflikt", f"Feld blieb offen: {reason}")
        return ("unzureichende_evidenz", f"Goldkandidat nicht entschieden: {reason}")

    # Kein entschiedener Goldkandidat: Bindungsstufe untersuchen.
    if not value_candidates:
        return ("fehlender_kandidat", "kein Kandidat mit dem Goldwert erzeugt")
    kind = gold_field.split("_", 1)[1] if "_" in gold_field else gold_field
    arm = gold_field.split("_", 1)[0] if "_" in gold_field else ""
    kinds_present = {
        hypothesis.statistic
        for candidate in value_candidates
        for hypothesis in candidate.hypotheses
        if hypothesis.statistic
    }
    arms_present = {
        hypothesis.arm
        for candidate in value_candidates
        for hypothesis in candidate.hypotheses
        if hypothesis.arm
    }
    if not kinds_present and not arms_present:
        return (
            "unzureichende_bindung",
            "Kandidat mit Goldwert traegt keine semantische Hypothese",
        )
    if kind in kinds_present and arm not in arms_present:
        return (
            "falscher_arm",
            f"Statistik {kind!r} erkannt, aber kein Kandidat mit dem Goldarm {arm!r}",
        )
    if arm in arms_present and kind not in kinds_present:
        return (
            "falsche_statistik",
            f"Arm {arm!r} erkannt, aber keine Hypothese mit der Goldstatistik {kind!r}",
        )
    if kind in kinds_present and arm in arms_present:
        return (
            "unzureichende_bindung",
            "Wert, Arm und Statistik erkannt, Feld aber nicht entschieden gebunden",
        )
    if any("table" in (candidate.generation_paths or []) for candidate in value_candidates):
        return (
            "unzureichende_bindung",
            "Wert steht in einer Tabelle, aber ohne passende Arm-/Statistikbindung",
        )
    return (
        "unzureichende_bindung",
        "Wert nur in Prosa/Endpunktpfad, ohne passende Arm-/Statistikbindung",
    )


def _position_of_id(candidate_id: str, candidates: Sequence[Any]) -> Tuple[str, Optional[int], Optional[int]]:
    for candidate in candidates:
        if candidate.candidate_id == candidate_id:
            return _position(candidate)
    return "", None, None


def _chosen_endpoint(cell: Any) -> bool:
    return "endpunkt_1" in (cell.reason or "")


def _why_not_found(gold_field: str, value_candidates: Sequence[Any]) -> str:
    if not value_candidates:
        return "Der Goldwert wurde von keinem der vier Kandidatenpfade erzeugt."
    kinds = sorted({
        hypothesis.statistic
        for candidate in value_candidates
        for hypothesis in candidate.hypotheses
        if hypothesis.statistic
    })
    arms = sorted({
        hypothesis.arm
        for candidate in value_candidates
        for hypothesis in candidate.hypotheses
        if hypothesis.arm
    })
    return (
        f"Goldwert existiert als Kandidat, aber gebundene Arten {kinds or '[]'} "
        f"und Arme {arms or '[]'} treffen das Goldfeld {gold_field!r} nicht."
    )


def _case(
    record: Dict[str, Any],
    document: Any,
    gold: Dict[str, Any],
    cells: Dict[str, Any],
    conflicts: Sequence[Any],
    candidates: Sequence[Any],
    assignments: Sequence[Any],
    verdicts: Sequence[Any],
) -> Dict[str, Any]:
    field = str(gold.get("field") or "")
    value = float(gold["value"])
    by_id = {candidate.candidate_id: candidate for candidate in candidates}
    assignment_by_id = {assignment.candidate_id: assignment for assignment in assignments}
    verdict_by_id = {verdict.candidate_id: verdict for verdict in verdicts}
    chosen = cells.get(field)
    chosen_assignment = (
        assignment_by_id.get(chosen.candidate_id)
        if chosen is not None and chosen.candidate_id else None
    )

    value_candidates = [
        candidate for candidate in candidates if _same(candidate.value_normalized, value)
    ]
    key_assignments = [
        assignment for assignment in assignments
        if assignment.status == "resolved"
        and assignment.field == field and _same(assignment.value, value)
    ]
    key_assignments.sort(key=lambda item: (
        0 if "table" in (item.generation_paths or []) else 1,
        item.candidate_id,
    ))
    key_assignment = key_assignments[0] if key_assignments else None
    key_candidate = by_id.get(key_assignment.candidate_id) if key_assignment else None

    error_class = ""
    why = ""
    if chosen is None or chosen.status != "resolved" or chosen.value is None or not _same(chosen.value, value):
        error_class, why = _classify(
            field, value, cells, key_assignment, key_candidate,
            chosen_assignment, value_candidates,
        )
        if error_class == "fehlender_kandidat":
            raw = str(gold.get("raw") or "")
            if not _value_in_text(document, raw):
                why = (
                    "Goldwert kommt im Dokumenttext nicht vor "
                    "(Gold-/Konvertierungsgrenze, kein Kandidatenfehler)"
                )
            else:
                why = (
                    "Goldwert steht im Dokumenttext, wurde aber von keinem "
                    "der vier Pfade als Kandidat erzeugt"
                )

    table = None
    row_index = None
    if key_candidate is not None:
        table_id, row_index, _ = _position(key_candidate)
        table = next((item for item in document.tables if item.table_id == table_id), None)
    elif value_candidates:
        table_id, row_index, _ = _position(value_candidates[0])
        table = next((item for item in document.tables if item.table_id == table_id), None)

    key_case = _candidate_brief(key_candidate, key_assignment, verdict_by_id.get(key_assignment.candidate_id)) if key_candidate else None
    chosen_case = None
    if chosen is not None:
        chosen_case = chosen.to_dict()
        chosen_case["assignment"] = (
            chosen_assignment.to_dict() if chosen_assignment is not None else None
        )
        chosen_case["position"] = _position_of_id(chosen.candidate_id, candidates) if chosen.candidate_id else ("", None, None)

    candidates_case = [
        _candidate_brief(
            candidate,
            assignment_by_id.get(candidate.candidate_id),
            verdict_by_id.get(candidate.candidate_id),
        )
        for candidate in value_candidates[:16]
    ]

    return {
        "record_id": str(record.get("record_id") or ""),
        "document_id": str((record.get("document") or {}).get("id") or ""),
        "field": field,
        "gold_value": value,
        "gold_raw": gold.get("raw"),
        "gold_timepoint": gold.get("timepoint"),
        "gold_in_text": _value_in_text(document, str(gold.get("raw") or "")),
        "correct": not error_class,
        "error_class": error_class,
        "error_label": ERROR_LABELS.get(error_class, ""),
        "why": why,
        "chosen": chosen_case,
        "key_candidate": key_case,
        "key_candidates_total": len(key_assignments),
        "value_candidates_total": len(value_candidates),
        "value_candidates": candidates_case,
        "table": {
            "table_id": table.table_id if table is not None else "",
            "source_id": table.source_id if table is not None else "",
            "caption": table.caption if table is not None else "",
            "label": table.label if table is not None else "",
            "header_rows": table.header_rows if table is not None else [],
            "header_paths": table.header_paths if table is not None else [],
            "continued_from": table.continued_from if table is not None else "",
            "continued_in": table.continued_in if table is not None else "",
        },
        "segment": _segment_of(table, row_index),
        "row": _row_of(table, row_index),
        "header_path": key_candidate.context.get("header", "") if key_candidate else (
            value_candidates[0].context.get("header", "") if value_candidates else ""
        ),
        "row_label": key_candidate.context.get("row_label", "") if key_candidate else (
            value_candidates[0].context.get("row_label", "") if value_candidates else ""
        ),
        "footnotes": [
            {"footnote_id": note.footnote_id, "text": note.text}
            for note in (table.footnotes if table is not None else [])
        ],
        "prose": _prose_snippet(document, str(gold.get("raw") or "")),
        "open_conflicts": [
            conflict.to_dict() for conflict in conflicts
            if not conflict.resolved and conflict.field == field
        ],
    }


def _choose_cases(matrix: Sequence[Dict[str, Any]], limit: int) -> List[Dict[str, Any]]:
    """Fallbeispiele breit ueber Fehlerklassen streuen, vollstaendig belegt."""
    grouped: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for case in matrix:
        if case["correct"]:
            continue
        grouped[case["error_class"]].append(case)
    for items in grouped.values():
        items.sort(key=lambda item: (
            0 if item["key_candidate"] else 1,
            item["record_id"], item["field"],
        ))
    chosen: List[Dict[str, Any]] = []
    index = 0
    ordered = [name for name in CLASS_ORDER if name in grouped]
    while len(chosen) < limit and ordered:
        progressed = False
        for name in ordered:
            if index < len(grouped[name]) and len(chosen) < limit:
                chosen.append(grouped[name][index])
                progressed = True
        index += 1
        if not progressed:
            break
    return chosen


def _aggregate(
    records: Sequence[Dict[str, Any]],
    matrix: Sequence[Dict[str, Any]],
    metrics: Dict[str, Any],
    candidates_total: int,
) -> Dict[str, Any]:
    classes = Counter(case["error_class"] for case in matrix if not case["correct"])
    per_field: Dict[str, Dict[str, Any]] = defaultdict(lambda: {"gold": 0, "correct": 0, "classes": Counter()})
    for case in matrix:
        row = per_field[case["field"]]
        row["gold"] += 1
        if case["correct"]:
            row["correct"] += 1
        else:
            row["classes"][case["error_class"]] += 1

    key_hits = [case for case in matrix if case["key_candidate"]]
    key_open = [case for case in key_hits if not case["correct"] and case["chosen"] is not None
                and case["chosen"].get("status") in ("conflicting", "not_found")]
    key_wrong = [case for case in key_hits if not case["correct"] and case["chosen"] is not None
                 and case["chosen"].get("status") == "resolved"]
    key_missing = [case for case in matrix if not case["key_candidate"]]

    row_binding = [
        case for case in key_hits
        if case["chosen"] is not None and case["chosen"].get("status") == "resolved"
    ]
    row_correct = 0
    for case in row_binding:
        chosen_position = case["chosen"].get("position") or ["", None, None]
        key_position = ("", None, None)
        if case["key_candidate"]:
            key_position = _brief_position(case["key_candidate"])
        if chosen_position[0] and chosen_position[0] == key_position[0] and chosen_position[1] == key_position[1]:
            row_correct += 1

    return {
        "records": len(records),
        "documents": len({str((record.get("document") or {}).get("id") or "") for record in records}),
        "gold_cells": len(matrix),
        "candidates_total": candidates_total,
        "baseline": {
            "key_recall": metrics["semantics"]["key_recall"],
            "key_recall_ambiguous": metrics["semantics"]["key_recall_ambiguous"],
            "candidate_precision": metrics["semantics"]["precision"],
            "cell_recall": metrics["recall"],
            "cell_precision": metrics["precision"],
            "cells": metrics["cells"],
        },
        "gap": {
            "correct": sum(1 for case in matrix if case["correct"]),
            "key_hit_open": len(key_open),
            "key_hit_wrong_value": len(key_wrong),
            "no_key_assignment": len(key_missing),
        },
        "missing_candidate_detail": {
            "gold_in_text": sum(
                1 for case in matrix
                if case["error_class"] == "fehlender_kandidat" and case["gold_in_text"]
            ),
            "gold_not_in_text": sum(
                1 for case in matrix
                if case["error_class"] == "fehlender_kandidat" and not case["gold_in_text"]
            ),
        },
        "error_classes": {name: classes.get(name, 0) for name in CLASS_ORDER if classes.get(name)},
        "error_labels": {name: ERROR_LABELS[name] for name in CLASS_ORDER},
        "per_field": {
            field: {
                "gold": row["gold"],
                "correct": row["correct"],
                "classes": dict(row["classes"]),
            }
            for field, row in sorted(per_field.items())
        },
        "row_binding": {
            "measurable": len(row_binding),
            "correct": row_correct,
            "share": round(row_correct / len(row_binding), 6) if row_binding else None,
            "definition": (
                "Anteil der Faelle mit entschiedenem Goldkandidaten, in denen die "
                "ausgegebene Zelle dieselbe Tabelle und Zeile bindet"
            ),
        },
    }


def _brief_position(candidate: Dict[str, Any]) -> Tuple[str, Optional[int], Optional[int]]:
    table = candidate.get("table_id") or ""
    row = col = None
    for ref in candidate.get("source_refs") or []:
        if table and not ref.startswith(table):
            continue
        row_match = ROW_RE.search(ref)
        col_match = COL_RE.search(ref)
        if row_match and row is None:
            row = int(row_match.group(1))
        if col_match and col is None:
            col = int(col_match.group(1))
    return table, row, col


def _markdown(
    summary: Dict[str, Any],
    cases: Sequence[Dict[str, Any]],
    out_dir: Path,
) -> str:
    def share(value: Any) -> str:
        return "—" if value is None else f"{value:.4f}".replace(".", ",")

    lines = [
        "# Phase A — Zeilenbindung diagnostizieren (v4)",
        "",
        f"Stand: {datetime.now().strftime('%d.%m.%Y')} · Split: {summary['baseline'].get('split', 'dev')} "
        f"· Records: {summary['records']} · Dokumente: {summary['documents']} "
        f"· Goldzellen: {summary['gold_cells']} · Kandidaten: {summary['candidates_total']}",
        "",
        "Gold nur lesend verwendet. Keine Aenderung an Gold, Matching, Metrikdefinitionen, "
        "Splits, v3 oder Holdout/Validation. Kein Modellaufruf, kein Netzzugang.",
        "",
        "## 1. Reproduzierte Ausgangswerte",
        "",
        "| Groesse | Wert |",
        "|---|---:|",
        f"| Key-Recall (entschieden) | {share(summary['baseline']['key_recall']['share'])} "
        f"({summary['baseline']['key_recall']['hits']}/{summary['gold_cells']}) |",
        f"| Key-Recall inkl. mehrdeutig | {share(summary['baseline']['key_recall_ambiguous']['share'])} |",
        f"| Kandidaten-Precision | {share(summary['baseline']['candidate_precision']['share'])} |",
        f"| Zell-Recall | {share(summary['baseline']['cell_recall']['share'])} "
        f"({summary['baseline']['cell_recall']['hits']}/{summary['gold_cells']}) |",
        f"| Zell-Precision | {share(summary['baseline']['cell_precision']['share'])} "
        f"({summary['baseline']['cell_precision']['hits']}/{summary['baseline']['cell_precision']['total']}) |",
        f"| entschieden | {summary['baseline']['cells']['resolved']} |",
        f"| offen | {summary['baseline']['cells']['conflicting']} |",
        f"| nicht gefunden | {summary['baseline']['cells']['not_found']} |",
        "",
        "## 2. Luecke zwischen Key-Recall und Zell-Recall",
        "",
        "| Anteil | Zellen |",
        "|---|---:|",
        f"| korrekt ausgegeben | {summary['gap']['correct']} |",
        f"| Goldkandidat vorhanden, Feld blieb offen | {summary['gap']['key_hit_open']} |",
        f"| Goldkandidat vorhanden, anderer Wert ausgegeben | {summary['gap']['key_hit_wrong_value']} |",
        f"| kein entschiedener Goldkandidat | {summary['gap']['no_key_assignment']} |",
        "",
        "Die dritte Zeile ist die eigentliche Zeilen-/Semantikfrage: Der richtige "
        "Kandidat existiert und ist entschieden, aber die Aufloesung waehlt einen "
        "anderen Wert. Die vierte Zeile ist die Bindungsfrage.",
        "",
        "## 3. Fehlerklassen",
        "",
        "| Klasse | Zellen | Bedeutung |",
        "|---|---:|---|",
    ]
    for name, count in sorted(summary["error_classes"].items(), key=lambda item: -item[1]):
        lines.append(f"| `{name}` | {count} | {summary['error_labels'].get(name, '')} |")
    missing = summary.get("missing_candidate_detail") or {}
    if missing:
        lines += [
            "",
            f"Davon beim fehlenden Kandidaten: **{missing.get('gold_in_text', 0)}** "
            f"Goldwerte stehen im Text und wurden nicht extrahiert, "
            f"**{missing.get('gold_not_in_text', 0)}** stehen gar nicht im Dokumenttext "
            f"(Gold-/Konvertierungsgrenze, kein Kandidatenfehler).",
        ]
    lines += [
        "",
        "## 4. Zeilenbindung",
        "",
        f"- messbare Faelle: {summary['row_binding']['measurable']}",
        f"- richtige Tabelle und Zeile: {summary['row_binding']['correct']}",
        f"- Anteil: {share(summary['row_binding']['share'])}",
        f"- Definition: {summary['row_binding']['definition']}",
        "",
        "## 5. Fehler je Feld",
        "",
        "| Feld | Gold | korrekt | haeufigste Klassen |",
        "|---|---:|---:|---|",
    ]
    for field, row in summary["per_field"].items():
        classes = ", ".join(
            f"{name} {count}" for name, count in sorted(row["classes"].items(), key=lambda item: -item[1])[:4]
        )
        lines.append(f"| `{field}` | {row['gold']} | {row['correct']} | {classes or '—'} |")

    lines += [
        "",
        f"## 6. Fallbeispiele ({len(cases)})",
        "",
        "Jeder Fall nennt Record, Feld, Goldwert, Fehlerklasse, gewaehlte Zelle, "
        "Goldkandidaten mit Source-IDs, Tabelle/Zeile/Segment, Kopfpfad und "
        "Begruendung. Vollstaendige Maschinenfassung: `fehlermatrix.jsonl`.",
        "",
    ]
    for index, case in enumerate(cases, start=1):
        chosen = case["chosen"] or {}
        key = case["key_candidate"] or {}
        key_context = key.get("context") or {}
        lines += [
            f"### Fall {index}: `{case['record_id']}` · `{case['field']}`",
            "",
            f"- **Gold:** {case['gold_value']} (roh `{case['gold_raw']}`), Zeitpunkt "
            f"{case['gold_timepoint'] or 'nicht annotiert'}",
            f"- **Fehlerklasse:** `{case['error_class']}` — {case['error_label']}",
            f"- **Begruendung:** {case['why']}",
            f"- **Gewaehlt:** Status `{chosen.get('status', '—')}`, Wert "
            f"{chosen.get('value', '—')}, Evidenz {chosen.get('evidence_class', '—')}, "
            f"Grund `{chosen.get('reason', '—')}`",
            f"- **Gewaehlte Quellen:** {', '.join(chosen.get('source_refs') or []) or '—'}",
            f"- **Tabelle:** `{case['table']['table_id'] or '—'}` · Caption: "
            f"{case['table']['caption'] or '—'}",
            f"- **Kopf:** {' / '.join(case['table']['header_rows'][0]) if case['table']['header_rows'] else '—'}",
            f"- **Kopfpfad:** {case['header_path'] or '—'}",
            f"- **Zeile:** {case['row']['row_label'] or '—'} "
            f"(`{case['row']['row_source_id'] or '—'}`)",
            (
                f"- **Segment:** {case['segment']['source_id']} (abgeleitet, Zeilen "
                f"{case['segment']['row_start']}–"
                f"{(case['segment']['row_start'] or 0) + (case['segment']['rows'] or 0) - 1})"
                if case["segment"]["source_id"] else
                "- **Segment:** nicht segmentiert (Tabelle ohne erkannte Segmente)"
            ),
            (
                f"- **Goldkandidat:** `{key.get('candidate_id')}` · Wert "
                f"{key.get('value_normalized')} · Pfade "
                f"{', '.join(key.get('generation_paths') or []) or '—'} · "
                f"Arm {key_context.get('arm') or (key.get('assignment') or {}).get('arm', '—')} · "
                f"Quellen {', '.join(key.get('source_refs') or []) or '—'}"
                if key else
                "- **Goldkandidat:** kein entschiedener Kandidat mit Goldfeld und Goldwert"
            ),
        ]
        if case["value_candidates"]:
            lines.append("- **Weitere Kandidaten mit Goldwert:**")
            for candidate in case["value_candidates"][:6]:
                context = candidate.get("context") or {}
                assignment = candidate.get("assignment") or {}
                lines.append(
                    f"  - `{candidate['candidate_id']}` = {candidate['value_normalized']} · "
                    f"{'/'.join(candidate['generation_paths'])} · "
                    f"Kopf `{context.get('header', '')}` · Zeile `{context.get('row_label', '')}` · "
                    f"Feld `{assignment.get('field', '')}` ({assignment.get('status', 'ohne Zuordnung')})"
                )
        if case["footnotes"]:
            lines.append(f"- **Fussnoten:** {' | '.join(note['text'] for note in case['footnotes'])[:400]}")
        if case["prose"]:
            lines.append(f"- **Fliesstext:** {case['prose'][:400]}")
        lines.append("")

    lines += [
        "## 7. Reproduktion",
        "",
        "```bash",
        "PYTHONIOENCODING=utf-8 .venv/bin/python scripts/v4_phaseA_fehlerdiagnose.py \\",
        "  --records public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl \\",
        "  --split dev --limit 0 --out data/harness_v4/phaseA_diagnose",
        "```",
        "",
        "Artefakte: `fehlermatrix.jsonl` (eine Zeile je Goldzelle), "
        "`zusammenfassung.json` (Aggregate), `bericht.md` (dieser Bericht).",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--records", required=True)
    parser.add_argument("--split", default="dev")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--out", default="data/harness_v4/phaseA_diagnose")
    parser.add_argument("--cases", type=int, default=32)
    parser.add_argument("--holdout-freigabe", action="store_true")
    args = parser.parse_args()

    assert_holdout_clearance(args.split, args.holdout_freigabe)
    records = load_jsonl(args.records)
    chosen_records = _select(records, args.split, args.limit or None)
    if not chosen_records:
        raise SystemExit(f"keine Records im Split {args.split!r}")

    started = time.monotonic()
    documents: Dict[str, Any] = {}
    matrix: List[Dict[str, Any]] = []
    cells_by_record: Dict[str, Any] = {}
    conflicts_by_record: Dict[str, Any] = {}
    assignments_by_record: Dict[str, Any] = {}
    verdicts_by_record: Dict[str, Any] = {}
    candidates_total = 0

    for record in chosen_records:
        meta = record.get("document") or {}
        document_id = str(meta.get("id") or "")
        relative = str(meta.get("path") or "")
        if document_id not in documents:
            path = Path(relative)
            text = path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""
            documents[document_id] = build_document(text, document_id, path=relative)
        document = documents[document_id]
        record_id = str(record.get("record_id") or "")
        merged = _candidates_for(document, record, document_id)
        candidates_total += len(merged.candidates)
        assignments = bind_candidates(document, record, merged.candidates)
        repaired, verdicts = repair(document, record, merged.candidates, assignments)
        cells, conflicts = resolve_record(record, repaired, verdicts)
        cells_by_record[record_id] = cells
        conflicts_by_record[record_id] = conflicts
        assignments_by_record[record_id] = repaired
        verdicts_by_record[record_id] = verdicts
        cells_by_field = {cell.field: cell for cell in cells}
        for gold in _gold_cells(record):
            matrix.append(_case(
                record, document, gold, cells_by_field, conflicts,
                merged.candidates, repaired, verdicts,
            ))

    resolution = resolution_metrics(chosen_records, cells_by_record, conflicts_by_record)
    metrics = {
        "semantics": semantic_metrics(chosen_records, assignments_by_record),
        "recall": resolution["recall"],
        "precision": resolution["precision"],
        "cells": resolution["cells"],
    }

    summary = _aggregate(chosen_records, matrix, metrics, candidates_total)
    summary["baseline"]["split"] = args.split
    summary["generated"] = datetime.now().isoformat(timespec="seconds")
    summary["seconds"] = round(time.monotonic() - started, 2)
    summary["records_file"] = str(args.records)

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    jsonl_path = out_dir / "fehlermatrix.jsonl"
    with jsonl_path.open("w", encoding="utf-8") as handle:
        for case in matrix:
            handle.write(json.dumps(case, ensure_ascii=False) + "\n")
    summary_path = out_dir / "zusammenfassung.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    cases = _choose_cases(matrix, args.cases)
    (out_dir / "fälle.jsonl").write_text(
        "\n".join(json.dumps(case, ensure_ascii=False) for case in cases) + "\n",
        encoding="utf-8",
    )
    md_path = out_dir / "bericht.md"
    md_path.write_text(_markdown(summary, cases, out_dir), encoding="utf-8")

    print(json.dumps({
        "records": summary["records"],
        "gold_cells": summary["gold_cells"],
        "candidates": summary["candidates_total"],
        "gap": summary["gap"],
        "error_classes": summary["error_classes"],
        "row_binding": summary["row_binding"],
        "seconds": summary["seconds"],
    }, ensure_ascii=False, indent=2))
    print(f"geschrieben: {jsonl_path}\n            {summary_path}\n            {md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
