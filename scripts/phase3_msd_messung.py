#!/usr/bin/env python3
"""Phase 3: M(SD)-Lesung aus dem PDF-Layout, ohne Goldzugriff.

Misst je Primaerstudie, was der neue Leser liefert:

    Zellen | belegt | mit Armzuordnung | Tabellen

und gibt je Studie drei Beispiele aus (Zeilenlabel, Arm, Paar, Zitat).
Keine Goldwerte, keine Referenzergebnisse - das Skript kennt nur PDF und
gespeicherten Text.

Aufruf:
    .venv/bin/python.exe scripts/phase3_msd_messung.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research_agent.meta.pdf_text import normalize as pdf_normalize  # noqa: E402
from research_agent.research.table_msd import msd_zellen_aus_pdf  # noqa: E402

BASE = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431"
STUDIEN = BASE / "primaerstudien"
ZIEL = BASE / "daten" / "phase3_msd_messung.json"
BERICHT = BASE / "phase3_msd_report.md"


def messe(pdf: Path, text: str) -> dict:
    zellen = msd_zellen_aus_pdf(str(pdf), text)
    return {
        "studie": pdf.stem,
        "zellen": len(zellen),
        "belegt": sum(1 for z in zellen if z.belegt),
        "mit_arm": sum(1 for z in zellen if z.arm),
        # Abstention Quality: offen ist erlaubt, aber der Grund muss dranstehen.
        "offen_mit_grund": sum(1 for z in zellen if not z.arm and z.gruppe_raw),
        "offen_ohne_grund": sum(1 for z in zellen if not z.arm and not z.gruppe_raw),
        "tabelle": sorted({z.tabelle for z in zellen if z.tabelle}),
        "zeilen_labels": len({z.zeile for z in zellen if z.zeile}),
        "beispiele": [z.to_dict() for z in zellen[:3]],
        "alle": [z.to_dict() for z in zellen],
    }


def main() -> int:
    pdfs = sorted(STUDIEN.glob("*.pdf"))
    if not pdfs:
        print("keine PDFs in", STUDIEN)
        return 2
    ergebnisse = []
    for pdf in pdfs:
        txt = pdf.with_suffix(".txt")
        text = (pdf_normalize(txt.read_text(encoding="utf-8", errors="replace"))
                if txt.exists() else "")
        ergebnisse.append(messe(pdf, text))

    ZIEL.write_text(json.dumps({"studien": ergebnisse}, ensure_ascii=False, indent=2),
                    encoding="utf-8")

    md = ["# Phase 3: M(SD)-Lesung aus dem PDF-Layout\n",
          "Kein Goldzugriff: das Messskript liest nur PDF und gespeicherten",
          "Text. Bewertet wird die Extraktionsleistung, nicht die Trefferquote.\n",
          "| Studie | Zellen | belegt | mit Armzuordnung | offen mit Grund | offen ohne Grund | Tabellen |",
          "|---|---:|---:|---:|---:|---:|---|"]
    for e in ergebnisse:
        md.append("| %s | %d | %d | %d | %d | %d | %s |" % (
            e["studie"], e["zellen"], e["belegt"], e["mit_arm"],
            e["offen_mit_grund"], e["offen_ohne_grund"],
            ", ".join(e["tabelle"]) or "-"))
    md.append("")
    md.append("Zelle = ein M(SD)-Paar. *belegt* = das Paar steht so im")
    md.append("gespeicherten Dokumenttext. *mit Armzuordnung* = die Spalte")
    md.append("traegt ein eindeutiges Label aus dem mehrzeiligen Kopf.")
    md.append("*offen mit Grund* = ein Gruppenlabel wurde erkannt, ist aber")
    md.append("mehrdeutig; *offen ohne Grund* = gar kein Label gefunden.\n")
    md.append("Abstention Quality: offen ist zulaessig, solange der Grund")
    md.append("dokumentiert ist - eine hohe Zuordnungsquote mit falschen")
    md.append("Zuordnungen waere schlechter.\n")
    md.append("## Beispiele\n")
    for e in ergebnisse:
        if not e["beispiele"]:
            continue
        md.append("**%s**\n" % e["studie"])
        for z in e["beispiele"]:
            md.append("- `%s` | %s | M = %s, SD = %s | Zitat: `%s`" % (
                z["zeile"] or "(ohne Label)", z["arm"] or "(Arm unbekannt)",
                z["mittelwert"], z["streuung"], z["zitat"] or "(kein Beleg)"))
        md.append("")
    md.append("## Grenze\n")
    md.append("Der Leser uebernimmt die Zahlen wie gedruckt und ordnet sie")
    md.append("ueber die x-Position zu. Er entscheidet nicht, welche Spalte")
    md.append("Behandlung und welche Kontrolle ist, und er deutet SD nicht in")
    md.append("SE um. Zellen ohne Beleg zaehlen als unbelegt, nicht als Fund.")
    BERICHT.write_text("\n".join(md) + "\n", encoding="utf-8")

    print("%-6s %8s %8s %8s %8s %8s" % ("Studie", "Zellen", "belegt", "Arm",
                                        "offen+G", "offen-G"))
    for e in ergebnisse:
        print("%-6s %8d %8d %8d %8d %8d" % (
            e["studie"], e["zellen"], e["belegt"], e["mit_arm"],
            e["offen_mit_grund"], e["offen_ohne_grund"]))
    print("\ngeschrieben:", ZIEL.name, "und", BERICHT.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
