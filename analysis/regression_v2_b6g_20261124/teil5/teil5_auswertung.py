"""Teil 5: V2-Generalisierung und Fehlerstruktur (offline, deterministisch).

Vorab fixierte Regeln (identisch in zusammenfassung_teil5.md):
- Scorer: evaluation.py (Schluessel Feld+Arm, TOLERANCE 1e-6, Greedy je Record).
- Disjunktheit auf Record-ID-Ebene gegen Dev379-Run-IDs.
- Gold-Vergleichbarkeit: nur Feld/Arm/Wert verglichen (Metadaten ignoriert).
- Gold-im-Volltext: erste Fundstelle des Goldwerts im Markdown (Wortgrenzen,
  Komma/Punkt egal); Fundstellenart: Ueberschrift davor enthaelt 'abstract'
  -> Abstract; Zeile enthaelt '|' -> Tabelle; sonst Prosa.
- V2-Ausgabe je FN-Zelle: 'keine' (keine V2-Zelle gleichen Felds) oder
  'anderer Wert' (erste V2-Zelle gleichen Felds mit abweichendem Wert).
- Muster-Prioritaet (erste zutreffende): Arm vertauscht > Events/Prozent >
  SE/CI statt SD > Aenderungswert statt Endwert > andere N im Dokument >
  anderer Zeitpunkt > sonst.
  Definitionen: Arm vertauscht = V2-Wert == Goldwert desselben Felds, anderer
  Arm, gleicher Record. Events/Prozent = V2-Wert == Gold-Events-Wert desselben
  Arms, gleicher Record (nur Nicht-Events-Felder). SE/CI = Wort 'SE'/'standard
  error'/'CI'/'confidence' im 300-Zeichen-Fenster um die V2-Wert-Fundstelle.
  Aenderung = Wort 'change'/'difference'/'improvement'/'reduction'/'increase'/
  'decrease'/'delta' im Fenster (nur Mean/SD/group_size). Andere N = Feld ist
  group_size und V2-Wert == group_size-Goldwert eines anderen Records
  desselben Dokuments. Zeitpunkt = Fenster enthaelt Zeitwort
  (baseline/follow/week/month/day/year/visit/endpoint/post/pre) an anderer
  Stelle als die Gold-Fundstelle.
- FP-Zusatz: 'Feld nicht gefragt' = Record hat kein Gold in diesem Feld.
- Record-Typ binaer/stetig aus context.outcome_type (sonst 'nicht geprüft').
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
V2_FILE = REPO / "public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/predictions_nachzug_20261122.jsonl"
B6_FILE = REPO / "data/harness_v4/phaseB_b6g_dev379/resolution.json"
MD_DIR = REPO / "public_benchmark/raw_data/yun_volltexte_20261121/markdown_v2"
SETS = {
    "yun699_v2": "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl",
    "yun_test186": "public_benchmark/extended_benchmark/records/yun_test186.jsonl",
    "yun_kandidaten": "public_benchmark/extended_benchmark/records/yun_kandidaten.jsonl",
    "yun_test76_ziel": "public_benchmark/extended_benchmark/records/yun_test76_ziel.jsonl",
    "yun_test76_ohne": "public_benchmark/extended_benchmark/records/yun_test76_ohne_ziel.jsonl",
    "yun_dev43": "public_benchmark/extended_benchmark/records/yun_dev.jsonl",
    "yun450": "public_benchmark/extended_benchmark/records/yun.jsonl",
}
TIME_WORDS = ["baseline", "follow", "week", "month", "day", "year", "visit", "endpoint", "post", "pre"]
SE_WORDS = ["standard error", "confid", " SE ", " SE,", "SE:", "(SE", "CI:", "(CI", "[CI"]
CHANGE_WORDS = ["change", "difference", "improvement", "reduction", "increase", "decrease", "delta"]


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


def num_pattern(raw: str, val: float):
    gr = (raw or "").strip().replace(",", ".")
    try:
        fv = float(gr)
    except ValueError:
        fv = val
    iv = int(round(fv))
    if abs(fv - iv) < 1e-9:
        return re.compile(r"(?<![0-9.])" + re.escape(str(iv)) + r"(?![0-9.])")
    return re.compile(r"(?<![0-9.])" + re.escape(gr) + r"(?![0-9.])")


def find_occurrence(doc_id: str, raw: str, val: float):
    """(gefunden, art, fenster, position)."""
    p = MD_DIR / f"{doc_id}.md"
    if not p.is_file():
        return False, "nicht geprüft", "", -1
    try:
        text = p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False, "nicht geprüft", "", -1
    m = num_pattern(raw, val).search(text)
    if not m:
        return False, "", "", -1
    lines = text.splitlines()
    pos = m.start()
    acc = 0
    line_hit = ""
    head = ""
    for ln in lines:
        acc_next = acc + len(ln) + 1
        if acc <= pos < acc_next:
            line_hit = ln
        if ln.startswith("#"):
            if acc <= pos:
                head = ln
        acc = acc_next
    if "abstract" in head.lower():
        art = "Abstract"
    elif "|" in line_hit:
        art = "Tabelle"
    else:
        art = "Prosa"
    s = max(0, pos - 300)
    e = min(len(text), pos + 300)
    return True, art, " ".join(text[s:e].split()), pos


def main() -> int:
    base_recs = load_jsonl(REPO / SETS["yun699_v2"])
    base_by_id = {str(r.get("record_id") or ""): r for r in base_recs}
    v2_by_id = merge_predictions(load_jsonl(V2_FILE))
    res = json.loads(B6_FILE.read_text(encoding="utf-8"))
    dev_ids = [str(r.get("record_id") or "") for r in res["runs"]]
    dev_set = set(dev_ids)
    run_doc = {str(r.get("record_id") or ""): str(r.get("document_id") or "") for r in res["runs"]}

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

    # 1a. Mengen
    sets_ids: dict[str, set] = {}
    for name, rel in SETS.items():
        ids = set()
        with open(REPO / rel, encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    ids.add(str(json.loads(line).get("record_id") or ""))
        sets_ids[name] = ids
    union = set().union(*[v for k, v in sets_ids.items() if k != "yun699_v2"])
    rest = sets_ids["yun699_v2"] - union
    with open(OUT / "mengen_disjunktheit.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["menge", "n", "overlap_dev379", "disjunkt_zu_dev379"])
        for name in SETS:
            w.writerow([name, len(sets_ids[name]), len(sets_ids[name] & dev_set), len(sets_ids[name] - dev_set)])
        w.writerow(["rest_699_minus_union", len(rest), len(rest & dev_set), len(rest - dev_set)])

    # Gold-Vergleichbarkeit (Feld/Arm/Wert)
    gold_cmp = []
    base_gold = {}
    for r in base_recs:
        base_gold[str(r.get("record_id") or "")] = sorted(
            (str(c.get("field") or ""), str(c.get("arm") or ""), float(zahl(c.get("value"))))
            for c in ((r.get("gold") or {}).get("cells") or []) if zahl(c.get("value")) is not None
        )
    for name, rel in SETS.items():
        if name == "yun699_v2":
            continue
        same_n = diff_n = 0
        with open(REPO / rel, encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                r = json.loads(line)
                rid = str(r.get("record_id") or "")
                g = sorted(
                    (str(c.get("field") or ""), str(c.get("arm") or ""), float(zahl(c.get("value"))))
                    for c in ((r.get("gold") or {}).get("cells") or []) if zahl(c.get("value")) is not None
                )
                if rid in base_gold:
                    if g == base_gold[rid]:
                        same_n += 1
                    else:
                        diff_n += 1
        gold_cmp.append({"menge": name, "gemeinsam_mit_yun699v2": same_n + diff_n,
                         "gold_identisch_feld_arm_wert": same_n, "abweichend": diff_n})
    with open(OUT / "gold_vergleichbarkeit.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(gold_cmp[0].keys()))
        w.writeheader()
        w.writerows(gold_cmp)

    # 1b. V2 auf disjunkten Mengen (mit Gold der jeweiligen Menge)
    disj = {
        "yun699_minus_dev": sorted(sets_ids["yun699_v2"] - dev_set),
        "test186_minus_dev": sorted(sets_ids["yun_test186"] - dev_set),
        "kandidaten_minus_dev": sorted(sets_ids["yun_kandidaten"] - dev_set),
        "test76_minus_dev": sorted((sets_ids["yun_test76_ziel"] | sets_ids["yun_test76_ohne"]) - dev_set),
        "yun_dev43_minus_dev": sorted(sets_ids["yun_dev43"] - dev_set),
        "yun450_minus_dev": sorted(sets_ids["yun450"] - dev_set),
    }
    file_of = {"yun699_minus_dev": SETS["yun699_v2"], "test186_minus_dev": SETS["yun_test186"],
               "kandidaten_minus_dev": SETS["yun_kandidaten"], "test76_minus_dev": SETS["yun_test76_ziel"],
               "yun_dev43_minus_dev": SETS["yun_dev43"], "yun450_minus_dev": SETS["yun450"]}
    v2_detail = []
    v2_sum = []
    for name, ids in disj.items():
        recs = {}
        with open(REPO / file_of[name], encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    r = json.loads(line)
                    if str(r.get("record_id") or "") in set(ids):
                        recs[str(r.get("record_id") or "")] = r
        rec_list = [recs[i] for i in ids if i in recs]
        preds = {i: v2_by_id[i] for i in ids if i in v2_by_id}
        fehlend = [i for i in ids if i not in v2_by_id]
        t_tp = t_fp = t_fn = 0
        pf = defaultdict(lambda: Counter())
        for r in rec_list:
            rid = str(r.get("record_id") or "")
            gold = gold_list(r)
            vp = v2_preds(rid)
            h, u = match_gold(gold, vp)
            t_tp += sum(1 for x in h if x)
            t_fn += sum(1 for x in h if not x)
            for gi, g in enumerate(gold):
                pf[g["field"]]["tp" if h[gi] else "fn"] += 1
            for pi, p in enumerate(vp):
                if not u[pi]:
                    t_fp += 1
                    pf[p["field"]]["fp"] += 1
        p = t_tp / (t_tp + t_fp) if (t_tp + t_fp) else None
        rc = t_tp / (t_tp + t_fn) if (t_tp + t_fn) else None
        f1 = (2 * p * rc / (p + rc)) if (p and rc and (p + rc)) else None
        v2_sum.append({"menge": name, "n": len(ids), "v2_abdeckung": len(preds),
                       "ohne_v2": len(fehlend), "tp": t_tp, "fp": t_fp, "fn": t_fn,
                       "precision": p, "recall": rc, "f1": f1})
        for fld, c in sorted(pf.items()):
            v2_detail.append({"menge": name, "field": fld, "tp": c.get("tp", 0),
                              "fp": c.get("fp", 0), "fn": c.get("fn", 0)})
    with open(OUT / "v2_disjunkt_mengen.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(v2_sum[0].keys()))
        w.writeheader()
        w.writerows(v2_sum)
    with open(OUT / "v2_disjunkt_felder.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(v2_detail[0].keys()))
        w.writeheader()
        w.writerows(v2_detail)

    # Helfer: Doku-N-Goldwerte
    doc_gs: dict[tuple, set] = defaultdict(set)
    for rid in dev_ids:
        rec = base_by_id.get(rid)
        doc = run_doc.get(rid, "")
        for g in (gold_list(rec) if rec else []):
            if g["field"] in ("intervention_group_size", "comparator_group_size"):
                arm = "intervention" if g["field"].startswith("intervention") else "comparator"
                doc_gs[(doc, arm)].add(float(g["value"]))

    def classify_fn(rid: str, g: dict, doc: str):
        vp = v2_preds(rid)
        same_field = [p["value"] for p in vp if cell_key({"field": p["field"]}) == cell_key({"field": g["field"]})]
        if not same_field:
            return "keine V2-Ausgabe im Feld", "", -1, ""
        vv = same_field[0]
        rec = base_by_id.get(rid, {})
        gold = gold_list(rec)
        arm = "intervention" if g["field"].startswith("intervention") else "comparator"
        other_arm = "comparator" if arm == "intervention" else "intervention"
        ofield = g["field"].replace(arm, other_arm)
        if any(same(vv, x["value"]) for x in gold if x["field"] == ofield):
            return "Arm vertauscht", vv, -1, ""
        if not g["field"].endswith("_events"):
            ev = [x["value"] for x in gold if x["field"] == f"{arm}_events"]
            if any(same(vv, e) for e in ev):
                return "Events/Prozent statt Wert", vv, -1, ""
        found, _art, win, pos = find_occurrence(doc, str(vv), vv)
        low = win.lower()
        if g["field"].endswith("standard_deviation") and any(s in low for s in ["standard error", "confid", " se ", " se,", "se:", "(se", "ci:", "(ci", "[ci"]):
            return "SE/CI statt SD", vv, pos, win[:300]
        if g["field"] in ("intervention_mean", "comparator_mean", "intervention_standard_deviation",
                          "comparator_standard_deviation", "intervention_group_size",
                          "comparator_group_size") and any(s in low for s in CHANGE_WORDS):
            return "Aenderungswert statt Endwert", vv, pos, win[:300]
        if g["field"] in ("intervention_group_size", "comparator_group_size"):
            others = {v for (d, a), vs in doc_gs.items() if d == doc and a == arm for v in vs}
            if any(same(vv, o) for o in others if not same(o, g["value"])):
                return "andere N im Dokument", vv, pos, win[:300]
        if found and any(s in low for s in TIME_WORDS):
            _gf, _ga, _gw, gpos = find_occurrence(doc, g["raw"], g["value"])
            if gpos != pos:
                return "anderer Zeitpunkt", vv, pos, win[:300]
        return "sonst", vv, pos, win[:300]

    # 2. V2-FN
    fn_rows = []
    for rid in dev_ids:
        rec = base_by_id.get(rid)
        if rec is None:
            continue
        doc = run_doc.get(rid, "")
        gold = gold_list(rec)
        vp = v2_preds(rid)
        h, _ = match_gold(gold, vp)
        otype = str(((rec.get("context") or {}).get("outcome_type")) or "nicht geprüft")
        for gi, g in enumerate(gold):
            if h[gi]:
                continue
            found, art, _win, _pos = find_occurrence(doc, g["raw"], g["value"])
            pat, vv, _p, win = classify_fn(rid, g, doc)
            fn_rows.append({
                "record_id": rid, "document_id": doc, "field": g["field"],
                "gold_value": g["value"], "gold_im_text": "ja" if found else "nein",
                "fundstellenart": art if found else "", "v2_wert": vv,
                "muster": pat, "outcome_type": otype,
                "textauszug": (win if pat not in ("keine V2-Ausgabe im Feld",) else "")[:1200],
            })
    with open(OUT / "v2_fn_385.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(fn_rows[0].keys()))
        w.writeheader()
        w.writerows(fn_rows)

    # 3. V2-FP
    fp_rows = []
    for rid in dev_ids:
        rec = base_by_id.get(rid)
        if rec is None:
            continue
        doc = run_doc.get(rid, "")
        gold = gold_list(rec)
        vp = v2_preds(rid)
        _h, u = match_gold(gold, vp)
        gold_fields = {g["field"] for g in gold}
        otype = str(((rec.get("context") or {}).get("outcome_type")) or "nicht geprüft")
        for pi, p in enumerate(vp):
            if u[pi]:
                continue
            gg = [g for g in gold if cell_key({"field": g["field"]}) == cell_key({"field": p["field"]})]
            if not gg:
                fp_rows.append({
                    "record_id": rid, "document_id": doc, "field": p["field"],
                    "v2_value": p["value"], "gold_im_feld": "Feld nicht gefragt",
                    "goldwert_feld": "", "gold_im_text": "", "fundstellenart": "",
                    "muster": "Feld nicht gefragt", "outcome_type": otype, "textauszug": "",
                })
                continue
            g = gg[0]
            found, art, _w, _p = find_occurrence(doc, g["raw"], g["value"])
            # Muster gegen Gold desselben Felds
            rec_gold = gold
            arm = "intervention" if p["field"].startswith("intervention") else "comparator"
            other_arm = "comparator" if arm == "intervention" else "intervention"
            ofield = p["field"].replace(arm, other_arm)
            if any(same(p["value"], x["value"]) for x in rec_gold if x["field"] == ofield):
                pat = "Arm vertauscht"
            elif not p["field"].endswith("_events") and any(
                    same(p["value"], x["value"]) for x in rec_gold if x["field"] == f"{arm}_events"):
                pat = "Events/Prozent statt Wert"
            else:
                pat = "sonst (Gold im Feld mit anderem Wert)"
            fp_rows.append({
                "record_id": rid, "document_id": doc, "field": p["field"],
                "v2_value": p["value"], "gold_im_feld": "Gold mit anderem Wert",
                "goldwert_feld": g["value"], "gold_im_text": "ja" if found else "nein",
                "fundstellenart": art if found else "", "muster": pat,
                "outcome_type": otype, "textauszug": "",
            })
    with open(OUT / "v2_fp_261.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(fp_rows[0].keys()))
        w.writeheader()
        w.writerows(fp_rows)

    # 4. Konzentration
    top11 = Counter()
    for r in fn_rows:
        top11[r["document_id"]] += 1
    top11_docs = [d for d, _c in Counter({r["document_id"]: 0 for r in fn_rows}).most_common(0)]  # Platzhalter
    doc_gold_n: Counter = Counter()
    for rid in dev_ids:
        doc_gold_n[run_doc.get(rid, "")] += len(gold_list(base_by_id.get(rid, {})) or [])
    top11 = doc_gold_n.most_common(11)
    top11_ids = {d for d, _c in top11}
    fn_top = sum(1 for r in fn_rows if r["document_id"] in top11_ids)
    fp_top = sum(1 for r in fp_rows if r["document_id"] in top11_ids)
    type_fn = Counter(r["outcome_type"] for r in fn_rows)
    type_fp = Counter(r["outcome_type"] for r in fp_rows)

    # 5. Beispiele
    rng = random.Random(SEED)
    beispiele = []
    for name, rows, key in (("FN", fn_rows, "muster"), ("FP", fp_rows, "muster")):
        top_pat = [p for p, _c in Counter(r[key] for r in rows).most_common(3)]
        for pat in top_pat:
            pool = [r for r in rows if r[key] == pat]
            for r in rng.sample(pool, min(5, len(pool))):
                b = {"typ": name, "muster": pat, "record_id": r["record_id"], "field": r["field"]}
                if name == "FN":
                    b.update({"v2_wert": r["v2_wert"], "goldwert": r["gold_value"],
                              "fundstelle": (r["textauszug"] or "")[:300]})
                else:
                    b.update({"v2_wert": r["v2_value"], "goldwert": r["goldwert_feld"],
                              "fundstelle": (r["textauszug"] or "")[:300]})
                beispiele.append(b)
    with open(OUT / "beispiele_muster.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(beispiele[0].keys()))
        w.writeheader()
        w.writerows(beispiele)

    summary = {
        "fn_n": len(fn_rows),
        "fp_n": len(fp_rows),
        "fn_muster": dict(Counter(r["muster"] for r in fn_rows)),
        "fp_muster": dict(Counter(r["muster"] for r in fp_rows)),
        "fn_fundstelle": dict(Counter(r["fundstellenart"] or "(leer)" for r in fn_rows)),
        "fn_gold_im_text": sum(1 for r in fn_rows if r["gold_im_text"] == "ja"),
        "fn_top11_anteil": [fn_top, len(fn_rows)],
        "fp_top11_anteil": [fp_top, len(fp_rows)],
        "top11": [{"document_id": d, "gold": c} for d, c in top11],
        "fn_outcome_type": dict(type_fn),
        "fp_outcome_type": dict(type_fp),
        "v2_summen": v2_sum,
    }
    (OUT / "teil5_metriken.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ["fn_n", "fp_n", "fn_muster", "fp_muster", "fn_gold_im_text"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
