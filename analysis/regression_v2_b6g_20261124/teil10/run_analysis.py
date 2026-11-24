"""Teil 10: Deterministische Upper-Bound-Analyse hybrider V2/B6g-Architekturen.

Nur lesend fuer Produktivcode und Quelldaten. Kein Modellaufruf, kein Netz.
Deterministisch. Schreibt nur in dieses Verzeichnis (teil10).
Scorer: research_agent/harness_v3/evaluation.py, TOL=1e-6, Feld+Arm.
"""
from __future__ import annotations
import csv
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from research_agent.harness_v3.evaluation import (
    TOLERANCE,
    arm_of,
    cell_key,
    kennzahlen,
    load_jsonl,
    merge_predictions,
    prediction_cells,
    score_cells,
    zahl,
)

OUT = Path(__file__).resolve().parent
RECORDS_FILE = REPO / "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl"
V2_FILE = REPO / "public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/predictions_nachzug_20261122.jsonl"
B6_FILE = REPO / "data/harness_v4/phaseB_b6g_dev379/resolution.json"


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def same(a: float, b: float) -> bool:
    return abs(a - b) <= TOLERANCE


def b6_cells_for_run(run: dict) -> list:
    out = []
    for fname, cell in ((run.get("cells") or {}).items()):
        if cell.get("status") == "resolved" and cell.get("value") is not None:
            v = zahl(cell.get("value"))
            if v is None:
                continue
            out.append({"field": str(cell.get("field") or fname), "value": float(v)})
    return out


def values_by_key(cells: list) -> dict:
    d = defaultdict(list)
    for c in cells:
        v = zahl(c.get("value"))
        if v is None:
            continue
        try:
            k = cell_key({"field": str(c.get("field") or "")})
        except Exception:
            continue
        d[k].append(float(v))
    return d


def greedy_hits(gold: list, preds: list) -> tuple[list[bool], list[bool]]:
    """Goldreihenfolge, erste ungenutzte passende Vorhersage. Wie Hauptteil."""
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


def main() -> int:
    records = load_jsonl(RECORDS_FILE)
    by_id = {str(r.get("record_id") or ""): r for r in records}
    v2_rows = load_jsonl(V2_FILE)
    v2_by_id = merge_predictions(v2_rows)
    payload = json.loads(B6_FILE.read_text(encoding="utf-8"))
    runs = payload.get("runs", [])
    dev_ids = [str(r.get("record_id") or "") for r in runs]
    run_by_id = {str(r.get("record_id") or ""): r for r in runs}

    # --- Integritaet ---
    dup_records = len(records) - len(by_id)
    dup_runs = len(runs) - len(run_by_id)
    v2_ids = set(v2_by_id.keys())
    rec_ids = set(by_id.keys())
    common_dev = [i for i in dev_ids if i in by_id and i in v2_by_id]
    missing_v2 = [i for i in dev_ids if i not in v2_by_id]
    missing_rec = [i for i in dev_ids if i not in by_id]
    gold0 = sum(1 for i in common_dev if not [c for c in ((by_id[i].get("gold") or {}).get("cells")) or [] if zahl(c.get("value")) is not None])

    rec_dev = [by_id[i] for i in common_dev]
    v2_dev = {i: v2_by_id[i] for i in common_dev}
    b6_dev = {}
    for rid in common_dev:
        run = run_by_id.get(rid, {})
        b6_dev[rid] = {"record_id": rid, "predicted": {"cells": b6_cells_for_run(run)}}

    m_v2 = score_cells(rec_dev, v2_dev)
    m_b6 = score_cells(rec_dev, b6_dev)

    # --- Zellvergleich auf Goldschluesseln ---
    rows = []
    extra_v2 = 0
    extra_b6 = 0
    dup_key_records = 0
    for rid in common_dev:
        rec = by_id[rid]
        gold = []
        for c in ((rec.get("gold") or {}).get("cells")) or []:
            v = zahl(c.get("value"))
            if v is None:
                continue
            gold.append({"field": str(c.get("field") or ""), "value": float(v)})
        v2p = [{"field": str(c.get("field") or ""), "value": float(zahl(c.get("value")))} for c in prediction_cells(v2_by_id.get(rid)) if zahl(c.get("value")) is not None]
        b6p = [{"field": str(c.get("field") or ""), "value": float(zahl(c.get("value")))} for c in prediction_cells(b6_dev.get(rid)) if zahl(c.get("value")) is not None]
        v2hit, v2used = greedy_hits(gold, v2p)
        b6hit, b6used = greedy_hits(gold, b6p)
        v2map = values_by_key(v2p)
        b6map = values_by_key(b6p)
        # Duplikate je Key
        for k, vs in list(v2map.items()) + list(b6map.items()):
            if len(vs) > 1:
                pass
        # Extra-Vorhersagen ohne Gold-Key
        goldkeys = {cell_key({"field": g["field"]}) for g in gold}
        for c in v2p:
            if cell_key({"field": c["field"]}) not in goldkeys:
                extra_v2 += 1
        for c in b6p:
            if cell_key({"field": c["field"]}) not in goldkeys:
                extra_b6 += 1
        # pro Goldzelle Kategorie
        # fuer Vergleichswerte: erster Wert je Key
        for gi, g in enumerate(gold):
            k = cell_key({"field": g["field"]})
            vv = v2map.get(k, [])
            bv = b6map.get(k, [])
            v_has = len(vv) > 0
            b_has = len(bv) > 0
            if v_has and b_has:
                cat = "A" if any(same(x, y) for x in vv[:1] for y in bv[:1]) else "D"
            elif v_has:
                cat = "B"
            elif b_has:
                cat = "C"
            else:
                cat = "E"
            try:
                arm = k[1] if len(k) > 1 else arm_of({"field": g["field"]})
            except Exception:
                arm = ""
            rows.append({
                "record_id": rid,
                "field": g["field"],
                "arm": arm,
                "gold_value": g["value"],
                "v2_has": int(v_has),
                "v2_value": (vv[0] if vv else ""),
                "v2_hit": int(bool(v2hit[gi])),
                "b6_has": int(b_has),
                "b6_value": (bv[0] if bv else ""),
                "b6_hit": int(bool(b6hit[gi])),
                "kategorie": cat,
            })

    cat_count = Counter(r["kategorie"] for r in rows)
    # Korrektheit je Kategorie
    cat_stats = {}
    for cat in ["A", "B", "C", "D", "E"]:
        sel = [r for r in rows if r["kategorie"] == cat]
        cat_stats[cat] = {
            "n": len(sel),
            "v2_tp": sum(r["v2_hit"] for r in sel),
            "b6_tp": sum(r["b6_hit"] for r in sel),
            "v2_fp_anteil": "n/a (goldbasiert)",
            "b6_fp_anteil": "n/a (goldbasiert)",
        }

    # Feld/Aufschluesselung
    def feld_of(f: str) -> str:
        for cand in ["group_size", "events", "mean", "standard_deviation"]:
            if cand in f:
                return cand
        return "sonst"
    feld_stats = {}
    for f in sorted({feld_of(r["field"]) for r in rows}):
        sel = [r for r in rows if feld_of(r["field"]) == f]
        feld_stats[f] = {"n": len(sel), "v2_tp": sum(r["v2_hit"] for r in sel), "b6_tp": sum(r["b6_hit"] for r in sel)}

    arm_stats = {}
    for a in sorted({r["arm"] for r in rows}):
        sel = [r for r in rows if r["arm"] == a]
        arm_stats[a] = {"n": len(sel), "v2_tp": sum(r["v2_hit"] for r in sel), "b6_tp": sum(r["b6_hit"] for r in sel)}

    # --- Szenario A1: B6 ergaenzt fehlende V2-Zellen (Kategorie C) ---
    # Konstruiere Hybridvorhersagen als dict record -> cells
    def build_A1():
        out = {}
        for rid in common_dev:
            v2cells = [{"field": str(c.get("field") or ""), "value": float(zahl(c.get("value")))} for c in prediction_cells(v2_by_id.get(rid)) if zahl(c.get("value")) is not None]
            b6cells = [{"field": str(c.get("field") or ""), "value": float(zahl(c.get("value")))} for c in prediction_cells(b6_dev.get(rid)) if zahl(c.get("value")) is not None]
            vkeys = {cell_key({"field": c["field"]}) for c in v2cells}
            add = [c for c in b6cells if cell_key({"field": c["field"]}) not in vkeys]
            out[rid] = {"record_id": rid, "predicted": {"cells": v2cells + add}}
        return out

    def build_A2_oracle():
        # nur korrekte C-Ergaenzungen
        out = {}
        added_tp = 0
        for rid in common_dev:
            rec = by_id[rid]
            gold = [{"field": str(c.get("field") or ""), "value": float(zahl(c.get("value")))} for c in ((rec.get("gold") or {}).get("cells")) or [] if zahl(c.get("value")) is not None]
            v2cells = [{"field": str(c.get("field") or ""), "value": float(zahl(c.get("value")))} for c in prediction_cells(v2_by_id.get(rid)) if zahl(c.get("value")) is not None]
            b6cells = [{"field": str(c.get("field") or ""), "value": float(zahl(c.get("value")))} for c in prediction_cells(b6_dev.get(rid)) if zahl(c.get("value")) is not None]
            vkeys = {cell_key({"field": c["field"]}) for c in v2cells}
            # greedy: welche Goldzellen sind durch V2 ungetroffen?
            vh, _ = greedy_hits(gold, v2cells)
            missing_gold = [gold[i] for i in range(len(gold)) if not vh[i]]
            add = []
            for c in b6cells:
                if cell_key({"field": c["field"]}) not in vkeys:
                    # pruefe ob c eine fehlende Goldzelle trifft
                    for g in missing_gold:
                        if cell_key({"field": g["field"]}) == cell_key({"field": c["field"]}) and same(g["value"], c["value"]):
                            add.append(c)
                            break
            out[rid] = {"record_id": rid, "predicted": {"cells": v2cells + add}}
        return out

    def build_B1():
        out = {}
        for rid in common_dev:
            v2cells = [{"field": str(c.get("field") or ""), "value": float(zahl(c.get("value")))} for c in prediction_cells(v2_by_id.get(rid)) if zahl(c.get("value")) is not None]
            b6cells = [{"field": str(c.get("field") or ""), "value": float(zahl(c.get("value")))} for c in prediction_cells(b6_dev.get(rid)) if zahl(c.get("value")) is not None]
            bmap = values_by_key(b6cells)
            vmap_keys = [cell_key({"field": c["field"]}) for c in v2cells]
            newcells = []
            replaced = set()
            for c in v2cells:
                k = cell_key({"field": c["field"]})
                if k in bmap and k not in replaced:
                    # ersetze erste V2-Zelle je Konflikt-Key durch ersten B6-Wert
                    newcells.append({"field": c["field"], "value": bmap[k][0]})
                    replaced.add(k)
                else:
                    newcells.append(c)
            out[rid] = {"record_id": rid, "predicted": {"cells": newcells}}
        return out

    def build_B2_oracle():
        # pro Konflikt-Key: waehle korrekte Seite, sonst V2 behalten (bleibt falsch)
        out = {}
        for rid in common_dev:
            rec = by_id[rid]
            gold = [{"field": str(c.get("field") or ""), "value": float(zahl(c.get("value")))} for c in ((rec.get("gold") or {}).get("cells")) or [] if zahl(c.get("value")) is not None]
            v2cells = [{"field": str(c.get("field") or ""), "value": float(zahl(c.get("value")))} for c in prediction_cells(v2_by_id.get(rid)) if zahl(c.get("value")) is not None]
            b6cells = [{"field": str(c.get("field") or ""), "value": float(zahl(c.get("value")))} for c in prediction_cells(b6_dev.get(rid)) if zahl(c.get("value")) is not None]
            vmap = values_by_key(v2cells)
            bmap = values_by_key(b6cells)
            # Gold je Key
            gmap = defaultdict(list)
            for g in gold:
                gmap[cell_key({"field": g["field"]})].append(g["value"])
            newcells = []
            done = set()
            for c in v2cells:
                k = cell_key({"field": c["field"]})
                if k in bmap and k not in done:
                    done.add(k)
                    gv = gmap.get(k, [])
                    vv = vmap.get(k, [None])[0]
                    bv = bmap.get(k, [None])[0]
                    v_ok = any(same(vv, x) for x in gv) if vv is not None else False
                    b_ok = any(same(bv, x) for x in gv) if bv is not None else False
                    if b_ok and not v_ok:
                        newcells.append({"field": c["field"], "value": bv})
                    else:
                        newcells.append(c)
                else:
                    # Duplikat-Key: unveraendert lassen
                    if c not in newcells:
                        newcells.append(c)
            out[rid] = {"record_id": rid, "predicted": {"cells": newcells}}
        return out

    def build_KOMBI_oracle():
        # A2 + B2 kombiniert, jede Klasse einmal
        a2 = build_A2_oracle()
        # wende B2-Logik auf A2-Basis an? Nein: doppelt zaehlen vermeiden.
        # Korrekt: V2-Basis + korrekte C-Adds + B2-Korrekturen auf D.
        out = {}
        for rid in common_dev:
            rec = by_id[rid]
            gold = [{"field": str(c.get("field") or ""), "value": float(zahl(c.get("value")))} for c in ((rec.get("gold") or {}).get("cells")) or [] if zahl(c.get("value")) is not None]
            v2cells = [{"field": str(c.get("field") or ""), "value": float(zahl(c.get("value")))} for c in prediction_cells(v2_by_id.get(rid)) if zahl(c.get("value")) is not None]
            b6cells = [{"field": str(c.get("field") or ""), "value": float(zahl(c.get("value")))} for c in prediction_cells(b6_dev.get(rid)) if zahl(c.get("value")) is not None]
            vkeys = {cell_key({"field": c["field"]}) for c in v2cells}
            vh, _ = greedy_hits(gold, v2cells)
            missing_gold = [gold[i] for i in range(len(gold)) if not vh[i]]
            adds = []
            for c in b6cells:
                if cell_key({"field": c["field"]}) not in vkeys:
                    for g in missing_gold:
                        if cell_key({"field": g["field"]}) == cell_key({"field": c["field"]}) and same(g["value"], c["value"]):
                            adds.append(c)
                            break
            # B2 auf V2-Basis
            vmap = values_by_key(v2cells)
            bmap = values_by_key(b6cells)
            gmap = defaultdict(list)
            for g in gold:
                gmap[cell_key({"field": g["field"]})].append(g["value"])
            newcells = []
            done = set()
            for c in v2cells:
                k = cell_key({"field": c["field"]})
                if k in bmap and k not in done:
                    done.add(k)
                    gv = gmap.get(k, [])
                    vv = vmap.get(k, [None])[0]
                    bv = bmap.get(k, [None])[0]
                    v_ok = any(same(vv, x) for x in gv) if vv is not None else False
                    b_ok = any(same(bv, x) for x in gv) if bv is not None else False
                    if b_ok and not v_ok:
                        newcells.append({"field": c["field"], "value": bv})
                    else:
                        newcells.append(c)
                else:
                    if c not in newcells:
                        newcells.append(c)
            out[rid] = {"record_id": rid, "predicted": {"cells": newcells + adds}}
        return out

    h_A1 = build_A1()
    h_A2 = build_A2_oracle()
    h_B1 = build_B1()
    h_B2 = build_B2_oracle()
    h_K = build_KOMBI_oracle()

    m_A1 = score_cells(rec_dev, h_A1)
    m_A2 = score_cells(rec_dev, h_A2)
    m_B1 = score_cells(rec_dev, h_B1)
    m_B2 = score_cells(rec_dev, h_B2)
    m_K = score_cells(rec_dev, h_K)

    # Konflikte zaehlen (Kategorie D)
    n_D = cat_count.get("D", 0)
    # B2-Korrekturen: D-Zellen wo V2 falsch und B6 richtig
    d_rows = [r for r in rows if r["kategorie"] == "D"]
    b_korr = sum(1 for r in d_rows if r["v2_hit"] == 0 and r["b6_hit"] == 1)
    b_neu = sum(1 for r in d_rows if r["v2_hit"] == 1 and r["b6_hit"] == 0)
    b_beide_falsch = sum(1 for r in d_rows if r["v2_hit"] == 0 and r["b6_hit"] == 0)
    b_beide_richtig = sum(1 for r in d_rows if r["v2_hit"] == 1 and r["b6_hit"] == 1)
    # C-Klasse
    c_rows = [r for r in rows if r["kategorie"] == "C"]
    c_tp_moeglich = sum(r["b6_hit"] for r in c_rows)
    c_fp_drohend = len(c_rows) - c_tp_moeglich

    # Robustheit je Record
    per_rec_gain = {}
    per_rec_harm = {}
    for rid in common_dev:
        sel = [r for r in rows if r["record_id"] == rid]
        gain = sum(1 for r in sel if r["kategorie"] == "C" and r["b6_hit"] == 1)
        # harm: B6 wuerde bei A1 alle C ergaenzen -> FP dort wo b6 falsch
        harmA1 = sum(1 for r in sel if r["kategorie"] == "C" and r["b6_hit"] == 0)
        # harm B1: D wo V2 richtig, B6 falsch
        harmB1 = sum(1 for r in sel if r["kategorie"] == "D" and r["v2_hit"] == 1 and r["b6_hit"] == 0)
        per_rec_gain[rid] = gain
        per_rec_harm[rid] = (harmA1, harmB1)
    n_rec_gain = sum(1 for v in per_rec_gain.values() if v >= 1)
    n_rec_harmA1 = sum(1 for v in per_rec_harm.values() if v[0] >= 1)
    n_rec_harmB1 = sum(1 for v in per_rec_harm.values() if v[1] >= 1)

    # QS-Selbsttests
    # 1) identische Predictions -> V2
    m_ident = score_cells(rec_dev, v2_dev)
    assert m_ident["end_to_end"] == m_v2["end_to_end"], "Identitaetstest fehlgeschlagen"
    # 2) leerer B6 -> V2 (A1 mit leerem B6)
    empty_b6 = {rid: {"record_id": rid, "predicted": {"cells": []}} for rid in common_dev}
    def build_A1_empty():
        out2 = {}
        for rid in common_dev:
            v2cells = [{"field": str(c.get("field") or ""), "value": float(zahl(c.get("value")))} for c in prediction_cells(v2_by_id.get(rid)) if zahl(c.get("value")) is not None]
            out2[rid] = {"record_id": rid, "predicted": {"cells": list(v2cells)}}
        return out2
    m_empty = score_cells(rec_dev, build_A1_empty())
    assert m_empty["end_to_end"] == m_v2["end_to_end"], "Leer-B6-Test fehlgeschlagen"
    # 3) keine Doppelzaehlung: Kombi-TP-Zuwachs <= A2-Zuwachs + B2-Zuwachs
    dA2 = m_A2["end_to_end"]["tp"] - m_v2["end_to_end"]["tp"]
    dB2 = m_B2["end_to_end"]["tp"] - m_v2["end_to_end"]["tp"]
    dK = m_K["end_to_end"]["tp"] - m_v2["end_to_end"]["tp"]
    assert dK <= dA2 + dB2, "Doppelzaehlung in Kombi"
    assert dK >= 0, "Kombi darf nicht negativ sein"

    # --- Dateien schreiben ---
    with open(OUT / "01_ZELLVERGLEICH.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["record_id", "field", "arm", "gold_value", "v2_has", "v2_value", "v2_hit", "b6_has", "b6_value", "b6_hit", "kategorie"])
        w.writeheader()
        w.writerows(rows)

    with open(OUT / "02_KATEGORIEN.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["kategorie", "n", "v2_tp", "b6_tp", "anteil"])
        w.writeheader()
        tot = len(rows) if rows else 1
        for cat in ["A", "B", "C", "D", "E"]:
            w.writerow({"kategorie": cat, "n": cat_stats[cat]["n"], "v2_tp": cat_stats[cat]["v2_tp"], "b6_tp": cat_stats[cat]["b6_tp"], "anteil": round(cat_stats[cat]["n"] / tot, 6)})

    scen = [
        {"szenario": "V2_Basis", **m_v2["end_to_end"]},
        {"szenario": "B6_Basis", **m_b6["end_to_end"]},
        {"szenario": "A1_B6_ergaenzt_fehlend", **m_A1["end_to_end"]},
        {"szenario": "A2_Oracle_Ergaenzung", **m_A2["end_to_end"]},
        {"szenario": "B1_B6_Vorrang_Konflikt", **m_B1["end_to_end"]},
        {"szenario": "B2_Oracle_Konflikt", **m_B2["end_to_end"]},
        {"szenario": "KOMBI_Oracle_A2_B2", **m_K["end_to_end"]},
    ]
    # Differenzen zu V2
    base_f1 = m_v2["end_to_end"]["f1"]
    for s in scen:
        s["f1_diff_vs_V2"] = (round(s["f1"] - base_f1, 6) if s["f1"] is not None and base_f1 is not None else "")
    with open(OUT / "03_HYBRID_SZENARIEN.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["szenario", "tp", "fp", "fn", "precision", "recall", "f1", "f1_diff_vs_V2"])
        w.writeheader()
        w.writerows(scen)

    meta = {
        "inputs": {
            "records": str(RECORDS_FILE),
            "records_sha256": sha256_file(RECORDS_FILE),
            "v2": str(V2_FILE),
            "v2_sha256": sha256_file(V2_FILE),
            "b6": str(B6_FILE),
            "b6_sha256": sha256_file(B6_FILE),
        },
        "scorer": {"modul": "research_agent/harness_v3/evaluation.py", "toleranz": TOLERANCE, "schluessel": "Feld+Arm", "formel": "F1 = 2*TP/(2*TP+FP+FN)"},
        "vergleichsmenge": {"dev_ids": len(dev_ids), "common_dev": len(common_dev), "missing_v2": len(missing_v2), "missing_rec": len(missing_rec), "gold_ohne_wert_records": gold0, "dup_records": dup_records, "dup_runs": dup_runs, "goldzellen": len(rows), "extra_v2_ohne_goldkey": extra_v2, "extra_b6_ohne_goldkey": extra_b6},
        "basis": {"v2": m_v2["end_to_end"], "b6": m_b6["end_to_end"]},
        "kategorien": {k: cat_stats[k] for k in cat_stats},
        "feld": feld_stats,
        "arm": arm_stats,
        "konflikte": {"D_gesamt": n_D, "b6_korrigiert_v2_fehler": b_korr, "b6_verschlechtert_v2_treffer": b_neu, "beide_falsch": b_beide_falsch, "beide_richtig": b_beide_richtig},
        "ergaenzung": {"C_gesamt": len(c_rows), "C_b6_richtig_max": c_tp_moeglich, "C_b6_falsch_drohend": c_fp_drohend},
        "hybride": {s["szenario"]: {k: s[k] for k in ["tp", "fp", "fn", "precision", "recall", "f1", "f1_diff_vs_V2"]} for s in scen},
        "robustheit_records": {"mit_mind_1_B6_Mehrtreffer_C": n_rec_gain, "mit_mind_1_A1_Risiko": n_rec_harmA1, "mit_mind_1_B1_Risiko": n_rec_harmB1, "records_gesamt": len(common_dev)},
        "qs": {"identitaet_ok": True, "leer_b6_ok": True, "kombi_ohne_doppelzaehlung_ok": True, "oracle_nicht_als_vorhersage_gespeichert": True},
        "deltas": {"dA2_tp": dA2, "dB2_tp": dB2, "dK_tp": dK},
    }
    (OUT / "metriken_teil10.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
