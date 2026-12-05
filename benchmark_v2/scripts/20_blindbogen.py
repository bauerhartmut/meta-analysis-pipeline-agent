"""Schritt 20: Blindbogen fuer die unabhaengige Zweitpruefung (nur lesend).

Der Bogen enthaelt je Zeile den Registry-Anspruch und den Beleg im Wortlaut,
aber **keine** Einordnung. Die Reihenfolge ist gemischt (fester Seed), damit die
Studienbloecke die Beurteilung nicht tragen. Ziel: eine zweite Person fuellt
Typ, Streuung, Fallzahl und Urteil aus, ohne die erste Einordnung zu sehen.

Zusaetzlich entsteht das Protokoll mit der Auswertung (Cohens Kappa) und der
Regel fuer Meinungsverschiedenheiten.
"""

from __future__ import annotations

import argparse
import json
import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = 20261205


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pruefung", default=None)
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    basis = ROOT / "audits" / "goldluecken_20261205"
    pfad = Path(args.pruefung) if args.pruefung else basis / "typkonflikt_pruefung.json"
    daten = json.loads(pfad.read_text(encoding="utf-8"))
    zeilen = list(daten["zeilen"])
    random.Random(SEED).shuffle(zeilen)

    t = [
        "# Blindbogen: unabhaengige Zweitpruefung",
        "",
        f"{len(zeilen)} Zeilen, Reihenfolge gemischt (Seed {SEED}).",
        "",
        "Anleitung: je Zeile den Beleg im Wortlaut lesen und die vier Felder",
        "ausfuellen. Nicht in `typkonflikt_pruefung.md` schauen, bevor der Bogen",
        "fertig ist. Erlaubte Werte:",
        "",
        "- Statistiktyp (Tabelle): `mean`, `least_squares_mean`, `median`, `unklar`",
        "- Streuung (Tabelle): `sd`, `se`, `range`, `ci95`, `keine`, `unklar`",
        "- Fallzahl am Wert: die Zahl in Klammern hinter dem Wert, sonst `-`",
        "- Urteil: `A` (Gold unvollstaendig), `B` (Typwiderspruch),",
        "  `C` (Extraktion falsch), `D` (nicht entscheidbar)",
        "",
        "| Nr | record_id | Studie | Registry (Typ / Streuung / n) | Beleg im Wortlaut | Typ | Streuung | n am Wert | Urteil |",
        "| ---: | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for nummer, e in enumerate(zeilen, start=1):
        r = e["registry"]
        if e.get("zitat"):
            beleg = e["zitat"]
        else:
            # Beleg = Caption, die Kopfzeile mit dem Statistikbegriff, dann die
            # Zelle. Ohne diesen Kopf ist der Fall nicht beurteilbar.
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
        beleg = beleg.replace("|", "/")[:230]
        t.append(
            f"| {nummer} | `{e['record_id']}` | {e['studie']} "
            f"| {r['value_type']} / {r['spread_type']} / {r['n']} | {beleg} "
            f"|  |  |  |  |"
        )
    t += [
        "",
        "## Auswertung",
        "",
        "Zwei Boegen (Rater 1 = erste Pruefung, Rater 2 = unabhaengig) werden zeilenweise",
        "verglichen. Uebereinstimmung je Feld als Anteil und als Cohens Kappa:",
        "",
        "```",
        "kappa = (p_beob - p_zufall) / (1 - p_zufall)",
        "```",
        "",
        "Bei Widerspruch entscheidet kein Mehrheitsvotum, sondern ein dritter Blick",
        "auf die Tabelle mit Zitat. Bleibt der Widerspruch, gilt `D` und die Zeile",
        "kommt nicht in die Migration.",
        "",
        "Der Bogen ist erst vollstaendig, wenn beide Boegen vorliegen; die erste",
        "Einordnung allein ist keine Adjudikation.",
        "",
    ]
    ausgabe = Path(args.out) if args.out else basis / "adjudikation_blind.md"
    ausgabe.write_text("\n".join(t) + "\n", encoding="utf-8")
    print(f"geschrieben: {ausgabe} ({len(zeilen)} Zeilen, Seed {SEED})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
