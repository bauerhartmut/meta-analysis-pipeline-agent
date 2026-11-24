"""Teil 4: Uebereinstimmungs-Analyse V2 gegen B6g auf Dev 379 (offline, deterministisch).

Vorab fixierte Regeln (identisch in zusammenfassung_teil4.md):
- V2-Grundmenge: alle V2-Vorhersagezellen der 379 Dev-Records (1.347).
- B6-Status je (Record, Feld): B6 gibt genau dann "etwas aus", wenn die
  Resolutionszelle status resolved mit Wert hat.
  (a) Uebereinstimmung: B6-Wert vorhanden und |V2-B6| <= TOLERANCE.
  (b) Abweichung: B6-Wert vorhanden und verschieden.
  (c) nichts: kein B6-Wert (conflicting/not_found/fehlend).
- Gleichheit und TP/FP nach evaluation.py (cell_key Feld+Arm, TOLERANCE 1e-6,
  Greedy-Verbrauch je Record).
- Kopfangabe ja = B6-Reason enthaelt "kopf_1", sonst nein.
- S1: bei (b) gewinnt B6 genau bei E1 mit Kopfangabe, sonst V2; (a)/(c) unveraendert.
- S2: wie S1, aber nur fuer group_size-Felder, sonst V2.
- S3: V2-Zellen mit (b) bei E1/Kopf werden gestrichen, nicht ersetzt.
- Ersetzung je (Record, Feld): alle V2-Zellen des Feldes werden durch genau
  eine B6-Zelle ersetzt (S1/S2) bzw. gestrichen (S3).
- Obergrenze: alle V2-FP in (a)/(b) streichen, TP unveraendert (rechnerisch).
- "Gar nicht pruefbar": V2-FP in (c) mit leerer Alternativenliste UND
  (kein fehlermatrix-Eintrag oder value_candidates_total == 0).
Seed nicht noetig (keine Auswahl). Kein Modellaufruf, kein Netz.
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
    TOLERANCE,
    cell_key,
    load_jsonl,
    merge_predictions,
    zahl,
)

OUT = Path(__file__).resolve().parent
RECORDS_FILE = REPO / "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl"
V2_FILE = REPO / "public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/predictions_nachzug_20261122.jsonl"
B6_FILE = REPO / "data/harness_v4/phaseB_b6g_dev379/resolution.json"
FEHLER_FILE = REPO / "data/harness_v4/phaseA_diagnose_b6g/fehlermatrix.jsonl"
FIELDS = [
    "intervention_group_size", "intervention_events",
    "intervention_mean", "intervention_standard_deviation",
    "comparator_group_size", "comparator_events",
    "comparator_mean", "comparator_standard_deviation",
]


def same(a: float, b: float) -> bool:
    return abs(a - b) <= TOLERANCE


def gold_list(record: dict) -> list:
    out = []
    for cell in ((record.get("gold") or {}).get("cells") or []):
        v = zahl(cell.get("value"))
        if v is None:
            continue
        out.append({"field": str(cell.get("field") or ""), "value": float(v)})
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
            if same(p["value"], g["value"]):
                used[pi] = True
                hit[gi] = True
                break
    return hit, used


def prf(tp: int, fp: int, fn: int):
    p = tp / (tp + fp) if (tp + fp) else None
    r = tp / (tp + fn) if (tp + fn) else None
    f = (2 * p * r / (p + r)) if (p is not None and r is not None and (p + r)) else None
    return p, r, f


def main() -> int:
    records = load_jsonl(RECORDS_FILE)
    by_id = {str(r.get("record_id") or ""): r for r in records}
    v2_by_id = merge_predictions(load_jsonl(V2_FILE))
    payload = json.loads(B6_FILE.read_text(encoding="utf-8"))
    runs = payload.get("runs", [])
    run_by_id = {str(r.get("record_id") or ""): r for r in runs}
    dev_ids = [str(r.get("record_id") or "") for r in runs]
    fehler = {}
    for line in FEHLER_FILE.read_text(encoding="utf-8").splitlines():
        if line.strip():
            e = json.loads(line)
            fehler[(str(e.get("record_id")), str(e.get("field")))] = e

    def v2_cells(rid: str) -> list:
        row = v2_by_id.get(rid)
        if not row:
            return []
        out = []
        for cell in (((row.get("predicted") or {}).get("cells")) or row.get("rows") or []):
            v = zahl(cell.get("value"))
            if v is not None:
                out.append({"field": str(cell.get("field") or ""), "value": float(v)})
        return out

    # V2-TP/FP je Zelle bestimmen (Greedy je Record)
    v2_used: dict[str, list] = {}
    for rid in dev_ids:
        rec = by_id.get(rid)
        if rec is None:
            v2_used[rid] = []
            continue
        _h, u = match_gold(gold_list(rec), v2_cells(rid))
        v2_used[rid] = u

    # 1. je V2-Zelle B6-Status
    rows = []
    for rid in dev_ids:
        run = run_by_id.get(rid, {})
        bcells = run.get("cells") or {}
        for pi, p in enumerate(v2_cells(rid)):
            bcell = bcells.get(p["field"], {})
            bval = zahl(bcell.get("value")) if bcell.get("status") == "resolved" else None
            if bval is not None:
                grp = "a" if same(float(bval), p["value"]) else "b"
            else:
                grp = "c"
            rows.append({
                "record_id": rid, "field": p["field"], "v2_value": p["value"],
                "v2_tp": "TP" if v2_used[rid][pi] else "FP",
                "gruppe": grp,
                "b6_status": str(bcell.get("status") or "fehlt"),
                "b6_value": (float(bval) if bval is not None else ""),
                "b6_evidenz": (str(bcell.get("evidence_class") or "") if grp in ("a", "b") else ""),
                "b6_kopf": ("ja" if "kopf_1" in str(bcell.get("reason") or "") else ("nein" if grp in ("a", "b") else "")),
            })
    with open(OUT / "v2_zellen_gruppen.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    # 2. Abweichungen: wer richtig (B6-richtig aus Artefakten: B6-TP-Match je Record/Feld)
    b6_hit: dict[tuple, bool] = {}
    for rid in dev_ids:
        rec = by_id.get(rid)
        if rec is None:
            continue
        gold = gold_list(rec)
        run = run_by_id.get(rid, {})
        bcells = run.get("cells") or {}
        for g in gold:
            c = bcells.get(g["field"], {})
            bv = zahl(c.get("value")) if c.get("status") == "resolved" else None
            b6_hit[(rid, g["field"])] = bool(bv is not None and same(float(bv), g["value"]))
    dev_out = []
    for r in rows:
        if r["gruppe"] != "b":
            continue
        v2_ok = r["v2_tp"] == "TP"
        b6_ok = bool(b6_hit.get((r["record_id"], r["field"]), False))
        if v2_ok and not b6_ok:
            wer = "V2"
        elif b6_ok and not v2_ok:
            wer = "B6"
        elif not v2_ok and not b6_ok:
            wer = "keiner"
        else:
            wer = "beide (nicht erwartet)"
        dev_out.append({**r, "richtig": wer})
    with open(OUT / "abweichungen_wer_richtig.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(dev_out[0].keys()))
        w.writeheader()
        w.writerows(dev_out)

    # 3. Simulationen: finale Vorhersagelisten je Record bauen
    def final_lists(mode: str) -> dict[str, list]:
        out: dict[str, list] = {}
        for rid in dev_ids:
            run = run_by_id.get(rid, {})
            bcells = run.get("cells") or {}
            by_field: dict[str, list] = defaultdict(list)
            for p in v2_cells(rid):
                by_field[p["field"]].append(p)
            fin = []
            for fld, cells in by_field.items():
                bcell = bcells.get(fld, {})
                bval = zahl(bcell.get("value")) if bcell.get("status") == "resolved" else None
                if bval is None:
                    fin.extend(cells)
                    continue
                same_flag = any(same(float(bval), c["value"]) for c in cells)
                if same_flag:
                    fin.extend(cells)
                    continue
                ev = str(bcell.get("evidence_class") or "")
                kopf = "kopf_1" in str(bcell.get("reason") or "")
                e1kopf = ev == "E1" and kopf
                if mode == "S1" and e1kopf:
                    fin.append({"field": fld, "value": float(bval)})
                elif mode == "S2" and e1kopf and fld in ("intervention_group_size", "comparator_group_size"):
                    fin.append({"field": fld, "value": float(bval)})
                elif mode == "S3" and e1kopf:
                    pass
                else:
                    fin.extend(cells)
            out[rid] = fin
        return out

    sim_summary = {}
    sim_field_rows = []
    for mode in ("S1", "S2", "S3"):
        fl = final_lists(mode)
        t_tp = t_fp = t_fn = 0
        pf: dict[str, Counter] = defaultdict(Counter)
        for rid in dev_ids:
            rec = by_id.get(rid)
            if rec is None:
                continue
            gold = gold_list(rec)
            preds = fl[rid]
            h, u = match_gold(gold, preds)
            t_tp += sum(1 for x in h if x)
            t_fn += sum(1 for x in h if not x)
            for pi, p in enumerate(preds):
                if not u[pi]:
                    t_fp += 1
                    pf[p["field"]]["fp"] += 1
            for gi, g in enumerate(gold):
                if h[gi]:
                    pf[g["field"]]["tp"] += 1
                else:
                    pf[g["field"]]["fn"] += 1
        p, rc, f1 = prf(t_tp, t_fp, t_fn)
        sim_summary[mode] = {"tp": t_tp, "fp": t_fp, "fn": t_fn, "p": p, "r": rc, "f1": f1}
        for fld in FIELDS:
            c = pf.get(fld, Counter())
            p2, r2, f2 = prf(c.get("tp", 0), c.get("fp", 0), c.get("fn", 0))
            sim_field_rows.append({"regel": mode, "field": fld, "tp": c.get("tp", 0),
                                  "fp": c.get("fp", 0), "fn": c.get("fn", 0),
                                  "precision": p2, "recall": r2, "f1": f2})
    with open(OUT / "simulation_schiedsregeln.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(sim_field_rows[0].keys()))
        w.writeheader()
        w.writerows(sim_field_rows)

    # 4. Obergrenze: V2-FP in (a)/(b) streichen
    fp_ab = sum(1 for r in rows if r["gruppe"] in ("a", "b") and r["v2_tp"] == "FP")
    v2_tp_total = sum(1 for r in rows if r["v2_tp"] == "TP")
    ober_fp = 261 - fp_ab
    ober_fn = 385
    ober_p, ober_r, ober_f1 = prf(v2_tp_total, ober_fp, ober_fn)

    # 5. V2-FP in (c) + gar nicht pruefbar
    fp_c = [r for r in rows if r["gruppe"] == "c" and r["v2_tp"] == "FP"]
    gar_nicht = 0
    for r in fp_c:
        run = run_by_id.get(r["record_id"], {})
        cell = (run.get("cells") or {}).get(r["field"], {})
        alts = cell.get("alternatives") or []
        fe = fehler.get((r["record_id"], r["field"]))
        if not alts and (fe is None or (fe.get("value_candidates_total") or 0) == 0):
            gar_nicht += 1

    summary = {
        "v2_zellen_n": len(rows),
        "sim": sim_summary,
        "obergrenze": {"tp": v2_tp_total, "fp": ober_fp, "fn": ober_fn,
                       "p": ober_p, "r": ober_r, "f1": ober_f1, "gestrichen_fp_ab": fp_ab},
        "fp_c_n": len(fp_c),
        "gar_nicht_pruefbar_n": gar_nicht,
    }
    (OUT / "teil4_metriken.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
