"""V2.2-I: Bereinigte Obergrenze und Pilotlisten. Nur lesend, kein Modellaufruf.

a) Zustand der V2-Zeile fuer alle A/B-Zellen (78 Zellen, 46 Records)
b) Kandidaten gepoolt, nur Zustand "echte Auslassung"
c) K1 gepoolt, vollstaendige Antwort, group_size-TP
d) K2 gepoolt, Gold ohne group_size und Gold-Zellen > 0
e) Prompt-Laenge je Record mit build_prompt (limit 70000 und 45000)
"""
from __future__ import annotations
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "public_benchmark" / "extended_benchmark"))

from research_agent.harness_v3.evaluation import (
    gold_cells, load_jsonl, merge_predictions, prediction_cells, status_cells, zahl,
)
import run_extended_extraction as rx

OUT = Path(__file__).resolve().parent
EXPLIZIT = REPO / "analysis/regression_v2_b6g_20261124/v22g_explizit/v22g_explizit.json"
HYBRID = REPO / "analysis/regression_v2_b6g_20261124/v22d_hybrid/predictions_hybrid_v22d.jsonl"
RECORDS_FILE = REPO / "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl"
V2_FILE = REPO / "public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/predictions_nachzug_20261122.jsonl"
B6_FILE = REPO / "data/harness_v4/phaseB_b6g_dev379/resolution.json"
FALLBACK = {
    "yun2024:63", "yun2024:65", "yun2024:66", "yun2024:130", "yun2024:159",
    "yun2024:209", "yun2024:213", "yun2024:304", "yun2024:525", "yun2024:556",
    "yun2024:557", "yun2024:558", "yun2024:582", "yun2024:624",
}
MAX_PRO_DOK = 2
MAX_LISTE = 12
LIMITS = (70000, 45000)


def waehle(pool: list[str], docs: dict[str, str], schritt: int, verboten: set[str]) -> tuple[list[str], dict]:
    sortiert = [r for r in sorted(pool) if r not in verboten]
    gewaehlt: list[str] = []
    pro_dok: Counter = Counter()
    for i in range(0, len(sortiert), schritt):
        if len(gewaehlt) >= MAX_LISTE:
            break
        rid = sortiert[i]
        if pro_dok[docs[rid]] >= MAX_PRO_DOK:
            continue
        gewaehlt.append(rid)
        pro_dok[docs[rid]] += 1
    if len(gewaehlt) < MAX_LISTE:
        for rid in sortiert:
            if len(gewaehlt) >= MAX_LISTE:
                break
            if rid in gewaehlt or pro_dok[docs[rid]] >= MAX_PRO_DOK:
                continue
            gewaehlt.append(rid)
            pro_dok[docs[rid]] += 1
    return gewaehlt, {"schrittweite": schritt, "pool": len(sortiert), "gewaehlt": len(gewaehlt)}


def main() -> int:
    records = load_jsonl(RECORDS_FILE)
    by_id = {str(r.get("record_id") or ""): r for r in records}
    dev_ids = [str(r.get("record_id") or "") for r in json.loads(B6_FILE.read_text(encoding="utf-8")).get("runs", [])]
    dev_set = set(dev_ids)
    v2 = merge_predictions(load_jsonl(V2_FILE))
    hyb = merge_predictions(load_jsonl(HYBRID))
    expl = json.loads(EXPLIZIT.read_text(encoding="utf-8"))["zellen"]

    def dok(rid: str) -> str:
        return (by_id[rid].get("document") or {}).get("id") or "?"

    def split(rid: str) -> str:
        return "dev379" if rid in dev_set else "disjunkt320"

    def gold_n(rid: str) -> int:
        return len([c for c in gold_cells(by_id[rid]) if zahl(c.get("value")) is not None])

    def text_len(rid: str) -> int:
        return int((by_id[rid].get("document") or {}).get("text_chars") or 0)

    def zustand(rid: str) -> str:
        zeile = v2.get(rid) or {}
        if zeile.get("finish_reason") == "length":
            return "length"
        zellen = prediction_cells(zeile)
        if not zellen:
            return "leere_antwort"
        if any(z["status"] == "tp" and z["field"].endswith("group_size") for z in status_cells(by_id[rid], zeile)):
            return "group_size_vorhanden"
        return "echte_auslassung"

    # ---------------- a) Zustaende der A/B-Zellen
    ab = [z for z in expl if z["klasse"] in ("A", "B")]
    je_record: dict[str, str] = {}
    for z in ab:
        je_record[z["record_id"]] = zustand(z["record_id"])

    def agg(rows: list[dict]) -> dict:
        zellen = Counter(je_record[r["record_id"]] for r in rows)
        recs = defaultdict(set)
        docs = defaultdict(set)
        for r in rows:
            st = je_record[r["record_id"]]
            recs[st].add(r["record_id"])
            docs[st].add(r["dokument"])
        return {
            "zellen": dict(sorted(zellen.items())),
            "records": {k: len(v) for k, v in sorted(recs.items())},
            "dokumente": {k: len(v) for k, v in sorted(docs.items())},
        }

    a = {
        "zellen_gesamt": len(ab),
        "records_gesamt": len(je_record),
        "gesamt": agg(ab),
        "dev379": agg([z for z in ab if z["split"] == "dev379"]),
        "disjunkt320": agg([z for z in ab if z["split"] == "disjunkt320"]),
        "zustand_je_record": {rid: st for rid, st in sorted(je_record.items())},
    }
    # Fallback-Anteil und Hybrid-Rest-FN
    fb_cells = [z for z in ab if z["record_id"] in FALLBACK]
    a["fallback_zellen"] = len(fb_cells)
    a["fallback_zellen_je_zustand"] = dict(Counter(je_record[z["record_id"]] for z in fb_cells))
    rest_fn = []
    for z in fb_cells:
        rid = z["record_id"]
        rec = by_id[rid]
        feld = z["arm"] + "_group_size"
        tp = any(x["status"] == "tp" and x["field"] == feld for x in status_cells(rec, hyb.get(rid)))
        if not tp:
            rest_fn.append({"record_id": rid, "feld": feld, "klasse": z["klasse"]})
    a["fallback_nach_hybrid_noch_fn"] = len(rest_fn)
    a["fallback_rest_fn_liste"] = rest_fn

    # ---------------- b) Kandidaten (nur echte Auslassung)
    kand_pool = sorted(r for r, st in je_record.items() if st == "echte_auslassung")
    klassen: dict[str, set] = defaultdict(set)
    arme: dict[str, set] = defaultdict(set)
    for z in ab:
        if z["record_id"] in kand_pool:
            klassen[z["record_id"]].add(z["klasse"])
            arme[z["record_id"]].add(z["arm"])
    kandidaten, kand_info = waehle(kand_pool, {r: dok(r) for r in kand_pool}, 1, set())

    def liste(rid: str) -> dict:
        zeile = v2.get(rid) or {}
        return {
            "record_id": rid,
            "split": split(rid),
            "dokument": dok(rid),
            "klassen": sorted(klassen.get(rid, set())),
            "arme": sorted(arme.get(rid, set())),
            "goldzellen": gold_n(rid),
            "text_chars": text_len(rid),
            "v2_zellen": len(prediction_cells(zeile)),
            "v2_finish": zeile.get("finish_reason"),
        }

    b = {"info": kand_info, "pool_records": len(kand_pool), "liste": [liste(r) for r in kandidaten]}

    # ---------------- c) K1
    tp_pool = []
    for rid in by_id:
        zeile = v2.get(rid) or {}
        if not any(z["status"] == "tp" and z["field"].endswith("group_size") for z in status_cells(by_id[rid], zeile)):
            continue
        if zeile.get("finish_reason") != "stop":
            continue
        if not prediction_cells(zeile) or (zeile.get("content_chars") or 0) == 0:
            continue
        tp_pool.append(rid)
    verboten = set(kandidaten) | FALLBACK
    k1_pool = [r for r in tp_pool if r not in verboten]
    schritt = max(1, len(k1_pool) // MAX_LISTE)
    k1, k1_info = waehle(k1_pool, {r: dok(r) for r in k1_pool}, schritt, set())
    c = {"info": k1_info, "pool_tp_gesamt": len(tp_pool), "pool_offen": len(k1_pool),
         "liste": [liste(r) for r in k1]}

    # ---------------- d) K2
    k2_pool, gold0 = [], []
    fp_ohne_gold = 0
    for rid in by_id:
        hat_gs = any(str(c2.get("field") or "").endswith("group_size") for c2 in gold_cells(by_id[rid]))
        if hat_gs:
            continue
        if gold_n(rid) == 0:
            gold0.append(rid)
            continue
        k2_pool.append(rid)
        if any(z["field"].endswith("group_size") and z["status"] == "fp" for z in status_cells(by_id[rid], v2.get(rid))):
            fp_ohne_gold += 1
    k2_pool_offen = [r for r in k2_pool if r not in verboten]
    schritt2 = max(1, len(k2_pool_offen) // MAX_LISTE)
    k2, k2_info = waehle(k2_pool_offen, {r: dok(r) for r in k2_pool_offen}, schritt2, set())
    d = {"info": k2_info, "pool_records": len(k2_pool), "pool_offen": len(k2_pool_offen),
         "dokumente": len({dok(r) for r in k2_pool}), "mit_group_size_fp": fp_ohne_gold,
         "gold0_records": sorted(gold0), "gold0_anzahl": len(gold0),
         "liste": [liste(r) for r in k2]}

    # ---------------- e) Prompt-Laengen
    def prompt_laengen(ids: list[str]) -> dict:
        aus = {}
        for rid in ids:
            rec = by_id[rid]
            pfad = (rec.get("document") or {}).get("path") or ""
            p = REPO / pfad if pfad else None
            text = p.read_text(encoding="utf-8", errors="replace") if p and p.is_file() else ""
            aus[rid] = {f"prompt_chars_limit_{lim}": len(rx.build_prompt(rec, text, limit=lim)) for lim in LIMITS}
        return aus

    gruppen = {"kandidaten": kandidaten, "k1": k1, "k2": k2}
    e = {"je_record": {}, "summen": {}}
    for name, ids in gruppen.items():
        laengen = prompt_laengen(ids)
        e["je_record"][name] = laengen
        e["summen"][name] = {
            "records": len(ids),
            **{f"prompt_chars_limit_{lim}": sum(v[f"prompt_chars_limit_{lim}"] for v in laengen.values()) for lim in LIMITS},
        }
    gesamt = {f"prompt_chars_limit_{lim}": sum(e["summen"][n][f"prompt_chars_limit_{lim}"] for n in gruppen) for lim in LIMITS}
    e["summen"]["gesamt"] = {"records": sum(len(v) for v in gruppen.values()), **gesamt}
    e["token_schaetzung"] = {
        "annahme": "4 Zeichen je Token (Schaetzung, keine Messung)",
        **{f"tokens_limit_{lim}": round(gesamt[f"prompt_chars_limit_{lim}"] / 4) for lim in LIMITS},
    }

    res = {"a_zustaende": a, "b_kandidaten": b, "c_k1": c, "d_k2": d, "e_prompt": e}
    (OUT / "v22i_obergrenze.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")

    print("A gesamt:", json.dumps(a["gesamt"], ensure_ascii=False))
    print("A dev:", json.dumps(a["dev379"], ensure_ascii=False))
    print("A disj:", json.dumps(a["disjunkt320"], ensure_ascii=False))
    print("A fallback:", a["fallback_zellen"], a["fallback_zellen_je_zustand"], "noch FN:", a["fallback_nach_hybrid_noch_fn"])
    print("B:", json.dumps({"info": b["info"], "pool": b["pool_records"]}, ensure_ascii=False))
    print("C:", json.dumps({"info": c["info"], "pool": c["pool_offen"]}, ensure_ascii=False))
    print("D:", json.dumps({k: v for k, v in d.items() if k != "liste"}, ensure_ascii=False))
    print("E:", json.dumps({"summen": e["summen"], "tokens": e["token_schaetzung"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
