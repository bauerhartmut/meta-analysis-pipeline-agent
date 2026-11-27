#!/usr/bin/env python3
"""PAGR-01, Schritt 1: Belegkontext je Studie aus den lokalen Volltexten.

Druckt für jede Studie der Stichprobe die Tabellenblöcke und Sätze, in denen
ein Register-Goldwert vorkommt — mit Kopfzeile, Zeilennummern und den
fehlenden Werten. Grundlage sind ausschließlich die bereits eingefrorenen
Volltext-Renderings unter ``../documents/<PMCID>.md``; es findet kein
Netzwerkzugriff und kein Modellaufruf statt.

Der Dump dient der manuellen Zuordnung (Paper-Wert → Register-Zelle). Er
entscheidet nichts; die Entscheidungen stehen in ``pagr_zellen.json``.

Aufruf::

    python pagr_kontext.py                # alle Studien -> stdout
    python pagr_kontext.py --ids NCT03028896
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
BENCH = BASE.parent
PILOT = BENCH / "extended_benchmark" / "ctgov_pmc_pilot_5"
sys.path.insert(0, str(BENCH / "extended_benchmark"))
sys.path.insert(0, str(PILOT))

from suche_kandidaten import value_variants  # noqa: E402

KANDIDATEN = BASE / "pool_kandidaten.jsonl"
STICHPROBE = BASE / "stichprobe.json"
DOCS = BASE / "documents"


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def tabellen(text: str) -> list[tuple[int, int, list[str]]]:
    """Zusammenhängende Pipe-Zeilen als (start, ende, zeilen)."""
    lines = text.splitlines()
    bloecke: list[tuple[int, int, list[str]]] = []
    start = None
    for index, line in enumerate(lines):
        if line.strip().startswith("|"):
            if start is None:
                start = index
        elif start is not None:
            bloecke.append((start, index - 1, lines[start:index]))
            start = None
    if start is not None:
        bloecke.append((start, len(lines) - 1, lines[start:]))
    return bloecke


def saetze(text: str) -> list[str]:
    out: list[str] = []
    for absatz in text.splitlines():
        if absatz.strip().startswith("|"):
            continue
        for satz in absatz.split(". "):
            if len(satz.strip()) > 20:
                out.append(satz.strip())
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ids", default="")
    args = parser.parse_args()

    kandidaten = {e["nct"]: e for e in read_jsonl(KANDIDATEN)}
    gezogen = [e["nct"] for e in json.loads(STICHPROBE.read_text(encoding="utf-8"))["studien"]]
    ids = [i.strip() for i in args.ids.split(",") if i.strip()] or gezogen

    for nct in ids:
        eintrag = kandidaten[nct]
        outcome = eintrag["outcome"]
        pfad = DOCS / f"{eintrag['pmcid']}.md"
        text = pfad.read_text(encoding="utf-8", errors="replace")
        varianten = {c["field"]: value_variants(float(c["value"])) for c in outcome["gold"]}

        print("=" * 118)
        print(f"### {nct} {eintrag['pmcid']}  ({len(text)} Zeichen)")
        print(f"OUTCOME : {outcome['outcome']}")
        print(f"ZEIT/POP: {outcome['time_frame']} | {outcome['population'][:160]}")
        print(f"ARME    : I={outcome['arm_titel'][0]!r} ({outcome['arm_typen'][0]})  vs  "
              f"C={outcome['arm_titel'][1]!r} ({outcome['arm_typen'][1]})")
        print(f"TYP     : {outcome['param_type']} / {outcome['dispersion'] or '-'} / {outcome['unit']}")
        print("GOLD    : " + ", ".join(f"{c['field']}={c['value']}" for c in outcome["gold"]))

        def hat(hay: str, feld: str) -> bool:
            return any(v in hay for v in varianten[feld])

        bloecke = tabellen(text)
        treffer = 0
        for start, ende, zeilen in bloecke:
            blocktext = "\n".join(zeilen)
            felder = [f for f in varianten if hat(blocktext, f)]
            if not felder:
                continue
            treffer += 1
            if treffer > 4:
                print("   ... weitere Tabellen mit Treffern ausgelassen")
                break
            kopf = [z for z in zeilen[:4]]
            print(f"-- TABELLE Zeilen {start + 1}-{ende + 1} | Treffer: {felder}")
            for z in kopf:
                print(f"     KOPF {z[:230]}")
            if len(zeilen) > 6:
                print("     ...")
            for z in zeilen:
                if any(hat(z, f) for f in varianten):
                    print(f"     >> {z[:250]}")

        satz_treffer = [
            s for s in saetze(text)
            if sum(1 for f in varianten if hat(s, f)) >= 2
            or (sum(1 for f in varianten if hat(s, f)) >= 1 and ("±" in s or "mean" in s.lower()))
        ]
        for s in satz_treffer[:6]:
            print(f"-- SATZ: {s[:400]}")

        fehlend = [f"{f}={varianten[f][0]}" for f in varianten if not hat(text, f)]
        print(f"-- FEHLT IM GESAMTTEXT: {fehlend or 'nichts'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
