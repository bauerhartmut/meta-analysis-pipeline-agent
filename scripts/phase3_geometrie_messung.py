#!/usr/bin/env python3
"""Phase D2: Vergleich Baseline-Layouttext vs. geometrischer Visitor-Pfad.

Read-only, kein Gold, kein Netz. Stellt je Studie gegenueber:

    Zellen | belegt | eindeutig zugeordnet | offen mit Grund | offen ohne Grund

und liefert fuer S004 zusaetzlich die erkannten Study-Bloecke je Seite
(Table 2 = S. 7, Table 3 = S. 11) sowie die Verteilung der Abstentionsgruende.

Aufruf:
    .venv/bin/python.exe scripts/phase3_geometrie_messung.py
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research_agent.meta.pdf_text import normalize as pdf_normalize  # noqa: E402
from research_agent.research.table_msd import (  # noqa: E402
    geo_bloecke, geo_zeilen, msd_zellen_aus_pdf, msd_zellen_geometrisch,
)

BASE = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431"
STUDIEN = BASE / "primaerstudien"
ZIEL = BASE / "daten" / "phase3_geometrie.json"
BERICHT = BASE / "phase3_geometrie_report.md"
S004_TABELLEN = {7: "Table 2", 11: "Table 3"}


def zaehle(zellen) -> dict:
    return {
        "zellen": len(zellen),
        "belegt": sum(1 for z in zellen if z.belegt),
        "eindeutig": sum(1 for z in zellen if z.arm),
        "offen_mit_grund": sum(1 for z in zellen if not z.arm and z.gruppe_raw),
        "offen_ohne_grund": sum(1 for z in zellen if not z.arm and not z.gruppe_raw),
    }


def bloecke_s004() -> list:
    from pypdf import PdfReader
    reader = PdfReader(str(STUDIEN / "S004.pdf"))
    ausgabe = []
    for seite_nr, titel in S004_TABELLEN.items():
        zeilen = geo_zeilen(reader.pages[seite_nr - 1])
        bloecke = geo_bloecke(zeilen)
        ausgabe.append({
            "seite": seite_nr,
            "tabelle": titel,
            "bloecke": [{"study": b["study"], "y": b["y"],
                         "zeilen_mit_paaren": sum(
                             1 for z in b["zeilen"] if any(
                                 "(" in s["text"] for s in z["stuecke"]))}
                        for b in bloecke],
        })
    return ausgabe


def main() -> int:
    pdfs = sorted(STUDIEN.glob("*.pdf"))
    if not pdfs:
        print("keine PDFs in", STUDIEN)
        return 2

    studien = []
    for pdf in pdfs:
        txt = pdf.with_suffix(".txt")
        text = (pdf_normalize(txt.read_text(encoding="utf-8", errors="replace"))
                if txt.exists() else "")
        basis = msd_zellen_aus_pdf(str(pdf), text)
        proto = msd_zellen_geometrisch(str(pdf), text)
        gruende = Counter(z.abstention.split(" ")[0] for z in proto if z.abstention)
        studien.append({
            "studie": pdf.stem,
            "baseline": zaehle(basis),
            "prototyp": zaehle(proto),
            "studien_labels": sorted({z.study for z in proto if z.study}),
            "arme": sorted({z.arm for z in proto if z.arm}),
            "abstention_gruende": dict(gruende),
            "beispiele": [z.to_dict() for z in proto[:4]],
            "alle": [z.to_dict() for z in proto],
        })

    bloecke = bloecke_s004()
    ZIEL.write_text(json.dumps({"studien": studien, "s004_bloecke": bloecke},
                               ensure_ascii=False, indent=2), encoding="utf-8")

    md = ["# Phase D2: geometrischer Visitor-Prototyp (deaktiviert)\n",
          "Kein Goldzugriff, kein Netz, kein Modellaufruf. Baseline ist der",
          "bestehende Layouttext-Pfad, unveraendert.\n",
          "## Study-Bloecke in S004\n",
          "| Seite | Tabelle | Bloecke | Study-Labels | y |",
          "|---:|---|---:|---|---|"]
    for eintrag in bloecke:
        labels = ", ".join(b["study"] for b in eintrag["bloecke"]) or "-"
        ys = ", ".join("%.1f" % b["y"] for b in eintrag["bloecke"]) or "-"
        md.append("| %d | %s | %d | %s | %s |" % (
            eintrag["seite"], eintrag["tabelle"], len(eintrag["bloecke"]), labels, ys))

    md += ["", "## Baseline gegen Prototyp\n",
           "| Studie | Zellen | belegt | Arm (Basis) | Arm (Geo) | offen+G | offen-G |",
           "|---|---:|---:|---:|---:|---:|---:|"]
    for e in studien:
        md.append("| %s | %d | %d | %d | %d | %d | %d |" % (
            e["studie"], e["prototyp"]["zellen"], e["prototyp"]["belegt"],
            e["baseline"]["eindeutig"], e["prototyp"]["eindeutig"],
            e["prototyp"]["offen_mit_grund"], e["prototyp"]["offen_ohne_grund"]))

    md += ["", "## Abstentionsgruende des Prototyps\n"]
    for e in studien:
        if e["abstention_gruende"]:
            md.append("- **%s**: %s" % (e["studie"], ", ".join(
                "%s: %d" % (k, v) for k, v in sorted(e["abstention_gruende"].items()))))
    md += ["", "## Beispiele\n"]
    for e in studien:
        if not e["beispiele"]:
            continue
        md.append("**%s**\n" % e["studie"])
        for z in e["beispiele"]:
            md.append("- `%s` | %s | x = %.1f (Slot %.1f) | %s | %s | %s" % (
                z["zeile"] or "(ohne Label)", z["arm"] or "(offen)",
                z["paar_x"], z["slot_x"], z["mittelwert"], z["streuung"],
                z["abstention"] or "eindeutig"))
        md.append("")
    md += ["## Grenze\n",
           "Der Study-Block ist belegt (eigene Zeile, y-Position). Die",
           "Faktorenebene ueber Human/AI ist im Visitor teilweise verschmolzen",
           "(`Message Source Message Label` als ein Stueck) und wird deshalb",
           "nicht aufgeloest. Wo derselbe Arm im selben Block mehrfach",
           "vorkommt, bleibt die Zelle offen - mit Grund."]
    BERICHT.write_text("\n".join(md) + "\n", encoding="utf-8")

    print("%-6s %7s %7s %8s %8s %8s" % ("Studie", "Zellen", "belegt", "Arm-Basis",
                                        "Arm-Geo", "offen"))
    for e in studien:
        print("%-6s %7d %7d %8d %8d %8d" % (
            e["studie"], e["prototyp"]["zellen"], e["prototyp"]["belegt"],
            e["baseline"]["eindeutig"], e["prototyp"]["eindeutig"],
            e["prototyp"]["offen_mit_grund"] + e["prototyp"]["offen_ohne_grund"]))
    for eintrag in bloecke:
        print("S. %d %s: %d Bloecke %s" % (
            eintrag["seite"], eintrag["tabelle"], len(eintrag["bloecke"]),
            [b["study"] for b in eintrag["bloecke"]]))
    print("\ngeschrieben:", ZIEL.name, "und", BERICHT.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
