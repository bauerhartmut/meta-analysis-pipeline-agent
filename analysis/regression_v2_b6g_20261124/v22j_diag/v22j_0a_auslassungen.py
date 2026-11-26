"""V2.2-J, Phase 0a: von den 25 echten Auslassungen — nicht ausgegeben oder falscher Wert?

Nur lesend. Fuer jede der 25 Zellen (Klasse A/B, Zustand "echte Auslassung",
also Zeile hat Zellen, aber kein group_size-TP) wird geprueft, ob die Antwort
fuer denselben Arm eine group_size-Zelle enthaelt:
  - keine Zelle        -> "nicht_ausgegeben" (reiner FN)
  - Zelle mit Wert     -> "falscher_wert" (FP+FN-Paar)
Zusaetzlich werden die 32 leeren V2-Zeilen (finish_reason stop, cells leer)
ermittelt und als ID-Liste abgelegt.
"""
from __future__ import annotations
import json
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "public_benchmark" / "extended_benchmark"))

from research_agent.harness_v3.evaluation import (
    gold_cells, load_jsonl, merge_predictions, prediction_cells, status_cells, zahl,
)

OUT = Path(__file__).resolve().parent
RECORDS_FILE = REPO / "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl"
V2_FILE = REPO / "public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/predictions_nachzug_20261122.jsonl"
EXPLIZIT = REPO / "analysis/regression_v2_b6g_20261124/v22g_explizit/v22g_explizit.json"
B6_FILE = REPO / "data/harness_v4/phaseB_b6g_dev379/resolution.json"


def main() -> int:
    records = {str(r["record_id"]): r for r in load_jsonl(RECORDS_FILE)}
    v2 = merge_predictions(load_jsonl(V2_FILE))
    expl = json.loads(EXPLIZIT.read_text(encoding="utf-8"))["zellen"]
    dev_set = {str(r["record_id"]) for r in json.loads(B6_FILE.read_text(encoding="utf-8"))["runs"]}

    def zustand(rid: str) -> str:
        zeile = v2.get(rid) or {}
        if zeile.get("finish_reason") == "length":
            return "length"
        if not prediction_cells(zeile):
            return "leere_antwort"
        if any(z["status"] == "tp" and z["field"].endswith("group_size")
               for z in status_cells(records[rid], zeile)):
            return "group_size_vorhanden"
        return "echte_auslassung"

    faelle = []
    for z in expl:
        if z["klasse"] not in ("A", "B"):
            continue
        rid = z["record_id"]
        if zustand(rid) != "echte_auslassung":
            continue
        feld = z["arm"] + "_group_size"
        pred = [c for c in prediction_cells(v2[rid])
                if str(c.get("field") or "").strip() == feld]
        gold = [c for c in gold_cells(records[rid])
                if str(c.get("field") or "").strip() == feld]
        gold_wert = zahl(gold[0].get("value")) if gold else None
        if not pred:
            art = "nicht_ausgegeben"
        else:
            art = "falscher_wert"
        faelle.append({
            "record_id": rid,
            "split": z["split"],
            "dokument": z["dokument"],
            "arm": z["arm"],
            "feld": feld,
            "klasse": z["klasse"],
            "art": art,
            "gold_wert": gold_wert,
            "pred_werte": [zahl(c.get("value")) for c in pred],
            "pred_status": [s["status"] for s in status_cells(records[rid], v2[rid]) if s["field"] == feld],
        })

    je_split = {s: dict(Counter(f["art"] for f in faelle if f["split"] == s))
                for s in ("dev379", "disjunkt320")}
    leer_ids = []
    for rid, zeile in v2.items():
        if zeile.get("finish_reason") == "stop" and not prediction_cells(zeile):
            leer_ids.append(rid)
    leer_ids.sort()
    leer_split = dict(Counter("dev379" if rid in dev_set else "disjunkt320" for rid in leer_ids))

    res = {
        "zellen": len(faelle),
        "gesamt": dict(Counter(f["art"] for f in faelle)),
        "je_split": je_split,
        "faelle": faelle,
        "leere_zeilen": {"anzahl": len(leer_ids), "je_split": leer_split, "ids": leer_ids},
    }
    (OUT / "v22j_0a_auslassungen.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "ids_leer_stop.txt").write_text("\n".join(leer_ids) + "\n", encoding="utf-8")

    print("Zellen:", res["zellen"], res["gesamt"])
    print("je Split:", je_split)
    print("leere stop-Zeilen:", len(leer_ids), leer_split)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
