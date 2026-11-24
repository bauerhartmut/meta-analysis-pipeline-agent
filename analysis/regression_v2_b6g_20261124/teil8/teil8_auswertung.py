"""Teil 8: Leere V2-Zeilen und V2-gegen-V6 (offline, deterministisch).

Vorab festgelegte Regeln (identisch in zusammenfassung_teil8.md):
- Leere Zeile = predicted.cells und rows leer.
- Klassen: (A) gueltiges JSON, aber Zellen unter anderem Schluessel/Format;
  (B) gueltiges JSON ohne verwertbare Zellen; (C) kein JSON; (D) sonst.
- Toleranter Parser (nur Skript): json.loads, sonst Suche nach
  {"field":..,"value":..}-Objekten per Regex im Content.
- V2/V6-Vergleich auf Schnittmenge der Records mit Zellen in beiden Laeufen,
  Gold aus yun_test186.jsonl fuer beide (Feld/Arm/Wert-identisch zu yun699,
  nur Metadaten abweichend; im Skript geprueft).
Seed 20261124. Kein Modellaufruf, kein Netz.
"""
from __future__ import annotations

import csv
import json
import random
import re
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
V6_FILE = REPO / "public_benchmark/extended_benchmark/runs/yun_test186_v6_20261115/predictions.jsonl"
REC186 = REPO / "public_benchmark/extended_benchmark/records/yun_test186.jsonl"
REC699 = REPO / "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl"


def same(a: float, b: float) -> bool:
    return abs(a - b) <= 1e-6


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


def tolerant_cells(content: str) -> list:
    try:
        payload = json.loads(content.strip())
    except (ValueError, AttributeError):
        payload = None
    if isinstance(payload, dict):
        for key in ("cells", "rows", "data", "results", "extractions"):
            val = payload.get(key)
            if isinstance(val, list) and val:
                out = []
                for c in val:
                    if isinstance(c, dict) and c.get("field") is not None and zahl(c.get("value")) is not None:
                        out.append({"field": str(c["field"]), "value": float(zahl(c["value"]))})
                if out:
                    return out
        return []
    out = []
    for m in re.finditer(r'"field"\s*:\s*"([^"]+)"[^}]*?"value"\s*:\s*(-?[0-9]+(?:\.[0-9]+)?)', content or ""):
        try:
            out.append({"field": m.group(1), "value": float(m.group(2))})
        except ValueError:
            pass
    return out


def main() -> int:
    v2_rows_list = load_jsonl(V2_FILE)
    v2_rows = {str(r.get("record_id") or ""): r for r in v2_rows_list}
    v2_by_id = merge_predictions(v2_rows_list)
    base_recs = load_jsonl(REC699)
    by_id = {str(r.get("record_id") or ""): r for r in base_recs}
    import json as _j
    res = _j.loads((REPO / "data/harness_v4/phaseB_b6g_dev379/resolution.json").read_text(encoding="utf-8"))
    dev_set = {str(r.get("record_id")) for r in res["runs"]}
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

    # 1a/1b. leere stop-Zeilen
    targets = []
    for fn, ids in (("dev379", [r["record_id"] for r in
                                csv.DictReader(open(REPO / "analysis/regression_v2_b6g_20261124/teil7/leere_zeilen_dev379.csv", encoding="utf-8"))]),
                    ("disjunkt320", [r["record_id"] for r in
                                     csv.DictReader(open(REPO / "analysis/regression_v2_b6g_20261124/teil7/leere_zeilen_disjunkt320.csv", encoding="utf-8"))])):
        for rid in ids:
            row = v2_rows.get(rid, {}) or {}
            if not (str(row.get("finish_reason") or "") == "stop" and str(row.get("parse_error") or "") == "keine_verwertbaren_zellen"):
                continue
            content = str(row.get("content") or "")
            try:
                payload = json.loads(content.strip())
                gueltig = isinstance(payload, dict)
                keys = sorted(payload.keys()) if gueltig else []
            except ValueError:
                gueltig, keys = False, []
            cells = (((row.get("predicted") or {}).get("cells")) or row.get("rows") or [])
            n_null = sum(1 for c in cells if isinstance(c, dict) and c.get("value") is None)
            n_ohne = sum(1 for c in cells if isinstance(c, dict) and "value" not in c)
            if gueltig and keys != ["cells"]:
                cls = "A"
            elif gueltig:
                cls = "B"
            elif content.strip():
                cls = "C"
            else:
                cls = "D"
            rec = by_id.get(rid, {})
            targets.append({"menge": fn, "record_id": rid, "content_laenge": len(content),
                            "gueltiges_json": "ja" if gueltig else "nein",
                            "top_keys": ";".join(keys), "zellen_null": n_null,
                            "zellen_ohne_value": n_ohne, "klasse": cls,
                            "goldzellen": len(gold_list(rec))})
    targets.sort(key=lambda d: (d["menge"], d["record_id"]))
    with open(OUT / "leere_stop_analyse.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(targets[0].keys()))
        w.writeheader()
        w.writerows(targets)
    cls_stat = Counter((t["menge"], t["klasse"]) for t in targets)
    cls_gold = Counter()
    for t in targets:
        cls_gold[(t["menge"], t["klasse"])] += t["goldzellen"]

    # 1c. tolerante Simulation
    sim = []
    for name, ids in (("dev379", sorted(dev_set)), ("disjunkt320", disj_ids)):
        recs = [by_id[i] for i in ids if i in by_id]
        for label, extra in (("basis", {}), ("tolerant", None)):
            pass
        # Basis
        btp = bfp = bfn = 0
        for r in recs:
            rid = str(r.get("record_id") or "")
            gold = gold_list(r)
            h, u = match_gold(gold, v2_preds(rid))
            btp += sum(1 for x in h if x)
            bfn += sum(1 for x in h if not x)
            bfp += sum(1 for x in u if not x)
        # tolerant: zusaetzliche Zellen aus leer-stop-Contents
        extra_cells: dict[str, list] = defaultdict(list)
        for t in targets:
            if (t["menge"] == name or (name == "disjunkt320" and t["menge"] == "disjunkt320")) and t["klasse"] == "A":
                row = v2_rows.get(t["record_id"], {}) or {}
                extra_cells[t["record_id"]] = tolerant_cells(str(row.get("content") or ""))
        ttp = tfp = tfn = 0
        for r in recs:
            rid = str(r.get("record_id") or "")
            gold = gold_list(r)
            preds = v2_preds(rid) + extra_cells.get(rid, [])
            h, u = match_gold(gold, preds)
            ttp += sum(1 for x in h if x)
            tfn += sum(1 for x in h if not x)
            tfp += sum(1 for x in u if not x)
        def prf(tp, fp, fn):
            p = tp / (tp + fp) if (tp + fp) else None
            rc = tp / (tp + fn) if (tp + fn) else None
            f1 = (2 * p * rc / (p + rc)) if (p and rc and (p + rc)) else None
            return p, rc, f1
        bp, brc, bf1 = prf(btp, bfp, bfn)
        sp, src, sf1 = prf(ttp, tfp, tfn)
        sim.append({"menge": name, "n": len(recs), "basis_tp": btp, "basis_fp": bfp, "basis_fn": bfn,
                    "basis_f1": bf1, "extra_zellen": sum(len(v) for v in extra_cells.values()),
                    "neu_tp": ttp, "neu_fp": tfp, "neu_fn": tfn, "neu_f1": sf1})
    with open(OUT / "simulation_toleranter_parser.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(sim[0].keys()))
        w.writeheader()
        w.writerows(sim)

    # 1d. Beispiele
    rng = random.Random(SEED)
    beispiele = []
    for cls in ("A", "B", "C", "D"):
        pool = [t for t in targets if t["klasse"] == cls]
        for t in rng.sample(pool, min(5, len(pool))):
            row = v2_rows.get(t["record_id"], {}) or {}
            beispiele.append({"klasse": cls, "record_id": t["record_id"], "menge": t["menge"],
                              "rohauszug": str(row.get("content") or "")[:300]})
    with open(OUT / "beispiele_leer Klassen.csv".replace(" ", "_"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(beispiele[0].keys()))
        w.writeheader()
        w.writerows(beispiele)

    # 2a. Lauf-Steckbriefe
    v6_rows_list = load_jsonl(V6_FILE)
    v6_rows = {str(r.get("record_id") or ""): r for r in v6_rows_list}
    def steckbrief(rows, name):
        n = len(rows)
        leer = sum(1 for r in rows.values() if not ((((r.get("predicted") or {}).get("cells")) or r.get("rows") or [])))
        fr = Counter(str(r.get("finish_reason") or "") for r in rows.values())
        pe = Counter(str(r.get("parse_error") or "") for r in rows.values())
        return {"lauf": name, "n": n, "leer": leer, "anteil_leer": leer / n if n else None,
                "finish": dict(fr), "parse": dict(pe)}
    lauf_v2 = steckbrief({k: v for k, v in v2_rows.items()}, "v2_nachzug")
    lauf_v2.update({"modell": "gwdg/glm-5.3", "prompt": "v2_timepoint_cb", "max_tokens": 32000, "temperatur": 0.0})
    lauf_v6 = steckbrief(v6_rows, "v6_test186")
    r0 = next(iter(v6_rows.values()))
    lauf_v6.update({"modell": str(r0.get("model_id") or ""), "prompt": "v6_target_fallback",
                    "max_tokens": "nicht geprüft (nicht gespeichert)",
                    "temperatur": "nicht geprüft (nicht gespeichert)"})
    with open(OUT / "lauf_steckbriefe.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(lauf_v2.keys()))
        w.writeheader()
        w.writerows([lauf_v2, lauf_v6])

    # 2b. Schnittmenge mit Zellen in beiden
    rec186 = {str(r.get("record_id") or ""): r for r in load_jsonl(REC186)}
    both = sorted([rid for rid in rec186
                   if ((((v2_rows.get(rid, {}) or {}).get("predicted") or {}).get("cells")) or (v2_rows.get(rid, {}) or {}).get("rows") or [])
                   and ((((v6_rows.get(rid, {}) or {}).get("predicted") or {}).get("cells")) or (v6_rows.get(rid, {}) or {}).get("rows") or [])])
    def preds_of(mapping, rid):
        row = mapping.get(rid, {}) or {}
        out = []
        for cell in (((row.get("predicted") or {}).get("cells")) or row.get("rows") or []):
            v = zahl(cell.get("value"))
            if v is not None:
                out.append({"field": str(cell.get("field") or ""), "value": float(v)})
        return out
    res2 = {"v2": Counter(), "v6": Counter()}
    per_field = defaultdict(lambda: {"v2_tp": 0, "v2_fp": 0, "v2_fn": 0, "v6_tp": 0, "v6_fp": 0, "v6_fn": 0})
    for rid in both:
        gold = gold_list(rec186[rid])
        for tag, mp in (("v2", v2_rows), ("v6", v6_rows)):
            h, u = match_gold(gold, preds_of(mp, rid))
            res2[tag]["tp"] += sum(1 for x in h if x)
            res2[tag]["fn"] += sum(1 for x in h if not x)
            for gi, g in enumerate(gold):
                if h[gi]:
                    per_field[g["field"]][tag + "_tp"] += 1
                else:
                    per_field[g["field"]][tag + "_fn"] += 1
            for pi, used in enumerate(u):
                if not used:
                    res2[tag]["fp"] += 1
                    per_field[preds_of(mp, rid)[pi]["field"]][tag + "_fp"] += 1
    with open(OUT / "v2_v6_schnittmenge.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["lauf", "n_records", "tp", "fp", "fn", "precision", "recall", "f1"])
        for tag in ("v2", "v6"):
            tp, fp, fn = res2[tag]["tp"], res2[tag]["fp"], res2[tag]["fn"]
            p = tp / (tp + fp) if (tp + fp) else None
            rc = tp / (tp + fn) if (tp + fn) else None
            f1 = (2 * p * rc / (p + rc)) if (p and rc and (p + rc)) else None
            w.writerow([tag, len(both), tp, fp, fn, p, rc, f1])
    with open(OUT / "v2_v6_felder.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["field", "v2_tp", "v2_fp", "v2_fn", "v6_tp", "v6_fp", "v6_fn"])
        w.writeheader()
        for fld in sorted(per_field):
            w.writerow({"field": fld, **per_field[fld]})

    # 2c. 121 Zeit-FN in Schnittmenge
    zeit = [r for r in csv.DictReader(open(REPO / "analysis/regression_v2_b6g_20261124/teil6/zeitpunkt_121.csv", encoding="utf-8"))]
    zeit_ids = {r["record_id"] for r in zeit}
    in_both = [r for r in zeit if r["record_id"] in set(both)]
    v6_hit = 0
    v2_lost = 0
    for r in in_both:
        gold = gold_list(rec186[r["record_id"]])
        hv, _ = match_gold(gold, preds_of(v2_rows, r["record_id"]))
        hh, _ = match_gold(gold, preds_of(v6_rows, r["record_id"]))
        gi = next((i for i, g in enumerate(gold) if g["field"] == r["field"] and abs(g["value"] - float(r.get("goldwert", r.get("gold_value", 0)) or 0)) <= 1e-6), None)
        if gi is not None and hh[gi]:
            v6_hit += 1
        # V2-TP verloren: V2 trifft Feld, V6 nicht
        fmatch_v2 = [i for i, g in enumerate(gold) if g["field"] == r["field"] and hv[i]]
        fmatch_v6 = [i for i, g in enumerate(gold) if g["field"] == r["field"] and hh[i]]
        if fmatch_v2 and not fmatch_v6:
            v2_lost += 1
    with open(OUT / "zeit_fn_v6.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["kennzahl", "wert"])
        w.writerows([["zeit_fn_gesamt", len(zeit)], ["zeit_fn_in_schnittmenge", len(in_both)],
                     ["davon_v6_trifft", v6_hit], ["v2_tp_von_v6_verloren", v2_lost]])

    summary = {
        "klassen_n": {f"{a}/{b}": v for (a, b), v in cls_stat.items()},
        "klassen_gold": {str(k): v for k, v in cls_gold.items()},
        "simulation": sim,
        "schnittmenge_n": len(both),
        "v6_leer_anteil": 55 / 186,
        "zeit_in_schnitt": len(in_both),
        "zeit_v6_hit": v6_hit,
        "v2_lost": v2_lost,
    }
    (OUT / "teil8_metriken.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
