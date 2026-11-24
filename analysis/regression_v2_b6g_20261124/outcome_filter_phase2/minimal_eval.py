"""Minimalvariante offline: nur mean-bei-binary streichen (Phase 2 Beschluss)."""
from __future__ import annotations
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "public_benchmark" / "extended_benchmark"))

from research_agent.harness_v3.evaluation import load_jsonl, merge_predictions, prediction_cells, score_cells, zahl
from yun_full.validator import outcome_filter_minimal

OUT = Path(__file__).resolve().parent
RECORDS_FILE = REPO / "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl"
V2_FILE = REPO / "public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/predictions_nachzug_20261122.jsonl"
B6_FILE = REPO / "data/harness_v4/phaseB_b6g_dev379/resolution.json"

def main() -> int:
    records = load_jsonl(RECORDS_FILE)
    by_id = {str(r.get("record_id") or ""): r for r in records}
    v2_by_id = merge_predictions(load_jsonl(V2_FILE))
    dev_ids = [str(r.get("record_id") or "") for r in json.loads(B6_FILE.read_text(encoding="utf-8")).get("runs", [])]
    dev_set = set(dev_ids)
    disj_ids = sorted(set(by_id) - dev_set)
    rec_dev = [by_id[i] for i in dev_ids if i in by_id]
    rec_disj = [by_id[i] for i in disj_ids]
    log = []
    chall_dev, chall_disj = {}, {}
    for rid in sorted(set(dev_ids) | set(disj_ids)):
        if rid not in by_id:
            continue
        rec = by_id[rid]
        cells = [{"field": str(c.get("field") or ""), "value": float(zahl(c.get("value")))} for c in prediction_cells(v2_by_id.get(rid)) if zahl(c.get("value")) is not None]
        kept, removed = outcome_filter_minimal(rec, cells)
        for c in removed:
            log.append({"record_id": rid, "field": c["field"], "wert": c["value"], "outcome_type": str(((rec.get("context") or {}).get("outcome_type")) or "")})
        row = {"record_id": rid, "predicted": {"cells": kept}}
        (chall_dev if rid in dev_set else chall_disj).__setitem__(rid, row)
    champ_dev = {i: v2_by_id[i] for i in dev_ids if i in v2_by_id}
    champ_disj = {i: v2_by_id[i] for i in disj_ids if i in v2_by_id}
    m_cd, m_hd = score_cells(rec_dev, chall_dev), score_cells(rec_dev, champ_dev)
    m_cj, m_hj = score_cells(rec_disj, chall_disj), score_cells(rec_disj, champ_disj)
    res = {
        "minimal_entfernt_gesamt": len(log),
        "minimal_entfernt_dev": sum(1 for r in log if r["record_id"] in dev_set),
        "minimal_entfernt_disjunkt": sum(1 for r in log if r["record_id"] not in dev_set),
        "dev_champion": m_hd["end_to_end"], "dev_challenger_minimal": m_cd["end_to_end"],
        "disjunkt_champion": m_hj["end_to_end"], "disjunkt_challenger_minimal": m_cj["end_to_end"],
        "diff_dev_tp": m_cd["end_to_end"]["tp"] - m_hd["end_to_end"]["tp"],
        "diff_dev_fp": m_cd["end_to_end"]["fp"] - m_hd["end_to_end"]["fp"],
        "diff_disj_tp": m_cj["end_to_end"]["tp"] - m_hj["end_to_end"]["tp"],
        "diff_disj_fp": m_cj["end_to_end"]["fp"] - m_hj["end_to_end"]["fp"],
        "tor": "PASS" if (m_cd["end_to_end"]["tp"] == m_hd["end_to_end"]["tp"] and m_cj["end_to_end"]["tp"] == m_hj["end_to_end"]["tp"]) else "FAIL",
    }
    (OUT / "12_minimal_evaluation.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "12_minimal_filter_log.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in sorted(log, key=lambda d: (d["record_id"], d["field"]))) + "\n" if log else "", encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False))
    if res["tor"] != "PASS":
        return 1
    return 0
if __name__ == "__main__":
    raise SystemExit(main())
