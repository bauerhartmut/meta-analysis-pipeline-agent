"""Phase B: erste Fehlerursache je Bindungsverlust und Systemvergleich.

Zwei Aufgaben, ein Lauf, kein Modellaufruf, kein Netzzugang:

1. Fuer jede der 819 Bindungsverluste (Goldwert im Text, Wertkandidaten
   vorhanden, aber kein entschiedener Kandidat mit Goldfeld) genau eine
   erste Fehlerursache bestimmen. Die Ursache wird aus den vorhandenen
   Diagnosefeldern der v4-Kette abgeleitet (Hypothesen, Zuordnungsstatus,
   Begruendung, Erzeugungspfad). Die Reihenfolge der Pruefung folgt der
   Verarbeitungskette: Wert -> Statistik/Arm -> gemeinsame Hypothese ->
   Bindungsentscheidung.

2. V2, V3 und B6 (v4) auf genau denselben Records vergleichen. Schnittmenge
   ist der Dev-Slice mit V3-Antworten (40 Records, alle ``yun2024``), fuer
   den V2-Vorhersagen und der B6-Lauf vorliegen. Alle drei werden mit
   derselben Zellregel (Feld + Wert, Toleranz 1e-6) gegen dasselbe Gold
   gemessen; zusaetzlich Kreuztabelle je Goldzelle.

Gold, Matching, Metrikdefinitionen und Splits werden nur lesend verwendet.

    python scripts/v4_phaseB_erstursache_vergleich.py
"""

from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from research_agent.harness_v3.evaluation import (  # noqa: E402
    TOLERANCE,
    assert_holdout_clearance,
    bilanz,
    cell_key,
    load_jsonl,
    merge_predictions,
    prediction_cells,
    score_cells,
    zahl,
)
from research_agent.harness_v3.model_run import (  # noqa: E402
    ReplayCandidateExtractor,
    load_answers,
    predictions_from_results,
)
from research_agent.harness_v3.pipeline import run_pipeline  # noqa: E402
from research_agent.harness_v4.cli import _candidates_for, _select  # noqa: E402
from research_agent.harness_v4.document import build_document  # noqa: E402
from research_agent.harness_v4.evidence import repair  # noqa: E402
from research_agent.harness_v4.resolution import (  # noqa: E402
    resolution_metrics,
    resolve_record,
)
from research_agent.harness_v4.semantics import bind_candidates  # noqa: E402

RECORDS = "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl"
V2_PREDICTIONS = (
    "public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/"
    "predictions_nachzug_20261122.jsonl"
)
V3_ANSWERS = "data/harness_v3/model_run_dev40b_20261122/answers.jsonl"
OUT_DIR = Path("data/harness_v4/phaseB_erstursache_vergleich")

# Erste Ursachen in Kettenreihenfolge. Die Reihenfolge ist die Pruefordnung:
# fehlt die semantische Hypothese, ist jede spaetere Bindung nachgelagert.
CAUSES: List[Tuple[str, str]] = [
    ("semantik_ohne_hypothese", "Goldwertkandidat traegt keine Arm-/Statistikhypothese"),
    ("goldarm_nicht_erkannt", "Goldstatistik erkannt, Goldarm in keiner Hypothese"),
    ("goldstatistik_nicht_erkannt", "Goldarm erkannt, Goldstatistik in keiner Hypothese"),
    ("hypothese_ohne_goldbezug", "Hypothesen vorhanden, aber weder Goldarm noch Goldstatistik"),
    ("arm_statistik_getrennt", "Goldarm und Goldstatistik erkannt, aber nicht an derselben Hypothese"),
    ("bindung_mehrdeutig_arm", "Goldarm und Goldstatistik vorhanden, Arm mehrdeutig"),
    ("bindung_mehrdeutig_statistik", "Goldarm und Goldstatistik vorhanden, Statistikart mehrdeutig"),
    ("bindung_mehrdeutig_ereignis", "Goldarm und Goldstatistik vorhanden, Ereignis ohne binaeren Endpunkt"),
    ("bindung_mehrdeutig_sonstig", "Goldarm und Goldstatistik vorhanden, andere Mehrdeutigkeit"),
    ("feld_anders_gebunden", "Kandidat mit Goldarm und Goldstatistik auf anderes Feld gebunden"),
    ("bindung_ungebunden", "Kandidat mit Goldarm und Goldstatistik bleibt ohne entschiedene Zuordnung"),
]
CAUSE_LABEL = dict(CAUSES)
CAUSE_ORDER = [name for name, _ in CAUSES]


def _same(left: float, right: float) -> bool:
    return abs(left - right) <= max(TOLERANCE, abs(right) * TOLERANCE)


def _gold_cells(record: Dict[str, Any]) -> Iterable[Dict[str, Any]]:
    for cell in (record.get("gold") or {}).get("cells") or []:
        try:
            float(cell.get("value"))
        except (TypeError, ValueError):
            continue
        yield cell


def _split_field(field: str) -> Tuple[str, str]:
    if "_" not in field:
        return "", field
    arm, kind = field.split("_", 1)
    return arm, kind


def _hypothesis_sets(candidates: Sequence[Any]) -> Tuple[set, set]:
    kinds: set = set()
    arms: set = set()
    for candidate in candidates:
        for hypothesis in candidate.hypotheses or []:
            if hypothesis.statistic:
                kinds.add(hypothesis.statistic)
            if hypothesis.arm:
                arms.add(hypothesis.arm)
    return kinds, arms


def _joint(candidates: Sequence[Any], arm: str, kind: str) -> List[Any]:
    """Kandidaten, die Goldarm und Goldstatistik in derselben Hypothese tragen."""
    out = []
    for candidate in candidates:
        if any(
            hypothesis.arm == arm and hypothesis.statistic == kind
            for hypothesis in candidate.hypotheses or []
        ):
            out.append(candidate)
    return out


def _ambiguity_cause(reason: str) -> str:
    if "arm" in reason:
        return "bindung_mehrdeutig_arm"
    if "art" in reason or "statistik" in reason:
        return "bindung_mehrdeutig_statistik"
    if "ereignis" in reason:
        return "bindung_mehrdeutig_ereignis"
    return "bindung_mehrdeutig_sonstig"


def _unbound_detail(reason: str) -> str:
    if "prozent" in reason:
        return "prozent_ist_keine_zielgroesse"
    if "p_wert" in reason:
        return "p_wert_ist_keine_zielgroesse"
    if "arm" in reason:
        return "arm_fehlt_trotz_hypothese"
    if "statistik" in reason:
        return "statistik_fehlt_trotz_hypothese"
    return reason or "ohne_begruendung"


def first_cause(
    candidates: Sequence[Any],
    assignments: Dict[str, Any],
    arm: str,
    kind: str,
) -> Dict[str, Any]:
    """Genau eine erste Ursache fuer eine Goldzelle mit Wertkandidaten."""
    kinds, arms = _hypothesis_sets(candidates)
    detail: Dict[str, Any] = {
        "statistiken_erkannt": sorted(kinds),
        "arme_erkannt": sorted(arms),
    }
    if not kinds and not arms:
        detail["begruendung"] = "keine_hypothese"
        return {"cause": "semantik_ohne_hypothese", "detail": detail}
    if kind in kinds and arm not in arms:
        detail["begruendung"] = "goldarm_fehlt"
        return {"cause": "goldarm_nicht_erkannt", "detail": detail}
    if arm in arms and kind not in kinds:
        detail["begruendung"] = "goldstatistik_fehlt"
        return {"cause": "goldstatistik_nicht_erkannt", "detail": detail}
    if kind not in kinds and arm not in arms:
        detail["begruendung"] = "weder_goldarm_noch_goldstatistik"
        return {"cause": "hypothese_ohne_goldbezug", "detail": detail}

    joint = _joint(candidates, arm, kind)
    if not joint:
        detail["begruendung"] = "hypothesen_getrennt"
        return {"cause": "arm_statistik_getrennt", "detail": detail}

    statuses = []
    for candidate in joint:
        assignment = assignments.get(candidate.candidate_id)
        statuses.append({
            "candidate_id": candidate.candidate_id,
            "status": getattr(assignment, "status", "fehlt"),
            "reason": getattr(assignment, "reason", ""),
            "field": getattr(assignment, "field", ""),
            "paths": list(candidate.generation_paths or []),
        })
    detail["gemeinsame_kandidaten"] = statuses
    ambiguous = [item for item in statuses if item["status"] == "ambiguous"]
    resolved = [item for item in statuses if item["status"] == "resolved"]
    unresolved = [
        item for item in statuses if item["status"] not in ("ambiguous", "resolved")
    ]
    detail["mehrdeutig_und_gebunden"] = bool(ambiguous and resolved)
    detail["statusverteilung"] = {
        name: len([item for item in statuses if item["status"] == name])
        for name in sorted({item["status"] for item in statuses})
    }
    if ambiguous:
        cause = _ambiguity_cause(ambiguous[0]["reason"])
        detail["begruendung"] = ambiguous[0]["reason"]
        return {"cause": cause, "detail": detail}
    if resolved:
        detail["begruendung"] = "feld_anders_gebunden"
        detail["gebundenes_feld"] = resolved[0]["field"]
        return {"cause": "feld_anders_gebunden", "detail": detail}
    reason = unresolved[0]["reason"] if unresolved else ""
    detail["begruendung"] = _unbound_detail(reason)
    return {"cause": "bindung_ungebunden", "detail": detail}


def _paths_of(candidates: Sequence[Any]) -> List[str]:
    paths = sorted({
        path
        for candidate in candidates
        for path in (candidate.generation_paths or [])
    })
    return paths or ["unbekannt"]


def _run_v4(records: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    documents: Dict[str, Any] = {}
    rows: List[Dict[str, Any]] = []
    cells_by_record: Dict[str, Any] = {}
    conflicts_by_record: Dict[str, Any] = {}
    candidates_total = 0
    for record in records:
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
        assignment_by_id = {item.candidate_id: item for item in repaired}
        cell_by_field = {cell.field: cell for cell in cells}
        for gold in _gold_cells(record):
            field = str(gold.get("field") or "")
            value = float(gold["value"])
            arm, kind = _split_field(field)
            value_candidates = [
                candidate for candidate in merged.candidates
                if _same(candidate.value_normalized, value)
            ]
            key_hits = [
                item for item in repaired
                if item.status == "resolved" and item.field == field
                and _same(item.value, value)
            ]
            chosen = cell_by_field.get(field)
            correct = (
                chosen is not None and chosen.status == "resolved"
                and chosen.value is not None and _same(chosen.value, value)
            )
            row: Dict[str, Any] = {
                "record_id": record_id,
                "document_id": document_id,
                "field": field,
                "arm": arm,
                "statistic": kind,
                "gold_value": value,
                "gold_in_text": bool(
                    str(gold.get("raw") or "") in (document.text or "")
                    or str(gold.get("raw") or "").replace(".", ",") in (document.text or "")
                ),
                "correct": correct,
                "value_candidates_total": len(value_candidates),
                "key_candidates_total": len(key_hits),
                "generation_paths": _paths_of(value_candidates),
            }
            if not correct and not key_hits and value_candidates:
                verdict = first_cause(
                    value_candidates, assignment_by_id, arm, kind,
                )
                row["cause"] = verdict["cause"]
                row["cause_detail"] = verdict["detail"]
            else:
                row["cause"] = ""
                row["cause_detail"] = {}
            rows.append(row)
    return {
        "rows": rows,
        "cells_by_record": cells_by_record,
        "conflicts_by_record": conflicts_by_record,
        "candidates_total": candidates_total,
        "documents": len(documents),
    }


def _system_correct(
    gold: Dict[str, Any],
    cells: Sequence[Dict[str, Any]],
) -> Tuple[bool, bool]:
    """(richtig, Zelle fuer das Feld ausgegeben) unter Feld+Wert-Regel."""
    key = cell_key(gold)
    expected = zahl(gold.get("value"))
    if expected is None:
        return False, False
    emitted = [cell for cell in cells if cell["key"] == key]
    for cell in emitted:
        if _same(cell["value"], expected):
            return True, True
    return False, bool(emitted)


def _prediction_entries(predictions: Dict[str, Dict[str, Any]], record: Dict[str, Any]) -> List[Dict[str, Any]]:
    entries = []
    for index, cell in enumerate(prediction_cells(predictions.get(str(record.get("record_id") or "")))):
        value = zahl(cell.get("value"))
        if value is None:
            continue
        entries.append({
            "i": index,
            "field": str(cell.get("field") or ""),
            "arm": str(cell.get("arm") or ""),
            "value": value,
            "key": cell_key(cell),
        })
    return entries


def _v4_entries(cells: Sequence[Any]) -> List[Dict[str, Any]]:
    entries = []
    for cell in cells:
        if cell.status != "resolved" or cell.value is None:
            continue
        gold_like = {"field": cell.field, "value": cell.value}
        entries.append({
            "field": cell.field,
            "arm": "",
            "value": float(cell.value),
            "key": cell_key(gold_like),
        })
    return entries


def _compare(
    records: Sequence[Dict[str, Any]],
    v2_predictions: Dict[str, Dict[str, Any]],
    v3_predictions: Dict[str, Dict[str, Any]],
    v4_cells: Dict[str, Any],
) -> Dict[str, Any]:
    combos: Counter = Counter()
    per_system = {
        name: {"richtig": 0, "falsche_zelle": 0, "keine_zelle": 0}
        for name in ("v2", "v3", "b6")
    }
    cells_total = 0
    for record in records:
        record_id = str(record.get("record_id") or "")
        entries = {
            "v2": _prediction_entries(v2_predictions, record),
            "v3": _prediction_entries(v3_predictions, record),
            "b6": _v4_entries(v4_cells.get(record_id, [])),
        }
        for gold in _gold_cells(record):
            expected = zahl(gold.get("value"))
            if expected is None:
                continue
            cells_total += 1
            key = cell_key(gold)
            flags = {}
            for name, system_cells in entries.items():
                emitted = [cell for cell in system_cells if cell["key"] == key]
                hit = any(_same(cell["value"], expected) for cell in emitted)
                flags[name] = hit
                if hit:
                    per_system[name]["richtig"] += 1
                elif emitted:
                    per_system[name]["falsche_zelle"] += 1
                else:
                    per_system[name]["keine_zelle"] += 1
            combos[(flags["v2"], flags["v3"], flags["b6"])] += 1
    return {
        "goldzellen": cells_total,
        "je_system": per_system,
        "kombinationen": [
            {"v2": key[0], "v3": key[1], "b6": key[2], "zellen": count}
            for key, count in sorted(combos.items(), key=lambda item: (-item[1], item[0]))
        ],
    }


def _kennzahlen(tp: int, fp: int, fn: int) -> Dict[str, Any]:
    precision = tp / (tp + fp) if (tp + fp) else None
    recall = tp / (tp + fn) if (tp + fn) else None
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision is not None and recall is not None and (precision + recall)
        else None
    )
    return {
        "tp": tp, "fp": fp, "fn": fn,
        "precision": round(precision, 6) if precision is not None else None,
        "recall": round(recall, 6) if recall is not None else None,
        "f1": round(f1, 6) if f1 is not None else None,
    }


def _v4_bilanz(
    records: Sequence[Dict[str, Any]],
    cells_by_record: Dict[str, Any],
) -> Dict[str, Any]:
    """Dieselbe Zellregel wie score_cells: Gold x entschiedene Zelle, Feld+Wert."""
    tp = fn = 0
    fp = 0
    for record in records:
        record_id = str(record.get("record_id") or "")
        resolved = [
            cell for cell in cells_by_record.get(record_id, [])
            if cell.status == "resolved" and cell.value is not None
        ]
        gold = [
            (cell_key(cell), zahl(cell.get("value")))
            for cell in _gold_cells(record)
            if zahl(cell.get("value")) is not None
        ]
        used = [False] * len(resolved)
        for key, expected in gold:
            match = None
            for index, cell in enumerate(resolved):
                if used[index]:
                    continue
                if cell_key({"field": cell.field}) != key:
                    continue
                if _same(float(cell.value), expected):
                    match = index
                    break
            if match is None:
                fn += 1
            else:
                used[match] = True
                tp += 1
        fp += sum(1 for index in range(len(resolved)) if not used[index])
    return _kennzahlen(tp, fp, fn)


def _examples(rows: Sequence[Dict[str, Any]], limit: int = 2) -> List[Dict[str, Any]]:
    grouped: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for row in rows:
        if row.get("cause"):
            grouped[row["cause"]].append(row)
    out: List[Dict[str, Any]] = []
    for cause in CAUSE_ORDER:
        items = sorted(grouped.get(cause, []), key=lambda item: item["record_id"])
        out.extend(items[:limit])
    return out


def _pct(value: Any) -> str:
    if value is None:
        return "—"
    return f"{value * 100:.2f} %".replace(".", ",")


def _num(value: Any) -> str:
    if value is None:
        return "—"
    return f"{value:.4f}".replace(".", ",")


def _markdown(summary: Dict[str, Any]) -> str:
    binding = summary["bindung"]
    comp = summary["vergleich"]
    lines = [
        "# Phase B — Erste Fehlerursache der Bindungsverluste und Systemvergleich",
        "",
        f"Stand: {datetime.now().strftime('%d.%m.%Y')} · Dev-Split: "
        f"{summary['records']} Records, {summary['documents']} Dokumente, "
        f"{summary['gold_cells']} Goldzellen · kein Modellaufruf, kein Netzzugang.",
        "",
        "Gold, Matching, Metrikdefinitionen und Splits nur lesend verwendet. "
        "Quellen: `fehlermatrix.jsonl` des B6g-Laufs, neu berechnete v4-Kette "
        "fuer die Kandidaten- und Zuordnungsfelder, V2-Vorhersagen "
        "`predictions_nachzug_20261122.jsonl`, V3-Antworten "
        "`model_run_dev40b_20261122/answers.jsonl`.",
        "",
        "## 1. Bindungsverluste: genau eine erste Ursache je Goldzelle",
        "",
        "Grundmenge: 819 Goldzellen mit Goldwert im Text, mindestens einem "
        "Wertkandidaten und ohne entschiedenen Kandidaten mit Goldfeld.",
        "Die Ursache wird in Kettenreihenfolge bestimmt; die erste zutreffende "
        "Zeile gilt.",
        "",
        "| Erste Ursache | Zellen | Anteil | Bedeutung |",
        "|---|---:|---:|---|",
    ]
    total = binding["total"]
    for cause in CAUSE_ORDER:
        count = binding["by_cause"].get(cause, 0)
        if not count:
            continue
        lines.append(
            f"| `{cause}` | {count} | {_pct(count / total)} | {CAUSE_LABEL[cause]} |"
        )
    lines += [
        f"| **Summe** | **{total}** | **100,00 %** | |",
        "",
        "Kontrollrechnung: die Summe der Ursachen entspricht der Zahl der "
        "Bindungsverluste; jede Zelle erhaelt genau einen Eintrag.",
        f"{binding['ohne_textbeleg']} weitere Zellen ohne entschiedenen "
        "Goldkandidaten tragen einen Goldwert, der nicht im Text steht; sie "
        "gehoeren zum Quellenverlust und bleiben hier aussen vor.",
        f"In {binding['mehrdeutig_und_gebunden']} Zellen traegt ein Kandidat "
        "Goldarm und Goldstatistik zugleich und ist mehrdeutig, waehrend ein "
        "anderer auf ein anderes Feld gebunden ist. Dort gilt Mehrdeutigkeit "
        "als erste Ursache, weil der Kandidat ohne Entscheidung bleibt.",
        "",
        "### 1.1 Ursache und Erzeugungspfad des Goldwerts",
        "",
        "| Erste Ursache | Tabelle | Prosa | Endpunkt | gemischt |",
        "|---|---:|---:|---:|---:|",
    ]
    for cause in CAUSE_ORDER:
        row = binding["by_cause_path"].get(cause)
        if not row:
            continue
        lines.append(
            f"| `{cause}` | {row.get('table', 0)} | {row.get('prose', 0)} | "
            f"{row.get('endpoint', 0)} | {row.get('mixed', 0)} |"
        )
    lines += [
        "",
        "### 1.2 Ursache und Feld",
        "",
        "| Feld | Zellen | haeufigste erste Ursache |",
        "|---|---:|---|",
    ]
    for field, row in sorted(binding["by_field"].items(), key=lambda item: -item[1]["total"]):
        top = sorted(row["causes"].items(), key=lambda item: -item[1])[:2]
        top_text = ", ".join(f"`{name}` {count}" for name, count in top)
        lines.append(f"| `{field}` | {row['total']} | {top_text} |")
    lines += [
        "",
        "### 1.3 Beispiele",
        "",
        "| Record | Feld | Gold | Ursache | Begruendung |",
        "|---|---|---:|---|---|",
    ]
    for row in summary["beispiele"]:
        detail = row.get("cause_detail") or {}
        lines.append(
            f"| `{row['record_id']}` | `{row['field']}` | {row['gold_value']} | "
            f"`{row['cause']}` | {detail.get('begruendung', '')} |"
        )
    lines += [
        "",
        "## 2. Systemvergleich auf identischen Records",
        "",
        f"Schnittmenge: {comp['records']} Records, fuer die V2-Vorhersage, "
        f"V3-Antwort und B6-Zellen vorliegen; {comp['goldzellen']} Goldzellen. "
        "Alle drei Systeme werden mit derselben Regel gemessen: eine Zelle "
        "trifft, wenn Feld (inklusive Arm) und Wert innerhalb 1e-6 "
        "uebereinstimmen.",
        "",
        "| System | TP | FP | FN | Precision | Recall | F1 |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for name, label in (("v2", "V2 (699-Nachzug)"), ("v3", "V3 (Antwort dev40b, Prüfungen an)"), ("b6", "B6 (v4, Konfliktauflösung)")):
        row = comp["kennzahlen"][name]
        lines.append(
            f"| {label} | {row['tp']} | {row['fp']} | {row['fn']} | "
            f"{_num(row['precision'])} | {_num(row['recall'])} | {_num(row['f1'])} |"
        )
    lines += [
        "",
        "Hinweis: V2 und V3 geben Zellen aus dem Modellpfad aus, B6 nur "
        "entschiedene Zellen der v4-Kette. Die Zellregel ist identisch, die "
        "Zahl der ausgegebenen Zellen unterscheidet sich stark.",
        "",
        "### 2.1 Wo jede Zelle landet",
        "",
        "| System | richtig | falsche Zelle | keine Zelle |",
        "|---|---:|---:|---:|",
    ]
    for name, label in (("v2", "V2"), ("v3", "V3"), ("b6", "B6")):
        row = comp["je_system"][name]
        lines.append(
            f"| {label} | {row['richtig']} | {row['falsche_zelle']} | {row['keine_zelle']} |"
        )
    lines += [
        "",
        "### 2.2 Kreuztabelle je Goldzelle",
        "",
        "| V2 | V3 | B6 | Zellen |",
        "|---|---|---|---:|",
    ]
    for item in comp["kombinationen"]:
        mark = lambda flag: "richtig" if flag else "falsch"  # noqa: E731
        lines.append(
            f"| {mark(item['v2'])} | {mark(item['v3'])} | {mark(item['b6'])} | {item['zellen']} |"
        )
    lines += [
        "",
        "## 3. Bindungsverluste im Vergleichsset",
        "",
        f"Im {comp['records']}-Record-Set liegen {comp['bindung_im_set']} "
        "Bindungsverluste der v4-Kette. Ihre erste Ursache und das Abschneiden "
        "der beiden Modellpfade:",
        "",
        "| Erste Ursache | Zellen | V2 richtig | V3 richtig |",
        "|---|---:|---:|---:|",
    ]
    for cause in CAUSE_ORDER:
        row = comp["bindung_im_set_je_ursache"].get(cause)
        if not row:
            continue
        lines.append(
            f"| `{cause}` | {row['zellen']} | {row['v2_richtig']} | {row['v3_richtig']} |"
        )
    lines += [
        "",
        "## 4. Grenzen",
        "",
        "- Die Ursachenzuordnung nutzt ausschliesslich vorhandene Diagnosefelder. "
        "Sie sagt, an welcher Stelle die Kette zuerst scheitert, nicht warum "
        "der Parser oder die Regel dort scheitert.",
        "- Der Systemvergleich umfasst nur die 40 Dev-Records mit "
        "V3-Antworten; er ist keine Holdout-Messung und nicht repraesentativ "
        "fuer die 379 Dev-Records.",
        "- V2 und V3 stammen aus Modelllaeufen, B6 ist eine regelbasierte "
        "Kette ohne Modellpfad. Der Vergleich misst Systeme, nicht Regeln.",
        "- Keine Regel, kein Gold, kein Split und keine Metrik wurde geaendert.",
        "",
        "## 5. Reproduktion",
        "",
        "```bash",
        "PYTHONIOENCODING=utf-8 .venv/bin/python scripts/v4_phaseB_erstursache_vergleich.py",
        "```",
        "",
        "Artefakte: `erstursachen.jsonl` (eine Zeile je Goldzelle), "
        "`zusammenfassung.json`, `bericht.md`.",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    assert_holdout_clearance("dev", False)
    records = load_jsonl(RECORDS)
    chosen = _select(records, "dev", None)
    if not chosen:
        raise SystemExit("keine Dev-Records")

    v4 = _run_v4(chosen)
    rows = v4["rows"]
    binding_rows = [row for row in rows if row["cause"] and row["gold_in_text"]]
    without_text = [row for row in rows if row["cause"] and not row["gold_in_text"]]
    by_cause = Counter(row["cause"] for row in binding_rows)
    by_cause_path: Dict[str, Counter] = defaultdict(Counter)
    by_field: Dict[str, Dict[str, Any]] = defaultdict(lambda: {"total": 0, "causes": Counter()})
    for row in binding_rows:
        paths = row["generation_paths"]
        bucket = paths[0] if len(paths) == 1 else ("mixed" if len(paths) > 1 else "unbekannt")
        by_cause_path[row["cause"]][bucket] += 1
        by_field[row["field"]]["total"] += 1
        by_field[row["field"]]["causes"][row["cause"]] += 1

    v2_rows = load_jsonl(V2_PREDICTIONS)
    v2_predictions = merge_predictions(v2_rows)
    answers = load_answers(V3_ANSWERS)
    common = [
        record for record in chosen
        if str(record.get("record_id") or "") in v2_predictions
        and str(record.get("record_id") or "") in answers
        and answers[str(record.get("record_id") or "")].get("answer") is not None
    ]
    extractor = ReplayCandidateExtractor({
        record_id: row.get("answer") for record_id, row in answers.items()
        if row.get("answer") is not None
    })
    v3_results = run_pipeline(
        common, repo_root=".", extractor=extractor,
        endpoint_check=True, arm_check=True, percent_check=True, baseline_check=True,
    )
    v3_predictions = predictions_from_results(v3_results)
    metrics_v2 = score_cells(common, v2_predictions)
    metrics_v3 = score_cells(common, v3_predictions)

    common_ids = {str(record.get("record_id") or "") for record in common}
    common_cells = {key: value for key, value in v4["cells_by_record"].items() if key in common_ids}
    comparison = _compare(common, v2_predictions, v3_predictions, common_cells)

    b6 = _v4_bilanz(common, common_cells)
    kennzahlen = {
        "v2": metrics_v2["end_to_end"],
        "v3": metrics_v3["end_to_end"],
        "b6": b6,
    }

    binding_in_set = [row for row in binding_rows if row["record_id"] in common_ids]
    fate: Dict[str, Dict[str, int]] = defaultdict(lambda: {"zellen": 0, "v2_richtig": 0, "v3_richtig": 0})
    for row in binding_in_set:
        entry = fate[row["cause"]]
        entry["zellen"] += 1
        record = next(
            (item for item in common if str(item.get("record_id") or "") == row["record_id"]),
            None,
        )
        if record is None:
            continue
        gold = {
            "field": row["field"], "value": row["gold_value"],
        }
        key = cell_key(gold)
        for name, predictions in (("v2", v2_predictions), ("v3", v3_predictions)):
            hit = any(
                cell["key"] == key and _same(cell["value"], row["gold_value"])
                for cell in _prediction_entries(predictions, record)
            )
            if hit:
                entry[f"{name}_richtig"] += 1

    summary = {
        "generated": datetime.now().isoformat(timespec="seconds"),
        "records": len(chosen),
        "documents": v4["documents"],
        "gold_cells": len(rows),
        "candidates_total": v4["candidates_total"],
        "bindung": {
            "total": len(binding_rows),
            "by_cause": {cause: by_cause.get(cause, 0) for cause in CAUSE_ORDER if by_cause.get(cause)},
            "by_cause_path": {
                cause: {
                    bucket: by_cause_path[cause].get(bucket, 0)
                    for bucket in ("table", "prose", "endpoint", "mixed", "unbekannt")
                }
                for cause in CAUSE_ORDER if cause in by_cause_path
            },
            "by_field": {
                field: {"total": data["total"], "causes": dict(data["causes"])}
                for field, data in sorted(by_field.items())
            },
            "ohne_textbeleg": len(without_text),
            "mehrdeutig_und_gebunden": sum(
                1 for row in binding_rows
                if (row.get("cause_detail") or {}).get("mehrdeutig_und_gebunden")
            ),
        },
        "vergleich": {
            "records": len(common),
            "goldzellen": comparison["goldzellen"],
            "kennzahlen": kennzahlen,
            "je_system": comparison["je_system"],
            "kombinationen": comparison["kombinationen"],
            "bindung_im_set": len(binding_in_set),
            "bindung_im_set_je_ursache": {
                cause: dict(entry) for cause, entry in fate.items()
            },
            "vorhersagezellen": {
                "v2": metrics_v2["vorhersagezellen"],
                "v3": metrics_v3["vorhersagezellen"],
                "b6": sum(
                    1 for value in common_cells.values()
                    for cell in value if cell.status == "resolved" and cell.value is not None
                ),
            },
        },
        "beispiele": _examples(binding_rows),
        "causes": [{"name": name, "label": label} for name, label in CAUSES],
    }

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with (OUT_DIR / "erstursachen.jsonl").open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    (OUT_DIR / "zusammenfassung.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8",
    )
    (OUT_DIR / "bericht.md").write_text(_markdown(summary), encoding="utf-8")

    print(json.dumps({
        "bindung": summary["bindung"]["total"],
        "by_cause": summary["bindung"]["by_cause"],
        "vergleich_records": len(common),
        "goldzellen": comparison["goldzellen"],
        "kennzahlen": kennzahlen,
        "bindung_im_set": len(binding_in_set),
        "vorhersagezellen": summary["vergleich"]["vorhersagezellen"],
    }, ensure_ascii=False, indent=2))
    print(f"geschrieben: {OUT_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
