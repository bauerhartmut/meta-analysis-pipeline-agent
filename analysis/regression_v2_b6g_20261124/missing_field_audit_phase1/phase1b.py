"""Phase 1b (V2.2): Offline-Checks auf den 240 Im-Prompt-FN-Faellen.

Rein deterministisch, keine Pipeline-Aenderung, kein Modelllauf.
Quellen: audit_truncation_zeilen.csv, Teil6/Teil7-CSVs, Records, V2-Nachzug.
Checks: A length-Abrueche, B Feld-/Strukturverteilung, C Teil-Auslassung.
"""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

OUT = Path(__file__).resolve().parent
AUD = OUT / "audit_truncation_zeilen.csv"
T6 = REPO / "analysis/regression_v2_b6g_20261124/teil6/fehlende_v2_klassifikation.csv"
T7_LD = REPO / "analysis/regression_v2_b6g_20261124/teil7/leere_zeilen_dev379.csv"
T7_LJ = REPO / "analysis/regression_v2_b6g_20261124/teil7/leere_zeilen_disjunkt320.csv"
SETS699 = REPO / "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl"
V2_FILE = REPO / "public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/predictions_nachzug_20261122.jsonl"


def read_csv(pfad: Path) -> list[dict]:
    with open(pfad, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def load_jsonl(pfad: Path) -> list[dict]:
    return [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines() if z.strip()]


def feld_statistik(rows: list[dict]) -> dict:
    return dict(Counter(r["field"].split("_", 1)[-1] for r in rows))


def main() -> int:
    zeilen = read_csv(AUD)
    prompt240 = [z for z in zeilen if z["status"] == "im_prompt_trotzdem_fn"]
    dev240 = [z for z in prompt240 if z["split"] == "dev379"]
    dis240 = [z for z in prompt240 if z["split"] == "disjunkt320"]

    recs = {str(r.get("record_id") or ""): r for r in load_jsonl(SETS699)}

    # --- Check A: length-Abrueche ---
    leer_dev, leer_dis = read_csv(T7_LD), read_csv(T7_LJ)
    len_dev = [r for r in leer_dev if r.get("finish_reason") == "length"]
    len_dis = [r for r in leer_dis if r.get("finish_reason") == "length"]

    def gold_n(r: dict) -> int:
        return len((recs.get(r["record_id"], {}).get("gold") or {}).get("cells") or [])

    a = {
        "length_dev_records": len(len_dev),
        "length_disjunkt_records": len(len_dis),
        "length_dev_ids": sorted(r["record_id"] for r in len_dev),
        "length_disjunkt_ids": sorted(r["record_id"] for r in len_dis),
        "length_dev_goldzellen": sum(gold_n(r) for r in len_dev),
        "length_disjunkt_goldzellen": sum(gold_n(r) for r in len_dis),
    }

    # --- Check B: Feld- & Strukturverteilung der 240 ---
    b = {
        "n_gesamt": len(prompt240), "n_dev": len(dev240), "n_disjunkt": len(dis240),
        "nach_feld_gesamt": feld_statistik(prompt240),
        "nach_feld_dev": feld_statistik(dev240),
        "nach_feld_disjunkt": feld_statistik(dis240),
        "nach_arm_gesamt": dict(Counter(z["arm"] for z in prompt240)),
        "nach_fundstelle_gesamt": dict(Counter(z["fundstelle_art"] for z in prompt240)),
        "nach_fundstelle_dev": dict(Counter(z["fundstelle_art"] for z in dev240)),
        "nach_fundstelle_disjunkt": dict(Counter(z["fundstelle_art"] for z in dis240)),
    }

    # --- Check C: Teil-Auslassung in den 59 Dev-iii-Records ---
    t6 = read_csv(T6)
    iii_ids = sorted({r["record_id"] for r in t6 if r.get("klasse") == "iii_feld_fehlt"})
    v2_by_id: dict[str, list[dict]] = {}
    for row in load_jsonl(V2_FILE):
        rid = str(row.get("record_id") or "")
        cells = (((row.get("predicted") or {}).get("cells")) or []) or (row.get("rows") or [])
        v2_by_id.setdefault(rid, []).extend(
            [{"field": str(c.get("field") or ""), "value": c.get("value")} for c in cells if str(c.get("field") or "")]
        )
    status_pro_feld = {(z["record_id"], z["field"]): z["status"] for z in zeilen if z["split"] == "dev379"}
    iii_status = Counter(status_pro_feld.get((r["record_id"], r["field"]), "ohne_audit") for r in t6 if r.get("klasse") == "iii_feld_fehlt")
    fn_pro_rec: dict[str, list[str]] = {}
    for r in t6:
        if r.get("klasse") != "iii_feld_fehlt":
            continue
        if status_pro_feld.get((r["record_id"], r["field"])) == "im_prompt_trotzdem_fn":
            fn_pro_rec.setdefault(r["record_id"], []).append(r["field"])
    muster = Counter()
    sd_ohne_mean_extrahiert = mean_ohne_sd = gs_fehlt_rest_da = 0
    for rid in iii_ids:
        fn_felder = set(fn_pro_rec.get(rid, []))
        pred_felder = {c["field"] for c in v2_by_id.get(rid, [])}
        fn_stat = {f.split("_", 1)[-1] for f in fn_felder}
        pred_stat = {f.split("_", 1)[-1] for f in pred_felder}
        if "standard_deviation" in fn_stat and "mean" in pred_stat:
            sd_ohne_mean_extrahiert += 1
        if "mean" in fn_stat and "standard_deviation" in pred_stat:
            mean_ohne_sd += 1
        if "group_size" in fn_stat and (pred_stat - {"group_size"}):
            gs_fehlt_rest_da += 1
        muster[f"fn={sorted(fn_stat)}|pred={sorted(pred_stat)}"] += 1
    c = {
        "iii_records": len(iii_ids),
        "iii_fn_gesamt": 112,
        "iii_fn_nach_audit_status": dict(iii_status),
        "iii_fn_im_prompt": sum(len(v) for v in fn_pro_rec.values()),
        "sd_fehlt_aber_mean_extrahiert_records": sd_ohne_mean_extrahiert,
        "mean_fehlt_aber_sd_extrahiert_records": mean_ohne_sd,
        "group_size_fehlt_aber_rest_extrahiert_records": gs_fehlt_rest_da,
        "top_muster": muster.most_common(10),
    }

    ergebnis = {"check_a_length": a, "check_b_verteilung": b, "check_c_teilauslassung": c}
    (OUT / "phase1b.json").write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(ergebnis, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
