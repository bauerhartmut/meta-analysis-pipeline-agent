"""Schritt 22: Vorlage und Auswertung fuer die unabhaengige Zweitpruefung.

Betriebsarten:

- ``--template``: schreibt `phase3_zweitpruefung.csv` (38 Faelle, Reihenfolge wie
  der Blindbogen, Seed 20261205), Bewertungsspalten leer.
- ``--rater1 A.csv --rater2 B.csv``: vergleicht beide Boegen je Feld.

Berichtet wird nicht nur Kappa, sondern:

- Rohuebereinstimmung je Feld,
- Cohens Kappa je Feld,
- Konfusionsmatrix je Feld (Art der Abweichung),
- Konfliktquote (Anteil Faelle ohne eindeutiges Urteil),
- Uebereinstimmung ueber alle Felder zusammen.

Kappa allein reicht nicht: bei 38 Faellen und schiefer Verteilung kann Kappa
niedrig sein, obwohl fast alles uebereinstimmt, und hoch, obwohl die seltenen
Konfliktfaelle alle verschieden beurteilt wurden. Die 38 (plus 20 Kontrollfaelle)
sind keine Zufallsstichprobe des Gesamtbenchmarks; Kappa beschreibt die
Uebereinstimmung in diesem Audit-Sample, nicht die Zuverlaessigkeit des Systems.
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
FELDER = (
    "statistic_type",
    "dispersion_type",
    "sample_size",
    "analysis_population",
    "urteil",
)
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
    "evidenz_situation",
    "urteil",
    "kommentar",
)
KONFLIKT = {"D", "D_quellenkonflikt", "unresolved", "unklar", "nicht entscheidbar"}


def kappa(a: list[str], b: list[str]) -> tuple[float, float]:
    if not a or len(a) != len(b):
        return 0.0, 0.0
    n = len(a)
    beob = sum(1 for x, y in zip(a, b) if x == y) / n
    ka, kb = Counter(a), Counter(b)
    zufall = sum((ka[k] / n) * (kb[k] / n) for k in set(a) | set(b))
    if zufall >= 1:
        return beob, 1.0
    return beob, (beob - zufall) / (1 - zufall)


def beleg_text(e: dict) -> str:
    if e.get("zitat"):
        return e["zitat"]
    teile = (e["gedruckt"]["banner"] or "").split(" ⏎ ")
    caption = teile[0][:70] if teile else ""
    stat = re.sub(r"(\s*/\s*)+", " | ", e["gedruckt"].get("kopf_stat") or "")
    return f"{caption} | {stat.strip(' |')[:120]} ⇢ {e['gedruckt']['zelle']}"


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
            schreiber.writerow(
                {
                    "nr": nummer,
                    "record_id": e["record_id"],
                    "studie": e["studie"],
                    "registry_typ": r["value_type"],
                    "registry_streuung": r["spread_type"],
                    "registry_n": r["n"],
                    "beleg": beleg_text(e).replace("|", "/")[:230],
                    "statistic_type": "",
                    "dispersion_type": "",
                    "sample_size": "",
                    "analysis_population": "",
                    "evidenz_situation": "",
                    "urteil": "",
                    "kommentar": "",
                }
            )
    print(f"geschrieben: {ziel} ({len(zeilen)} Zeilen, Seed {SEED})")


def konfusion(a: list[str], b: list[str]) -> tuple[list[str], list[list[int]]]:
    labels = sorted(set(a) | set(b))
    matrix = [[0 for _ in labels] for _ in labels]
    for x, y in zip(a, b):
        matrix[labels.index(x)][labels.index(y)] += 1
    return labels, matrix


def auswerten(pfad1: Path, pfad2: Path, ziel: Path | None) -> int:
    with pfad1.open(encoding="utf-8") as fh:
        b1 = {z["record_id"]: z for z in csv.DictReader(fh)}
    with pfad2.open(encoding="utf-8") as fh:
        b2 = {z["record_id"]: z for z in csv.DictReader(fh)}
    gemeinsam = sorted(set(b1) & set(b2))
    if not gemeinsam:
        print("keine gemeinsamen record_ids")
        return 1

    md = [
        "# Auswertung der Zweitpruefung",
        "",
        f"Gemeinsame Faelle: **{len(gemeinsam)}**.",
        "",
        "Die Faelle sind keine Zufallsstichprobe des Gesamtbenchmarks. Kappa",
        "beschreibt die Uebereinstimmung in diesem Audit-Sample, nicht die",
        "Zuverlaessigkeit des Systems.",
        "",
        "## Uebereinstimmung je Feld",
        "",
        "| Feld | Rohuebereinstimmung | Cohens Kappa | ausgefuellt |",
        "| --- | ---: | ---: | --- |",
    ]
    print(f"gemeinsame Faelle: {len(gemeinsam)}")
    for feld in FELDER:
        a = [b1[k].get(feld, "") for k in gemeinsam]
        b = [b2[k].get(feld, "") for k in gemeinsam]
        if not any(a) or not any(b):
            md.append(f"| `{feld}` | — | — | nein |")
            print(f"  {feld}: nicht ausgefuellt")
            continue
        beob, k = kappa(a, b)
        md.append(f"| `{feld}` | {beob:.3f} | {k:.3f} | ja |")
        print(f"  {feld}: Roh {beob:.3f}, Kappa {k:.3f}")

    md += ["", "## Konfusionsmatrizen", ""]
    for feld in FELDER:
        a = [b1[k].get(feld, "") for k in gemeinsam]
        b = [b2[k].get(feld, "") for k in gemeinsam]
        if not any(a) or not any(b):
            continue
        labels, matrix = konfusion(a, b)
        md += [
            f"### {feld}",
            "",
            "| Bogen 1 \\ Bogen 2 | " + " | ".join(f"`{x}`" for x in labels) + " |",
            "| --- | " + " | ".join("---:" for _ in labels) + " |",
        ]
        for i, label in enumerate(labels):
            md.append(
                f"| `{label}` | " + " | ".join(str(v) for v in matrix[i]) + " |"
            )
        md.append("")

    konflikt1 = sum(1 for k in gemeinsam if b1[k].get("urteil", "").strip() in KONFLIKT)
    konflikt2 = sum(1 for k in gemeinsam if b2[k].get("urteil", "").strip() in KONFLIKT)
    md += [
        "## Konfliktquote",
        "",
        f"- Bogen 1 ohne eindeutiges Urteil: **{konflikt1}/{len(gemeinsam)}**",
        f"- Bogen 2 ohne eindeutiges Urteil: **{konflikt2}/{len(gemeinsam)}**",
        "",
        "Ein Fall, den beide Boegen als Konflikt fuehren, ist kein Fehler des",
        "Auditverfahrens, sondern ein Befund ueber die Quellen. Er darf nicht als",
        "Extraktionsfehler in die Bewertung eingehen.",
        "",
    ]
    if ziel:
        ziel.write_text("\n".join(md) + "\n", encoding="utf-8")
        print(f"geschrieben: {ziel}")
    offen = [k for k in gemeinsam if not b2[k].get("urteil")]
    if offen:
        print(f"  Bogen 2 ohne Urteil: {len(offen)} Zeilen")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--template", default=None)
    parser.add_argument("--rater1", default=None)
    parser.add_argument("--rater2", default=None)
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    if args.template:
        vorlage(Path(args.template))
        return 0
    if args.rater1 and args.rater2:
        return auswerten(Path(args.rater1), Path(args.rater2), Path(args.out) if args.out else None)
    parser.error("entweder --template oder --rater1 mit --rater2 angeben")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
