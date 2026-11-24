"""Offline-Regressionsauswertung V2 gegen B6g (nur lesend, deterministisch).

Liest: Records-Gold, V2-Nachzug, B6g-resolution, Stufe-0-Config,
erstursachen.jsonl, faelle.jsonl (f\u00e4lle.jsonl mit Umlaut).
Schreibt nur in dieses Verzeichnis: CSVs plus metriken.json.
Kein Modellaufruf, kein Netz, keine \u00c4nderung an bestehenden Dateien.
"""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from research_agent.harness_v3.evaluation import (  # noqa: E402
    TOLERANCE,
    cell_key,
    load_jsonl,
    merge_predictions,
    score_cells,
    zahl,
)

OUT = Path(__file__).resolve().parent
RECORDS_FILE = REPO / "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl"
V2_FILE = REPO / "public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/predictions_nachzug_20261122.jsonl"
B6_FILE = REPO / "data/harness_v4/phaseB_b6g_dev379/resolution.json"
STUFE0 = REPO / "docs/harness_v4/stufe0_experiment_config_v1.json"
ERST_FILE = REPO / "data/harness_v4/phaseB_erstursache_vergleich/erstursachen.jsonl"
FAELLE_FILE = REPO / "data/harness_v4/phaseA_diagnose_b6g/f\u00e4lle.jsonl"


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


def pred_list_v2(row: dict | None) -> list:
    if not row:
        return []
    cells = ((row.get("predicted") or {}).get("cells")) or row.get("rows") or []
    out = []
    for cell in cells:
        v = zahl(cell.get("value"))
        if v is None:
            continue
        out.append({"field": str(cell.get("field") or ""), "value": float(v)})
    return out


def match_gold(gold: list, preds: list) -> tuple[list[bool], list[bool]]:
    """Greedy wie bilanz: Goldreihenfolge, erste ungenutzte passende Vorhersage."""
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
    stufe0 = json.loads(STUFE0.read_text(encoding="utf-8"))
    ids40 = list(stufe0["sets"]["dev40_voll_40"])
    records = load_jsonl(RECORDS_FILE)
    by_id = {str(r.get("record_id") or ""): r for r in records}

    v2_rows = load_jsonl(V2_FILE)
    v2_by_id = merge_predictions(v2_rows)

    payload = json.loads(B6_FILE.read_text(encoding="utf-8"))
    runs = payload.get("runs", [])
    dev_ids = [str(run.get("record_id") or "") for run in runs]
    b6_by_id: dict[str, dict] = {}
    for run in runs:
        rid = str(run.get("record_id") or "")
        cells = []
        for _field, cell in ((run.get("cells") or {}).items()):
            if cell.get("status") == "resolved" and cell.get("value") is not None:
                v = zahl(cell.get("value"))
                if v is None:
                    continue
                cells.append({"field": str(cell.get("field") or ""), "value": float(v)})
        b6_by_id[rid] = {"record_id": rid, "predicted": {"cells": cells}}

    rec40 = [by_id[i] for i in ids40 if i in by_id]
    rec_dev = [by_id[i] for i in dev_ids if i in by_id]
    v2_40 = {i: v2_by_id[i] for i in ids40 if i in v2_by_id}
    b6_40 = {i: b6_by_id[i] for i in ids40 if i in b6_by_id}
    v2_dev = {i: v2_by_id[i] for i in dev_ids if i in v2_by_id}
    b6_dev = {i: b6_by_id[i] for i in dev_ids if i in b6_by_id}

    m_v2_40 = score_cells(rec40, v2_40)
    m_b6_40 = score_cells(rec40, b6_40)
    m_v2_dev = score_cells(rec_dev, v2_dev)
    m_b6_dev = score_cells(rec_dev, b6_dev)

    # Pro Goldzelle 40er
    run_by_id = {str(run.get("record_id") or ""): run for run in runs}
    erst_by_key: dict[tuple, dict] = {}
    for line in ERST_FILE.read_text(encoding="utf-8").splitlines():
        if line.strip():
            e = json.loads(line)
            erst_by_key[(str(e.get("record_id")), str(e.get("field")))] = e
    faelle_by_key: dict[tuple, dict] = {}
    for line in FAELLE_FILE.read_text(encoding="utf-8").splitlines():
        if line.strip():
            e = json.loads(line)
            faelle_by_key[(str(e.get("record_id")), str(e.get("field")))] = e

    zellen = []
    for rid in ids40:
        rec = by_id.get(rid)
        if rec is None:
            continue
        gold = gold_list(rec)
        v2p = pred_list_v2(v2_by_id.get(rid))
        b6p = pred_list_v2(b6_by_id.get(rid))
        v2hit, _ = match_gold(gold, v2p)
        b6hit, _ = match_gold(gold, b6p)
        run = run_by_id.get(rid, {})
        bcells = (run.get("cells") or {})
        for gi, g in enumerate(gold):
            bcell = bcells.get(g["field"], {})
            status = str(bcell.get("status") or "nicht geprüft")
            bval = zahl(bcell.get("value"))
            alts = [x for x in (bcell.get("alternatives") or []) if zahl(x) is not None]
            alts_f = [float(zahl(x)) for x in alts]  # type: ignore[arg-type]
            in_alts = any(same(a, g["value"]) for a in alts_f) if alts_f else False
            rang = ""
            if in_alts:
                srt = sorted(alts_f)
                for idx, a in enumerate(srt, start=1):
                    if same(a, g["value"]):
                        rang = idx
                        break
            fentry = faelle_by_key.get((rid, g["field"]), {})
            kand = ""
            if fentry:
                vc = fentry.get("value_candidates") or []
                vals = [float(zahl(c.get("value_normalized"))) for c in vc if zahl(c.get("value_normalized")) is not None]
                if vals and any(same(a, g["value"]) for a in vals):
                    kand = "ja"
                elif vals:
                    kand = "nein"
            # V2-Ausgabe: erster passender Wert mit Schluessel, sonst leer
            v2val = ""
            gk = cell_key({"field": g["field"]})
            for p in v2p:
                if cell_key({"field": p["field"]}) == gk and same(p["value"], g["value"]):
                    v2val = p["value"]
                    break
            zellen.append({
                "record_id": rid,
                "document_id": str(run.get("document_id") or ""),
                "field": g["field"],
                "arm": str(cell_key({"field": g["field"]})[1]) if len(cell_key({"field": g["field"]})) > 1 else "",
                "gold_value": g["value"],
                "v2_value": v2val,
                "v2_hit": "TP" if v2hit[gi] else "FN",
                "b6_status": status,
                "b6_value": (float(bval) if bval is not None else ""),
                "b6_hit": "TP" if b6hit[gi] else "FN",
                "gold_in_alternativen": ("ja" if in_alts else ("nein" if alts_f else "")),
                "alternativ_rang_sortiert": rang,
                "gold_in_kandidaten_faelle": kand,
                "erstursache": str((erst_by_key.get((rid, g["field"]), {}) or {}).get("cause") or ""),
                "fehlerklasse_faelle": str((fentry or {}).get("error_class") or ""),
            })

    with open(OUT / "tabelle_40_goldzellen.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(zellen[0].keys()))
        w.writeheader()
        w.writerows(zellen)

    v2only = [z for z in zellen if z["v2_hit"] == "TP" and z["b6_hit"] == "FN"]
    b6only = [z for z in zellen if z["v2_hit"] == "FN" and z["b6_hit"] == "TP"]
    beide = [z for z in zellen if z["v2_hit"] == "TP" and z["b6_hit"] == "TP"]
    with open(OUT / "verluststufen_v2only.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(v2only[0].keys()) if v2only else ["hinweis"])
        w.writeheader()
        if v2only:
            w.writerows(v2only)
        else:
            w.writerow({"hinweis": "keine"})

    cause_counts = Counter(z["erstursache"] or "(leer)" for z in v2only)
    class_counts = Counter(z["fehlerklasse_faelle"] or "(leer)" for z in v2only)
    ohne = [z for z in v2only if not z["erstursache"] and not z["fehlerklasse_faelle"]]

    # Je Dokument Dev 379
    doc_gold: dict[str, int] = Counter()
    doc_v2tp: dict[str, int] = Counter()
    doc_b6tp: dict[str, int] = Counter()
    doc_b6fp: dict[str, int] = Counter()
    doc_b6res: dict[str, int] = Counter()
    doc_of: dict[str, str] = {}
    for rid in dev_ids:
        rec = by_id.get(rid)
        run = run_by_id.get(rid, {})
        doc = str(run.get("document_id") or "")
        doc_of[rid] = doc
        gold = gold_list(rec) if rec else []
        doc_gold[doc] += len(gold)
        v2p = pred_list_v2(v2_by_id.get(rid))
        b6p = pred_list_v2(b6_by_id.get(rid))
        vh, vu = match_gold(gold, v2p)
        bh, bu = match_gold(gold, b6p)
        doc_v2tp[doc] += sum(1 for x in vh if x)
        doc_b6tp[doc] += sum(1 for x in bh if x)
        doc_b6fp[doc] += sum(1 for u in bu if not u)
        doc_b6res[doc] += len(b6p)
    docs = sorted(set(doc_of.values()) | set(doc_gold.keys()))
    with open(OUT / "je_dokument_dev379.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["document_id", "gold", "v2_tp", "b6_tp", "b6_fp", "b6_resolved", "b6_ohne_treffer"])
        for d in docs:
            w.writerow([d, doc_gold.get(d, 0), doc_v2tp.get(d, 0), doc_b6tp.get(d, 0),
                        doc_b6fp.get(d, 0), doc_b6res.get(d, 0),
                        "ja" if doc_b6tp.get(d, 0) == 0 else "nein"])

    # PMC115849
    pmc_runs = [r for r in runs if r.get("document_id") == "PMC115849"]
    pmc_gold_by_field: dict[str, list[tuple[str, float]]] = defaultdict(list)
    for r in pmc_runs:
        rec = by_id.get(str(r.get("record_id")))
        for g in (gold_list(rec) if rec else []):
            pmc_gold_by_field[g["field"]].append((str(r.get("record_id")), g["value"]))
    pmc_rows = []
    for r in pmc_runs:
        for fname, cell in ((r.get("cells") or {}).items()):
            if cell.get("status") != "resolved" or cell.get("value") is None:
                continue
            bv = float(zahl(cell.get("value")))  # type: ignore[arg-type]
            same_field = pmc_gold_by_field.get(fname, [])
            best = ""
            best_rec = ""
            if same_field:
                br, bv_g = min(same_field, key=lambda t: abs(t[1] - bv))
                best_rec, best = br, bv_g
            pmc_rows.append({
                "record_id": str(r.get("record_id")),
                "field": fname,
                "b6_value": bv,
                "naechster_goldwert_gleiches_feld": best,
                "naechster_gold_record": best_rec,
                "abstand": (abs(bv - best) if best != "" else ""),
                "source_refs": ";".join(cell.get("source_refs") or []),
                "reason": str(cell.get("reason") or ""),
            })
    pmc_rows.sort(key=lambda d: (d["field"], d["record_id"]))
    with open(OUT / "pmc115849_b6_gegen_gold.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(pmc_rows[0].keys()) if pmc_rows else ["hinweis"])
        w.writeheader()
        w.writerows(pmc_rows if pmc_rows else [{"hinweis": "keine"}])

    metriken = {
        "v2_40": m_v2_40, "b6_40": m_b6_40, "v2_dev379": m_v2_dev, "b6_dev379": m_b6_dev,
        "ids40_n": len(ids40), "dev_n": len(dev_ids),
        "gold40": sum(1 for z in zellen for _ in [0]) // 1,
        "v2_tp_40": sum(1 for z in zellen if z["v2_hit"] == "TP"),
        "b6_tp_40": sum(1 for z in zellen if z["b6_hit"] == "TP"),
        "nur_v2": len(v2only), "nur_b6": len(b6only), "beide": len(beide),
        "keiner": sum(1 for z in zellen if z["v2_hit"] == "FN" and z["b6_hit"] == "FN"),
        "erstursache_zaehlung_v2only": dict(cause_counts),
        "fehlerklasse_zaehlung_v2only": dict(class_counts),
        "v2only_ohne_ursache_n": len(ohne),
        "pmc115849_b6_resolved_n": len(pmc_rows),
        "pmc115849_docs_runs_n": len(pmc_runs),
    }
    (OUT / "metriken.json").write_text(json.dumps(metriken, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: metriken[k] for k in ["v2_40", "b6_40", "v2_dev379", "b6_dev379", "nur_v2", "nur_b6", "beide", "keiner"]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
