"""V2.2-O, Teil e: Stichprobe je Klasse mit Kontext.

Fester Seed (20261126), hoechstens 15 Zellen je Klasse, damit jede Zahl im
Bericht nachpruefbar ist.
"""
from __future__ import annotations
import json
import random
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
RECORDS = REPO / "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl"
SEED = 20261126
PRO_KLASSE = 15


def main() -> int:
    b = {z["record_id"] + "|" + z["field"] + "|" + z["arm"]: z
         for z in json.loads((OUT / "v22o_b_berechenbarkeit.json").read_text(encoding="utf-8"))["zeilen"]}
    c = {z["record_id"] + "|" + z["field"] + "|" + z["arm"]: z
         for z in json.loads((OUT / "v22o_c_rest.json").read_text(encoding="utf-8"))["zeilen"]}
    recs = {r["record_id"]: r for r in (json.loads(z) for z in RECORDS.open(encoding="utf-8"))}
    rng = random.Random(SEED)

    klassen: dict[str, list[dict]] = {}
    for key, e in b.items():
        klasse = e["status"] if e["status"] != "not_derivable" else c.get(key, {}).get("einordnung", "keine_spur")
        rec = recs.get(e["record_id"], {})
        pfad = REPO / rec.get("document", {}).get("path", "")
        text = pfad.read_text(encoding="utf-8").lower() if pfad.exists() else ""
        kontext = ""
        if e["gold_value"]:
            m = re.search(r"(?<![\d.,])" + re.escape(e["gold_value"]).replace(r"\.", "[.,]") + r"(?!\d)", text)
            if m:
                kontext = re.sub(r"\s+", " ", text[max(0, m.start() - 120):m.end() + 120]).strip()
        klassen.setdefault(klasse, []).append({
            "record_id": e["record_id"], "split": e["split"], "dokument_id": e["dokument_id"],
            "field": e["field"], "gold_value": e["gold_value"], "formel_id": e["formel_id"],
            "wert": e["wert"], "innerhalb_rundung": e["innerhalb_rundung"],
            "begruendung": e["begruendung"], "fundstelle": e["fundstelle"],
            "outcome": rec.get("context", {}).get("outcome", ""), "kontext_gold": kontext,
        })

    stichprobe = {}
    for klasse, zeilen in klassen.items():
        rng2 = random.Random(SEED + sum(map(ord, klasse)))
        stichprobe[klasse] = {
            "zellen": len(zeilen),
            "stichprobe": rng2.sample(zeilen, min(PRO_KLASSE, len(zeilen))),
        }
    (OUT / "v22o_e_stichprobe.json").write_text(
        json.dumps({"seed": SEED, "je_klasse": PRO_KLASSE, "klassen": stichprobe},
                   ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v["zellen"] for k, v in stichprobe.items()}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
