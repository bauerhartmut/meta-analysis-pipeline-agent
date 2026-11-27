#!/usr/bin/env python3
"""PAGR-01, Schritt 3: gezielte Einzelabfragen in den Volltexten.

Kleine, themenbezogene Fenster (Suchmuster → Zeilenfenster) für die Studien,
bei denen die automatische Belegsuche keinen eindeutigen Treffer geliefert hat.
Rein lesend, keine Bewertung.

Aufruf::

    python pagr_lookup.py
    python pagr_lookup.py --pmcid PMC3752969 --muster HbA1c
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
DOCS = HERE.parent / "documents"

ABFRAGEN: dict[str, list[str]] = {
    "PMC3752969": [r"HbA1c", r"Trial 3583", r"3583"],
    "PMC4681014": [r"proportion of", r"adherence to", r"0\.58", r"58%", r"77%"],
    "PMC5054929": [r"Mean . s\.d\. HbA1c", r"\bn = 215", r"1\.015", r"1\.088"],
    "PMC4675019": [r"40\.22", r"CRIS", r"community reintegration", r"2 months"],
    "PMC7766785": [r"tremor amplitude", r"0\.47", r"0\.63"],
    "PMC6971821": [r"retention", r"completed", r"randomized"],
    "PMC8288812": [r"n = 24", r"n = 8", r"Stage 2", r"placebo"],
    "PMC7216857": [r"SIME", r"emulsion", r"HA "],
    "PMC9545869": [r"HbA1c", r"1\.5", r"1\.2"],
    "PMC7933702": [r"failure load", r"FEA", r"0\.08", r"0\.37"],
    "PMC9846621": [r"BPI", r"pain", r"6\.3", r"6\.6"],
    "PMC13292121": [r"carotenoid", r"produce", r"Title|title"],
    "PMC13549587": [r"Fugl", r"UEFM", r"32\.6", r"28\.1"],
    "PMC8638438": [r"Wong", r"mean", r"1\.04", r"4\.24"],
    "PMC12553885": [r"Net Promoter", r"4\.13", r"4\.29"],
    "PMC2547889": [r"strengthening", r"worst pain"],
    "PMC1971065": [r"34\.5", r"SIGH"],
    "PMC9966742": [r"adherence", r"LP299V"],
    "PMC10223314": [r"3\.65", r"MKNA"],
    "PMC6555754": [r"first attempt"],
    "PMC8700279": [r"day 5", r"44", r"BRII"],
    "PMC7065111": [r"9\.1", r"weight change"],
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pmcid", default="")
    parser.add_argument("--muster", default="")
    parser.add_argument("--fenster", type=int, default=4)
    args = parser.parse_args()

    auswahl = {args.pmcid: [args.muster]} if args.pmcid and args.muster else ABFRAGEN
    for pmcid, muster in auswahl.items():
        pfad = DOCS / f"{pmcid}.md"
        if not pfad.exists():
            print(f"### {pmcid}: Dokument fehlt")
            continue
        zeilen = pfad.read_text(encoding="utf-8", errors="replace").splitlines()
        print("=" * 110)
        print(f"### {pmcid} ({len(zeilen)} Zeilen)")
        for m in muster:
            regex = re.compile(m)
            treffer = [i for i, z in enumerate(zeilen) if regex.search(z)]
            print(f"-- Muster {m!r}: {len(treffer)} Zeilen")
            for i in treffer[:6]:
                for j in range(max(0, i - args.fenster), min(len(zeilen), i + args.fenster + 1)):
                    marker = ">>" if j == i else "  "
                    print(f"   {marker} {j + 1:5d} {zeilen[j][:240]}")
                print("   ---")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
