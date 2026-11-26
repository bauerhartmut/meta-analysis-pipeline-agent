"""V2.2-D b) bis e): Hybrid-Auswertung, offline, nur lesend.

b) V2.0 | V2.1 | V2.0+Fallback | V2.1+Fallback je Dev379 und disjunkt320
c) FP-Zerlegung der 12 Fallback-FP (Feld nicht gefragt / anderer Wert / Arm vertauscht)
d) Pro Record der 14: TP/FP/FN, finish_reason, Tokens, reasoning_tokens
e) Streuung: zweite Antwort derselben Records unter gleichen Parametern?
"""
from __future__ import annotations
import glob
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "public_benchmark" / "extended_benchmark"))

from research_agent.harness_v3.evaluation import (
    arm_of, cell_key, gold_cells, load_jsonl, merge_predictions,
    prediction_cells, score_cells, status_cells, zahl,
)
from yun_full.validator import outcome_filter_minimal

OUT = Path(__file__).resolve().parent
RECORDS_FILE = REPO / "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl"
BASE_FILE = REPO / "public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/predictions_nachzug_20261122.jsonl"
HYBRID_FILE = OUT / "predictions_hybrid_v22d.jsonl"
B6_FILE = REPO / "data/harness_v4/phaseB_b6g_dev379/resolution.json"
TOL = 1e-6
BEKANNT = {
    "v2_dev": {"tp": 1086, "fp": 261, "fn": 385, "f1": 0.770759},
    "v21_dev": {"tp": 1086, "fp": 253, "fn": 385, "f1": 0.772954},
    "v2_disj": {"tp": 941, "fp": 250, "fn": 361, "f1": 0.754914},
    "v21_disj": {"tp": 941, "fp": 224, "fn": 361, "f1": 0.76287},
}


def filter_v21(records: dict[str, dict], preds: dict[str, dict]) -> tuple[dict[str, dict], list[dict]]:
    """Minimalfilter (mean-bei-binary) auf die Zellen jeder Zeile anwenden."""
    aus: dict[str, dict] = {}
    entfernt: list[dict] = []
    for rid, zeile in preds.items():
        rec = records.get(rid) or {}
        zellen = [
            {"field": str(c.get("field") or ""), "value": float(zahl(c.get("value")))}
            for c in prediction_cells(zeile) if zahl(c.get("value")) is not None
        ]
        behalten, weg = outcome_filter_minimal(rec, zellen)
        aus[rid] = {"record_id": rid, "predicted": {"cells": behalten}}
        for z in weg:
            entfernt.append({"record_id": rid, "field": z["field"], "value": z["value"]})
    return aus, entfernt


def fp_klasse(rec: dict, zelle: dict) -> dict:
    """Ordnet eine FP-Zelle einer der drei Kategorien zu."""
    key = zelle["key"]
    wert = zelle["value"]
    gold = [(cell_key(c), zahl(c.get("value"))) for c in gold_cells(rec) if zahl(c.get("value")) is not None]
    gold_keys = {k for k, _v in gold}
    feld, arm = key[0], key[1]
    if key in gold_keys:
        return {"klasse": "anderer_wert", "gold": [v for k, v in gold if k == key]}
    andere_arm = (feld, "comparator" if arm == "intervention" else "intervention")
    for k, v in gold:
        if k == andere_arm and abs(v - wert) <= TOL:
            return {"klasse": "arm_vertauscht", "gold": [v]}
    for k, v in gold:
        if k != key and abs(v - wert) <= TOL:
            return {"klasse": "anderer_wert", "hinweis": "wert_anderer_schluessel", "von": list(k)}
    if feld not in {k[0] for k in gold_keys}:
        return {"klasse": "feld_nicht_gefragt", "gold_felder": sorted({k[0] for k in gold_keys})}
    return {"klasse": "feld_nicht_gefragt", "hinweis": "feld_im_gold_nur_anderer_arm"}


def main() -> int:
    records = load_jsonl(RECORDS_FILE)
    by_id = {str(r.get("record_id") or ""): r for r in records}
    dev_ids = [str(r.get("record_id") or "") for r in json.loads(B6_FILE.read_text(encoding="utf-8")).get("runs", [])]
    dev_set = set(dev_ids)
    disj_ids = sorted(set(by_id) - dev_set)
    rec_dev = [by_id[i] for i in dev_ids if i in by_id]
    rec_disj = [by_id[i] for i in disj_ids]

    base = merge_predictions(load_jsonl(BASE_FILE))
    hybrid = merge_predictions(load_jsonl(HYBRID_FILE))
    base_f, weg_base = filter_v21(by_id, base)
    hyb_f, weg_hyb = filter_v21(by_id, hybrid)

    def metrik(preds: dict[str, dict], recs: list) -> dict:
        return score_cells(recs, {i: preds[i] for i in (str(r.get("record_id")) for r in recs) if i in preds})["end_to_end"]

    varianten = {
        "V2.0": {"dev379": metrik(base, rec_dev), "disjunkt320": metrik(base, rec_disj)},
        "V2.1": {"dev379": metrik(base_f, rec_dev), "disjunkt320": metrik(base_f, rec_disj)},
        "V2.0+Fallback": {"dev379": metrik(hybrid, rec_dev), "disjunkt320": metrik(hybrid, rec_disj)},
        "V2.1+Fallback": {"dev379": metrik(hyb_f, rec_dev), "disjunkt320": metrik(hyb_f, rec_disj)},
    }
    abweichung = {}
    for name, key_dev, key_disj in (("V2.0", "v2_dev", "v2_disj"), ("V2.1", "v21_dev", "v21_disj")):
        for split, ref in (("dev379", key_dev), ("disjunkt320", key_disj)):
            got = varianten[name][split]
            soll = BEKANNT[ref]
            gleich = all(got[k] == soll[k] for k in ("tp", "fp", "fn")) and abs((got["f1"] or 0) - soll["f1"]) < 5e-7
            abweichung[f"{name}_{split}"] = {"gleich": gleich, "ist": {k: got[k] for k in ("tp", "fp", "fn", "f1")}, "soll": soll}

    # c) FP der Fallback-Zeilen
    fallback_ids = [i for i in sorted(by_id) if (hybrid.get(i) or {}).get("provenienz", {}).get("basis_zeile_ersetzt")]
    fp_liste = []
    for rid in fallback_ids:
        rec = by_id[rid]
        for zelle in status_cells(rec, hybrid.get(rid)):
            if zelle["status"] != "fp":
                continue
            info = fp_klasse(rec, zelle)
            gestrichen = any(e["record_id"] == rid and e["field"] == zelle["field"]
                             and abs(e["value"] - zelle["value"]) <= TOL for e in weg_hyb)
            fp_liste.append({
                "record_id": rid,
                "field": zelle["field"],
                "arm": zelle["arm"],
                "wert": zelle["value"],
                "klasse": info["klasse"],
                "detail": {k: v for k, v in info.items() if k != "klasse"},
                "v21_streicht": gestrichen,
                "split": "dev379" if rid in dev_set else "disjunkt320",
            })

    # d) Pro Record
    pro_record = []
    for rid in fallback_ids:
        rec = by_id[rid]
        zeile = hybrid.get(rid) or {}
        zellen = status_cells(rec, zeile)
        tp = sum(1 for z in zellen if z["status"] == "tp")
        fp = sum(1 for z in zellen if z["status"] == "fp")
        gold = len([c for c in gold_cells(rec) if zahl(c.get("value")) is not None])
        pro_record.append({
            "record_id": rid,
            "split": "dev379" if rid in dev_set else "disjunkt320",
            "tp": tp, "fp": fp, "fn": gold - tp, "goldzellen": gold,
            "finish_reason": zeile.get("finish_reason"),
            "content_chars": zeile.get("content_chars"),
            "completion_tokens": zeile.get("completion_tokens"),
            "reasoning_tokens": zeile.get("reasoning_tokens"),
            "parse_error": zeile.get("parse_error"),
            "quelle": (zeile.get("provenienz") or {}).get("quelle"),
        })

    # e) Streuung: gleiche Records, gleiche Parameter, zweite Antwort?
    gleiche: dict[str, list] = {}
    for pfad in glob.glob(str(REPO / "public_benchmark/extended_benchmark/runs" / "*" / "predictions.jsonl")):
        for zeile in load_jsonl(Path(pfad)):
            rid = str(zeile.get("record_id") or "")
            params = zeile.get("gateway_params") or {}
            if rid in fallback_ids and params.get("reasoning_effort") == "low" and zeile.get("http_status") == 200:
                gleiche.setdefault(rid, []).append({
                    "lauf": Path(pfad).parent.name,
                    "zellen": len(prediction_cells(zeile)),
                    "content_chars": zeile.get("content_chars"),
                    "completion_tokens": zeile.get("completion_tokens"),
                    "reasoning_tokens": zeile.get("reasoning_tokens"),
                })
    streuung = {rid: laeufe for rid, laeufe in gleiche.items() if len(laeufe) > 1}

    ergebnis = {
        "varianten": varianten,
        "abweichung_bekannter_zahlen": abweichung,
        "v21_entfernt": {"dev379": sum(1 for e in weg_base if e["record_id"] in dev_set),
                         "disjunkt320": sum(1 for e in weg_base if e["record_id"] not in dev_set)},
        "fallback_ids": fallback_ids,
        "fallback_fp": fp_liste,
        "fallback_fp_klassen": {k: sum(1 for f in fp_liste if f["klasse"] == k)
                                for k in ("feld_nicht_gefragt", "anderer_wert", "arm_vertauscht")},
        "fallback_fp_v21_gestrichen": sum(1 for f in fp_liste if f["v21_streicht"]),
        "pro_record": pro_record,
        "streuung_kandidaten": gleiche,
        "streuung_mehrfach": streuung,
    }
    (OUT / "eval_v22d.json").write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps(varianten, ensure_ascii=False, indent=1))
    print("ABWEICHUNG:", json.dumps({k: v["gleich"] for k, v in abweichung.items()}, ensure_ascii=False))
    print("FP-Klassen:", json.dumps(ergebnis["fallback_fp_klassen"], ensure_ascii=False),
          "| v21 streicht:", ergebnis["fallback_fp_v21_gestrichen"])
    print("Streuung mehrfach:", sorted(streuung), "| Kandidaten:", {k: len(v) for k, v in gleiche.items()})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
