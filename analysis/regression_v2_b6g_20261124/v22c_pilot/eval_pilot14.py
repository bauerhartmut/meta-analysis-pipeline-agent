"""V2.2-C Pilot: 14 Length-Records, Challenger (reasoning_effort low) vs V2-Basis.

Nur lesend: liest Records, V2-Basis-Predictions und die Pilot-Ausgaben,
schreibt ein JSON in dieses Verzeichnis. Kein Modellaufruf.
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
    fehlend = [i for i in IDS if i not in by_id]
    v2 = merge_predictions(load_jsonl(V2_FILE))
    pilot_rows = []
    for f in PILOT_FILES:
        if f.exists():
            pilot_rows.extend(load_jsonl(f))
    pilot = merge_predictions(pilot_rows)
    recs = [by_id[i] for i in IDS if i in by_id]
    champ = {i: v2[i] for i in IDS if i in v2}
    chall = {i: pilot[i] for i in IDS if i in pilot}
    m_c = score_cells(recs, chall)["end_to_end"]
    m_h = score_cells(recs, champ)["end_to_end"]
    per_rec = {}
    for i in IDS:
        if i not in by_id:
            continue
        c = score_cells([by_id[i]], {i: chall[i]} if i in chall else {})["end_to_end"]
        h = score_cells([by_id[i]], {i: champ[i]} if i in champ else {})["end_to_end"]
        per_rec[i] = {
            "challenger": {"tp": c["tp"], "fp": c["fp"], "fn": c["fn"]},
            "v2": {"tp": h["tp"], "fp": h["fp"], "fn": h["fn"]},
        }
    res = {
        "ids": IDS,
        "ids_nicht_in_records": fehlend,
        "pilot_zeilen": len(pilot_rows),
        "v2_basis": m_h,
        "pilot_low": m_c,
        "diff_tp": m_c["tp"] - m_h["tp"],
        "diff_fp": m_c["fp"] - m_h["fp"],
        "diff_fn": m_c["fn"] - m_h["fn"],
        # f1 ist None, wenn keine Zelle uebrig ist (V2: 0 Vorhersagen bei diesen 14).
        "diff_f1": round((m_c["f1"] or 0.0) - (m_h["f1"] or 0.0), 6),
        "f1_definition": "None = keine Vorhersagezelle, im Delta als 0 gefuehrt",
        "pro_record": per_rec,
    }
    (OUT / "eval_pilot14.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("v2_basis", "pilot_low", "diff_tp", "diff_fp", "diff_fn", "diff_f1", "pilot_zeilen")}, ensure_ascii=False))
    for i in IDS:
        if i in per_rec:
            r = per_rec[i]
            print(f"{i}: v2 tp{r['v2']['tp']} fp{r['v2']['fp']} fn{r['v2']['fn']} -> low tp{r['challenger']['tp']} fp{r['challenger']['fp']} fn{r['challenger']['fn']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
