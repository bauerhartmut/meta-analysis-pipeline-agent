#!/usr/bin/env python3
"""Harness-Ergebnisse als offene Review-Zeilen eintragen (kein Netz).

    python scripts/harness_zeilen_eintragen.py <laufverzeichnis> [--schreiben]

Ohne `--schreiben` nur der Bericht (Trockenlauf). Mit `--schreiben` werden
die Zeilen in `berichte/review.json` ergaenzt (Entscheidung `offen`) und der
Bericht nach `berichte/harness_eintrag_<datum>.json` geschrieben. Bereits
vorhandene Zeilen und Entscheidungen bleiben unberuehrt.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from research_agent.meta import review, review_harness, review_ui  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("verzeichnis")
    parser.add_argument("--schreiben", action="store_true")
    args = parser.parse_args()
    basis = Path(args.verzeichnis)
    db_pfad = str(basis / "lauf.db")
    zustand = review.lade_review(basis)

    def volltext(text_id, pmcid):
        return review_ui._volltext(db_pfad, [text_id, "demo:%s" % pmcid, pmcid])

    bericht = review_harness.trage_ein(
        zustand, basis, volltext, lambda text, pico: review_ui._kandidaten(text, pico, None))
    for e in bericht["eingetragen"]:
        print("eingetragen  %-12s %s/%s vs %s/%s  %s" % (
            e["pmcid"], *e["werte"], ("FEHLER " if e["fehler"] else "") + ",".join(e["befunde"])))
    for u in bericht["uebersprungen"]:
        print("uebersprungen %-12s %s" % (u["pmcid"], u["grund"][:90]))
    if args.schreiben:
        review.schreibe_review(basis, zustand)
        ziel = basis / "berichte" / ("harness_eintrag_%s.json" % date.today().strftime("%Y%m%d"))
        ziel.write_text(json.dumps(bericht, indent=2, ensure_ascii=False), encoding="utf-8")
        print("geschrieben: %s, %s" % (basis / "berichte" / review.REVIEW_DATEI, ziel))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
