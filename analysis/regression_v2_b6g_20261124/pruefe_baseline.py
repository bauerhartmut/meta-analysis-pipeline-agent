"""Regressionstest fuer die Baseline V2 + Pass 2 (Variante B).

Laedt die Baseline-Predictions, bewertet sie auf Dev379 mit unveraendertem
Scoring und vergleicht die Kennzahlen mit den dokumentierten Werten. Der
Test schlaegt fehl, wenn sich Predictions, Recordliste oder Scorer aendern.

Aufruf:
    python analysis/regression_v2_b6g_20261124/pruefe_baseline.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
BASIS = Path(__file__).resolve().parent
BENCH = (REPO / "public_benchmark/extended_benchmark/analysis"
         "/benchmark_recovery_20261121")
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "public_benchmark"))
sys.path.insert(0, str(BENCH))

from metriken_20261121 import TOLERANZ, bewerte  # noqa: E402
from research_agent.harness_v3.evaluation import load_jsonl, merge_predictions  # noqa: E402

BASELINE = BASIS / "v23_twopass/predictions_v23b_dev379.jsonl"
V2 = BENCH / "predictions_nachzug_20261122.jsonl"
RESOLUTION = REPO / "data/harness_v4/phaseB_b6g_dev379/resolution.json"
REC699 = REPO / "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl"

ERWARTET = {
    "v2": {"tp": 1086, "fp": 261, "fn": 385, "f1": 0.7708},
    "baseline": {"tp": 1127, "fp": 273, "fn": 344, "f1": 0.7851},
}


def lade_records() -> list:
    alle = {}
    for line in REC699.read_text(encoding="utf-8").splitlines():
        if line.strip():
            record = json.loads(line)
            alle[record["record_id"]] = record
    runs = json.loads(RESOLUTION.read_text(encoding="utf-8"))["runs"]
    return [alle[str(run["record_id"])] for run in runs if str(run["record_id"]) in alle]


def kennzahlen(records, preds) -> dict:
    b = bewerte(records, preds, modus="feld_arm", umfang="end_to_end",
                toleranz=TOLERANZ)
    return {"tp": b["tp"], "fp": b["fp"], "fn": b["fn"],
            "f1": round(float(b["f1"]), 4)}


def main() -> int:
    records = lade_records()
    v2 = {rid: row for rid, row in merge_predictions(load_jsonl(V2)).items()
          if rid in {r["record_id"] for r in records}}
    baseline = {rid: row for rid, row in merge_predictions(load_jsonl(BASELINE)).items()
                if rid in {r["record_id"] for r in records}}
    ist = {"v2": kennzahlen(records, v2), "baseline": kennzahlen(records, baseline)}
    fehler = []
    for name, soll in ERWARTET.items():
        for schluessel, wert in soll.items():
            if ist[name][schluessel] != wert:
                fehler.append(f"{name}.{schluessel}: erwartet {wert}, "
                              f"gemessen {ist[name][schluessel]}")
    print(json.dumps({"records": len(records), "ist": ist}, ensure_ascii=False, indent=1))
    if fehler:
        print("ABWEICHUNG:")
        for zeile in fehler:
            print(" -", zeile)
        return 1
    print("Baseline bestaetigt: F1", ist["baseline"]["f1"], "gegen V2", ist["v2"]["f1"],
          "(Differenz", round(ist["baseline"]["f1"] - ist["v2"]["f1"], 4), ")")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
