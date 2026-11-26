"""V2.2-E: Restliche FN verstehen (a, b, c). Nur lesend, kein Modellaufruf.

a) 28 FN der 14 Fallback-Records: Feld, Arm, Goldwert im Volltext?
b) group_size-FN aus Phase 1b: Prosa vs. Tabelle
c) Auswahlvorschlag N_EXPLIZIT-Pilot: 17 Dev-Records mit fehlendem group_size
   plus gleich grosse Kontrollmenge mit group_size-TP
"""
from __future__ import annotations
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "public_benchmark" / "extended_benchmark"))

from research_agent.harness_v3.evaluation import (
    cell_key, gold_cells, load_jsonl, merge_predictions, status_cells, zahl,
)

OUT = Path(__file__).resolve().parent
RECORDS_FILE = REPO / "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl"
HYBRID_FILE = REPO / "analysis/regression_v2_b6g_20261124/v22d_hybrid/predictions_hybrid_v22d.jsonl"
V2_FILE = REPO / "public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/predictions_nachzug_20261122.jsonl"
B6_FILE = REPO / "data/harness_v4/phaseB_b6g_dev379/resolution.json"
AUD = REPO / "analysis/regression_v2_b6g_20261124/missing_field_audit_phase1/audit_truncation_zeilen.csv"
T6 = REPO / "analysis/regression_v2_b6g_20261124/teil6/fehlende_v2_klassifikation.csv"
MD_DIR = REPO / "public_benchmark/raw_data/yun_volltexte_20261121/markdown_v2"
TOL = 1e-6
FALLBACK_IDS = [
    "yun2024:63", "yun2024:65", "yun2024:66", "yun2024:130", "yun2024:159",
    "yun2024:209", "yun2024:213", "yun2024:304", "yun2024:525", "yun2024:556",
    "yun2024:557", "yun2024:558", "yun2024:582", "yun2024:624",
]


def read_csv(pfad: Path) -> list[dict]:
    with open(pfad, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def num_varianten(wert: float) -> list[str]:
    out = [repr(wert)]
    if float(wert).is_integer():
        out.append(str(int(wert)))
    s = repr(wert).rstrip("0").rstrip(".")
    if s and s not in out:
        out.append(s)
    return list(dict.fromkeys(out))


def fundstelle(text: str, wert: float):
    for var in num_varianten(wert):
        m = re.compile(r"(?<![0-9.,])" + re.escape(var) + r"(?![0-9.,])").search(text)
        if m:
            return m.start()
    return None


def kontext_art(text: str, pos: int) -> str:
    start = text.rfind("\n", 0, pos) + 1
    end = text.find("\n", pos)
    zeile = text[start:end if end != -1 else len(text)]
    if "|" in zeile:
        return "Tabelle"
    if "abstract" in text[max(0, pos - 1200):pos].lower()[-400:]:
        return "Abstract"
    return "Prosa"


def volltext(rec: dict) -> str:
    """Volltext aus dem Record-Pfad (repo-relativ) oder ueber die Dokument-ID."""
    doc = rec.get("document") or {}
    kandidaten = []
    pfad = doc.get("path") or ""
    if pfad:
        kandidaten += [REPO / pfad, MD_DIR / pfad, MD_DIR / Path(pfad).name]
    if doc.get("id"):
        kandidaten.append(MD_DIR / f"{doc['id']}.md")
    for p in kandidaten:
        if p.is_file():
            return p.read_text(encoding="utf-8", errors="replace")
    return ""


def fn_zellen(rec: dict, row: dict | None) -> list[dict]:
    """Goldzellen, die die Zeile nicht trifft (Feld+Arm, TOL)."""
    gold = [(cell_key(c), zahl(c.get("value")), c) for c in gold_cells(rec) if zahl(c.get("value")) is not None]
    pred = [z for z in status_cells(rec, row)]
    verbraucht = [False] * len(pred)
    offen = []
    for key, wert, zelle in gold:
        treffer = False
        for i, eintrag in enumerate(pred):
            if verbraucht[i] or eintrag["key"] != key:
                continue
            if abs(eintrag["value"] - wert) <= TOL:
                verbraucht[i] = True
                treffer = True
                break
        if not treffer:
            offen.append({"field": str(zelle.get("field") or ""), "arm": str(zelle.get("arm") or ""), "gold": wert})
    return offen


def main() -> int:
    records = load_jsonl(RECORDS_FILE)
    by_id = {str(r.get("record_id") or ""): r for r in records}
    dev_ids = [str(r.get("record_id") or "") for r in json.loads(B6_FILE.read_text(encoding="utf-8")).get("runs", [])]
    dev_set = set(dev_ids)
    hybrid = merge_predictions(load_jsonl(HYBRID_FILE))
    v2 = merge_predictions(load_jsonl(V2_FILE))

    # ---------------- a) 28 FN der Fallback-Records
    fn_liste = []
    for rid in FALLBACK_IDS:
        rec = by_id[rid]
        text = volltext(rec)
        for fn in fn_zellen(rec, hybrid.get(rid)):
            pos = fundstelle(text, fn["gold"]) if text else None
            fn_liste.append({
                "record_id": rid,
                "split": "dev379" if rid in dev_set else "disjunkt320",
                "field": fn["field"],
                "feldart": fn["field"].split("_", 1)[-1],
                "arm": fn["arm"],
                "gold": fn["gold"],
                "volltext_zeichen": len(text),
                "gold_im_volltext": "ja" if pos is not None else ("nein" if text else "nicht geprüft"),
                "fundstelle_art": kontext_art(text, pos) if pos is not None else "",
            })
    a = {
        "n_fn": len(fn_liste),
        "nach_feldart": dict(Counter(f["feldart"] for f in fn_liste)),
        "group_size_fn": sum(1 for f in fn_liste if f["feldart"] == "group_size"),
        "nach_arm": dict(Counter(f["arm"] for f in fn_liste)),
        "im_volltext": dict(Counter(f["gold_im_volltext"] for f in fn_liste)),
        "im_volltext_je_feldart": {
            art: dict(Counter(f["gold_im_volltext"] for f in fn_liste if f["feldart"] == art))
            for art in sorted({f["feldart"] for f in fn_liste})
        },
        "fundstelle_art": dict(Counter(f["fundstelle_art"] for f in fn_liste if f["fundstelle_art"])),
        "zeilen": fn_liste,
    }

    # ---------------- b) group_size-FN aus Phase 1b
    audit = read_csv(AUD)
    prompt = [z for z in audit if z["status"] == "im_prompt_trotzdem_fn"]
    gs = [z for z in prompt if z["field"].split("_", 1)[-1] == "group_size"]
    b = {
        "im_prompt_fn_gesamt": len(prompt),
        "group_size_fn_gesamt": len(gs),
        "group_size_nach_fundstelle": dict(Counter(z["fundstelle_art"] for z in gs)),
        "group_size_nach_fundstelle_dev": dict(Counter(z["fundstelle_art"] for z in gs if z["split"] == "dev379")),
        "group_size_nach_fundstelle_disjunkt": dict(Counter(z["fundstelle_art"] for z in gs if z["split"] != "dev379")),
        "group_size_nach_arm": dict(Counter(z["arm"] for z in gs)),
        "group_size_gold_im_volltext": dict(Counter(z["gold_im_volltext"] for z in gs)),
        "prosa_anteil": round(sum(1 for z in gs if z["fundstelle_art"] == "Prosa") / len(gs), 4) if gs else None,
        "tabelle_anteil": round(sum(1 for z in gs if z["fundstelle_art"] == "Tabelle") / len(gs), 4) if gs else None,
    }

    # ---------------- c) Auswahl N_EXPLICIT-Pilot
    t6 = read_csv(T6)
    status_pro_feld = {(z["record_id"], z["field"]): z["status"] for z in audit if z["split"] == "dev379"}
    fn_pro_rec: dict[str, list[str]] = {}
    for r in t6:
        if r.get("klasse") != "iii_feld_fehlt":
            continue
        if status_pro_feld.get((r["record_id"], r["field"])) == "im_prompt_trotzdem_fn":
            fn_pro_rec.setdefault(r["record_id"], []).append(r["field"])
    v2_felder: dict[str, set[str]] = {}
    for rid in fn_pro_rec:
        v2_felder[rid] = {str(c.get("field") or "") for c in (v2.get(rid) or {}).get("predicted", {}).get("cells") or []}

    kandidaten = []
    for rid in sorted(fn_pro_rec):
        if rid not in dev_set or rid not in by_id:
            continue
        fn_stat = {f.split("_", 1)[-1] for f in fn_pro_rec[rid]}
        pred_stat = {f.split("_", 1)[-1] for f in v2_felder.get(rid, set())}
        if "group_size" in fn_stat and (pred_stat - {"group_size"}):
            kandidaten.append(rid)

    # Kontrolle: Dev-Records mit group_size-TP in V2
    kontrolle_pool = []
    for rid in dev_ids:
        if rid not in by_id:
            continue
        zellen = status_cells(by_id[rid], v2.get(rid))
        if any(z["status"] == "tp" and z["field"].endswith("group_size") for z in zellen):
            kontrolle_pool.append(rid)
    kontrolle_pool.sort()
    n = len(kandidaten)
    schritt = max(1, len(kontrolle_pool) // n) if n else 1
    kontrolle = kontrolle_pool[::schritt][:n]

    def zeile(rid: str, gruppe: str) -> dict:
        rec = by_id[rid]
        row = v2.get(rid) or {}
        return {
            "gruppe": gruppe,
            "record_id": rid,
            "goldzellen": len([c for c in gold_cells(rec) if zahl(c.get("value")) is not None]),
            "dokument_text_chars": (rec.get("document") or {}).get("text_chars"),
            "finish_reason": row.get("finish_reason"),
            "content_chars": row.get("content_chars"),
            "outcome_type": (rec.get("context") or {}).get("outcome_type"),
        }

    c = {
        "kandidaten_n": len(kandidaten),
        "kandidaten": [zeile(r, "kandidat") for r in kandidaten],
        "kontrolle_n": len(kontrolle),
        "kontrolle_pool_n": len(kontrolle_pool),
        "kontrolle_auswahl": f"sortiert nach record_id, jeder {schritt}. Eintrag, erste {n}",
        "kontrolle": [zeile(r, "kontrolle") for r in kontrolle],
        "kandidaten_mit_fallback": sorted(set(kandidaten) & set(FALLBACK_IDS)),
    }

    ergebnis = {"a_fallback_fn": a, "b_group_size_fn": b, "c_auswahl": c}
    (OUT / "v22e_audit.json").write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    print("a:", json.dumps({k: a[k] for k in ("n_fn", "nach_feldart", "group_size_fn", "nach_arm", "im_volltext", "im_volltext_je_feldart", "fundstelle_art")}, ensure_ascii=False))
    print("b:", json.dumps(b, ensure_ascii=False))
    print("c:", json.dumps({k: c[k] for k in ("kandidaten_n", "kontrolle_n", "kontrolle_pool_n", "kandidaten_mit_fallback")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
