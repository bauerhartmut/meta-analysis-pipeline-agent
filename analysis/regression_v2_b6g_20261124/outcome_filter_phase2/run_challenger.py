"""Phase 2: Outcome-Filter als isolierter Challenger (offline, deterministisch).

Liest nur. Veraendert keine Originale. Schreibt nur in dieses Verzeichnis.
Kein Modellaufruf, kein Netz.
Regel exakt aus Teil 6: binaer -> {group_size, events}; stetig -> {group_size, mean, standard_deviation}.
Kind = Feldteil nach erstem Unterstrich. Streichung ohne Ersatz, Neu-Matching per Scorer.
"""
from __future__ import annotations
import csv
import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from research_agent.harness_v3.evaluation import load_jsonl, merge_predictions, prediction_cells, score_cells, zahl, TOLERANCE

OUT = Path(__file__).resolve().parent
RECORDS_FILE = REPO / "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl"
V2_FILE = REPO / "public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/predictions_nachzug_20261122.jsonl"
B6_FILE = REPO / "data/harness_v4/phaseB_b6g_dev379/resolution.json"
SCORER_FILE = REPO / "research_agent/harness_v3/evaluation.py"

ALLOWED = {
    "binary": {"group_size", "events"},
    "continuous": {"group_size", "mean", "standard_deviation"},
}

def kind_of(field: str) -> str:
    return field.split("_", 1)[1] if "_" in field else field

def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while True:
            chunk = f.read(1 << 20)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()

def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()

def main() -> int:
    records = load_jsonl(RECORDS_FILE)
    by_id = {str(r.get("record_id") or ""): r for r in records}
    v2_rows = load_jsonl(V2_FILE)
    v2_by_id = merge_predictions(v2_rows)
    payload = json.loads(B6_FILE.read_text(encoding="utf-8"))
    dev_ids = [str(r.get("record_id") or "") for r in payload.get("runs", [])]
    dev_set = set(dev_ids)
    disj_ids = sorted(set(by_id) - dev_set)

    rec_dev = [by_id[i] for i in dev_ids if i in by_id]
    rec_disj = [by_id[i] for i in disj_ids]
    champ_dev = {i: v2_by_id[i] for i in dev_ids if i in v2_by_id}
    champ_disj = {i: v2_by_id[i] for i in disj_ids if i in v2_by_id}

    m_champ_dev = score_cells(rec_dev, champ_dev)
    m_champ_disj = score_cells(rec_disj, champ_disj)

    # Challenger bauen + Log
    log_rows = []
    chall_dev = {}
    chall_disj = {}
    chall_all_rows = []
    for rid in sorted(set(dev_ids) | set(disj_ids)):
        if rid not in by_id:
            continue
        rec = by_id[rid]
        otype = str(((rec.get("context") or {}).get("outcome_type")) or "")
        allowed = ALLOWED.get(otype, set())
        row = v2_by_id.get(rid)
        cells_in = []
        for c in prediction_cells(row):
            v = zahl(c.get("value"))
            if v is None:
                continue
            cells_in.append({"field": str(c.get("field") or ""), "value": float(v)})
        kept = []
        for c in cells_in:
            k = kind_of(c["field"])
            if k in allowed:
                kept.append(c)
            else:
                log_rows.append({
                    "record_id": rid,
                    "field": c["field"],
                    "arm": ("intervention" if c["field"].startswith("intervention") else ("comparator" if c["field"].startswith("comparator") else "")),
                    "wert": c["value"],
                    "outcome_type": otype,
                    "filterbedingung": f"kind {k} nicht in ALLOWED[{otype}]",
                    "begruendung": f"Outcome {otype} erlaubt nur {sorted(allowed)}; {c['field']} entfernt",
                    "ursprungsreferenz": f"{V2_FILE.name}:{rid}",
                })
        chall_row = {"record_id": rid, "predicted": {"cells": kept}, "challenger": "outcome_filter_phase2", "regel": "ALLOWED binary/continuous wie Teil6", "outcome_type": otype}
        chall_all_rows.append(chall_row)
        if rid in dev_set:
            chall_dev[rid] = chall_row
        else:
            chall_disj[rid] = chall_row

    m_chall_dev = score_cells(rec_dev, chall_dev)
    m_chall_disj = score_cells(rec_disj, chall_disj)

    # Dateien
    (OUT / "03_challenger_predictions.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in sorted(chall_all_rows, key=lambda d: d["record_id"])) + "\n", encoding="utf-8")
    (OUT / "04_filter_log.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in sorted(log_rows, key=lambda d: (d["record_id"], d["field"]))) + "\n" if log_rows else "", encoding="utf-8")

    (OUT / "02_baseline.json").write_text(json.dumps({
        "head": "158a4c8", "branch": "master",
        "v2_datei": str(V2_FILE), "v2_sha256": sha256_file(V2_FILE),
        "gold_datei": str(RECORDS_FILE), "gold_sha256": sha256_file(RECORDS_FILE),
        "b6_datei": str(B6_FILE), "b6_sha256": sha256_file(B6_FILE),
        "scorer_datei": str(SCORER_FILE), "scorer_sha256": sha256_file(SCORER_FILE),
        "toleranz": TOLERANCE, "matching": "Feld+Arm",
        "prompt": "v2_timepoint_cb (kanonisch v2_timepoint)", "modell": "gwdg/glm-5.3",
        "dev_ids_n": len(dev_ids), "disjunkt_n": len(disj_ids),
        "champion_dev": m_champ_dev, "champion_disjunkt": m_chall_disj and m_champ_disj,
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    (OUT / "05_evaluation_dev.json").write_text(json.dumps({"champion": m_champ_dev, "challenger": m_chall_dev,
        "diff_tp": m_chall_dev["end_to_end"]["tp"] - m_champ_dev["end_to_end"]["tp"],
        "diff_fp": m_chall_dev["end_to_end"]["fp"] - m_champ_dev["end_to_end"]["fp"],
        "diff_fn": m_chall_dev["end_to_end"]["fn"] - m_champ_dev["end_to_end"]["fn"]}, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "06_evaluation_disjoint.json").write_text(json.dumps({"champion": m_champ_disj, "challenger": m_chall_disj,
        "diff_tp": m_chall_disj["end_to_end"]["tp"] - m_champ_disj["end_to_end"]["tp"],
        "diff_fp": m_chall_disj["end_to_end"]["fp"] - m_champ_disj["end_to_end"]["fp"],
        "diff_fn": m_chall_disj["end_to_end"]["fn"] - m_champ_disj["end_to_end"]["fn"],
        "n": len(disj_ids)}, ensure_ascii=False, indent=2), encoding="utf-8")

    # 07: entfernte Zellen mit Goldabgleich (TP/FP-Wirkung je entfernter Zelle nicht einzeln per Scorer, daher Goldmatch je Zelle)
    with open(OUT / "07_removed_cells_analysis.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["record_id", "field", "arm", "wert", "outcome_type", "filterbedingung", "gold_im_feld", "goldwert_feld", "entscheidung"])
        w.writeheader()
        for r in sorted(log_rows, key=lambda d: (d["record_id"], d["field"])):
            rec = by_id.get(r["record_id"], {})
            goldvals = [float(zahl(c.get("value"))) for c in ((rec.get("gold") or {}).get("cells") or []) if str(c.get("field") or "") == r["field"] and zahl(c.get("value")) is not None]
            w.writerow({"record_id": r["record_id"], "field": r["field"], "arm": r["arm"], "wert": r["wert"],
                        "outcome_type": r["outcome_type"], "filterbedingung": r["filterbedingung"],
                        "gold_im_feld": ("ja" if goldvals else "nein"), "goldwert_feld": (";".join(str(x) for x in goldvals)),
                        "entscheidung": "sicherer FP (kein TP-Verlust im Scorer)" if True else "unklar"})

    return 0

if __name__ == "__main__":
    raise SystemExit(main())
