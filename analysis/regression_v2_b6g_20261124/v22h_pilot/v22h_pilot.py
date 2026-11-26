"""V2.2-H: Pilot-Listen und Kostenschaetzung. Nur lesend, kein Modellaufruf.

a) Kandidaten (Dev, group_size-FN Klasse A oder B, max 2 je Dokument, max 12)
b) K1 (Dev, group_size-TP in V2, ohne Kandidaten/Fallback, max 2 je Dokument, 12)
c) K2 (Dev, Gold ohne group_size, max 2 je Dokument, 12)
d) Kostenschaetzung aus gespeicherten V2-Zeilen
e) length/leer-Pruefung der drei Listen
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
    gold_cells, load_jsonl, merge_predictions, status_cells, zahl,
)

OUT = Path(__file__).resolve().parent
EXPLIZIT = REPO / "analysis/regression_v2_b6g_20261124/v22g_explizit/v22g_explizit.json"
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


def waehle(pool: list[str], docs: dict[str, str], schritt: int, verboten: set[str]) -> tuple[list[str], dict]:
    """Deterministisch: nach record_id sortiert, jeder `schritt`-te Eintrag.

    Regel: Liste ist sortiert; wir laufen mit Schrittweite schritt durch und
    nehmen einen Record nur, wenn sein Dokument noch < MAX_PRO_DOK Eintraege hat
    und er nicht verboten ist. Wird die Liste nicht voll, folgt ein zweiter
    Durchlauf mit Schrittweite 1 ueber die Reste (dokumentlimits bleiben).
    """
    sortiert = [r for r in sorted(pool) if r not in verboten]
    gewaehlt: list[str] = []
    pro_dok: Counter = Counter()
    for start in (0,):
        for i in range(start, len(sortiert), schritt):
            rid = sortiert[i]
            if len(gewaehlt) >= MAX_LISTE:
                break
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
    expl = json.loads(EXPLIZIT.read_text(encoding="utf-8"))["zellen"]

    def dok(rid: str) -> str:
        return (by_id[rid].get("document") or {}).get("id") or "?"

    def gold_n(rid: str) -> int:
        return len([c for c in gold_cells(by_id[rid]) if zahl(c.get("value")) is not None])

    def text_len(rid: str) -> int:
        return int((by_id[rid].get("document") or {}).get("text_chars") or 0)

    def zeile(rid: str) -> dict:
        return v2.get(rid) or {}

    # ---------- a) Kandidaten
    klassen: dict[str, set] = defaultdict(set)
    arme: dict[str, set] = defaultdict(set)
    for z in expl:
        if z["klasse"] in ("A", "B") and z["split"] == "dev379":
            klassen[z["record_id"]].add(z["klasse"])
            arme[z["record_id"]].add(z["arm"])
    kandidaten_pool = sorted(r for r in klassen if r in by_id)
    kandidaten, kand_info = waehle(kandidaten_pool, {r: dok(r) for r in kandidaten_pool}, 1, set())

    def zeile_liste(rid: str) -> dict:
        return {
            "record_id": rid,
            "dokument": dok(rid),
            "klassen": sorted(klassen.get(rid, set())),
            "arme": sorted(arme.get(rid, set())),
            "goldzellen": gold_n(rid),
            "text_chars": text_len(rid),
            "v2_finish_reason": zeile(rid).get("finish_reason"),
            "v2_content_chars": zeile(rid).get("content_chars"),
            "v2_completion_tokens": zeile(rid).get("completion_tokens"),
        }

    a_liste = [zeile_liste(r) for r in kandidaten]

    # ---------- b) K1: group_size-TP
    tp_pool = []
    for rid in dev_ids:
        if rid not in by_id:
            continue
        if any(z["status"] == "tp" and z["field"].endswith("group_size") for z in status_cells(by_id[rid], v2.get(rid))):
            tp_pool.append(rid)
    verboten_k1 = set(kandidaten) | FALLBACK
    k1_pool = [r for r in tp_pool if r not in verboten_k1]
    schritt = max(1, len(k1_pool) // MAX_LISTE)
    k1, k1_info = waehle(k1_pool, {r: dok(r) for r in k1_pool}, schritt, set())
    b_liste = [zeile_liste(r) for r in k1]

    # ---------- c) K2: Gold ohne group_size
    k2_pool = []
    fp_ohne_gold = 0
    for rid in dev_ids:
        if rid not in by_id:
            continue
        hat_gs = any(str(c.get("field") or "").endswith("group_size") for c in gold_cells(by_id[rid]))
        if hat_gs:
            continue
        k2_pool.append(rid)
        if any(z["field"].endswith("group_size") and z["status"] == "fp" for z in status_cells(by_id[rid], v2.get(rid))):
            fp_ohne_gold += 1
    verboten_k2 = set(kandidaten) | FALLBACK
    k2_pool_offen = [r for r in k2_pool if r not in verboten_k2]
    schritt2 = max(1, len(k2_pool_offen) // MAX_LISTE)
    k2, k2_info = waehle(k2_pool_offen, {r: dok(r) for r in k2_pool_offen}, schritt2, set())
    c_liste = [zeile_liste(r) for r in k2]

    # ---------- d) Kostenschaetzung
    def kosten(liste: list[dict]) -> dict:
        ct = [r["v2_completion_tokens"] or 0 for r in liste]
        tx = [r["text_chars"] or 0 for r in liste]
        return {
            "records": len(liste),
            "completion_tokens_summe": sum(ct),
            "completion_tokens_schnitt": round(sum(ct) / len(ct), 1) if ct else 0,
            "text_chars_summe": sum(tx),
            "text_chars_schnitt": round(sum(tx) / len(tx), 1) if tx else 0,
            "text_chars_ueber_45000": sum(1 for t in tx if t > 45000),
        }

    gruppen = {"kandidaten": a_liste, "k1": b_liste, "k2": c_liste}
    d = {name: kosten(liste) for name, liste in gruppen.items()}
    d["gesamt_72_aufrufe"] = {
        "records": sum(v["records"] for v in d.values()),
        "completion_tokens_summe": sum(v["completion_tokens_summe"] for v in d.values()),
        "text_chars_summe": sum(v["text_chars_summe"] for v in d.values()),
        "hinweis": "completion_tokens aus V2-Zeilen; text_chars aus den Records (nicht aus den V2-Zeilen), "
                   "Prompt-Zeichen sind in den V2-Zeilen nicht gespeichert",
    }

    # ---------- e) length / leer
    def auffaellig(liste: list[dict]) -> dict:
        lang = [r["record_id"] for r in liste if r["v2_finish_reason"] == "length"]
        leer = [r["record_id"] for r in liste if (r["v2_content_chars"] or 0) == 0]
        return {"finish_reason_length": lang, "leere_antwort": leer,
                "betroffen": sorted(set(lang) | set(leer))}

    e = {name: auffaellig(liste) for name, liste in gruppen.items()}

    res = {
        "a_kandidaten": {"info": kand_info, "pool_records": len(kandidaten_pool), "liste": a_liste},
        "b_k1": {"info": k1_info, "pool_tp_records": len(tp_pool), "pool_offen": len(k1_pool), "liste": b_liste},
        "c_k2": {"info": k2_info, "pool_records": len(k2_pool), "pool_offen": len(k2_pool_offen),
                 "dokumente": len({dok(r) for r in k2_pool}),
                 "mit_group_size_fp": fp_ohne_gold, "liste": c_liste},
        "d_kosten": d,
        "e_length_leer": e,
    }
    (OUT / "v22h_pilot.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")

    print("A", json.dumps({k: v for k, v in res["a_kandidaten"].items() if k != "liste"}, ensure_ascii=False))
    print("B", json.dumps({k: v for k, v in res["b_k1"].items() if k != "liste"}, ensure_ascii=False))
    print("C", json.dumps({k: v for k, v in res["c_k2"].items() if k != "liste"}, ensure_ascii=False))
    print("D", json.dumps(d, ensure_ascii=False))
    print("E", json.dumps(e, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
