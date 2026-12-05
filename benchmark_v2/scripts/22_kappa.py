"""Schritt 22: Vorlage und Auswertung fuer die unabhaengige Zweitpruefung.

Zwei Betriebsarten:

- ``--template``: schreibt `phase3_zweitpruefung.csv` mit einer Zeile je Fall,
  Reihenfolge wie im Blindbogen (Seed 20261205), Bewertungsspalten leer.
- ``--rater1 A.csv --rater2 B.csv``: vergleicht beide Boegen je Feld und gibt
  Uebereinstimmung und Cohens Kappa aus.

Keine Gold-, Prompt- oder Test-Aenderung. Keine Modellaufrufe.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = 20261205
FELDER = ("statistic_type", "dispersion_type", "sample_size", "analysis_population", "urteil")
SPALTEN = (
    "nr",
    "record_id",
    "studie",
    "registry_typ",
    "registry_streuung",
    "registry_n",
    "beleg",
    "statistic_type",
    "dispersion_type",
    "sample_size",
    "analysis_population",
    "urteil",
    "kommentar",
)


def kappa(a: list[str], b: list[str]) -> tuple[float, float]:
    """(Uebereinstimmung, Kappa) fuer zwei gleich lange Label-Listen."""
    if not a or len(a) != len(b):
        return 0.0, 0.0
    n = len(a)
    beob = sum(1 for x, y in zip(a, b) if x == y) / n
    ka, kb = Counter(a), Counter(b)
    zufall = sum((ka[k] / n) * (kb[k] / n) for k in set(a) | set(b))
    if zufall >= 1:
        return beob, 1.0
    return beob, (beob - zufall) / (1 - zufall)


def vorlage(ziel: Path) -> None:
    daten = json.loads(
        (ROOT / "audits" / "goldluecken_20261205" / "typkonflikt_pruefung.json").read_text(
            encoding="utf-8"
        )
    )
    zeilen = list(daten["zeilen"])
    random.Random(SEED).shuffle(zeilen)
    with ziel.open("w", encoding="utf-8", newline="") as fh:
        schreiber = csv.DictWriter(fh, fieldnames=SPALTEN)
        schreiber.writeheader()
        for nummer, e in enumerate(zeilen, start=1):
            r = e["registry"]
            if e.get("zitat"):
                beleg = e["zitat"]
            else:
                teile = (e["gedruckt"]["banner"] or "").split(" ⏎ ")
                caption = teile[0][:70] if teile else ""
                stat = next(
                    (
                        z
                        for z in reversed(teile)
                        if re.search(r"mean|median|\bLS\b|\bSE\b|\bSD\b", z, re.I)
                    ),
                    "",
                )
                beleg = f"{caption} | {stat[:120]} ⇢ {e['gedruckt']['zelle']}"
            beleg = beleg.replace("|", "/")
            schreiber.writerow(
                {
                    "nr": nummer,
                    "record_id": e["record_id"],
                    "studie": e["studie"],
                    "registry_typ": r["value_type"],
                    "registry_streuung": r["spread_type"],
                    "registry_n": r["n"],
                    "beleg": beleg[:160],
                    "statistic_type": "",
                    "dispersion_type": "",
                    "sample_size": "",
                    "analysis_population": "",
                    "urteil": "",
                    "kommentar": "",
                }
            )
    print(f"geschrieben: {ziel} ({len(zeilen)} Zeilen, Seed {SEED})")


def auswerten(pfad1: Path, pfad2: Path) -> int:
    with pfad1.open(encoding="utf-8") as fh:
        b1 = {z["record_id"]: z for z in csv.DictReader(fh)}
    with pfad2.open(encoding="utf-8") as fh:
        b2 = {z["record_id"]: z for z in csv.DictReader(fh)}
    gemeinsam = sorted(set(b1) & set(b2))
    if not gemeinsam:
        print("keine gemeinsamen record_ids")
        return 1
    print(f"gemeinsame Faelle: {len(gemeinsam)}")
    for feld in FELDER:
        a = [b1[k].get(feld, "") for k in gemeinsam]
        b = [b2[k].get(feld, "") for k in gemeinsam]
        if not any(a) or not any(b):
            print(f"  {feld}: nicht ausgefuellt")
            continue
        beob, k = kappa(a, b)
        print(f"  {feld}: Uebereinstimmung {beob:.3f}, Kappa {k:.3f}")
    offen = [k for k in gemeinsam if not b2[k].get("urteil")]
    if offen:
        print(f"  Bogen 2 ohne Urteil: {len(offen)} Zeilen")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--template", default=None)
    parser.add_argument("--rater1", default=None)
    parser.add_argument("--rater2", default=None)
    args = parser.parse_args()

    if args.template:
        vorlage(Path(args.template))
        return 0
    if args.rater1 and args.rater2:
        return auswerten(Path(args.rater1), Path(args.rater2))
    parser.error("entweder --template oder --rater1 mit --rater2 angeben")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
