#!/usr/bin/env python3
"""PAGR-01, Schritt 2: präzisionsbewusste Belegsuche.

Die exakte Teilstringsuche aus Schritt 1 übersieht zwei reale Fälle:

* Die Publikation druckt weniger Dezimalstellen als das Register
  (Register 16.186, Paper „16.2").
* Die Publikation verwendet das typografische Minus ``−`` (U+2212) statt
  ``-``.

Dieses Skript sucht Zahlen deshalb numerisch: ein Texttoken der Präzision *d*
passt auf einen Registerwert, wenn ``round(wert, d)`` dem Token entspricht.
Das ist **nur ein Locator** — die Zuordnung Wert→Arm→Zeitpunkt bleibt manuell
und wird in ``pagr_zellen.json`` begründet.

Aufruf::

    python pagr_kontext2.py            # alle Studien
    python pagr_kontext2.py --ids NCT03569202
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
DOCS = BASE / "documents"
KANDIDATEN = BASE / "pool_kandidaten.jsonl"
STICHPROBE = BASE / "stichprobe.json"
ZAHL = re.compile(r"\d+(?:[.,]\d+)?")


def tokenize(text: str) -> list[str]:
    return [t.replace(",", ".") for t in ZAHL.findall(text)]


def passt(wert: float, token: str) -> bool:
    nachkomma = len(token.split(".")[1]) if "." in token else 0
    try:
        zahl = float(token)
    except ValueError:
        return False
    if nachkomma == 0:
        return abs(wert - zahl) < 1e-9 or (round(wert, 0) == zahl and abs(wert - zahl) <= 0.5)
    return abs(round(wert, nachkomma) - zahl) < 1e-9


def treffer(text: str, wert: float) -> bool:
    return any(passt(wert, t) for t in tokenize(text))


def tabellen(text: str) -> list[tuple[int, int, list[str]]]:
    lines = text.splitlines()
    out, start = [], None
    for index, line in enumerate(lines):
        if line.strip().startswith("|"):
            if start is None:
                start = index
        elif start is not None:
            out.append((start, index - 1, lines[start:index]))
            start = None
    if start is not None:
        out.append((start, len(lines) - 1, lines[start:]))
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ids", default="")
    args = parser.parse_args()

    kandidaten = {
        json.loads(line)["nct"]: json.loads(line)
        for line in KANDIDATEN.read_text(encoding="utf-8").splitlines() if line.strip()
    }
    gezogen = [e["nct"] for e in json.loads(STICHPROBE.read_text(encoding="utf-8"))["studien"]]
    ids = [i.strip() for i in args.ids.split(",") if i.strip()] or gezogen

    for nct in ids:
        eintrag = kandidaten[nct]
        outcome = eintrag["outcome"]
        text = (DOCS / f"{eintrag['pmcid']}.md").read_text(encoding="utf-8", errors="replace")
        werte = {c["field"]: float(c["value"]) for c in outcome["gold"]}
        print("=" * 118)
        print(f"### {nct} {eintrag['pmcid']}  Ziel: {outcome['outcome'][:90]} | {outcome['time_frame']}")
        print("GOLD: " + ", ".join(f"{k}={v}" for k, v in werte.items()))

        gezeigt = 0
        for start, ende, zeilen in tabellen(text):
            block = "\n".join(zeilen)
            felder = [f for f, v in werte.items() if treffer(block, v)]
            if len(felder) < 2:
                continue
            gezeigt += 1
            if gezeigt > 3:
                print("   ... weitere Tabellen ausgelassen")
                break
            print(f"-- TAB Zeilen {start + 1}-{ende + 1} Felder {felder}")
            for z in zeilen[:200]:
                if any(treffer(z, werte[f]) for f in felder):
                    print(f"   >> {z[:260]}")

        saetze = [
            s for absatz in text.splitlines() if not absatz.strip().startswith("|")
            for s in absatz.split(". ")
            if sum(1 for v in werte.values() if treffer(s, v)) >= 3
        ]
        for s in saetze[:4]:
            print(f"-- SATZ: {s[:420]}")

        fehlend = [f for f, v in werte.items() if not treffer(text, v)]
        print(f"-- NICHT AUFFINDBAR: {fehlend or 'nichts'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
