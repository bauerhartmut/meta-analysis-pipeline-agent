"""Teil 2 der Regressionsanalyse V2 gegen B6g (offline, deterministisch).

Liest nur: Records, V2-Nachzug, B6-resolution, Stufe-0-Config,
erstursachen.jsonl, fehlermatrix.jsonl, Volltext-Markdown.
Schreibt nur in analysis/regression_v2_b6g_20261124/teil2/.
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
STUFE0 = REPO / "docs/harness_v4/stufe0_experiment_config_v1.json"
ERST_FILE = REPO / "data/harness_v4/phaseB_erstursache_vergleich/erstursachen.jsonl"
FEHLER_FILE = REPO / "data/harness_v4/phaseA_diagnose_b6g/fehlermatrix.jsonl"
MD_DIR = REPO / "public_benchmark/raw_data/yun_volltexte_20261121/markdown_v2"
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
            if same(p["value"], g["value"]):
                used[pi] = True
                hit[gi] = True
                break
    return hit, used


def excerpt_for(doc_id: str, gold_raw: str, gold_val: float) -> str:
    p = MD_DIR / f"{doc_id}.md"
    if not p.is_file():
        return "nicht geprüft (Datei fehlt)"
    try:
        text = p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return "nicht geprüft (nicht lesbar)"
    pat = None
    gr = (gold_raw or "").strip().replace(",", ".")
    try:
        fv = float(gr)
        iv = int(round(fv))
        if abs(fv - iv) < 1e-9:
            pat = re.compile(r"(?<![0-9.])" + re.escape(str(iv)) + r"(?![0-9.])")
        else:
            pat = re.compile(r"(?<![0-9.])" + re.escape(gr) + r"(?![0-9.])")
    except ValueError:
        pat = re.compile(re.escape(gold_raw))
    m = pat.search(text) if pat else None
    if not m:
        m2 = re.search(r"(?<![0-9.])" + re.escape(str(gold_raw).strip()) + r"(?![0-9.])", text)
        m = m2
    if not m:
        return "nicht gefunden"
    s = max(0, m.start() - 300)
    e = min(len(text), m.end() + 300)
    return " ".join(text[s:e].split())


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

    # 1. je Feld
    per_field = {}
    for f in FIELDS:
        per_field[f] = {"gold": 0, "v2_tp": 0, "v2_fp": 0, "v2_fn": 0,
                        "b6_tp": 0, "b6_fp": 0, "b6_fn": 0, "b6_resolved": 0}
    for rid in dev_ids:
        rec = by_id.get(rid)
        if rec is None:
            continue
        gold = gold_list(rec)
        vp, bp = v2_preds(rid), b6_preds(rid)
        vh, vu = match_gold(gold, vp)
        bh, bu = match_gold(gold, bp)
        for gi, g in enumerate(gold):
            row = per_field[g["field"]]
            row["gold"] += 1
            if vh[gi]:
                row["v2_tp"] += 1
            else:
                row["v2_fn"] += 1
            if bh[gi]:
                row["b6_tp"] += 1
            else:
                row["b6_fn"] += 1
        for pi, p in enumerate(vp):
            if not vu[pi]:
                per_field[p["field"]]["v2_fp"] += 1
        for pi, p in enumerate(bp):
            per_field[p["field"]]["b6_resolved"] += 1
            if not bu[pi]:
                per_field[p["field"]]["b6_fp"] += 1
    with open(OUT / "feldtabelle_dev379.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["field", "gold", "v2_tp", "v2_fp", "v2_fn", "v2_recall",
                    "b6_tp", "b6_fp", "b6_fn", "b6_resolved", "b6_recall"])
        for fld in FIELDS:
            r = per_field[fld]
            w.writerow([fld, r["gold"], r["v2_tp"], r["v2_fp"], r["v2_fn"],
                        round(r["v2_tp"] / r["gold"], 6) if r["gold"] else "",
                        r["b6_tp"], r["b6_fp"], r["b6_fn"], r["b6_resolved"],
                        round(r["b6_tp"] / r["gold"], 6) if r["gold"] else ""])

    # 2. group_size-Trace
    pool = []
    for rid in dev_ids:
        rec = by_id.get(rid)
        run = run_by_id.get(rid, {})
        if rec is None:
            continue
        for g in gold_list(rec):
            if g["field"] in ("intervention_group_size", "comparator_group_size"):
                pool.append({"record_id": rid,
                             "document_id": str(run.get("document_id") or ""),
                             "field": g["field"], "gold_value": g["value"],
                             "gold_raw": g["raw"]})
    pool.sort(key=lambda d: (d["record_id"], d["field"]))
    rng = random.Random(SEED)
    choice, used_seed = None, SEED
    for trial in range(20):
        cand = rng.sample(pool, 15) if trial == 0 else random.Random(SEED + trial).sample(pool, 15)
        if len({c["document_id"] for c in cand}) >= 5:
            choice, used_seed = cand, (SEED if trial == 0 else SEED + trial)
            break
    assert choice is not None
    choice.sort(key=lambda d: (d["record_id"], d["field"]))
    fehler = {}
    for line in FEHLER_FILE.read_text(encoding="utf-8").splitlines():
        if line.strip():
            e = json.loads(line)
            fehler[(str(e.get("record_id")), str(e.get("field")))] = e
    trace = []
    for c in choice:
        rid = c["record_id"]
        run = run_by_id.get(rid, {})
        bcell = (run.get("cells") or {}).get(c["field"], {})
        bval = zahl(bcell.get("value"))
        vp = v2_preds(rid)
        vv = ""
        for p in vp:
            if cell_key({"field": p["field"]}) == cell_key({"field": c["field"]}) and same(p["value"], c["gold_value"]):
                vv = p["value"]
                break
        fentry = fehler.get((rid, c["field"]), {})
        vcands = fentry.get("value_candidates") or []
        cand_strs = []
        gold_unter = False
        for vc in vcands[:8]:
            v = zahl(vc.get("value_normalized"))
            if v is None:
                continue
            if same(float(v), c["gold_value"]):
                gold_unter = True
            refs = vc.get("source_refs") or []
            ctx = vc.get("context") or {}
            stelle = (refs[0] if refs else "") or str(ctx.get("row_label") or ctx.get("sentence") or "")[:80]
            cand_strs.append(f"{float(v)} @ {stelle}")
        if not vcands:
            gold_unter_txt = "nicht geprüft (keine Kandidatenliste gespeichert)"
        else:
            gold_unter_txt = "ja" if gold_unter else "nein"
        trace.append({
            "record_id": rid, "document_id": c["document_id"], "field": c["field"],
            "gold_value": c["gold_value"], "v2_value": vv,
            "b6_status": str(bcell.get("status") or "nicht geprüft"),
            "b6_value": (float(bval) if bval is not None else ""),
            "gold_unter_kandidaten": gold_unter_txt,
            "kandidaten": " | ".join(cand_strs[:8]),
            "textauszug": excerpt_for(c["document_id"], c["gold_raw"], c["gold_value"]),
        })
    with open(OUT / "groupsize_trace_15.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(trace[0].keys()))
        w.writeheader()
        w.writerows(trace)

    # 3. Outcome-Typ
    b6_res_total = 0
    b6_res_ohne_goldfeld = 0
    b6_fp_ohne_goldfeld = 0
    per_field_ohne = Counter()
    for rid in dev_ids:
        rec = by_id.get(rid)
        run = run_by_id.get(rid, {})
        if rec is None:
            continue
        gold = gold_list(rec)
        gold_fields = {g["field"] for g in gold}
        bp = b6_preds(rid)
        _, bu = match_gold(gold, bp)
        for pi, p in enumerate(bp):
            b6_res_total += 1
            if p["field"] not in gold_fields:
                b6_res_ohne_goldfeld += 1
                per_field_ohne[p["field"]] += 1
                if not bu[pi]:
                    b6_fp_ohne_goldfeld += 1
    # 4. Nur-B6 / Nur-V2 auf Dev
    nur_v2 = nur_b6 = beide = keiner = 0
    nur_b6_cells = []
    for rid in dev_ids:
        rec = by_id.get(rid)
        if rec is None:
            continue
        gold = gold_list(rec)
        vh, _ = match_gold(gold, v2_preds(rid))
        bh, _ = match_gold(gold, b6_preds(rid))
        for gi, g in enumerate(gold):
            if vh[gi] and not bh[gi]:
                nur_v2 += 1
            elif bh[gi] and not vh[gi]:
                nur_b6 += 1
                nur_b6_cells.append({"record_id": rid, "field": g["field"], "gold_value": g["value"]})
            elif vh[gi] and bh[gi]:
                beide += 1
            else:
                keiner += 1
    with open(OUT / "nur_b6_dev379.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["record_id", "field", "gold_value"])
        w.writeheader()
        w.writerows(sorted(nur_b6_cells, key=lambda d: (d["record_id"], d["field"])))

    # 5. Gold-Struktur
    per_rec_counts = []
    doc_records: dict[str, set] = defaultdict(set)
    doc_gold: Counter = Counter()
    for rid in dev_ids:
        rec = by_id.get(rid)
        run = run_by_id.get(rid, {})
        doc = str(run.get("document_id") or "")
        doc_records[doc].add(rid)
        gold = gold_list(rec) if rec else []
        doc_gold[doc] += len(gold)
        per_rec_counts.append((rid, len(gold)))
    top11 = sorted(doc_gold.items(), key=lambda kv: -kv[1])[:11]
    # identische group_size-Goldwerte im selben Dokument
    docs_mit_dup = 0
    recs_mit_dup = 0
    for doc, rids in doc_records.items():
        vals: dict[float, list] = defaultdict(list)
        for rid in rids:
            rec = by_id.get(rid)
            for g in (gold_list(rec) if rec else []):
                if g["field"] in ("intervention_group_size", "comparator_group_size"):
                    vals[float(g["value"])].append(rid)
        dup_rids: set = set()
        for _v, lst in vals.items():
            if len(set(lst)) > 1:
                dup_rids |= set(lst)
        if dup_rids:
            docs_mit_dup += 1
            recs_mit_dup += len(dup_rids)

    # 6. FN-Rest (nicht Bindungsverlust)
    erst = {}
    for line in ERST_FILE.read_text(encoding="utf-8").splitlines():
        if line.strip():
            e = json.loads(line)
            erst[(str(e.get("record_id")), str(e.get("field")), float(e.get("gold_value")) if e.get("gold_value") is not None else None)] = e
    rest_rows = []
    for rid in dev_ids:
        rec = by_id.get(rid)
        if rec is None:
            continue
        gold = gold_list(rec)
        bh, _ = match_gold(gold, b6_preds(rid))
        vh, _ = match_gold(gold, v2_preds(rid))
        for gi, g in enumerate(gold):
            if bh[gi]:
                continue  # kein FN
            key = (rid, g["field"], float(g["value"]))
            e = erst.get(key, {})
            if (e.get("cause") or "") != "":
                continue  # Bindungsverlust mit Ursache
            fentry = fehler.get((rid, g["field"]), {})
            if fentry and zahl(fentry.get("gold_value")) is not None and not same(float(zahl(fentry.get("gold_value"))), g["value"]):  # type: ignore[arg-type]
                fentry = {}
            rest_rows.append({
                "record_id": rid, "field": g["field"], "gold_value": g["value"],
                "v2_hit": "TP" if vh[gi] else "FN",
                "gold_in_text": str((fentry or {}).get("gold_in_text", "")),
                "value_candidates_total": (fentry or {}).get("value_candidates_total", ""),
                "fehlerklasse": str((fentry or {}).get("error_class") or ""),
            })
    with open(OUT / "fn_rest_klassifikation.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rest_rows[0].keys()) if rest_rows else ["hinweis"])
        w.writeheader()
        if rest_rows:
            w.writerows(rest_rows)
    rest_cls = Counter(r["fehlerklasse"] or "(leer)" for r in rest_rows)
    rest_v2 = sum(1 for r in rest_rows if r["v2_hit"] == "TP")

    # 7. V2-Fehler nach Feld
    v2_fp_field: Counter = Counter()
    v2_fn_field: Counter = Counter()
    for rid in dev_ids:
        rec = by_id.get(rid)
        if rec is None:
            continue
        gold = gold_list(rec)
        vp = v2_preds(rid)
        vh, vu = match_gold(gold, vp)
        for gi, g in enumerate(gold):
            if not vh[gi]:
                v2_fn_field[g["field"]] += 1
        for pi, p in enumerate(vp):
            if not vu[pi]:
                v2_fp_field[p["field"]] += 1

    summary = {
        "felder": per_field,
        "trace_seed_verwendet": used_seed,
        "trace_gold_unter_kandidaten": sum(1 for t in trace if t["gold_unter_kandidaten"] == "ja"),
        "trace_n": len(trace),
        "trace_docs": len({t["document_id"] for t in trace}),
        "b6_resolved_total": b6_res_total,
        "b6_resolved_ohne_goldfeld": b6_res_ohne_goldfeld,
        "b6_resolved_ohne_goldfeld_nach_feld": dict(per_field_ohne),
        "b6_fp_ohne_goldfeld": b6_fp_ohne_goldfeld,
        "b6_fp_total": 126,
        "nur_v2_dev": nur_v2, "nur_b6_dev": nur_b6, "beide_dev": beide, "keiner_dev": keiner,
        "top11_docs": [{"document_id": d, "records": len(doc_records[d]), "gold": g} for d, g in top11],
        "docs_mit_dup_groupsize": docs_mit_dup,
        "recs_mit_dup_groupsize": recs_mit_dup,
        "fn_rest_n": len(rest_rows),
        "fn_rest_klassen": dict(rest_cls),
        "fn_rest_v2_tp": rest_v2,
        "v2_fp_nach_feld": dict(v2_fp_field),
        "v2_fn_nach_feld": dict(v2_fn_field),
        "v2_fp_summe": sum(v2_fp_field.values()),
        "v2_fn_summe": sum(v2_fn_field.values()),
    }
    (OUT / "teil2_metriken.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ["trace_seed_verwendet", "trace_gold_unter_kandidaten", "b6_resolved_ohne_goldfeld", "b6_fp_ohne_goldfeld", "nur_b6_dev", "nur_v2_dev", "fn_rest_n", "fn_rest_v2_tp"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
