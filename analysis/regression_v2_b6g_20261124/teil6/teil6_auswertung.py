"""Teil 6: V2-Verbesserungspotenziale (offline, deterministisch).

Vorab festgelegte Regeln (identisch in zusammenfassung_teil6.md):
- Outcome-Regel (aus Aufgabendefinition, nicht getunt): binaer ->
  {group_size, events} je Arm; stetig -> {group_size, mean,
  standard_deviation} je Arm. Arme beider Seiten symmetrisch.
- Simulation: V2-Zellen, deren Feld nicht zur Regel passt, werden gestrichen
  (kein Ersatz); danach Neu-Matching mit evaluation.py-Regel.
- Fehlende V2-Ausgaben: (i) keine V2-Zeile, (ii) Zeile ohne Zellen,
  (iii) Zeile mit Zellen, aber Feld fehlt.
- Tolerante Volltextsuche (zusaetzlich zur exakten): Tausendertrennung
  (Komma/Leer/Punkt), fuehrende Nullen, Dezimaltrennzeichen, Ganzzahlform
  (45.0<->45, auch mit .0-Endung im Text), Unicode-Minus, Prozent-als-Anteil
  (Gold 0.xx <-> "xx %" und umgekehrt xx <-> "0.xx").
- Tabellen-Nachpruefung: Zeile mit '|' -> Tabelle; sonst Zeile mit Tab oder
  >=3 Zahlenspalten (2+ Leerzeichen zwischen Zahlen) -> tab-getrennt;
  sonst Prosa.
Seed 20261124. Kein Modellaufruf, kein Netz.
"""
from __future__ import annotations

import csv
import json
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

OUT = Path(__file__).resolve().parent
V2_FILE = REPO / "public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/predictions_nachzug_20261122.jsonl"
B6_FILE = REPO / "data/harness_v4/phaseB_b6g_dev379/resolution.json"
SETS699 = REPO / "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl"
MD_DIR = REPO / "public_benchmark/raw_data/yun_volltexte_20261121/markdown_v2"
FIELDS = [
    "intervention_group_size", "intervention_events",
    "intervention_mean", "intervention_standard_deviation",
    "comparator_group_size", "comparator_events",
    "comparator_mean", "comparator_standard_deviation",
]
ALLOWED = {
    "binary": {"group_size", "events"},
    "continuous": {"group_size", "mean", "standard_deviation"},
}


def same(a: float, b: float) -> bool:
    return abs(a - b) <= TOLERANCE


def kind_of(field: str) -> str:
    return field.split("_", 1)[1] if "_" in field else field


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


def num_variants(raw: str, val: float) -> list:
    pats = []
    gr = (raw or "").strip().replace(",", ".")
    try:
        float(gr)
        base = gr
    except ValueError:
        base = str(val)
    iv = int(round(val))
    is_int = abs(val - iv) < 1e-9
    cands = {base, str(val)}
    if is_int:
        cands |= {str(iv), f"{iv}.0", f"{iv},0", f"{iv:03d}"}
        s = str(abs(iv))
        if len(s) > 3:
            grp = ""
            t = s
            while len(t) > 3:
                grp = "." + t[-3:] + grp
                t = t[:-3]
            grp = t + grp
            cands.add(("-" if iv < 0 else "") + grp)
            cands.add(("-" if iv < 0 else "") + grp.replace(".", ","))
            cands.add(("-" if iv < 0 else "") + grp.replace(".", " "))
            cands.add(("-" if iv < 0 else "") + grp.replace(".", "\u00a0"))
    else:
        cands.add(str(val).replace(".", ","))
    for c in sorted(cands):
        pats.append(re.compile(r"(?<![0-9.])" + re.escape(c) + r"(?![0-9.,])"))
    for um in ["\u2212", "\u2013", "\u2014"]:
        for c in sorted(cands):
            pats.append(re.compile(re.escape(um) + re.escape(c.lstrip("-")) + r"(?![0-9.,])"))
    if 0 < abs(val) < 1:
        pct = round(abs(val) * 100, 6)
        pi = int(pct)
        PP = str(pi if abs(pct - pi) < 1e-9 else pct)
        pats.append(re.compile(r"(?<![0-9.])" + re.escape(PP) + r"\s?%"))
    if abs(val) > 1:
        share = val / 100.0
        pats.append(re.compile(r"(?<![0-9.])" + re.escape(str(share)) + r"(?![0-9.])"))
    return pats


def main() -> int:
    base_recs = load_jsonl(SETS699)
    by_id = {str(r.get("record_id") or ""): r for r in base_recs}
    v2_rows = {str(json.loads(l).get("record_id")): json.loads(l) for l in
               open(V2_FILE, encoding="utf-8") if l.strip()}
    v2_by_id = merge_predictions(load_jsonl(V2_FILE))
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

    def allowed(field: str, otype: str) -> bool:
        return kind_of(field) in ALLOWED.get(otype, set())

    # 1a. Gold-Verletzungen der Regel in allen 699
    viol = []
    for rid, rec in by_id.items():
        otype = str(((rec.get("context") or {}).get("outcome_type")) or "")
        for g in gold_list(rec):
            if not allowed(g["field"], otype):
                viol.append({"record_id": rid, "outcome_type": otype, "field": g["field"],
                             "gold_value": g["value"]})
    viol.sort(key=lambda d: (d["outcome_type"], d["field"], d["record_id"]))
    with open(OUT / "gold_regelverletzungen.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["record_id", "outcome_type", "field", "gold_value"])
        w.writeheader()
        w.writerows(viol)

    # 1b. Simulation auf Dev379 und 320 disjunkten
    sim = []
    for name, ids in (("dev379", dev_ids), ("disjunkt320", disj_ids)):
        recs = [by_id[i] for i in ids if i in by_id]
        base_tp = base_fp = base_fn = 0
        sim_tp = sim_fp = sim_fn = 0
        rem_tp = rem_fp = 0
        pf = defaultdict(Counter)
        for r in recs:
            rid = str(r.get("record_id") or "")
            otype = str(((r.get("context") or {}).get("outcome_type")) or "")
            gold = gold_list(r)
            vp = v2_preds(rid)
            h, u = match_gold(gold, vp)
            base_tp += sum(1 for x in h if x)
            base_fn += sum(1 for x in h if not x)
            for pi, p in enumerate(vp):
                if not u[pi]:
                    base_fp += 1
            filt = [p for p in vp if allowed(p["field"], otype)]
            h2, u2 = match_gold(gold, filt)
            sim_tp += sum(1 for x in h2 if x)
            sim_fn += sum(1 for x in h2 if not x)
            for gi, g in enumerate(gold):
                if h[gi] and not h2[gi]:
                    rem_tp += 1
                    pf[g["field"]]["rem_tp"] += 1
            for pi, p in enumerate(filt):
                if not u2[pi]:
                    sim_fp += 1
                elif not u[[i for i, q in enumerate(vp) if q == p][0]]:
                    pass
            for pi, p in enumerate(vp):
                if not u[pi] and not allowed(p["field"], otype):
                    rem_fp += 1
                    pf[p["field"]]["rem_fp"] += 1
        def prf(tp, fp, fn):
            p = tp / (tp + fp) if (tp + fp) else None
            rc = tp / (tp + fn) if (tp + fn) else None
            f1 = (2 * p * rc / (p + rc)) if (p and rc and (p + rc)) else None
            return p, rc, f1
        bp, brc, bf1 = prf(base_tp, base_fp, base_fn)
        sp, src, sf1 = prf(sim_tp, sim_fp, sim_fn)
        sim.append({"menge": name, "n": len(recs), "base_tp": base_tp, "base_fp": base_fp,
                    "base_fn": base_fn, "base_f1": bf1, "entf_tp": rem_tp, "entf_fp": rem_fp,
                    "neu_tp": sim_tp, "neu_fp": sim_fp, "neu_fn": sim_fn, "neu_f1": sf1})
    with open(OUT / "simulation_outcome_filter.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(sim[0].keys()))
        w.writeheader()
        w.writerows(sim)

    # 1c. 76 Feld-nicht-gefragt-FP
    import csv as _csv
    fp_rows = list(_csv.DictReader(open(REPO / "analysis/regression_v2_b6g_20261124/teil5/v2_fp_261.csv", encoding="utf-8")))
    nf = [r for r in fp_rows if r["muster"] == "Feld nicht gefragt"]
    def erfasst(r):
        rec = by_id.get(r["record_id"], {})
        otype = str(((rec.get("context") or {}).get("outcome_type")) or "")
        return not allowed(r["field"], otype)
    with open(OUT / "fp_feldfrage_regel.csv", "w", encoding="utf-8", newline="") as f:
        w = _csv.DictWriter(f, fieldnames=["record_id", "field", "v2_value", "outcome_type", "von_regel_erfasst"])
        w.writeheader()
        for r in sorted(nf, key=lambda d: (d["field"], d["record_id"])):
            rec = by_id.get(r["record_id"], {})
            otype = str(((rec.get("context") or {}).get("outcome_type")) or "")
            w.writerow({"record_id": r["record_id"], "field": r["field"], "v2_value": r["v2_value"],
                        "outcome_type": otype, "von_regel_erfasst": "ja" if erfasst(r) else "nein"})
    erfasst_n = sum(1 for r in nf if erfasst(r))
    gs_erfasst = sum(1 for r in nf if erfasst(r) and kind_of(r["field"]) == "group_size")

    # 2a. fehlende V2-Ausgaben (206 FN)
    fn_rows = list(_csv.DictReader(open(REPO / "analysis/regression_v2_b6g_20261124/teil5/v2_fn_385.csv", encoding="utf-8")))
    missing = [r for r in fn_rows if r["muster"] == "keine V2-Ausgabe im Feld"]
    cls = Counter()
    per_cls_fn = Counter()
    for r in missing:
        row = v2_rows.get(r["record_id"])
        if row is None:
            c = "i_keine_zeile"
        elif not (((row.get("predicted") or {}).get("cells")) or row.get("rows") or []):
            c = "ii_zeile_ohne_zellen"
        else:
            c = "iii_feld_fehlt"
        cls[c] += 1
        per_cls_fn[c] += 1
    rec_cls = Counter()
    for r in missing:
        row = v2_rows.get(r["record_id"])
        if row is None:
            rec_cls["i_keine_zeile"] += 1
    # Records je Klasse (eindeutig)
    seen = {}
    for r in missing:
        row = v2_rows.get(r["record_id"])
        if row is None:
            seen[r["record_id"]] = "i_keine_zeile"
        elif not (((row.get("predicted") or {}).get("cells")) or row.get("rows") or []):
            seen[r["record_id"]] = "ii_zeile_ohne_zellen"
        else:
            seen[r["record_id"]] = "iii_feld_fehlt"
    rec_dist = Counter(seen.values())
    with open(OUT / "fehlende_v2_klassifikation.csv", "w", encoding="utf-8", newline="") as f:
        w = _csv.DictWriter(f, fieldnames=["record_id", "field", "klasse"])
        w.writeheader()
        for r in sorted(missing, key=lambda d: (d["record_id"], d["field"])):
            w.writerow({"record_id": r["record_id"], "field": r["field"], "klasse": seen[r["record_id"]]})

    # 2b. Rohfelder fuer (i)/(ii)
    raw12 = [r for r in missing if seen[r["record_id"]] in ("i_keine_zeile", "ii_zeile_ohne_zellen")]
    raw_dist = Counter()
    for r in raw12:
        row = v2_rows.get(r["record_id"], {}) or {}
        raw_dist[(str(row.get("finish_reason") or ""), str(row.get("parse_error") or ""),
                  str(row.get("error") or ""), str(bool(row.get("failed"))),
                  str(row.get("fehlerklasse") or ""))] += 1

    # 2c. gleiches Muster in 320 disjunkten
    disj_missing_cls = Counter()
    disj_fn = 0
    for rid in disj_ids:
        rec = by_id.get(rid)
        if rec is None:
            continue
        gold = gold_list(rec)
        vp = v2_preds(rid)
        h, _ = match_gold(gold, vp)
        for gi, g in enumerate(gold):
            if h[gi]:
                continue
            disj_fn += 1
            same_field = [p for p in vp if cell_key({"field": p["field"]}) == cell_key({"field": g["field"]})]
            if same_field:
                continue
            row = v2_rows.get(rid)
            if row is None:
                disj_missing_cls["i_keine_zeile"] += 1
            elif not (((row.get("predicted") or {}).get("cells")) or row.get("rows") or []):
                disj_missing_cls["ii_zeile_ohne_zellen"] += 1
            else:
                disj_missing_cls["iii_feld_fehlt"] += 1

    # 3. Zeitpunkt bei 121 FN
    zeit = [r for r in fn_rows if r["muster"] in ("anderer Zeitpunkt", "Aenderungswert statt Endwert")]
    zrows = []
    for r in zeit:
        rec = by_id.get(r["record_id"], {})
        tgt = (rec.get("timepoint") or {})
        row = v2_rows.get(r["record_id"], {}) or {}
        cells = (((row.get("predicted") or {}).get("cells")) or row.get("rows") or [])
        tp_out = ";".join(sorted({str(c.get("timepoint")) for c in cells if c.get("timepoint")}))
        zrows.append({"record_id": r["record_id"], "field": r["field"], "muster": r["muster"],
                      "zielzeitpunkt": str(tgt.get("target") or "")[:200],
                      "v2_zeitpunkt": tp_out, "entspricht": "nein (keine V2-Ausgabe)" if not tp_out else "nicht geprüft"})
    zrows.sort(key=lambda d: (d["muster"], d["record_id"], d["field"]))
    with open(OUT / "zeitpunkt_121.csv", "w", encoding="utf-8", newline="") as f:
        w = _csv.DictWriter(f, fieldnames=list(zrows[0].keys()))
        w.writeheader()
        w.writerows(zrows)

    # 4. tolerante Suche fuer 96 + Tabellen-Nachpruefung fuer 210 Prosa
    notext = [r for r in fn_rows if r["gold_im_text"] == "nein"]
    found_tol = 0
    tol_rows = []
    for r in notext:
        doc = r["document_id"]
        p = MD_DIR / f"{doc}.md"
        hit = ""
        if p.is_file():
            try:
                text = p.read_text(encoding="utf-8", errors="replace")
            except OSError:
                text = ""
            for pat in num_variants(r["goldwert"] if False else "", 0) if False else num_variants("", 0):
                pass
            for pat in num_variants(str(r.get("goldwert", "")), 0) if False else []:
                pass
            for pat in num_variants("", float(r["gold_value"])):
                if pat.search(text):
                    hit = pat.pattern[:80]
                    break
        if hit:
            found_tol += 1
        tol_rows.append({"record_id": r["record_id"], "field": r["field"], "gold_value": r["gold_value"],
                         "tolerant_gefunden": "ja" if hit else "nein"})
    with open(OUT / "tolerante_suche_96.csv", "w", encoding="utf-8", newline="") as f:
        w = _csv.DictWriter(f, fieldnames=list(tol_rows[0].keys()))
        w.writeheader()
        w.writerows(sorted(tol_rows, key=lambda d: (d["record_id"], d["field"])))
    prosa = [r for r in fn_rows if r["fundstellenart"] == "Prosa"]
    tab2 = 0
    for r in prosa:
        doc = r["document_id"]
        p = MD_DIR / f"{doc}.md"
        if not p.is_file():
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        m = None
        for pat in num_variants(r["goldwert"] if False else str(r["gold_value"]), float(r["gold_value"])):
            m = pat.search(text)
            if m:
                break
        if not m:
            continue
        line = text[:m.start()].count("\n")
        ln = text.splitlines()[line] if line < len(text.splitlines()) else ""
        if "\t" in ln or len(re.findall(r"  +\S", ln)) >= 3:
            tab2 += 1

    summary = {
        "gold_verletzungen_n": len(viol),
        "simulation": sim,
        "fp_nicht_gefragt_n": len(nf),
        "fp_nicht_gefragt_erfasst": erfasst_n,
        "fp_nicht_gefragt_erfasst_groupsize": gs_erfasst,
        "fehlend_n": len(missing),
        "fehlend_klassen_fn": dict(cls),
        "fehlend_klassen_records": dict(rec_dist),
        "rohfelder_i_ii": {str(k): v for k, v in raw_dist.items()},
        "disj_fn_n": disj_fn,
        "disj_fehlend_klassen": dict(disj_missing_cls),
        "zeit_121_v2_mit_zeitpunkt": sum(1 for z in zrows if z["v2_zeitpunkt"]),
        "tolerant_neu_gefunden": found_tol,
        "tolerant_n": len(tol_rows),
        "prosa_tab_getrennt": tab2,
        "prosa_n": len(prosa),
    }
    (OUT / "teil6_metriken.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
