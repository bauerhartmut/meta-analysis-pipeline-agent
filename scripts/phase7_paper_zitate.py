#!/usr/bin/env python3
"""Phase 7: die Paperstellen zur cluster-robusten Schaetzung belegen.

Liest `quellen/arxiv_2403.14380.pdf` (Preprint zu S003) und legt jede Seite,
die `cluster`, `Liang`, `Zeger` oder `inter-debate` enthaelt, als Text in
`paperstellen.json` ab. Zusaetzlich werden die Trefferabsaetze im Klartext
ausgegeben, damit der Bericht sie woertlich zitieren kann.

Kein Download hier: die PDF wird vorher mit curl geholt (siehe README im
Quellenordner). Das Skript ist offline und deterministisch.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
BASIS = ROOT / "data" / "meta_nachbau" / "phase7_reproduzierbarkeit"
PDF = BASIS / "quellen" / "arxiv_2403.14380.pdf"
ZIEL = BASIS / "paperstellen.json"

MUSTER = re.compile(r"(cluster|Liang|Zeger|inter-debate)", re.I)


def main() -> int:
    if not PDF.exists():
        print(f"fehlt: {PDF}")
        return 2
    leser = PdfReader(str(PDF))
    treffer = []
    for nummer, seite in enumerate(leser.pages, start=1):
        text = seite.extract_text() or ""
        if not MUSTER.search(text):
            continue
        zeilen = [z for z in text.splitlines() if MUSTER.search(z)]
        treffer.append({
            "seite": nummer,
            "treffer_zeilen": zeilen,
            "text": text,
        })

    ZIEL.write_text(json.dumps({
        "quelle": "https://arxiv.org/pdf/2403.14380",
        "seiten_gesamt": len(leser.pages),
        "treffer": [{"seite": t["seite"], "zeilen": t["treffer_zeilen"]}
                    for t in treffer],
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    for t in treffer:
        print(f"=== Seite {t['seite']} ===")
        for z in t["treffer_zeilen"]:
            print("   ", z.strip())
    print(f"\n{len(treffer)} Seiten mit Treffern, JSON: {ZIEL}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
