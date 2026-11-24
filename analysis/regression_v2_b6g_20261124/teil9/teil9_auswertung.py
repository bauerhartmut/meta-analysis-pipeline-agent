"""Teil 9: Retry-Pilot-Auswertung (offline, deterministisch).

Vorab festgelegte Regeln (identisch in zusammenfassung_teil9.md):
- 19 Pilot-Records: V2-Nachzug leer wegen length/kein_json oder Timeout.
- Merge nur hier: Pilot-Zellen ersetzen die V2-Zellen dieser Records,
  Rest unveraendert. Scorer identisch zu evaluation.py (Feld+Arm, TOL=1e-6).
- Kosten aus versuche.jsonl (usage-Felder, elapsed_s, Aufrufe).
Seed 20261124. Kein Modellaufruf, kein Netz.
"""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from research_agent.harness_v3.evaluation import (  # noqa: E402
    cell_key,
    load_jsonl,
    merge_predictions,
    zahl,
)

OUT = Path(__file__).resolve().parent
V2_FILE = REPO / "public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/predictions_nachzug_20261122.jsonl"
PILOT = REPO / "public_benchmark/extended_benchmark/runs/v2_retry_pilot_20261124/predictions.jsonl"
VERSUCHE = REPO / "public_benchmark/extended_benchmark/runs/v2_retry_pilot_20261124/versuche.jsonl"
SETS699 = REPO / "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl"


def same(a: float, b: float) -> bool:
    return abs(a - b) <= 1e-6


def preds_of(row: dict | None) -> list:
    if not row:
        return []
    out = []
    for cell in (((row.get("predicted") or {}).get("cells")) or row.get("rows") or []):
        v = zahl(cell.get("value"))
        if v is not None:
            out.append({"field": str(cell.get("field") or ""), "value": float(v)})
    return out


def score(records: list, pred_map: dict) -> tuple[dict, dict]:
    tot = Counter()
    per = defaultdict(Counter)
    for r in records:
        rid = str(r.get("record_id") or "")
        gold = [{"field": str(c.get("field") or ""), "value": float(zahl(c.get("value")))}
                for c in ((r.get("gold") or {}).get("cells") or []) if zahl(c.get("value")) is not None]
        preds = pred_map.get(rid, [])
        used = [False] * len(preds)
        for g in gold:
            gk = cell_key({"field": g["field"]})
            hit = False
            for pi, p in enumerate(preds):
                if used[pi]:
                    continue
                if cell_key({"field": p["field"]}) != gk:
                    continue
                if same(p["value"], g["value"]):
                    used[pi] = True
                    hit = True
                    break
            if hit:
                tot["tp"] += 1
                per[g["field"]]["tp"] += 1
            else:
                tot["fn"] += 1
                per[g["field"]]["fn"] += 1
        for pi, p in enumerate(preds):
            if not used[pi]:
                tot["fp"] += 1
                per[p["field"]]["fp"] += 1
    return tot, per


def prf(tp: int, fp: int, fn: int):
    p = tp / (tp + fp) if (tp + fp) else None
    r = tp / (tp + fn) if (tp + fn) else None
    f1 = (2 * p * r / (p + r)) if (p and r and (p + r)) else None
    return p, r, f1


def main() -> int:
    import json as _j
    res = _j.loads((REPO / "data/harness_v4/phaseB_b6g_dev379/resolution.json").read_text(encoding="utf-8"))
    dev_set = {str(r.get("record_id")) for r in res["runs"]}
    base_recs = load_jsonl(SETS699)
    by_id = {str(r.get("record_id") or ""): r for r in base_recs}
    v2_rows = {str(r.get("record_id") or ""): r for r in load_jsonl(V2_FILE)}
    pilot_rows = {str(r.get("record_id") or ""): r for r in load_jsonl(PILOT)}
    versuche = [json.loads(l) for l in VERSUCHE.read_text(encoding="utf-8").splitlines() if l.strip()]
    disj_ids = sorted(set(by_id) - dev_set)

    # 1. Record-Liste + Versuchsergebnis
    liste = []
    for rid in sorted(pilot_rows):
        vrow = v2_rows.get(rid, {}) or {}
        cells = preds_of(pilot_rows.get(rid))
        rec = by_id.get(rid, {})
        goldn = sum(1 for c in ((rec.get("gold") or {}).get("cells") or []) if zahl(c.get("value")) is not None)
        att = [v for v in versuche if v["record_id"] == rid]
        liste.append({
            "record_id": rid, "menge": "dev379" if rid in dev_set else "disjunkt320",
            "v2_rohstatus": f"{vrow.get('finish_reason') or ''}/{vrow.get('parse_error') or ''}",
            "goldzellen": goldn, "versuche": len(att),
            "rohstatus_versuch1": f"{(att[0].get('finish_reason') or '')}/{(att[0].get('parse_error') or '')}" if att else "",
            "rohstatus_versuch2": f"{(att[1].get('finish_reason') or '')}/{(att[1].get('parse_error') or '')}" if len(att) > 1 else "",
            "pilot_zellen": len(cells),
        })
    liste.sort(key=lambda d: (d["menge"], d["record_id"]))
    with open(OUT / "pilot_records.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(liste[0].keys()))
        w.writeheader()
        w.writerows(liste)

    # 2. Merge + Score vorher/nachher
    basis_map = {rid: preds_of(v2_rows.get(rid)) for rid in by_id}
    merge_map = dict(basis_map)
    for rid, prow in pilot_rows.items():
        if rid in merge_map:
            merge_map[rid] = preds_of(prow)
    dev_recs = [by_id[i] for i in sorted(dev_set) if i in by_id]
    disj_recs = [by_id[i] for i in disj_ids if i in by_id]
    for name, recs in (("dev379", dev_recs), ("disjunkt320", disj_recs)):
        for label, mp in (("vorher", basis_map), ("nachher", merge_map)):
            tot, per = score(recs, mp)
            p, r, f1 = prf(tot["tp"], tot["fp"], tot["fn"])
            print(f"{name} {label}: tp={tot['tp']} fp={tot['fp']} fn={tot['fn']} "
                  f"P={p:.4f} R={r:.4f} F1={f1:.4f}")
    tb, pb = score(dev_recs, basis_map)
    tm, pm = score(dev_recs, merge_map)
    with open(OUT / "merge_felder.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["feld", "vorher_tp", "vorher_fp", "vorher_fn", "nachher_tp", "nachher_fp", "nachher_fn"])
        for fld in sorted(set(pb) | set(pm)):
            w.writerow([fld, pb[fld]["tp"], pb[fld]["fp"], pb[fld]["fn"],
                        pm[fld]["tp"], pm[fld]["fp"], pm[fld]["fn"]])

    # 3. Kosten
    kosten = {
        "aufrufe": len(versuche),
        "records": len({v["record_id"] for v in versuche}),
        "prompt_tokens": sum(v.get("prompt_tokens") or 0 for v in versuche),
        "completion_tokens": sum(v.get("completion_tokens") or 0 for v in versuche),
        "dauer_s": round(sum(v.get("elapsed_s") or 0 for v in versuche), 1),
        "http429": sum(1 for v in versuche if v.get("http_status") == 429),
        "versuch2_noetig": sum(1 for v in versuche if v.get("versuch") == 2),
    }
    kosten["tokens_gesamt"] = kosten["prompt_tokens"] + kosten["completion_tokens"]
    (OUT / "pilot_kosten.json").write_text(json.dumps(kosten, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(kosten, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
