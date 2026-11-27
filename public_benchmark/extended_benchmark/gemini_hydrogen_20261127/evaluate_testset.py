#!/usr/bin/env python3
"""Bewertet die Gemini-Antworten auf dem GLM-Nulltreffer-Testset.

Scorer: ``extended_benchmark.evaluate_extended.evaluate_numeric`` — derselbe
Zellvergleich wie in der GLM-Auswertung (Feld und Arm, exakter Wert, 1:1
Verbrauch, Toleranz 1e-6).

Ausgabe: ``ergebnis.json`` plus eine Tabelle auf stdout. Die GLM-Referenz
(0 TP) kommt aus ``testset_meta.json`` und wird nicht neu gerechnet.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
REPO = BENCH.parents[1]
sys.path.insert(0, str(BENCH))

from evaluate_extended import evaluate_numeric  # noqa: E402

TESTSET = HERE / "testset_glm_null.jsonl"
META = HERE / "testset_meta.json"
DEFAULT_PRED = HERE / "gemini_predictions.jsonl"
OUT = HERE / "ergebnis.json"


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--predictions", type=Path, default=DEFAULT_PRED)
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()

    records = read_jsonl(TESTSET)
    meta = json.loads(META.read_text(encoding="utf-8"))
    rows: dict[str, dict[str, Any]] = {}
    for row in read_jsonl(args.predictions):
        record_id = str(row.get("record_id") or "")
        if record_id:
            rows[record_id] = row

    predictions = {
        record_id: {"predicted": row.get("predicted") or {}}
        for record_id, row in rows.items()
        if row.get("http_status") == 200
    }
    gesamt = evaluate_numeric(records, predictions)

    je_record = []
    for record in records:
        record_id = record["record_id"]
        row = rows.get(record_id) or {}
        einzeln = evaluate_numeric([record], {record_id: predictions[record_id]} if record_id in predictions else {})
        gl = (meta["records"].get(record_id) or {})
        je_record.append({
            "record_id": record_id,
            "outcome": record["context"].get("outcome"),
            "goldzellen": einzeln["gold_cells"],
            "zellen": einzeln["predicted_cells"],
            "tp": einzeln["matched_cells"],
            "fp": einzeln["predicted_cells"] - einzeln["matched_cells"],
            "fn": einzeln["gold_cells"] - einzeln["matched_cells"],
            "f1": einzeln["cell_f1"],
            "http_status": row.get("http_status"),
            "finish_reason": row.get("finish_reason"),
            "parse_error": row.get("parse_error", ""),
            "completion_tokens": row.get("completion_tokens", 0),
            "reasoning_tokens": row.get("reasoning_tokens", 0),
            "glm_p5_zellen": gl.get("glm_p5_zellen"),
            "glm_p5_tp": gl.get("glm_p5_tp"),
        })

    ergebnis = {
        "testset": {
            "datei": meta["testset"]["datei"],
            "sha256": meta["testset"]["sha256"],
            "records": meta["testset"]["records"],
            "goldzellen": meta["testset"]["goldzellen"],
        },
        "modell": next((row.get("model_id") for row in rows.values() if row.get("model_id")), ""),
        "prompt_version": next((row.get("prompt_version") for row in rows.values() if row.get("prompt_version")), ""),
        "max_tokens": next((row.get("max_tokens") for row in rows.values() if row.get("max_tokens")), None),
        "run_id": next((row.get("run_id") for row in rows.values() if row.get("run_id")), ""),
        "kosten": {
            "prompt_tokens": sum(int(row.get("prompt_tokens") or 0) for row in rows.values()),
            "completion_tokens": sum(int(row.get("completion_tokens") or 0) for row in rows.values()),
            "reasoning_tokens": sum(int(row.get("reasoning_tokens") or 0) for row in rows.values()),
            "records_mit_antwort": sum(1 for row in rows.values() if row.get("http_status") == 200),
        },
        "metriken": {
            "goldzellen": gesamt["gold_cells"],
            "zellen": gesamt["predicted_cells"],
            "tp": gesamt["matched_cells"],
            "fp": gesamt["predicted_cells"] - gesamt["matched_cells"],
            "fn": gesamt["gold_cells"] - gesamt["matched_cells"],
            "precision": gesamt["cell_precision"],
            "recall": gesamt["cell_recall"],
            "f1": gesamt["cell_f1"],
            "record_exact": gesamt["record_exact"],
            "records": gesamt["records"],
            "arm_swap_records": gesamt["arm_swap_records"],
            "arm_swap_evaluable": gesamt["arm_swap_evaluable"],
        },
        "glm_referenz": {
            "tp": 0,
            "zellen": meta["glm_referenz"]["zellen"],
            "fp": meta["glm_referenz"]["fp"],
            "fn": meta["glm_referenz"]["fn"],
            "hinweis": "P5-Lauf 24.000 Tokens; 8k-Referenzlauf ebenfalls 0 TP",
        },
        "felder": gesamt["fields"],
        "records": je_record,
    }
    args.out.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    m = ergebnis["metriken"]
    print(f"Modell: {ergebnis['modell']}  Prompt: {ergebnis['prompt_version']}  max_tokens: {ergebnis['max_tokens']}")
    print(f"Gold {m['goldzellen']} | Zellen {m['zellen']} | TP {m['tp']} | FP {m['fp']} | FN {m['fn']}")
    print(f"Precision {m['precision']:.4f} | Recall {m['recall']:.4f} | F1 {m['f1']:.4f} | exakte Records {m['record_exact']}/{m['records']}")
    print(f"GLM-Referenz auf denselben Records: TP {ergebnis['glm_referenz']['tp']}, Zellen {ergebnis['glm_referenz']['zellen']}")
    print()
    print(f"{'Record':<16}{'Gold':>5}{'Zell':>5}{'TP':>4}{'FP':>4}{'FN':>4}{'F1':>7}  Status")
    for row in je_record:
        status = row["finish_reason"] or row["parse_error"] or ""
        print(f"{row['record_id']:<16}{row['goldzellen']:>5}{row['zellen']:>5}{row['tp']:>4}{row['fp']:>4}{row['fn']:>4}{row['f1']:>7.2f}  {status}")
    print(f"\ngeschrieben: {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
