"""Teil 7: Fehlende V2-Felder und Zeitpunkt (offline, deterministisch).

Vorab festgelegte Regeln (identisch in zusammenfassung_teil7.md):
- Missing-Menge: V2-FN mit Muster 'keine V2-Ausgabe im Feld' aus Teil 5
  (Dev 379: 206, disjunkt 320: zugehoerige FN werden im Skript neu bestimmt).
- (a) explizit vs still: Roh-Content enthaelt den Feldnamen UND (null als Wert
  oder Woerter nicht_gefunden/not_found/not reported/missing/nicht berichtet)
  -> explizit; sonst still.
- (d) fast alle = mindestens 6 fehlende Felder im selben Record.
- (2) fehlgeschlagen = Zeile ohne verwertbare Zellen (predicted.cells und
  rows leer). Mehrfach-Fehlschlag = record_id kommt in vorhandenen V2-Dateien
  mehr als einmal vor (Nachzug 699 Zeilen/699 IDs plus dev40/dev40b/25-Dateien
  als andere Laeufe gezaehlt, aber als Nicht-V2 markiert).
- Fundstellenart/Outcome-Typ aus Teil-5-Tabelle uebernommen.
Seed 20261124. Kein Modellaufruf, kein Netz.
"""
from __future__ import annotations

import csv
import json
import random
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

SEED = 20261124
OUT = Path(__file__).resolve().parent
V2_FILE = REPO / "public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/predictions_nachzug_20261122.jsonl"
SETS699 = REPO / "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl"
B6_FILE = REPO / "data/harness_v4/phaseB_b6g_dev379/resolution.json"
EXTRA_V2 = [
    "data/harness_v3/model_run_dev40_20261122/answers.jsonl",
    "data/harness_v3/model_run_dev40b_20261122/answers.jsonl",
    "data/harness_v3/model_run_25_20261123/answers.jsonl",
]
EXPLIZIT = ["nicht_gefunden", "not_found", "not reported", "not reported", "missing", "nicht berichtet", "n/a"]


def gold_list(record: dict) -> list:
    out = []
    for cell in ((record.get("gold") or {}).get("cells") or []):
        v = zahl(cell.get("value"))
        if v is None:
            continue
        out.append({"field": str(cell.get("field") or ""), "value": float(v),
                    "raw": str(cell.get("raw") or cell.get("value"))})
    return out


def match_gold(gold: list, preds: list):
    used = [False] * len(preds)
    hit = [False] * len(gold)
    for gi, g in enumerate(gold):
        gk = cell_key({"field": g["field"]})
        for pi, p in enumerate(preds):
            if used[pi]:
                continue
            if cell_key({"field": p["field"]}) != gk:
                continue
            if abs(p["value"] - g["value"]) <= 1e-6:
                used[pi] = True
                hit[gi] = True
                break
    return hit, used


def main() -> int:
    base_recs = load_jsonl(SETS699)
    by_id = {str(r.get("record_id") or ""): r for r in base_recs}
    v2_rows_list = load_jsonl(V2_FILE)
    v2_rows = {str(r.get("record_id") or ""): r for r in v2_rows_list}
    v2_by_id = merge_predictions(v2_rows_list)
    res = json.loads(B6_FILE.read_text(encoding="utf-8"))
    dev_ids = [str(r.get("record_id") or "") for r in res["runs"]]
    dev_set = set(dev_ids)
    disj_ids = sorted(set(by_id) - dev_set)

    def v2_preds(rid: str) -> list:
        row = v2_by_id.get(rid)
        if not row:
            return []
        out = []
        for cell in (((row.get("predicted") or {}).get("cells")) or row.get("rows") or []):
            v = zahl(cell.get("value"))
            if v is not None:
                out.append({"field": str(cell.get("field") or ""), "value": float(v)})
        return out

    # Missing-Mengen bestimmen (konsistent mit Teil 5)
    fn5 = list(csv.DictReader(open(REPO / "analysis/regression_v2_b6g_20261124/teil5/v2_fn_385.csv", encoding="utf-8")))
    missing_dev = [r for r in fn5 if r["muster"] == "keine V2-Ausgabe im Feld"]
    # disjunkt neu bestimmen
    missing_disj = []
    for rid in disj_ids:
        rec = by_id.get(rid)
        if rec is None:
            continue
        gold = gold_list(rec)
        vp = v2_preds(rid)
        h, _ = match_gold(gold, vp)
        have = {p["field"] for p in vp}
        for gi, g in enumerate(gold):
            if not h[gi] and g["field"] not in have:
                missing_disj.append({"record_id": rid, "field": g["field"], "gold_value": g["value"],
                                     "gold_raw": g["raw"]})

    def klass_explizit(rid: str, field: str) -> str:
        row = v2_rows.get(rid, {}) or {}
        content = str(row.get("content") or "")
        low = content.lower()
        if field.lower() in low and (": null" in low or any(s in low for s in EXPLIZIT)):
            return "explizit"
        return "still"

    for name, miss in (("dev379", missing_dev), ("disjunkt320", missing_disj)):
        rows = []
        for r in miss:
            rid = r["record_id"]
            fld = r["field"]
            arm = "intervention" if fld.startswith("intervention") else "comparator"
            rec = by_id.get(rid, {})
            run_doc = ""
            for run in res["runs"]:
                if str(run.get("record_id")) == rid:
                    run_doc = str(run.get("document_id") or "")
                    break
            otype = str(((rec.get("context") or {}).get("outcome_type")) or "nicht geprüft")
            rows.append({
                "record_id": rid, "document_id": run_doc or str((rec.get("document") or {}).get("id") or ""),
                "field": fld, "arm": arm,
                "gold_value": r.get("gold_value") or r.get("gold_value", ""),
                "erwaehnung": klass_explizit(rid, fld),
                "outcome_type": otype,
            })
        # Fundstellenart aus Teil 5 joinen
        fund = {(x["record_id"], x["field"]): x["fundstellenart"] for x in fn5}
        for r in rows:
            r["fundstellenart"] = fund.get((r["record_id"], r["field"]), "")
            row = v2_rows.get(r["record_id"], {}) or {}
            r["rohauszug"] = str(row.get("content") or "")[:300]
        rows.sort(key=lambda d: (d["record_id"], d["field"]))
        with open(OUT / f"fehlendes_feld_{name}.csv", "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)

    # 1d. fast alle
    for name, fname in (("dev379", "fehlendes_feld_dev379.csv"), ("disjunkt320", "fehlendes_feld_disjunkt320.csv")):
        rows = list(csv.DictReader(open(OUT / fname, encoding="utf-8")))
        by_rec = Counter(r["record_id"] for r in rows)
        print(name, "fast_alle_ge6", sum(1 for _r, c in by_rec.items() if c >= 6),
              "max", max(by_rec.values()) if by_rec else 0)

    # 2. leere Zeilen
    for name, ids in (("dev379", dev_ids), ("disjunkt320", disj_ids)):
        leer = []
        for rid in ids:
            row = v2_rows.get(rid)
            cells = (((row.get("predicted") or {}).get("cells")) if row else None) or ((row.get("rows") or []) if row else [])
            if not cells:
                leer.append({"record_id": rid,
                             "finish_reason": str((row or {}).get("finish_reason") or ""),
                             "parse_error": str((row or {}).get("parse_error") or ""),
                             "error": str((row or {}).get("error") or ""),
                             "failed": str(bool((row or {}).get("failed"))),
                             "fehlerklasse": str((row or {}).get("fehlerklasse") or ""),
                             "prompt_version": str((row or {}).get("prompt_version") or ""),
                             "max_tokens": str(((row or {}).get("gateway_params") or {}).get("max_tokens") or "")})
        leer.sort(key=lambda d: d["record_id"])
        with open(OUT / f"leere_zeilen_{name}.csv", "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(leer[0].keys()) if leer else ["hinweis"])
            w.writeheader()
            if leer:
                w.writerows(leer)
            else:
                w.writerow({"hinweis": "keine"})
    # mehrfach fehlgeschlagen ueber Dateien
    counts = Counter()
    for rid in v2_rows:
        counts[rid] += 1
    for rel in EXTRA_V2:
        p = REPO / rel
        if not p.is_file():
            continue
        with open(p, encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    try:
                        counts[str(json.loads(line).get("record_id") or "")] += 1
                    except ValueError:
                        pass
    multi = {k: v for k, v in counts.items() if v > 1}
    # davon mit leerer V2-Zeile im Nachzug
    multi_leer = []
    for rid, c in sorted(multi.items()):
        row = v2_rows.get(rid, {}) or {}
        cells = (((row.get("predicted") or {}).get("cells")) or row.get("rows") or [])
        if not cells:
            multi_leer.append({"record_id": rid, "zeilen_gesamt": c,
                               "prompt_version": str(row.get("prompt_version") or ""),
                               "max_tokens": str((row.get("gateway_params") or {}).get("max_tokens") or "")})
    with open(OUT / "mehrfach_zeilen.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["record_id", "zeilen_gesamt", "prompt_version", "max_tokens"])
        w.writeheader()
        w.writerows(multi_leer)

    # 1e. Beispiele
    rng = random.Random(SEED)
    beispiele = []
    for fname in ("fehlendes_feld_dev379.csv", "fehlendes_feld_disjunkt320.csv"):
        rows = list(csv.DictReader(open(OUT / fname, encoding="utf-8")))
        top = [p for p, _c in Counter((r["field"], r["erwaehnung"]) for r in rows).most_common(3)]
        for fld, erw in top:
            pool = [r for r in rows if r["field"] == fld and r["erwaehnung"] == erw]
            for r in rng.sample(pool, min(5, len(pool))):
                beispiele.append({"menge": fname, "muster": f"{fld}/{erw}", **{k: r[k] for k in
                                  ("record_id", "field", "gold_value", "fundstellenart", "rohauszug")}})
    with open(OUT / "beispiele_fehlendes_feld.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(beispiele[0].keys()))
        w.writeheader()
        w.writerows(beispiele)
    print("beispiele", len(beispiele))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
