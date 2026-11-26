"""P2-Schritt 1: Kontext je Record, ohne Referenzwerte.

Liest aus `records/yun699_volltext_v2.jsonl` ausschliesslich die Felder
`record_id`, `document.id`, `context.intervention`, `context.comparator`,
`context.outcome`. Die Referenzzellen werden **nicht** gelesen.

Zusaetzlich wird die Dokumentliste der eingefrorenen 196 Zellen uebernommen -
nur die Spalte `dokument_id`, keine Werte.
"""
from __future__ import annotations
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
RECORDS = REPO / "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl"
ZELLEN = REPO / "analysis/regression_v2_b6g_20261124/v22o_ableitbarkeit/zellen_liste.json"

ERLAUBT = ("record_id", "dokument", "intervention", "comparator", "outcome")


def main() -> int:
    kontext = []
    for zeile in RECORDS.open(encoding="utf-8"):
        r = json.loads(zeile)
        c = r.get("context") or {}
        kontext.append({
            "record_id": r["record_id"],
            "dokument": (r.get("document") or {}).get("id", ""),
            "intervention": c.get("intervention", ""),
            "comparator": c.get("comparator", ""),
            "outcome": c.get("outcome", ""),
        })
    assert all(set(k) == set(ERLAUBT) for k in kontext), "unerlaubte Felder im Kontext"

    dokumente = sorted({z["dokument_id"] for z in json.loads(ZELLEN.read_text(encoding="utf-8"))})
    ergebnis = {
        "zweck": "P2-Kontext je Record; nur context-Felder, keine Referenzwerte",
        "records": len(kontext),
        "dokumente_mit_zellen": dokumente,
        "kontext": kontext,
    }
    (OUT / "v22p_02_kontext.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"records": len(kontext), "dokumente_mit_zellen": len(dokumente)},
                     ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
