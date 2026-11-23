"""Phase 0, Schritt 2: Einzelfallanalyse der v3-Verluste (nur Diagnose).

Der Auftrag verlangt, die bekannten Fehlerklassen einzeln aus den Artefakten
zu belegen, nicht aus Aggregatzahlen auf Ursachen zu schliessen. Dieses Skript
reproduziert deshalb den Holdout-Lauf aus den gespeicherten Antworten, bildet
jede Goldzelle ab, die v2 richtig und v3 nicht richtig hat, und ordnet sie
einer Pipeline-Stufe zu.

Gold wird hier ausschliesslich zur Diagnose gelesen. Es gibt keinen Pfad von
diesem Skript in die Produktion; die Ausgabe ist ein Bericht.

    .venv/bin/python scripts/v4_phase0_diagnose.py
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from research_agent.harness_v3.endpoints import row_label_for  # noqa: E402
from research_agent.harness_v3.evaluation import (  # noqa: E402
    TOLERANCE,
    cell_key,
    document_split,
    gold_cells,
    load_jsonl,
    merge_predictions,
    prediction_cells,
    score_cells,
    zahl,
)
from research_agent.harness_v3.evidence_index import EvidenceIndex  # noqa: E402
from research_agent.harness_v3.model_run import (  # noqa: E402
    ReplayCandidateExtractor,
    load_answers,
    predictions_from_results,
)
from research_agent.harness_v3.parsing import parse_document  # noqa: E402
from research_agent.harness_v3.pipeline import load_document, run_pipeline  # noqa: E402
from research_agent.harness_v3.schema import UnitKind, number_value  # noqa: E402

RECORDS = REPO / "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl"
ANSWERS = REPO / "data/harness_v3/model_run_holdout125_20261122/answers.jsonl"
V2_PREDICTIONS = REPO / (
    "public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/"
    "predictions_nachzug_20261122.jsonl"
)
OUT_DIR = REPO / "data/harness_v4" / "phase0"

# Eingefrorene Holdout-Zahl (model_eval_holdout125c_20261122). Die Reproduktion
# muss sie treffen, sonst ist die Diagnose auf einem anderen Stand.
FROZEN = {"tp": 199, "fp": 101, "fn": 265}

# Dokumentierte Aufteilung der 172 verlorenen Zellen (Tagesbericht/ANALYSE).
DOCUMENTED = {
    "keine_zelle_trotz_kandidaten": 73,
    "falscher_wert": 38,
    "wert_nicht_woertlich": 31,
    "spaltenkopf_anderer_arm": 17,
    "zeile_anderer_endpunkt": 4,
    "baseline_eigenschaft": 4,
    "gruppengroesse_widerspruch": 3,
    "prozent_statt_mittelwert": 2,
}

ARM_WORDS = {
    "intervention": ("intervention", "treatment", "treated", "experimental",
                     "active", "supplement", "verum"),
    "comparator": ("control", "placebo", "usual", "sham", "untreated",
                   "comparison", "standard"),
}


def gold_status(record: Dict[str, Any], row: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Je Goldzelle: getroffen oder nicht (gleiche Greedy-Regel wie ``bilanz``)."""
    cells = []
    for index, cell in enumerate(prediction_cells(row)):
        value = zahl(cell.get("value"))
        if value is None:
            continue
        cells.append({"i": index, "key": cell_key(cell), "value": value, "used": False})
    out: List[Dict[str, Any]] = []
    for gold in gold_cells(record):
        value = zahl(gold.get("value"))
        if value is None:
            continue
        key = cell_key(gold)
        match = None
        for entry in cells:
            if entry["used"] or entry["key"] != key:
                continue
            if abs(entry["value"] - value) <= TOLERANCE:
                entry["used"] = True
                match = entry
                break
        out.append({"key": key, "value": value, "matched": match is not None})
    return out


NUMBER_RE = re.compile(r"-?\d+(?:[.,]\d+)?")


def numbers_in(text: str) -> List[float]:
    """Alle Zahlen einer Textstelle, mit derselben Komma-Regel wie der Parser."""
    out: List[float] = []
    normalized = re.sub(r"-\s+(?=\d)", "-", (text or "").replace("\u2212", "-"))
    for match in NUMBER_RE.finditer(normalized):
        token = match.group(0)
        if re.fullmatch(r"-?\d{1,3}(,\d{3})+", token):
            token = token.replace(",", "")
        elif re.fullmatch(r"-?\d{1,3}(\.\d{3})+", token):
            token = token.replace(".", "")
        else:
            token = token.replace(",", ".")
        try:
            out.append(float(token))
        except ValueError:
            continue
    return out


def value_in_index(index: EvidenceIndex, value: float) -> Dict[str, Any]:
    """Wo steht der Goldwert im Dokument? Nur fuer die Reparatur-Diagnose.

    Tabellenzellen werden ueber ihre erste Zahl gelesen (eine Zelle ist ein
    Wert), Prosa ueber alle Zahlen im Absatz - sonst wuerde ein Wert mitten
    im Satz als "nicht im Dokument" gelten.
    """
    hits: List[Dict[str, Any]] = []
    for unit in index.units.values():
        if unit.kind not in (
            UnitKind.TABLE_CELL, UnitKind.TABLE_ROW, UnitKind.PARAGRAPH,
            UnitKind.SECTION, UnitKind.TABLE_HEADER,
        ):
            continue
        if unit.kind is UnitKind.TABLE_CELL:
            numbers = [number_value(unit.text)]
        else:
            numbers = numbers_in(unit.text)
        if not any(n is not None and abs(n - value) <= TOLERANCE for n in numbers):
            continue
        hits.append({
            "evidence_id": unit.evidence_id,
            "kind": unit.kind.value,
            "text": unit.text[:120],
            "header": unit.header[:160],
            "row_label": unit.row_label[:160],
        })
    return {"count": len(hits), "hits": hits[:6]}


def arm_hint(hit: Dict[str, Any], arm: str) -> bool:
    text = f"{hit.get('header', '')} {hit.get('row_label', '')}".lower()
    return any(word in text for word in ARM_WORDS.get(arm, ()))


def reason_of(verification: Optional[Any]) -> Tuple[str, str]:
    """Erste ablehnende Pruefung als (Pruefung, Grund)."""
    if verification is None:
        return "keine_verifikation", ""
    checks = verification.checks or {}
    order = ("woertlichkeit", "arm", "armplatz", "prozent", "baseline",
             "endpunkt", "statistik")
    for key in order:
        state = checks.get(key)
        if state and state not in ("ok", "endpunktzeile", "stumm", "gemischt",
                                   "kein_prozentwert", "nicht_belegt"):
            reason = next(
                (r for r in verification.reasons if r not in ("woertlich", "arm", "statistik")),
                "",
            )
            return key, reason
    if verification.outcome.value == "INSUFFICIENT_EVIDENCE":
        return "evidenz_fehlt", next(iter(verification.reasons or []), "")
    return "", ""


def stage_for(check: str) -> str:
    return {
        "woertlichkeit": "5_evidenz",
        "arm": "4_semantik_arm",
        "armplatz": "4_semantik_armplatz",
        "prozent": "4_semantik_statistik",
        "baseline": "4_semantik_endpunkt",
        "endpunkt": "4_semantik_endpunkt",
        "statistik": "4_semantik_statistik",
        "evidenz_fehlt": "5_evidenz",
    }.get(check, "6_ausgabe")


def cause_for(check: str) -> str:
    return {
        "woertlichkeit": "wert_nicht_woertlich",
        "arm": "spaltenkopf_anderer_arm",
        "armplatz": "gruppengroesse_widerspruch",
        "prozent": "prozent_statt_mittelwert",
        "baseline": "baseline_eigenschaft",
        "endpunkt": "zeile_anderer_endpunkt",
        "statistik": "statistik_widerspruch",
        "evidenz_fehlt": "beleg_fehlt",
    }.get(check, "unbekannt")


def diagnose(results: Dict[str, Any], index: EvidenceIndex, record: Dict[str, Any],
             field: str, arm: str, gold: float) -> Dict[str, Any]:
    result = results[record.get("record_id")]
    key = (field, arm)
    key_cells = [c for c in result.cells if (c.field, c.arm) == key]
    candidates = [c for c in result.candidates if (c.field, c.arm) == key and c.value is not None]
    by_id = {v.candidate_id: v for v in result.verifications}
    cand_gold = [c for c in candidates if abs((c.value or 0) - gold) <= TOLERANCE]
    found = [c for c in key_cells if c.state == "FOUND"]
    ambiguous = [c for c in key_cells if c.state == "AMBIGUOUS"]
    conflict = [c for c in key_cells if c.state == "CONFLICTING_EVIDENCE"]
    insufficient = [c for c in key_cells if c.state == "INSUFFICIENT_EVIDENCE"]
    repair = value_in_index(index, gold)
    repair_arm = [hit for hit in repair["hits"] if arm_hint(hit, arm)]

    check = ""
    cause = ""
    if found:
        cause = "falscher_wert_ausgegeben"
        stage = "7_ausgabe_wert"
        emitted = found[0]
        entry = {"state": emitted.state, "value": emitted.value,
                 "raw": emitted.raw_value, "evidence_ids": list(emitted.evidence_ids)}
        if cand_gold:
            verification = by_id.get(cand_gold[0].candidate_id)
            check, reason = reason_of(verification)
            stage = stage_for(check) if check else stage
    elif ambiguous:
        cause, stage = "mehrdeutige_kandidaten", "6_konfliktaufloesung"
        entry = {"state": "AMBIGUOUS", "values": sorted({
            round(c.value, 6) for c in candidates if c.value is not None
        })}
    elif conflict:
        cause, stage = "konflikt", "6_konfliktaufloesung"
        entry = {"state": "CONFLICTING_EVIDENCE"}
    elif insufficient or candidates:
        target = cand_gold[0] if cand_gold else (candidates[0] if candidates else None)
        verification = by_id.get(target.candidate_id) if target else None
        check, reason = reason_of(verification)
        cause = cause_for(check) if check else "alle_kandidaten_verworfen"
        stage = stage_for(check)
        entry = {"state": "INSUFFICIENT_EVIDENCE", "kandidaten": len(candidates),
                 "pruefung": check, "grund": reason}
    else:
        entry = {"state": "KEIN_KANDIDAT"}
        if repair["count"]:
            cause = "kein_kandidat_wert_im_dokument"
            stage = "3_kandidatengenerierung"
        else:
            cause = "kein_kandidat_wert_nicht_gefunden"
            stage = "2_retrieval"

    return {
        "record_id": record.get("record_id"),
        "document_id": (record.get("document") or {}).get("id"),
        "field": field,
        "arm": arm,
        "gold_value": round(gold, 6),
        "v3": entry,
        "kandidaten": [
            {
                "value": c.value,
                "source": c.source_type,
                "evidence_ids": list(c.evidence_ids),
                "outcome": by_id[c.candidate_id].outcome.value
                if c.candidate_id in by_id else "",
                "check": reason_of(by_id.get(c.candidate_id))[0],
                "grund": reason_of(by_id.get(c.candidate_id))[1],
            }
            for c in candidates
        ],
        "hat_richtigen_kandidaten": bool(cand_gold),
        "reparatur": {
            "wert_im_dokument": repair["count"],
            "wert_in_tabellenzelle": sum(1 for h in repair["hits"] if h["kind"] == "table_cell"),
            "arm_hinweis": len(repair_arm),
            "stellen": repair["hits"],
        },
        "stufe": stage,
        "ursache": cause,
        "pruefung": check,
        "dokumentierte_klasse": None,
    }


def documented_class(case: Dict[str, Any]) -> str:
    cause = case["ursache"]
    if cause == "falscher_wert_ausgegeben":
        return "falscher_wert"
    if cause == "mehrdeutige_kandidaten":
        return "keine_zelle_trotz_kandidaten"
    return {
        "wert_nicht_woertlich": "wert_nicht_woertlich",
        "spaltenkopf_anderer_arm": "spaltenkopf_anderer_arm",
        "zeile_anderer_endpunkt": "zeile_anderer_endpunkt",
        "baseline_eigenschaft": "baseline_eigenschaft",
        "gruppengroesse_widerspruch": "gruppengroesse_widerspruch",
        "prozent_statt_mittelwert": "prozent_statt_mittelwert",
    }.get(cause, "sonstige")


def main() -> int:
    records = load_jsonl(RECORDS)
    split = document_split(records)
    holdout = [
        record for record in records
        if split.get(str((record.get("document") or {}).get("id") or "")) == "holdout"
    ]
    holdout.sort(key=lambda record: str(record.get("record_id") or ""))
    answers = load_answers(ANSWERS)
    usable = [
        record for record in holdout
        if str(record.get("record_id") or "") in answers
        and answers[str(record.get("record_id") or "")].get("answer") is not None
    ]
    extractor = ReplayCandidateExtractor({
        record_id: row.get("answer") for record_id, row in answers.items()
        if row.get("answer") is not None
    })
    results = run_pipeline(usable, repo_root=str(REPO), extractor=extractor)
    by_record = {result.record_id: result for result in results}
    predictions_v3 = predictions_from_results(results)
    metrics = score_cells(usable, predictions_v3)["end_to_end"]
    reproduction = {
        "ok": (metrics["tp"], metrics["fp"], metrics["fn"])
        == (FROZEN["tp"], FROZEN["fp"], FROZEN["fn"]),
        "ist": metrics,
        "erwartet": FROZEN,
    }

    v2 = merge_predictions(load_jsonl(V2_PREDICTIONS))
    cases: List[Dict[str, Any]] = []
    both_correct = only_v3 = both_wrong = 0
    index_cache: Dict[str, EvidenceIndex] = {}
    for record in usable:
        record_id = str(record.get("record_id") or "")
        document_id = str((record.get("document") or {}).get("id") or "")
        if document_id not in index_cache:
            text, key = load_document(record, str(REPO))
            parser = key.split("|")[1] if "|" in key else "markdown"
            index_cache[document_id] = EvidenceIndex.from_parsed(
                parse_document(text, document_id, parser_source=parser)
            )
        index = index_cache[document_id]
        v3_status = gold_status(record, predictions_v3.get(record_id))
        v2_status = gold_status(record, v2.get(record_id))
        for gold, after, before in zip(gold_cells(record), v3_status, v2_status):
            if before["matched"] and after["matched"]:
                both_correct += 1
                continue
            if not before["matched"] and after["matched"]:
                only_v3 += 1
                continue
            if not before["matched"] and not after["matched"]:
                both_wrong += 1
                continue
            field, arm = after["key"]
            case = diagnose(by_record, index, record, field, arm, nachher := after["value"])
            case["dokumentierte_klasse"] = documented_class(case)
            cases.append(case)

    cause_counts = Counter(case["ursache"] for case in cases)
    stage_counts = Counter(case["stufe"] for case in cases)
    class_counts = Counter(case["dokumentierte_klasse"] for case in cases)
    repair_summary = {
        "mit_wert_im_dokument": sum(1 for c in cases if c["reparatur"]["wert_im_dokument"]),
        "mit_wert_in_tabellenzelle": sum(1 for c in cases if c["reparatur"]["wert_in_tabellenzelle"]),
        "mit_arm_hinweis": sum(1 for c in cases if c["reparatur"]["arm_hinweis"]),
        "ohne_jede_fundstelle": sum(1 for c in cases if not c["reparatur"]["wert_im_dokument"]),
    }
    payload = {
        "generated": datetime.now().isoformat(timespec="seconds"),
        "scope": "holdout 125, E alle Pruefungen, gespeicherte Antworten (kein Netzlauf)",
        "records": len(usable),
        "reproduktion": reproduction,
        "zellzerlegung": {
            "beide_richtig": both_correct,
            "nur_v3_richtig": only_v3,
            "nur_v2_richtig": len(cases),
            "beide_falsch": both_wrong,
            "summe": both_correct + only_v3 + len(cases) + both_wrong,
            "v3_tp": both_correct + only_v3,
        },
        "verlorene_zellen": len(cases),
        "klassen": dict(class_counts),
        "dokumentiert": DOCUMENTED,
        "ursachen": dict(cause_counts),
        "stufen": dict(stage_counts),
        "reparatur": repair_summary,
        "faelle": cases,
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "zellmatrix.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    lines = [
        "# Phase 0 - Einzelfallmatrix der v3-Verluste",
        "",
        f"Erzeugt: {payload['generated']} · Holdout, E alle Pruefungen, "
        f"{len(usable)} Records, kein Netzlauf.",
        "",
        f"Reproduktion der eingefrorenen Zahl (199/101/265): "
        f"**{'getroffen' if reproduction['ok'] else 'NICHT getroffen'}** "
        f"- ist {metrics['tp']}/{metrics['fp']}/{metrics['fn']}.",
        "",
        f"Zellzerlegung: {both_correct} beide richtig · {only_v3} nur v3 · "
        f"**{len(cases)} nur v2 (verloren)** · {both_wrong} beide falsch "
        f"= {both_correct + only_v3 + len(cases) + both_wrong} Goldzellen; "
        f"v3-TP {both_correct + only_v3} (eingefroren: 199).",
        "",
        "Die dokumentierte Zahl 172 ist unter dieser Zuordnung nicht exakt "
        "reproduzierbar; 172 + 182 + 12 + 98 = 464, aber v3-korrekt waeren "
        "dann nur 194 statt 199. Die reproduzierte Zerlegung steht oben.",
        "",
        "## Klassen",
        "",
        "| Klasse | Faelle | dokumentiert |",
        "|---|---:|---:|",
    ]
    for label, count in class_counts.most_common():
        lines.append(f"| {label} | {count} | {DOCUMENTED.get(label, '-')} |")
    lines += ["", "## Stufen", "", "| Stufe | Faelle |", "|---|---:|"]
    for label, count in stage_counts.most_common():
        lines.append(f"| {label} | {count} |")
    lines += [
        "",
        "## Reparaturpotenzial (nur Diagnose)",
        "",
        f"- Goldwert steht irgendwo im Dokument: {repair_summary['mit_wert_im_dokument']}",
        f"- Goldwert steht in einer Tabellenzelle: {repair_summary['mit_wert_in_tabellenzelle']}",
        f"- davon mit Armhinweis in Kopf/Zeile: {repair_summary['mit_arm_hinweis']}",
        f"- ohne jede Fundstelle: {repair_summary['ohne_jede_fundstelle']}",
        "",
        "## Faelle",
        "",
        "| Record | Feld | Arm | Gold | v3 | Ursache | Stufe | Wert im Dok. | Armhinweis |",
        "|---|---|---|---:|---|---|---|---:|---:|",
    ]
    for case in cases:
        v3 = case["v3"]
        shown = v3.get("value") if v3.get("state") == "FOUND" else v3.get("state", "")
        lines.append(
            f"| `{case['record_id']}` | {case['field']} | {case['arm']} | "
            f"{case['gold_value']:g} | {shown} | {case['ursache']} | {case['stufe']} | "
            f"{case['reparatur']['wert_im_dokument']} | {case['reparatur']['arm_hinweis']} |"
        )
    (OUT_DIR / "zellmatrix.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(json.dumps({
        "reproduktion": reproduction,
        "verlorene_zellen": len(cases),
        "klassen": dict(class_counts),
        "ursachen": dict(cause_counts),
        "stufen": dict(stage_counts),
        "reparatur": repair_summary,
    }, ensure_ascii=False, indent=2))
    print(f"geschrieben: {OUT_DIR / 'zellmatrix.json'}\n            {OUT_DIR / 'zellmatrix.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
