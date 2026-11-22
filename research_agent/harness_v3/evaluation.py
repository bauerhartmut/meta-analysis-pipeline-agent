"""Stufe 11: Benchmark und Evaluation (Auftrag §16, §18).

Die Zellmetriken sind ein **Port** von ``metriken_20261121`` (Stand 21.11.2026)
und werden nicht neu definiert:

* Schluessel ist ``(field, arm)``, Toleranz ``1e-6``, jede Vorhersagezelle
  wird hoechstens einmal verbraucht.
* Ein Record ohne numerisches Gold ist nicht bewertbar; seine
  Vorhersagezellen zaehlen nicht als FP.
* **End-to-End** bewertet alle Records, **Conditional** nur die mit
  mindestens einer Vorhersagezelle. Fuer Varianten bleibt die
  Conditional-Grundmenge die des ungefilterten Laufs — sonst wuerde ein
  Filter die Kennzahl durch Auswahl statt durch Genauigkeit heben.

``selftest`` prueft die veroeffentlichte v2-Bilanz (2 027 / 511 / 746 bzw.
FN 630 conditional) **vor** jeder Messung und bricht bei Abweichung ab.

Varianten (Auftrag §16):

    A  v2 unveraendert                         (offline messbar)
    B  v2 + harter Konsistenzfilter            (offline messbar)
    C  Retrieval + Evidence Objects            (braucht Lauf)
    D  C + Semantic Validation                 (braucht Lauf)
    E  vollstaendiger v3-Harness               (braucht Lauf)

Eine Variante, die einen Modellaufruf braucht, wird als ``requires_run``
ausgewiesen — mit Begruendung und ohne erfundene Zahl.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple

from .errors import Observation, learning_report
from .evidence_index import EvidenceIndex
from .rules import RULES, RuleSet, apply_rules, validate_candidates
from .schema import Candidate, CandidateState, VerificationOutcome

TOLERANCE = 1e-6
SCOPES = ("end_to_end", "conditional")
MODE_FIELD_ARM = "field_arm"
MODE_FIELD = "field"

# Veröffentlichte v2-Bilanz (gesamtbilanz_v2_20261121.json,
# konsistenzfilter_20261121.md). Der Selbsttest bindet jede Messung daran.
V2_EXPECTED = {
    "end_to_end": {"tp": 2027, "fp": 511, "fn": 746},
    "conditional": {"tp": 2027, "fp": 511, "fn": 630},
}


def zahl(value: Any) -> Optional[float]:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip().replace(",", ".")
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def arm_of(cell: Dict[str, Any]) -> str:
    arm = str(cell.get("arm") or "").strip().lower()
    if arm:
        return arm
    field_name = str(cell.get("field") or "")
    if field_name.startswith("intervention"):
        return "intervention"
    if field_name.startswith("comparator"):
        return "comparator"
    return ""


def cell_key(cell: Dict[str, Any], mode: str = MODE_FIELD_ARM) -> Tuple[str, ...]:
    field_name = str(cell.get("field") or "")
    if mode == MODE_FIELD:
        return (field_name,)
    if mode != MODE_FIELD_ARM:
        raise ValueError(f"unbekannter Modus {mode!r}")
    return (field_name, arm_of(cell))


def gold_cells(record: Dict[str, Any]) -> List[Dict[str, Any]]:
    return list(((record.get("gold") or {}).get("cells")) or [])


def prediction_cells(row: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
    if not row:
        return []
    predicted = (row.get("predicted") or {}).get("cells")
    if predicted is None:
        predicted = row.get("rows")
    return list(predicted or [])


def merge_predictions(rows: Iterable[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    """Je Record die letzte Zeile mit Zellen, sonst die erste Zeile.

    Dieselbe Regel wie ``index_zusammengefuehrt`` in ``fp_zerlegung_20261121``.
    """
    grouped: Dict[str, List[Dict[str, Any]]] = {}
    for row in rows:
        record_id = str(row.get("record_id") or "")
        if record_id:
            grouped.setdefault(record_id, []).append(row)
    out: Dict[str, Dict[str, Any]] = {}
    for record_id, series in grouped.items():
        with_cells = [row for row in series if prediction_cells(row)]
        out[record_id] = with_cells[-1] if with_cells else series[0]
    return out


def load_jsonl(path: Path | str) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def kennzahlen(tp: int, fp: int, fn: int) -> Dict[str, Any]:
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


def status_cells(record: Dict[str, Any], row: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Vorhersagezellen mit Status ``tp``/``fp`` (Goldreihenfolge, erster Treffer)."""
    gold = [
        (cell_key(cell), zahl(cell.get("value")))
        for cell in gold_cells(record)
        if zahl(cell.get("value")) is not None
    ]
    cells: List[Dict[str, Any]] = []
    for index, cell in enumerate(prediction_cells(row)):
        value = zahl(cell.get("value"))
        if value is None:
            continue
        cells.append({
            "i": index,
            "field": str(cell.get("field") or ""),
            "arm": arm_of(cell),
            "value": value,
            "raw": str(cell.get("raw") or cell.get("value")),
            "timepoint": str(cell.get("timepoint") or ""),
            "key": cell_key(cell),
            "status": "fp",
        })
    for key, expected in gold:
        for entry in cells:
            if entry["status"] == "fp" and entry["key"] == key and abs(entry["value"] - expected) <= TOLERANCE:
                entry["status"] = "tp"
                break
    return cells


def bilanz(record: Dict[str, Any], cells: Sequence[Dict[str, Any]]) -> Tuple[int, int]:
    gold = [
        (cell_key(cell), zahl(cell.get("value")))
        for cell in gold_cells(record)
        if zahl(cell.get("value")) is not None
    ]
    used = [False] * len(cells)
    tp = 0
    for key, expected in gold:
        for index, entry in enumerate(cells):
            if used[index] or entry["key"] != key:
                continue
            if abs(entry["value"] - expected) <= TOLERANCE:
                used[index] = True
                tp += 1
                break
    return tp, sum(1 for i in range(len(cells)) if not used[i])


def score_cells(
    records: Sequence[Dict[str, Any]],
    predictions: Dict[str, Dict[str, Any]],
    *,
    keep: Optional[Callable[[str, Dict[str, Any]], bool]] = None,
    reference_predictions: Optional[Dict[str, Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """E2E und Conditional in einem Durchgang.

    ``keep(record_id, cell)`` filtert Zellen (Variante B); die
    Conditional-Grundmenge kommt aus ``reference_predictions`` (unfilteriert).
    """
    e2e = {"tp": 0, "fp": 0, "fn": 0}
    cond = {"tp": 0, "fp": 0, "fn": 0}
    reference = reference_predictions if reference_predictions is not None else predictions
    fn_without_prediction = 0
    predicted_total = 0
    gold_total = 0
    cells_without_gold = 0
    conditional_records = 0

    for record in records:
        record_id = str(record.get("record_id") or "")
        row = predictions.get(record_id)
        cells = status_cells(record, row)
        gold = [c for c in gold_cells(record) if zahl(c.get("value")) is not None]
        if not gold:
            cells_without_gold += len(cells)
            continue
        gold_total += len(gold)
        predicted_total += len(cells)
        kept = [c for c in cells if keep is None or keep(record_id, c)]
        tp, fp = bilanz(record, kept)
        fn = len(gold) - tp
        e2e["tp"] += tp
        e2e["fp"] += fp
        e2e["fn"] += fn
        if not cells:
            fn_without_prediction += len(gold)
        has_reference = bool(prediction_cells(reference.get(record_id)))
        if has_reference:
            conditional_records += 1
            cond["tp"] += tp
            cond["fp"] += fp
            cond["fn"] += fn

    result = {
        "end_to_end": kennzahlen(**e2e),
        "conditional": kennzahlen(**cond),
        "goldzellen": gold_total,
        "vorhersagezellen": predicted_total,
        "zellen_ohne_gold": cells_without_gold,
        "fn_ohne_vorhersage": fn_without_prediction,
        "records_bewertet": conditional_records,
        "records": len(records),
    }
    result["coverage"] = coverage(result)
    return result


def coverage(metrics: Dict[str, Any]) -> Dict[str, Any]:
    records = metrics.get("records") or 0
    gold_total = metrics.get("goldzellen") or 0
    predicted = metrics.get("vorhersagezellen") or 0
    return {
        "record_coverage": round((metrics.get("records_bewertet") or 0) / records, 6) if records else None,
        "cell_coverage": round(predicted / gold_total, 6) if gold_total else None,
        "cell_recall": metrics["end_to_end"].get("recall"),
    }


# --------------------------------------------------------------------- Varianten
@dataclass(frozen=True)
class Variant:
    name: str
    description: str
    mode: str = "cells"          # "cells" = offline messbar, "requires_run" = braucht Lauf
    rule_ids: Tuple[str, ...] = ()
    components: Tuple[str, ...] = ()
    requires: str = ""


VARIANTS: Dict[str, Variant] = {
    "A": Variant("A", "Original v2 (unveraendert)", mode="cells"),
    "B": Variant(
        "B", "v2 + harter Konsistenzfilter (v3-Regeln, goldfrei)", mode="cells",
        # Nur Regeln, die im Sweep ausschliesslich FP getroffen haben:
        # Ereignisse > Gruppe und IQR als SD. H3-NEG-003 bleibt draussen,
        # weil sie ohne Feldkontext auch korrekte Change-Werte traefe.
        rule_ids=("H3-EVT-001", "H3-SD-002"),
        components=("rules",),
        requires="keine",
    ),
    "C": Variant(
        "C", "Retrieval + Evidence Objects", mode="requires_run",
        components=("retrieval", "evidence_index", "candidates"),
        requires="Modellaufruf je Record fuer die Kandidatenextraktion",
    ),
    "D": Variant(
        "D", "C + Semantic Validation", mode="requires_run",
        components=("retrieval", "evidence_index", "candidates", "semantic"),
        requires="Modellaufruf je Record; Semantik laeuft deterministisch mit",
    ),
    "E": Variant(
        "E", "vollstaendiger v3-Harness", mode="requires_run",
        components=("retrieval", "evidence_index", "candidates", "verification",
                    "semantic", "rules", "conflicts", "graph"),
        requires="Modellaufruf je Record plus Verifikationslauf",
    ),
}


def candidates_from_prediction(record: Dict[str, Any],
                               row: Optional[Dict[str, Any]]) -> List[Candidate]:
    """Adapter: v2-Vorhersagezellen als v3-Kandidaten (ohne Evidence-IDs).

    Bewusst verlustfrei: keine Belegstelle, keine Statistik, kein Zeitpunkt
    je Zelle. Genau das ist der Grund, warum die harten Regeln der Variante B
    nachrechnen koennen, die Belegpruefung aber nicht.
    """
    record_id = str(record.get("record_id") or "")
    out: List[Candidate] = []
    for index, cell in enumerate(prediction_cells(row)):
        value = zahl(cell.get("value"))
        if value is None:
            continue
        field_name = str(cell.get("field") or "")
        arm = arm_of(cell)
        out.append(
            Candidate(
                candidate_id=f"{record_id}:{field_name}:{arm}:{index:03d}",
                document_id=str((record.get("document") or {}).get("id") or ""),
                record_id=record_id,
                raw_value=str(cell.get("raw") or cell.get("value")),
                value=value,
                field=field_name,
                arm=arm,
                timepoint=str(cell.get("timepoint") or ""),
                state=CandidateState.FOUND,
                evidence_ids=[],
                note="v2_prediction_ohne_beleg",
            )
        )
    return out


def _variant_b_index(record: Dict[str, Any], repo_root: Path | str, cache: Dict[str, str]) -> EvidenceIndex:
    document_id = str((record.get("document") or {}).get("id") or "")
    if document_id not in cache:
        path = Path(repo_root) / str((record.get("document") or {}).get("path") or "")
        try:
            cache[document_id] = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            cache[document_id] = ""
    return EvidenceIndex(document_id=document_id, text=cache[document_id])


def filter_report(
    records: Sequence[Dict[str, Any]],
    predictions: Dict[str, Dict[str, Any]],
    rule_set: RuleSet,
    repo_root: Path | str = ".",
) -> Dict[str, Any]:
    """Treffer des Regelwerks nach Zellstatus (wie ``konsistenzfilter`` §3).

    Zeigt, ob ein Filter nur FP trifft oder auch TP kostet — die einzige
    Frage, die ueber eine Produktivschaltung entscheidet.
    """
    hits = {"tp": 0, "fp": 0}
    per_rule: Dict[str, Dict[str, int]] = {}
    cells: List[Dict[str, Any]] = []
    text_cache: Dict[str, str] = {}
    for record in records:
        record_id = str(record.get("record_id") or "")
        row = predictions.get(record_id)
        status = status_cells(record, row)
        if not status:
            continue
        candidates = candidates_from_prediction(record, row)
        index = _variant_b_index(record, repo_root, text_cache)
        findings = validate_candidates(candidates, index, rule_set)
        blocked = apply_rules(findings, rule_set)
        status_by_candidate = {c["field"] + ":" + c["arm"]: c for c in status}
        for finding in findings:
            if finding.candidate_id not in blocked:
                continue
            key = _key_from_candidate_id(finding.candidate_id)
            entry = status_by_candidate.get(key)
            state = entry["status"] if entry else "unbekannt"
            hits[state] = hits.get(state, 0) + 1
            bucket = per_rule.setdefault(finding.rule_id, {"tp": 0, "fp": 0})
            bucket[state] = bucket.get(state, 0) + 1
            cells.append({
                "record_id": record_id,
                "rule": finding.rule_id,
                "status": state,
                "message": finding.message,
                "field": entry["field"] if entry else "",
                "arm": entry["arm"] if entry else "",
                "value": entry["value"] if entry else None,
            })
    return {
        "rule_set": sorted(rule_set.enabled),
        "hits": hits,
        "per_rule": per_rule,
        "cells": cells,
    }


def _key_from_candidate_id(candidate_id: str) -> str:
    parts = candidate_id.split(":")
    if len(parts) >= 3:
        return f"{parts[-3]}:{parts[-2]}"
    return candidate_id


def measure_rule_set(
    records: Sequence[Dict[str, Any]],
    predictions: Dict[str, Dict[str, Any]],
    rule_set: RuleSet,
    repo_root: Path | str = ".",
) -> Dict[str, Any]:
    """Filter anwenden und Zellbilanz messen — die gemeinsame Messfunktion.

    ``filter_report`` zeigt Treffer nach Status (TP/FP), ``metrics`` die
    Bilanz nach dem Filter. Ein Filter, der TP trifft, ist damit sichtbar,
    bevor er produktiv geschaltet wird.
    """
    report = filter_report(records, predictions, rule_set, repo_root=repo_root)
    blocked = {(cell["record_id"], cell["field"], cell["arm"]) for cell in report["cells"]}
    keep = lambda record_id, cell: (record_id, cell["field"], cell["arm"]) not in blocked  # noqa: E731
    metrics = score_cells(records, predictions, keep=keep)
    return {
        "rule_set": sorted(rule_set.enabled),
        "filter": {key: value for key, value in report.items() if key != "cells"},
        "metrics": metrics,
    }


def rule_sweep(
    records: Sequence[Dict[str, Any]],
    predictions: Dict[str, Dict[str, Any]],
    *,
    repo_root: Path | str = ".",
) -> List[Dict[str, Any]]:
    """Jede Regel einzeln und die harte Kombination messen (Auftrag §11)."""
    baseline = score_cells(records, predictions)
    base_f1 = baseline["end_to_end"]["f1"]
    candidates: List[Tuple[str, RuleSet]] = [
        (rule_id, RuleSet.only(rule_id)) for rule_id in sorted(RULES)
    ]
    candidates.append(("H3-EVT-001+H3-SD-002",
                       RuleSet.only("H3-EVT-001", "H3-SD-002")))
    rows: List[Dict[str, Any]] = []
    for label, rule_set in candidates:
        measured = measure_rule_set(records, predictions, rule_set, repo_root=repo_root)
        block = measured["metrics"]["end_to_end"]
        f1 = block["f1"]
        rows.append({
            "rule": label,
            "hits_tp": measured["filter"]["hits"].get("tp", 0),
            "hits_fp": measured["filter"]["hits"].get("fp", 0),
            "tp": block["tp"], "fp": block["fp"], "fn": block["fn"],
            "f1": f1,
            # Keine Zelle mehr uebrig -> F1 nicht definiert; fuer den Vergleich
            # wird 0 eingesetzt und das im Bericht benannt.
            "delta_f1": round((f1 if f1 is not None else 0.0) - base_f1, 6),
        })
    return rows


def run_variant(
    name: str,
    records: Sequence[Dict[str, Any]],
    predictions: Dict[str, Dict[str, Any]],
    *,
    repo_root: Path | str = ".",
) -> Dict[str, Any]:
    """Eine Variante messen oder ausweisen, dass sie einen Lauf braucht."""
    variant = VARIANTS.get(name.upper())
    if variant is None:
        raise ValueError(f"unbekannte Variante {name!r}; erlaubt: {sorted(VARIANTS)}")
    if variant.mode == "requires_run":
        return {
            "variant": variant.name,
            "description": variant.description,
            "status": "requires_run",
            "components": list(variant.components),
            "requires": variant.requires,
            "note": (
                "Nicht offline messbar: ohne Modellaufruf gibt es keine "
                "Evidenzobjekte. Es wird keine Zahl geschaetzt."
            ),
        }

    if not variant.rule_ids:
        return {
            "variant": variant.name,
            "description": variant.description,
            "status": "measured",
            "rules": [],
            "metrics": score_cells(records, predictions),
        }

    measured = measure_rule_set(
        records, predictions, RuleSet.only(*variant.rule_ids), repo_root=repo_root
    )
    return {
        "variant": variant.name,
        "description": variant.description,
        "status": "measured",
        "rules": list(variant.rule_ids),
        "metrics": measured["metrics"],
        "filter": measured["filter"],
    }


def comparison_table(results: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for result in results:
        if result.get("status") != "measured":
            continue
        metrics = result["metrics"]
        for scope in SCOPES:
            block = metrics[scope]
            rows.append({
                "variant": result["variant"],
                "scope": scope,
                "tp": block["tp"], "fp": block["fp"], "fn": block["fn"],
                "precision": block["precision"], "recall": block["recall"],
                "f1": block["f1"],
            })
    return rows


# ------------------------------------------------------------ Zusatzmetriken §16
def evidence_metrics(
    records: Sequence[Dict[str, Any]], predictions: Dict[str, Dict[str, Any]]
) -> Dict[str, Any]:
    """Anteil Zellen mit Beleg, verifiziert, strittig — aus den Rohzeilen.

    v2 traegt **keine** Evidence-IDs; der Wert ist deshalb 0 und die
    verifizierten/strittigen Anteile sind ``None`` (nicht erhoben), nicht 1,0.
    """
    cells = 0
    with_evidence = 0
    verified = 0
    disputed = 0
    for record in records:
        row = predictions.get(str(record.get("record_id") or ""))
        for cell in prediction_cells(row):
            if zahl(cell.get("value")) is None:
                continue
            cells += 1
            if cell.get("evidence_ids"):
                with_evidence += 1
            if cell.get("verification") == VerificationOutcome.VERIFIED.value:
                verified += 1
            if cell.get("verification") == VerificationOutcome.DISPUTED.value:
                disputed += 1
    return {
        "cells": cells,
        "evidence_coverage": round(with_evidence / cells, 6) if cells else None,
        "verified_share": round(verified / cells, 6) if cells and with_evidence else None,
        "disputed_share": round(disputed / cells, 6) if cells and with_evidence else None,
        "reason": "" if with_evidence else "v2_zeilen_tragen_keine_evidence_ids",
    }


def cost_metrics(predictions: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    """Tokens und Laufzeit je Record sowie je korrekt extrahierter Zelle."""
    records = [r for r in predictions.values() if r]
    tokens = sum(int(r.get("completion_tokens") or 0) for r in records)
    seconds = sum(float(r.get("elapsed_s") or 0.0) for r in records)
    return {
        "records": len(records),
        "completion_tokens": tokens,
        "tokens_per_record": round(tokens / len(records), 1) if records else None,
        "seconds": round(seconds, 1),
        "seconds_per_record": round(seconds / len(records), 2) if records else None,
        "note": "nur Antwort-Tokens der Rohzeilen; Prompt-Tokens erfasst der Lauf nicht je Zeile",
    }


def attribute_accuracy(
    records: Sequence[Dict[str, Any]], predictions: Dict[str, Dict[str, Any]]
) -> Dict[str, Any]:
    """Treffer je Merkmal, soweit die Rohdaten es tragen.

    ``field``/``arm``: unter allen Vorhersagezellen, deren Zahl als Goldwert
    im selben Record vorkommt, der Anteil mit richtigem Feld bzw. Arm.
    ``timepoint``/``statistic``/``unit``: v2 erhebt sie nicht je Zelle ->
    ``None`` mit Begruendung (keine erfundene Genauigkeit).
    """
    field_hits = field_total = 0
    arm_hits = arm_total = 0
    for record in records:
        row = predictions.get(str(record.get("record_id") or ""))
        gold = gold_cells(record)
        gold_values = {round(v, 6) for v in (zahl(c.get("value")) for c in gold) if v is not None}
        for cell in prediction_cells(row):
            value = zahl(cell.get("value"))
            if value is None or round(value, 6) not in gold_values:
                continue
            field_total += 1
            if any(
                zahl(c.get("value")) is not None
                and abs(zahl(c.get("value")) - value) <= TOLERANCE
                and str(c.get("field")) == str(cell.get("field"))
                for c in gold
            ):
                field_hits += 1
            arm_total += 1
            if any(
                zahl(c.get("value")) is not None
                and abs(zahl(c.get("value")) - value) <= TOLERANCE
                and arm_of(c) == arm_of(cell)
                for c in gold
            ):
                arm_hits += 1
    return {
        "field_accuracy": round(field_hits / field_total, 6) if field_total else None,
        "arm_accuracy": round(arm_hits / arm_total, 6) if arm_total else None,
        "timepoint_accuracy": None,
        "statistic_accuracy": None,
        "unit_accuracy": None,
        "note": "Zeitpunkt/Statistik/Einheit sind in den v2-Zeilen nicht je Zelle erfasst",
    }


def error_profile(
    records: Sequence[Dict[str, Any]], predictions: Dict[str, Dict[str, Any]],
    repo_root: Path | str = ".",
) -> Dict[str, Any]:
    """FP nach Fehlerklasse (Auftrag §15), mit dokumentierter Prioritaetskette."""
    cache: Dict[str, str] = {}
    observations: List[Observation] = []
    for record in records:
        record_id = str(record.get("record_id") or "")
        row = predictions.get(record_id)
        status = status_cells(record, row)
        fps = [c for c in status if c["status"] == "fp"]
        if not fps:
            continue
        gold = gold_cells(record)
        gold_by_key = {
            (str(c.get("field")), arm_of(c)): zahl(c.get("value")) for c in gold
        }
        gold_by_field = {str(c.get("field")): zahl(c.get("value")) for c in gold}
        document_id = str((record.get("document") or {}).get("id") or "")
        if document_id not in cache:
            path = Path(repo_root) / str((record.get("document") or {}).get("path") or "")
            try:
                cache[document_id] = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                cache[document_id] = ""
        doc_text = cache[document_id]
        for cell in fps:
            other_arm = "comparator" if cell["arm"] == "intervention" else "intervention"
            value = cell["value"]
            observations.append(
                Observation(
                    record_id=record_id,
                    field=cell["field"],
                    arm=cell["arm"],
                    value=value,
                    expected=gold_by_key.get((cell["field"], cell["arm"])),
                    key_in_gold=(cell["field"], cell["arm"]) in gold_by_key,
                    duplicate_key=_is_duplicate(fps, cell),
                    has_evidence=bool(cell.get("evidence_ids")),
                    in_document=_in_text(doc_text, value),
                    other_arm_value=gold_by_key.get((f"{other_arm}_{cell['field'].rsplit('_', 1)[-1]}", other_arm)),
                    other_field_value=gold_by_field.get(cell["field"].replace(cell["arm"], other_arm)),
                    scale_hint=100.0 if abs(value) <= 100 else None,
                )
            )
    report = learning_report(observations)
    report["fp_total"] = len(observations)
    # Zweite Sicht: die Belegpruefung ausblenden. In v2 traegt keine Zelle eine
    # Evidence-ID; ohne diese Sicht waeren alle FP "fehlende_evidenz" und die
    # eigentliche Fehlzuordnung unsichtbar.
    report["ohne_evidenzpruefung"] = learning_report(observations, check_evidence=False)["clusters"]
    return report


def _is_duplicate(fps: Sequence[Dict[str, Any]], cell: Dict[str, Any]) -> bool:
    seen = 0
    for other in fps:
        if other["key"] == cell["key"]:
            seen += 1
        if other is cell:
            break
    return seen > 1


def _in_text(text: str, value: float) -> bool:
    if not text:
        return False
    forms = {f"{value:g}", f"{value:.1f}", f"{value:.2f}", f"{value:.3f}"}
    for form in forms | {form.replace(".", ",") for form in forms}:
        if form in text:
            return True
    return False


def aggregate_metrics(
    records: Sequence[Dict[str, Any]],
    predictions: Dict[str, Dict[str, Any]],
    *,
    repo_root: Path | str = ".",
    variants: Sequence[str] = ("A", "B"),
) -> Dict[str, Any]:
    """Der vollstaendige §16-Block: Varianten, Coverage, Evidenz, Kosten, Fehler."""
    results = [run_variant(name, records, predictions, repo_root=repo_root) for name in variants]
    return {
        "variants": results,
        "table": comparison_table(results),
        "evidence": evidence_metrics(records, predictions),
        "cost": cost_metrics(predictions),
        "attributes": attribute_accuracy(records, predictions),
        "errors": error_profile(records, predictions, repo_root=repo_root),
    }


# ------------------------------------------------------------ Selbsttest (v2-Stand)
class SelftestFailure(AssertionError):
    pass


def selftest(
    records: Sequence[Dict[str, Any]], predictions: Dict[str, Dict[str, Any]]
) -> Dict[str, Any]:
    """Prueft die v2-Bilanz. Bricht ab, wenn die Datenbasis nicht mehr stimmt."""
    metrics = score_cells(records, predictions)
    problems: List[str] = []
    for scope, expected in V2_EXPECTED.items():
        block = metrics[scope]
        actual = (block["tp"], block["fp"], block["fn"])
        want = (expected["tp"], expected["fp"], expected["fn"])
        if actual != want:
            problems.append(f"{scope}: ist {actual}, erwartet {want}")
    if problems:
        raise SelftestFailure(
            "Selbsttest fehlgeschlagen — Messung auf falscher Datenbasis: "
            + "; ".join(problems)
        )
    return {"ok": True, "metrics": metrics, "expected": V2_EXPECTED}


# ------------------------------------------------------------- Splits (Auftrag §18)
class HoldoutViolation(RuntimeError):
    pass


def document_split(
    records: Sequence[Dict[str, Any]],
    seed: str = "harness-v3",
    shares: Tuple[float, float, float] = (0.6, 0.2, 0.2),
) -> Dict[str, str]:
    """Deterministischer Split auf **Dokumentebene** (Hash, nicht Zufall).

    Alle Records einer Publikation landen im selben Split; sonst wuerde ein
    Paper ueber Dev und Holdout verteilt und der Holdout waere nicht
    unabhaengig.
    """
    if abs(sum(shares) - 1.0) > 1e-9:
        raise ValueError("Anteile muessen sich zu 1 addieren")
    out: Dict[str, str] = {}
    for record in records:
        document_id = str((record.get("document") or {}).get("id") or "")
        if not document_id:
            continue
        digest = hashlib.sha256(f"{seed}:{document_id}".encode("utf-8")).hexdigest()
        bucket = int(digest[:8], 16) / 0xFFFFFFFF
        if bucket < shares[0]:
            out[document_id] = "dev"
        elif bucket < shares[0] + shares[1]:
            out[document_id] = "validation"
        else:
            out[document_id] = "holdout"
    return out


def split_report(records: Sequence[Dict[str, Any]], split: Dict[str, str]) -> Dict[str, Any]:
    by_split: Dict[str, List[str]] = {"dev": [], "validation": [], "holdout": []}
    for record in records:
        document_id = str((record.get("document") or {}).get("id") or "")
        label = split.get(document_id)
        if label:
            by_split[label].append(str(record.get("record_id") or ""))
    return {
        "rule": "sha256('{seed}:{document_id}') in [0,0.6) dev, [0.6,0.8) validation, [0.8,1) holdout",
        "documents": {
            label: {
                "count": len({str((r.get("document") or {}).get("id")) for r in records
                              if split.get(str((r.get("document") or {}).get("id"))) == label}),
                "records": len(ids),
                "hashes": sorted({
                    hashlib.sha256(str((r.get("document") or {}).get("id")).encode()).hexdigest()[:12]
                    for r in records
                    if split.get(str((r.get("document") or {}).get("id"))) == label
                })[:5],
            }
            for label, ids in by_split.items()
        },
    }


def assert_development(document_ids: Iterable[str], split: Dict[str, str]) -> None:
    """Guard: Holdout darf nicht zur Entwicklung benutzt werden."""
    bad = [doc for doc in document_ids if split.get(doc) == "holdout"]
    if bad:
        raise HoldoutViolation(
            f"Holdout-Dokumente in der Entwicklung: {sorted(bad)[:5]} — "
            "Prompt-/Regelentwicklung nur auf dev/validation"
        )


HOLDOUT_SPLITS: Tuple[str, ...] = ("holdout", "all")


def assert_holdout_clearance(split: str, approved: bool) -> None:
    """Guard: ein Lauf auf dem Holdout braucht eine ausdrueckliche Freigabe.

    Der Holdout ist der Messsplit. Wer dort laeuft, um Regeln zu verbessern,
    optimiert gegen die Messung — genau das soll nicht versehentlich passieren.
    Deshalb verlangt jeder Lauf, der Holdout-Records liest (``holdout`` und
    ``all``), ``--holdout-freigabe``. ``dev`` und ``validation`` bleiben frei.
    """
    if split in HOLDOUT_SPLITS and not approved:
        raise HoldoutViolation(
            f"Split {split!r} enthaelt Holdout-Records — Lauf nur mit "
            "ausdruecklicher Freigabe (--holdout-freigabe); Entwicklung auf "
            "dev/validation"
        )
