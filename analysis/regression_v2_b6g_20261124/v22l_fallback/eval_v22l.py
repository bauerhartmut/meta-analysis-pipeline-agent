"""V2.2-L 3)-5): Auswertung des zweiten Fallback-Laufs, offline.

3) V2.0 | V2.1 | V2.0+Fallback2 | V2.1+Fallback2, zusaetzlich dieselben zwei
   Varianten mit Lauf 1 (v22d), je Dev379 und disjunkt320.
4) Streuung je Record der 14: Zellmenge Lauf 1 gegen Lauf 2, TP/FP/FN je Lauf,
   Summe, leere Zeilen und Length-Abbrueche je Lauf.
5) Die 12 FP aus Lauf 1: auch in Lauf 2? Welche neuen FP?
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "public_benchmark" / "extended_benchmark"))

from research_agent.harness_v3.evaluation import (
    bilanz, cell_key, gold_cells, load_jsonl, merge_predictions, prediction_cells,
    score_cells, status_cells, zahl,
)
from yun_full.validator import outcome_filter_minimal

OUT = Path(__file__).resolve().parent
RECORDS_FILE = REPO / "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl"
BASE_FILE = REPO / "public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/predictions_nachzug_20261122.jsonl"
HYB1 = REPO / "analysis/regression_v2_b6g_20261124/v22d_hybrid/predictions_hybrid_v22d.jsonl"
HYB2 = OUT / "predictions_hybrid_v22l.jsonl"
LAUF1 = [REPO / "public_benchmark/extended_benchmark/runs/v22c_canary2/predictions.jsonl",
         REPO / "public_benchmark/extended_benchmark/runs/v22c_pilot/predictions.jsonl"]
LAUF2 = REPO / "public_benchmark/extended_benchmark/runs/v22l_fallback/predictions.jsonl"
B6_FILE = REPO / "data/harness_v4/phaseB_b6g_dev379/resolution.json"
TOL = 1e-6
BEKANNT = {
    "v2_dev": (1086, 261, 385, 0.770759),
    "v21_dev": (1086, 253, 385, 0.772954),
    "v2_disj": (941, 250, 361, 0.754914),
    "v21_disj": (941, 224, 361, 0.762870),
}


def filter_v21(records: dict[str, dict], preds: dict[str, dict]) -> dict[str, dict]:
    aus: dict[str, dict] = {}
    for rid, zeile in preds.items():
        zellen = [{"field": str(c.get("field") or ""), "value": float(zahl(c.get("value")))}
                  for c in prediction_cells(zeile) if zahl(c.get("value")) is not None]
        behalten, _weg = outcome_filter_minimal(records.get(rid) or {}, zellen)
        aus[rid] = {"record_id": rid, "predicted": {"cells": behalten}}
    return aus


def main() -> int:
    by_id = {str(r["record_id"]): r for r in load_jsonl(RECORDS_FILE)}
    dev = {str(r["record_id"]) for r in json.loads(B6_FILE.read_text(encoding="utf-8"))["runs"]}
    rec_dev = [by_id[i] for i in sorted(dev) if i in by_id]
    rec_disj = [by_id[i] for i in sorted(set(by_id) - dev)]

    base = merge_predictions(load_jsonl(BASE_FILE))
    hyb1 = merge_predictions(load_jsonl(HYB1))
    hyb2 = merge_predictions(load_jsonl(HYB2))
    base_f, hyb1_f, hyb2_f = filter_v21(by_id, base), filter_v21(by_id, hyb1), filter_v21(by_id, hyb2)

    def metrik(preds: dict[str, dict], recs: list) -> dict:
        ids = [str(r.get("record_id")) for r in recs]
        return score_cells(recs, {i: preds[i] for i in ids if i in preds})["end_to_end"]

    varianten = {
        "V2.0": {"dev379": metrik(base, rec_dev), "disjunkt320": metrik(base, rec_disj)},
        "V2.1": {"dev379": metrik(base_f, rec_dev), "disjunkt320": metrik(base_f, rec_disj)},
        "V2.0+Fallback_Lauf2": {"dev379": metrik(hyb2, rec_dev), "disjunkt320": metrik(hyb2, rec_disj)},
        "V2.1+Fallback_Lauf2": {"dev379": metrik(hyb2_f, rec_dev), "disjunkt320": metrik(hyb2_f, rec_disj)},
        "V2.0+Fallback_Lauf1": {"dev379": metrik(hyb1, rec_dev), "disjunkt320": metrik(hyb1, rec_disj)},
        "V2.1+Fallback_Lauf1": {"dev379": metrik(hyb1_f, rec_dev), "disjunkt320": metrik(hyb1_f, rec_disj)},
    }
    abweichung = {}
    for name, keys in (("V2.0", ("v2_dev", "v2_disj")), ("V2.1", ("v21_dev", "v21_disj"))):
        for split, key in zip(("dev379", "disjunkt320"), keys):
            got, soll = varianten[name][split], BEKANNT[key]
            abweichung[f"{name}_{split}"] = {
                "gleich": (got["tp"], got["fp"], got["fn"]) == soll[:3]
                and abs((got["f1"] or 0) - soll[3]) < 5e-7,
                "ist": [got["tp"], got["fp"], got["fn"], got["f1"]], "soll": list(soll),
            }

    lauf1: dict[str, dict] = {}
    for pfad in LAUF1:
        for zeile in load_jsonl(pfad):
            lauf1[str(zeile["record_id"])] = zeile
    lauf2 = {str(z["record_id"]): z for z in load_jsonl(LAUF2)}
    ids14 = sorted(lauf2)

    def keys(row: dict | None) -> set:
        return {(str(c.get("field") or ""), str(c.get("arm") or "")) for c in prediction_cells(row)}

    def werte(row: dict | None) -> set:
        return {(str(c.get("field") or ""), str(c.get("arm") or ""), zahl(c.get("value")))
                for c in prediction_cells(row)}

    pro_record = []
    for rid in ids14:
        rec, z1, z2 = by_id[rid], lauf1.get(rid), lauf2.get(rid)
        gold = len([c for c in gold_cells(rec) if zahl(c.get("value")) is not None])
        tp1, fp1 = bilanz(rec, status_cells(rec, z1))
        tp2, fp2 = bilanz(rec, status_cells(rec, z2))
        pro_record.append({
            "record_id": rid, "split": "dev379" if rid in dev else "disjunkt320", "goldzellen": gold,
            "lauf1_tp": tp1, "lauf1_fp": fp1, "lauf1_fn": gold - tp1,
            "lauf2_tp": tp2, "lauf2_fp": fp2, "lauf2_fn": gold - tp2,
            "menge_gleich": keys(z1) == keys(z2), "werte_gleich": werte(z1) == werte(z2),
            "lauf1_finish": (z1 or {}).get("finish_reason"), "lauf2_finish": (z2 or {}).get("finish_reason"),
            "lauf1_zellen": len(prediction_cells(z1)), "lauf2_zellen": len(prediction_cells(z2)),
            "lauf1_leer": not prediction_cells(z1), "lauf2_leer": not prediction_cells(z2),
            "lauf1_content_chars": (z1 or {}).get("content_chars"),
            "lauf2_content_chars": (z2 or {}).get("content_chars"),
            "lauf2_rchars": (z2 or {}).get("reasoning_chars"),
        })
    summe = {
        "lauf1": {k: sum(r[f"lauf1_{k}"] for r in pro_record) for k in ("tp", "fp", "fn")},
        "lauf2": {k: sum(r[f"lauf2_{k}"] for r in pro_record) for k in ("tp", "fp", "fn")},
        "goldzellen": sum(r["goldzellen"] for r in pro_record),
        "menge_gleich": sum(1 for r in pro_record if r["menge_gleich"]),
        "werte_gleich": sum(1 for r in pro_record if r["werte_gleich"]),
        "lauf1_leer": [r["record_id"] for r in pro_record if r["lauf1_leer"]],
        "lauf2_leer": [r["record_id"] for r in pro_record if r["lauf2_leer"]],
        "lauf1_length": [r["record_id"] for r in pro_record if r["lauf1_finish"] == "length"],
        "lauf2_length": [r["record_id"] for r in pro_record if r["lauf2_finish"] == "length"],
    }

    # 5) FP-Vergleich der 14 Records
    def fp_zellen(rid: str, row: dict | None) -> list[dict]:
        return [{"feld": z["field"], "arm": z["arm"], "wert": z["value"], "key": list(z["key"])}
                for z in status_cells(by_id[rid], row) if z["status"] == "fp"]

    fp1 = [dict(z, record_id=rid) for rid in ids14 for z in fp_zellen(rid, lauf1.get(rid))]
    fp2 = [dict(z, record_id=rid) for rid in ids14 for z in fp_zellen(rid, lauf2.get(rid))]
    fp1_keys = {(z["record_id"], z["feld"], z["arm"]) for z in fp1}
    fp2_keys = {(z["record_id"], z["feld"], z["arm"]) for z in fp2}
    fp1_werte = {(z["record_id"], z["feld"], z["arm"], z["wert"]) for z in fp1}
    fp2_werte = {(z["record_id"], z["feld"], z["arm"], z["wert"]) for z in fp2}
    fp_vergleich = {
        "lauf1_anzahl": len(fp1), "lauf2_anzahl": len(fp2),
        "auch_in_lauf2_schluessel": len(fp1_keys & fp2_keys),
        "auch_in_lauf2_wert_gleich": len(fp1_werte & fp2_werte),
        "nur_lauf1_schluessel": sorted(fp1_keys - fp2_keys),
        "neu_in_lauf2": sorted(fp2_keys - fp1_keys),
        "lauf1": sorted(fp1, key=lambda z: (z["record_id"], z["feld"])),
        "lauf2": sorted(fp2, key=lambda z: (z["record_id"], z["feld"])),
    }

    ergebnis = {
        "varianten": varianten,
        "abweichung_bekannter_zahlen": abweichung,
        "pro_record": pro_record,
        "summe14": summe,
        "fp_vergleich": {k: v for k, v in fp_vergleich.items() if k not in ("lauf1", "lauf2")},
        "fp_lauf1": fp_vergleich["lauf1"],
        "fp_lauf2": fp_vergleich["lauf2"],
    }
    (OUT / "eval_v22l.json").write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps(varianten, ensure_ascii=False, indent=1))
    print("ABWEICHUNG:", json.dumps({k: v["gleich"] for k, v in abweichung.items()}, ensure_ascii=False))
    print("Summe14:", json.dumps(summe, ensure_ascii=False))
    print("FP:", json.dumps(ergebnis["fp_vergleich"], ensure_ascii=False))
    for r in pro_record:
        print(f"  {r['record_id']:13} {r['split'][:4]} gold={r['goldzellen']:>2} "
              f"L1 {r['lauf1_tp']}/{r['lauf1_fp']}/{r['lauf1_fn']} L2 {r['lauf2_tp']}/{r['lauf2_fp']}/{r['lauf2_fn']} "
              f"menge_gleich={r['menge_gleich']} werte_gleich={r['werte_gleich']} "
              f"zellen {r['lauf1_zellen']}->{r['lauf2_zellen']} fin {r['lauf1_finish']}->{r['lauf2_finish']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
