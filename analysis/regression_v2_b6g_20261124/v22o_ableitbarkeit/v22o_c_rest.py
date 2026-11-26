"""V2.2-O, Teil c: Einordnung der nicht ableitbaren Zellen.

Regelbasiert, dokumentiert:
  nur_abbildung  - im Dokument steht eine Abbildungsreferenz zum Outcome
  supplement     - Dokument verweist auf Zusatzmaterial (S1 Table, Additional file ...)
  andere_rundung - ein gerundeter/anders formatierter Wert des Goldes steht im Text
  keine_spur     - nichts davon

Die Einordnung ist eine Spur, kein Beweis; sie wird im Bericht als solche gefuehrt.
"""
from __future__ import annotations
import json
import re
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
RECORDS = REPO / "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl"


def main() -> int:
    b = json.loads((OUT / "v22o_b_berechenbarkeit.json").read_text(encoding="utf-8"))
    recs = {r["record_id"]: r for r in (json.loads(z) for z in RECORDS.open(encoding="utf-8"))}
    texte = {}
    zeilen = []
    for e in b["zeilen"]:
        if e["status"] != "not_derivable":
            continue
        rec = recs.get(e["record_id"], {})
        pfad = REPO / rec.get("document", {}).get("path", "")
        if e["dokument_id"] not in texte:
            texte[e["dokument_id"]] = pfad.read_text(encoding="utf-8").lower() if pfad.exists() else ""
        text = texte[e["dokument_id"]]
        outcome = (rec.get("context", {}).get("outcome", "") or "").lower()
        abschnitt = ""
        for m in re.finditer(r"(figure|fig\.)\s*\d+", text):
            if any(w in text[max(0, m.start() - 300):m.end() + 300] for w in outcome.split()[:3] if len(w) > 3):
                abschnitt = "nur_abbildung"
                break
        if not abschnitt and re.search(r"s\d+\s+table|additional file|supplementary|supporting information", text):
            abschnitt = "supplement"
        if not abschnitt and e["gold_value"]:
            wert = e["gold_value"].replace(".", "[.,]")
            if re.search(rf"(?<![\d.,]){wert}\d?(?!\d)", text):
                abschnitt = "andere_formatierung"
        zeilen.append(dict(e, einordnung=abschnitt or "keine_spur"))

    summary = {
        "zellen": len(zeilen),
        "je_einordnung": dict(Counter(z["einordnung"] for z in zeilen)),
        "je_einordnung_und_feld": {f"{a}/{b_}": c for (a, b_), c in
                                   Counter((z["field"], z["einordnung"]) for z in zeilen).items()},
        "je_einordnung_und_split": {f"{a}/{b_}": c for (a, b_), c in
                                    Counter((z["split"], z["einordnung"]) for z in zeilen).items()},
    }
    (OUT / "v22o_c_rest.json").write_text(json.dumps({"summary": summary, "zeilen": zeilen},
                                                     ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
