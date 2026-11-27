#!/usr/bin/env python3
"""Zeigt NCT-Nennungen und Publikationstyp-Merkmale fuer ausgewaehlte Volltexte."""
import re
from pathlib import Path

DOCS = Path(__file__).resolve().parent.parent / "documents"
ZIELE = {
    "NCT00982228": "PMC3752969",
    "NCT01816061": "PMC4675019",
    "NCT03047629": "PMC8288812",
    "NCT04179149": "PMC9846621",
    "NCT04817176": "PMC10223314",
    "NCT05708976": "PMC12553885",
    "NCT05780424": "PMC8700279",
    "NCT06606587": "PMC8638438",
}
MERKMALE = ["Results", "Table 1", "randomly assigned", "were randomized", "registered", "ClinicalTrials.gov"]

for nct, pmcid in ZIELE.items():
    text = (DOCS / f"{pmcid}.md").read_text(encoding="utf-8")
    flach = " ".join(text.split())
    print("=" * 100)
    print(f"{nct} / {pmcid}")
    for m in re.finditer(r"NCT\d{8}", flach):
        start = max(0, m.start() - 180)
        print(f"  ...{flach[start:m.end() + 180]}...")
    if not re.search(r"NCT\d{8}", flach):
        print("  (keine NCT-Nennung im Volltext)")
    print(f"  Merkmale: {[(w, flach.count(w)) for w in MERKMALE]}")
    for w in ("Results", "Study design", "Methods"):
        i = flach.find(w)
        if i >= 0:
            print(f"  [{w}] {flach[i:i + 220]}")
