#!/usr/bin/env python3
"""PAGR-02: Kontext fuer die unabhaengige Arm-/Spaltenpruefung.

Fuer jede Goldzelle wird die Belegzeile mit den unmittelbar vorangehenden
Zeilen ausgegeben (Tabellenkopf). Damit laesst sich pruefen, ob die im Erstlauf
behauptete Spalte tatsaechlich zum genannten Arm gehoert - genau der Punkt, den
die technische Belegpruefung aus PAGR-01 nicht abdeckt.

Aufruf (aus `pagr02/`)::

    ../../../.venv/bin/python tabellen_kontext.py
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
DOCS = BENCH / "documents"
GOLD = BENCH / "pagr01" / "pagr_gold.csv"


def normal(s: str) -> str:
    s = s.replace("\u2212", "-").replace("\u2013", "-")
    s = re.sub(r"\s*\|\s*", "|", s)
    return re.sub(r"\s+", " ", s).strip()


def main() -> int:
    zeilen = list(csv.DictReader(GOLD.open(encoding="utf-8")))
    for z in zeilen:
        text = (DOCS / f"{z['pmcid']}.md").read_text(encoding="utf-8")
        doc_zeilen = text.splitlines()
        ziel = normal(z["beleg"])
        treffer = [i for i, d in enumerate(doc_zeilen) if ziel and ziel in normal(d)]
        print("=" * 100)
        print(f"{z['cell_id']} | {z['pmcid']} | {z['field']} | Arm: {z['arm']} ({z['intervention_arm']} vs {z['comparator_arm']}) | {z['timepoint_paper']}")
        if not treffer:
            # Beleg kann ein Teilstring einer langen Zeile sein (z. B. Klammerausdruck)
            for i, d in enumerate(doc_zeilen):
                if ziel and ziel[:60] in normal(d):
                    treffer = [i]
                    break
        if not treffer:
            print("  BELEG NICHT GEFUNDEN")
            continue
        i = treffer[0]
        for j in range(max(0, i - 4), i + 1):
            print(f"  {j:5d}: {doc_zeilen[j][:300]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
