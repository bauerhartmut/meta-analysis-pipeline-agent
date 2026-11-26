"""V2.2-C Pilot: Was-aere-wenn auf Dev379 und disjunkt320 (nur lesend).

Ersetzt in den V2-Basis-Predictions die 14 Length-Records durch die Pilot-Zeilen
und bewertet beide Splits neu. Kein Modellaufruf, keine Datei ausser dem
Ergebnis-JSON wird geschrieben.
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "public_benchmark" / "extended_benchmark"))

from research_agent.harness_v3.evaluation import load_jsonl, merge_predictions, score_cells

OUT = Path(__file__).resolve().parent
RECORDS_FILE = REPO / "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl"
V2_FILE = REPO / "public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/predictions_nachzug_20261122.jsonl"
B6_FILE = REPO / "data/harness_v4/phaseB_b6g_dev379/resolution.json"
PILOT_FILES = [
    REPO / "public_benchmark/extended_benchmark/runs/v22c_canary2/predictions.jsonl",
    REPO / "public_benchmark/extended_benchmark/runs/v22c_pilot/predictions.jsonl",
]
IDS = [
    "yun2024:63", "yun2024:65", "yun2024:66", "yun2024:130", "yun2024:209",
    "yun2024:213", "yun2024:304", "yun2024:525", "yun2024:556", "yun2024:557",
    "yun2024:558", "yun2024:159", "yun2024:582", "yun2024:624",
]


def main() -> int:
    records = load_jsonl(RECORDS_FILE)
    by_id = {str(r.get("record_id") or ""): r for r in records}
    v2 = merge_predictions(load_jsonl(V2_FILE))
    pilot_rows = []
    for f in PILOT_FILES:
        if f.exists():
            pilot_rows.extend(load_jsonl(f))
    pilot = merge_predictions(pilot_rows)

    dev_ids = [str(r.get("record_id") or "") for r in json.loads(B6_FILE.read_text(encoding="utf-8")).get("runs", [])]
    dev_set = set(dev_ids)
    disj_ids = sorted(set(by_id) - dev_set)

    gemischt = dict(v2)
    ersetzt = 0
    for i in IDS:
        if i in pilot:
            gemischt[i] = pilot[i]
            ersetzt += 1

    res = {"ersetzte_records": ersetzt, "ids": IDS, "splits": {}}
    for name, ids in (("dev379", [i for i in dev_ids if i in by_id]), ("disjunkt320", disj_ids)):
        recs = [by_id[i] for i in ids]
        champ = score_cells(recs, {i: v2[i] for i in ids if i in v2})["end_to_end"]
        mix = score_cells(recs, {i: gemischt[i] for i in ids if i in gemischt})["end_to_end"]
        res["splits"][name] = {
            "n_records": len(recs),
            "v2_basis": champ,
            "mit_pilot": mix,
            "diff_tp": mix["tp"] - champ["tp"],
            "diff_fp": mix["fp"] - champ["fp"],
            "diff_fn": mix["fn"] - champ["fn"],
            "diff_f1": round(mix["f1"] - champ["f1"], 6),
        }
    (OUT / "eval_pilot14_gesamt.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(res["splits"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
