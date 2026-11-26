"""V2.2-F: Warum fehlt group_size? (b und c) plus Reasoning-Speicher-Check (a).

Nur lesend. Kein Modellaufruf.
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
sys.path.insert(0, str(REPO / "public_benchmark" / "extended_benchmark"))

from research_agent.harness_v3.evaluation import (
    cell_key, gold_cells, load_jsonl, merge_predictions, status_cells, zahl,
)

OUT = Path(__file__).resolve().parent
RECORDS_FILE = REPO / "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl"
V2_FILE = REPO / "public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/predictions_nachzug_20261122.jsonl"
B6_FILE = REPO / "data/harness_v4/phaseB_b6g_dev379/resolution.json"
AUD = REPO / "analysis/regression_v2_b6g_20261124/missing_field_audit_phase1/audit_truncation_zeilen.csv"
FAELLE = ["yun2024:208", "yun2024:487", "yun2024:83", "yun2024:638"]
SCHLUESSEL = ("randomi", "analys", "analyzed", "enrolled", "completed", "baseline",
              "assigned", "included", "lost to follow", "withdrew")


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


def volltext(rec: dict) -> str:
    doc = rec.get("document") or {}
    kandidaten = [REPO / (doc.get("path") or "")] if doc.get("path") else []
    if doc.get("id"):
        kandidaten.append(REPO / "public_benchmark/raw_data/yun_volltexte_20261121/markdown_v2" / f"{doc['id']}.md")
    for p in kandidaten:
        if p.is_file():
            return p.read_text(encoding="utf-8", errors="replace")
    return ""


def abschnitt(text: str, pos: int) -> str:
    """Letzte Markdown-Ueberschrift vor pos."""
    kopf = text[:pos]
    treffer = list(re.finditer(r"^#{1,6}\s*(.+)$", kopf, flags=re.M))
    return treffer[-1].group(1).strip() if treffer else "(kein Abschnitt)"


KONTEXT_WOERTER = ("n =", "n=", "n ", "patients", "subjects", "women", "participants",
                   "goats", "animals", "group", "randomi", "analys", "enrolled",
                   "assigned", "included", "allocated", "received", "underwent")


def fundstellen(text: str, wert: float) -> list[dict]:
    """Nur Fundstellen mit Stichwort im engeren Umfeld (Zahl allein reicht nicht)."""
    aus = []
    for var in num_varianten(wert):
        for m in re.finditer(r"(?<![0-9.,])" + re.escape(var) + r"(?![0-9.,])", text):
            nah = text[max(0, m.start() - 110):m.end() + 110].replace("\n", " ")
            zeile_start = text.rfind("\n", 0, m.start()) + 1
            zeile_ende = text.find("\n", m.start())
            zeile = text[zeile_start:zeile_ende if zeile_ende != -1 else len(text)]
            if not any(w in nah.lower() for w in KONTEXT_WOERTER) and "|" not in zeile:
                continue
            aus.append({
                "variante": var,
                "pos": m.start(),
                "im_prompt_45000": m.start() < 45000,
                "abschnitt": abschnitt(text, m.start()),
                "in_tabelle": "|" in zeile,
                "zeile": zeile.strip()[:200],
                "umfeld": nah[:260],
                "schluesselwoerter": sorted({k for k in SCHLUESSEL if k in nah.lower()}),
            })
    return aus[:8]


def main() -> int:
    records = load_jsonl(RECORDS_FILE)
    by_id = {str(r.get("record_id") or ""): r for r in records}
    dev_ids = [str(r.get("record_id") or "") for r in json.loads(B6_FILE.read_text(encoding="utf-8")).get("runs", [])]
    dev_set = set(dev_ids)
    v2 = merge_predictions(load_jsonl(V2_FILE))

    # ---------------- a) Reasoning-Speicherung
    zeilen = [r for r in load_jsonl(V2_FILE) if str(r.get("record_id")) in FAELLE]
    a = {
        "felder_mit_reasoning": [k for k in sorted(set().union(*[set(r) for r in load_jsonl(V2_FILE)])) if "reason" in k.lower()],
        "reasoning_text_gespeichert": False,
        "beleg": "run_extended_extraction.py:617 speichert nur len(reasoning_content) als reasoning_chars; Zeile 1029/1030 schreibt reasoning_chars und reasoning_tokens in die Zeile.",
        "je_record": [{"record_id": r["record_id"], "reasoning_chars": r.get("reasoning_chars"),
                       "reasoning_tokens": r.get("reasoning_tokens"), "content_chars": r.get("content_chars")} for r in zeilen],
        "raw_dumps_v2_lauf": "keine (runs/glm_volltext699_v2_20261121/ enthaelt nur predictions.jsonl; Log ohne reasoning_content)",
    }

    # ---------------- b) Gold-Konvention der 4 Records
    b = []
    for rid in FAELLE:
        rec = by_id[rid]
        text = volltext(rec)
        gold = [c for c in gold_cells(rec) if zahl(c.get("value")) is not None]
        eintrag = {
            "record_id": rid,
            "dokument": (rec.get("document") or {}).get("id"),
            "text_chars": (rec.get("document") or {}).get("text_chars"),
            "context": rec.get("context"),
            "timepoint": rec.get("timepoint"),
            "gold": [{"field": c.get("field"), "arm": c.get("arm"), "value": zahl(c.get("value")),
                      "timepoint": c.get("timepoint")} for c in gold],
            "group_size_fundstellen": [],
        }
        for c in gold:
            if not str(c.get("field") or "").endswith("group_size"):
                continue
            for f in fundstellen(text, zahl(c.get("value"))):
                eintrag["group_size_fundstellen"].append({"field": c.get("field"), "value": zahl(c.get("value")), **f})
        b.append(eintrag)

    # ---------------- c) Pools
    audit = read_csv(AUD)
    gs_fn = [z for z in audit if z["status"] == "im_prompt_trotzdem_fn" and z["field"].split("_", 1)[-1] == "group_size"]
    fn_ids = {z["record_id"] for z in gs_fn}
    tp_ids = set()
    for rid in by_id:
        if any(z["status"] == "tp" and z["field"].endswith("group_size") for z in status_cells(by_id[rid], v2.get(rid))):
            tp_ids.add(rid)

    def pool(ids: set[str], split: str) -> dict:
        teil = {i for i in ids if (i in dev_set) == (split == "dev379") and i in by_id}
        docs = defaultdict(list)
        for i in sorted(teil):
            docs[(by_id[i].get("document") or {}).get("id")].append(i)
        top = sorted(docs.items(), key=lambda kv: (-len(kv[1]), kv[0]))[:5]
        return {
            "records": len(teil),
            "dokumente": len(docs),
            "records_je_dokument_top5": [{"dokument": d, "records": len(v), "ids": sorted(v)[:6]} for d, v in top],
            "median_records_je_dokument": sorted(len(v) for v in docs.values())[len(docs) // 2] if docs else None,
        }

    c = {
        "fn_pool": {"dev379": pool(fn_ids, "dev379"), "disjunkt320": pool(fn_ids, "disjunkt320")},
        "kontroll_pool": {"dev379": pool(tp_ids, "dev379"), "disjunkt320": pool(tp_ids, "disjunkt320")},
        "fn_records_gesamt": len(fn_ids),
        "tp_records_gesamt": len(tp_ids),
        "tp_records_dev_gesamt": len([i for i in tp_ids if i in dev_set]),
    }

    ergebnis = {"a_reasoning": a, "b_gold": b, "c_pools": c}
    (OUT / "v22f_audit.json").write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"a": a["reasoning_text_gespeichert"], "a_records": a["je_record"]}, ensure_ascii=False))
    for e in b:
        print(f"\n{e['record_id']} ({e['dokument']}, {e['text_chars']} Zeichen) context={json.dumps(e['context'], ensure_ascii=False)}")
        for g in e["gold"]:
            print("   gold:", g)
        for f in e["group_size_fundstellen"]:
            print(f"   FUND {f['field']}={f['value']} pos={f['pos']} abschnitt={f['abschnitt']!r} tabelle={f['in_tabelle']} kw={f['schluesselwoerter']}")
            print("      zeile:", f["zeile"][:180])
    print("\nc:", json.dumps(c, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
