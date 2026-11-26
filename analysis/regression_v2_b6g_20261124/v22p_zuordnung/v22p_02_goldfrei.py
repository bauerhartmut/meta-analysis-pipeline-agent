"""P2-Schritt 3: goldfreie Metriken der Zuordnung.

Liest nur `runs/v22p_02_zuordnung.jsonl`; keine Referenzwerte. Ausgabe:
`v22p_02_metriken.json` (Abdeckung, Mehrdeutigkeit, Unikat-Quote, Belegarten).
"""
from __future__ import annotations
import json
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
VOLL = REPO / "public_benchmark/extended_benchmark/runs/v22p_02_zuordnung.jsonl"
sys.path.insert(0, str(REPO / "public_benchmark"))

from extended_benchmark.evaluation.gold_independent import metriken  # noqa: E402


def main() -> int:
    zeilen = [json.loads(z) for z in VOLL.open(encoding="utf-8")]
    m = metriken(zeilen)
    m["records"] = len({z["record_id"] for z in zeilen})
    m["dokumente"] = len({z["dokument"] for z in zeilen})
    m["belegarten"] = dict(Counter(b["art"] for z in zeilen for b in z["belege"]))
    m["ausgabe"] = str(VOLL.relative_to(REPO))
    (OUT / "v22p_02_metriken.json").write_text(
        json.dumps(m, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: m[k] for k in (
        "zuordnungen", "records", "dokumente", "status", "abdeckung",
        "mehrdeutigkeitsanteil", "unikat_quote", "orientierung", "arm", "statistik")},
        ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
