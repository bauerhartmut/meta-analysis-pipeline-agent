"""Teil 3: Upper-Bound-Analyse Resolution und group_size (offline, deterministisch).

Regeln vorab fixiert (siehe zusammenfassung_teil3.md, identisch):
- Basis: resolution.json unveraendert; Simulation nur im Skript.
- Konflikt-Scope: B6-FN-Goldzellen, deren Resolutionszelle Status
  conflicting/not_found mit nicht-leerer Alternativenliste hat.
- Rang: Position des Goldwerts in der numerisch aufsteigend sortierten
  Alternativenliste (1-basiert); Top-1/Top-2/spaeter.
- Top-1-Ausgabe: erstes Element der gespeicherten Alternativenliste
  (gespeichert sortiert, also numerisch kleinstes).
- R-a: alle Scope-Zellen. R-b: nur Grund gleichstand_gleicher_evidenz.
  R-c: nur Evidenzklasse E1 oder E2.
- Jede Scope-Zelle erzeugt genau eine Vorhersage: TP bei Match, sonst FP.
- 2a: Modus-Anteil je (Dokument, Arm) ueber group_size-Goldwerte;
  gezaehlt werden (Dok, Arm)-Einheiten mit Anteil >= 0,8 sowie Dokumente,
  in denen das fuer beide Arme gilt (bei vorhandenen Armen).
- 2b: je (Dok, Arm): korrekte B6-Werte = TP-Werte; jede weitere Goldzelle
  gleichen Dok+Arm mit gleichem Wert = +1 TP-Obergrenze, mit anderem Wert
  = +1 FP-Risiko.
- 2c: FP-Muster Prioritaet: 1) Wert 0,0; 2) Events statt N; 3) Gesamt-N;
  4) andere N im Dokument; 5) sonst.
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
    TOLERANCE,
    cell_key,
    load_jsonl,
    merge_predictions,
    zahl,
)

SEED = 20261124
OUT = Path(__file__).resolve().parent
RECORDS_FILE = REPO / "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl"
V2_FILE = REPO / "public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/predictions_nachzug_20261122.jsonl"
B6_FILE = REPO / "data/harness_v4/phaseB_b6g_dev379/resolution.json"
FIELDS = [
    "intervention_group_size", "intervention_events",
    "intervention_mean", "intervention_standard_deviation",
    "comparator_group_size", "comparator_events",
    "comparator_mean", "comparator_standard_deviation",
]
GS_FIELDS = ["intervention_group_size", "comparator_group_size"]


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

    def b6_preds(rid: str) -> list:
        run = run_by_id.get(rid, {})
        out = []
        for _f, cell in ((run.get("cells") or {}).items()):
            if cell.get("status") == "resolved" and cell.get("value") is not None:
                v = zahl(cell.get("value"))
                if v is not None:
                    out.append({"field": str(cell.get("field") or ""), "value": float(v)})
        return out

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

    # Basis je Feld
    base: dict[str, dict] = {f: {"tp": 0, "fp": 0, "fn": 0, "res": 0} for f in FIELDS}
    scope_rows = []  # je B6-FN-Goldzelle im Scope
    for rid in dev_ids:
        rec = by_id.get(rid)
        run = run_by_id.get(rid, {})
        if rec is None:
            continue
        gold = gold_list(rec)
        bp = b6_preds(rid)
        bh, bu = match_gold(gold, bp)
        for p, u in zip(bp, bu):
            base[p["field"]]["res"] += 1
            if not u:
                base[p["field"]]["fp"] += 1
        for gi, g in enumerate(gold):
            if bh[gi]:
                base[g["field"]]["tp"] += 1
            else:
                base[g["field"]]["fn"] += 1
                cell = (run.get("cells") or {}).get(g["field"], {})
                if cell.get("status") in ("conflicting", "not_found") and (cell.get("alternatives") or []):
                    alts = sorted(float(zahl(a)) for a in cell.get("alternatives") if zahl(a) is not None)  # type: ignore[arg-type]
                    rank = None
                    for idx, a in enumerate(alts, start=1):
                        if same(a, g["value"]):
                            rank = idx
                            break
                    scope_rows.append({
                        "record_id": rid, "document_id": str(run.get("document_id") or ""),
                        "field": g["field"], "gold_value": g["value"],
                        "reason": str(cell.get("reason") or ""),
                        "evidence_class": str(cell.get("evidence_class") or ""),
                        "alternatives_n": len(alts),
                        "top1_value": alts[0] if alts else "",
                        "gold_in_alts": rank is not None,
                        "gold_rank": rank if rank is not None else "",
                    })
    with open(OUT / "konflikte_scope.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(scope_rows[0].keys()))
        w.writeheader()
        w.writerows(scope_rows)

    # 1a: je Feld und je Grund
    by_field: dict = defaultdict(lambda: {"n": 0, "mit_gold": 0, "top1": 0, "top2": 0, "spaeter": 0})
    by_reason: dict = defaultdict(lambda: {"n": 0, "mit_gold": 0, "top1": 0, "top2": 0, "spaeter": 0})
    for r in scope_rows:
        for key in (by_field[r["field"]], by_reason[r["reason"] or "sonst"]):
            key["n"] += 1
            if r["gold_in_alts"]:
                key["mit_gold"] += 1
                if r["gold_rank"] == 1:
                    key["top1"] += 1
                elif r["gold_rank"] == 2:
                    key["top2"] += 1
                else:
                    key["spaeter"] += 1
    with open(OUT / "konflikte_nach_feld_grund.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["gruppe", "schluessel", "n", "mit_gold", "top1", "top2", "spaeter"])
        for fld in FIELDS:
            d = by_field.get(fld, {"n": 0, "mit_gold": 0, "top1": 0, "top2": 0, "spaeter": 0})
            w.writerow(["feld", fld, d["n"], d["mit_gold"], d["top1"], d["top2"], d["spaeter"]])
        for rs, d in sorted(by_reason.items()):
            w.writerow(["grund", rs, d["n"], d["mit_gold"], d["top1"], d["top2"], d["spaeter"]])

    # 1b: Simulationen
    def simulate(pred):
        add_tp: Counter = Counter()
        add_fp: Counter = Counter()
        for r in scope_rows:
            if not pred(r):
                continue
            if r["gold_in_alts"] and r["gold_rank"] == 1:
                add_tp[r["field"]] += 1
            else:
                add_fp[r["field"]] += 1
        return add_tp, add_fp

    rules = {
        "R-a": lambda r: True,
        "R-b": lambda r: r["reason"] == "gleichstand_gleicher_evidenz",
        "R-c": lambda r: r["evidence_class"] in ("E1", "E2"),
    }
    sim_rows = []
    sim_totals = {}
    for name, pred in rules.items():
        atp, afp = simulate(pred)
        t_tp = 147 + sum(atp.values())
        t_fp = 126 + sum(afp.values())
        t_fn = 1324 - sum(atp.values())
        p, rc, f1 = prf(t_tp, t_fp, t_fn)
        sim_totals[name] = {"tp": t_tp, "fp": t_fp, "fn": t_fn, "p": p, "r": rc, "f1": f1,
                            "add_tp": sum(atp.values()), "add_fp": sum(afp.values())}
        for fld in FIELDS:
            b = base[fld]
            ntp, nfp, nfn = b["tp"] + atp.get(fld, 0), b["fp"] + afp.get(fld, 0), b["fn"] - atp.get(fld, 0)
            p2, r2, f2 = prf(ntp, nfp, nfn)
            sim_rows.append({"regel": name, "field": fld, "add_tp": atp.get(fld, 0),
                             "add_fp": afp.get(fld, 0), "tp": ntp, "fp": nfp, "fn": nfn,
                             "precision": p2, "recall": r2, "f1": f2})
    # 1c: group_size vs Mean/SD/Events je Regel
    with open(OUT / "simulation_top1.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(sim_rows[0].keys()))
        w.writeheader()
        w.writerows(sim_rows)

    # 2a: Modus-Anteil
    doc_arm_vals: dict[tuple, list] = defaultdict(list)
    for rid in dev_ids:
        rec = by_id.get(rid)
        run = run_by_id.get(rid, {})
        if rec is None:
            continue
        doc = str(run.get("document_id") or "")
        for g in gold_list(rec):
            if g["field"] in GS_FIELDS:
                arm = "intervention" if g["field"].startswith("intervention") else "comparator"
                doc_arm_vals[(doc, arm)].append(float(g["value"]))
    units = []
    for (doc, arm), vals in doc_arm_vals.items():
        top = Counter(vals).most_common(1)[0][1]
        units.append({"document_id": doc, "arm": arm, "n": len(vals), "modus_anteil": top / len(vals)})
    units80 = [u for u in units if u["modus_anteil"] >= 0.8]
    docs_both: dict[str, dict] = defaultdict(dict)
    for u in units:
        docs_both[u["document_id"]][u["arm"]] = u["modus_anteil"]
    docs80both = [d for d, m in docs_both.items()
                  if "intervention" in m and "comparator" in m and min(m.values()) >= 0.8]
    with open(OUT / "groupsize_modus.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["document_id", "arm", "n", "modus_anteil"])
        w.writeheader()
        w.writerows(sorted(units, key=lambda d: (d["document_id"], d["arm"])))

    # 2b: Uebertragung Obergrenze
    doc_arm_tp_vals: dict[tuple, set] = defaultdict(set)
    for rid in dev_ids:
        rec = by_id.get(rid)
        run = run_by_id.get(rid, {})
        if rec is None:
            continue
        doc = str(run.get("document_id") or "")
        gold = gold_list(rec)
        bh, _ = match_gold(gold, b6_preds(rid))
        for gi, g in enumerate(gold):
            if g["field"] in GS_FIELDS and bh[gi]:
                arm = "intervention" if g["field"].startswith("intervention") else "comparator"
                doc_arm_tp_vals[(doc, arm)].add(float(g["value"]))
    ub_tp = 0
    ub_fp = 0
    ub_rows = []
    for rid in dev_ids:
        rec = by_id.get(rid)
        run = run_by_id.get(rid, {})
        if rec is None:
            continue
        doc = str(run.get("document_id") or "")
        gold = gold_list(rec)
        bh, _ = match_gold(gold, b6_preds(rid))
        for gi, g in enumerate(gold):
            if g["field"] not in GS_FIELDS or bh[gi]:
                continue
            arm = "intervention" if g["field"].startswith("intervention") else "comparator"
            correct = doc_arm_tp_vals.get((doc, arm), set())
            if not correct:
                continue
            if any(same(c, g["value"]) for c in correct):
                ub_tp += 1
                ub_rows.append({"record_id": rid, "document_id": doc, "field": g["field"],
                                "gold_value": g["value"], "wirkung": "TP-Obergrenze"})
            else:
                ub_fp += 1
                ub_rows.append({"record_id": rid, "document_id": doc, "field": g["field"],
                                "gold_value": g["value"], "wirkung": "FP-Risiko"})
    with open(OUT / "groupsize_uebertragung.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["record_id", "document_id", "field", "gold_value", "wirkung"])
        w.writeheader()
        w.writerows(sorted(ub_rows, key=lambda d: (d["document_id"], d["record_id"], d["field"])))
    docs_mit_tp = len({d for (d, _a) in doc_arm_tp_vals.keys()})

    # 2c: 41 group_size-FP klassifizieren
    fp_rows = []
    for rid in dev_ids:
        rec = by_id.get(rid)
        run = run_by_id.get(rid, {})
        if rec is None:
            continue
        doc = str(run.get("document_id") or "")
        gold = gold_list(rec)
        bp = b6_preds(rid)
        _bh, bu = match_gold(gold, bp)
        gold_by_field = {g["field"]: g["value"] for g in gold}
        events_vals = [g["value"] for g in gold if g["field"].endswith("_events")]
        gs_vals = [g["value"] for g in gold if g["field"] in GS_FIELDS]
        doc_gs_vals = []
        for rid2 in dev_ids:
            if run_by_id.get(rid2, {}).get("document_id") != doc or rid2 == rid:
                continue
            rec2 = by_id.get(rid2)
            for g in (gold_list(rec2) if rec2 else []):
                if g["field"] in GS_FIELDS:
                    doc_gs_vals.append(float(g["value"]))
        for pi, p in enumerate(bp):
            if bu[pi] or p["field"] not in GS_FIELDS:
                continue
            bv = float(p["value"])
            if abs(bv) < 1e-9:
                pat = "Wert 0,0"
            elif any(same(bv, e) for e in events_vals):
                pat = "Events statt N"
            elif len(gs_vals) == 2 and same(bv, gs_vals[0] + gs_vals[1]):
                pat = "Gesamt-N statt Gruppen-N"
            elif any(same(bv, d) for d in doc_gs_vals):
                pat = "andere N im Dokument"
            else:
                pat = "sonst"
            cell = (run.get("cells") or {}).get(p["field"], {})
            fp_rows.append({
                "record_id": rid, "document_id": doc, "field": p["field"],
                "b6_value": bv, "gold_gleiches_feld": gold_by_field.get(p["field"], ""),
                "muster": pat, "fundstelle": ";".join((cell.get("source_refs") or [])[:2]),
            })
    fp_rows.sort(key=lambda d: (d["document_id"], d["record_id"], d["field"]))
    with open(OUT / "groupsize_fp_41.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(fp_rows[0].keys()))
        w.writeheader()
        w.writerows(fp_rows)
    pat_count = Counter(r["muster"] for r in fp_rows)
    rng = random.Random(SEED)
    beispiele = rng.sample(fp_rows, min(10, len(fp_rows)))
    beispiele.sort(key=lambda d: (d["document_id"], d["record_id"], d["field"]))

    # 3. Nur-B6 (9)
    nur_b6 = []
    for rid in dev_ids:
        rec = by_id.get(rid)
        run = run_by_id.get(rid, {})
        if rec is None:
            continue
        gold = gold_list(rec)
        vh, _ = match_gold(gold, v2_preds(rid))
        bh, _ = match_gold(gold, b6_preds(rid))
        vp = v2_preds(rid)
        for gi, g in enumerate(gold):
            if bh[gi] and not vh[gi]:
                cell = (run.get("cells") or {}).get(g["field"], {})
                same_field_v2 = [p["value"] for p in vp if cell_key({"field": p["field"]}) == cell_key({"field": g["field"]})]
                if not same_field_v2:
                    why = "keine V2-Ausgabe im Feld"
                else:
                    why = f"V2-Wert abweichend ({same_field_v2[0]})"
                nur_b6.append({
                    "record_id": rid, "field": g["field"], "gold_value": g["value"],
                    "b6_value": (float(zahl(cell.get("value"))) if zahl(cell.get("value")) is not None else ""),
                    "b6_grund": str(cell.get("reason") or ""),
                    "b6_evidenz": str(cell.get("evidence_class") or ""),
                    "v2_grund": why,
                })
    nur_b6.sort(key=lambda d: (d["record_id"], d["field"]))
    with open(OUT / "nur_b6_9.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(nur_b6[0].keys()) if nur_b6 else ["hinweis"])
        w.writeheader()
        if nur_b6:
            w.writerows(nur_b6)
        else:
            w.writerow({"hinweis": "keine"})

    out = {
        "scope_n": len(scope_rows),
        "units_n": len(units),
        "units80_n": len(units80),
        "docs80both_n": len(docs80both),
        "docs_mit_tp_groupsize": docs_mit_tp,
        "ub_tp": ub_tp, "ub_fp": ub_fp,
        "fp_muster": dict(pat_count),
        "fp_n": len(fp_rows),
        "beispiele10": beispiele,
        "sim": sim_totals,
        "nur_b6_n": len(nur_b6),
    }
    (OUT / "teil3_metriken.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ["scope_n", "ub_tp", "ub_fp", "fp_n", "nur_b6_n"]}, ensure_ascii=False))
    print(json.dumps(out["sim"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
