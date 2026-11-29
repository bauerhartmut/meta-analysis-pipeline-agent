#!/usr/bin/env python3
"""Diagnose: gibt es in S004 Table 2/3 eine Study-Blockstruktur?

Read-only, keine Aenderung am Parser. Zwei Sichten je Tabelle:

A) Layoutzeilen mit Zeilennummer, x-Intervallen und erkannter Funktion
   (Caption, Kopf, Datenzeile, Leerzeile, Prosa).
B) Visitor-Sicht mit echter y-Koordinate und Fontgroesse je Textstueck -
   damit laesst sich pruefen, ob Zwischenueberschriften existieren und ob
   die "Study 12"-Reste Superscripts sind (kleinere Schrift, hoeheres y).

Aufruf:
    .venv/bin/python.exe scripts/phase3_s004_bloecke.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research_agent.research.table_extractor import (  # noqa: E402
    _caption_re, _split_cols,
)
from research_agent.research.table_msd import ist_paar  # noqa: E402

BASE = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431"
PDF = BASE / "primaerstudien" / "S004.pdf"
ZIEL = BASE / "daten" / "phase3_s004_bloecke.json"
SEITEN = (7, 11)


def layout_zeilen(page) -> list[dict]:
    text = page.extract_text(extraction_mode="layout") or ""
    ausgabe = []
    for nummer, roh in enumerate(text.splitlines(), start=1):
        zellen = _split_cols(roh)
        paare = [z for z in zellen if ist_paar(z[2])]
        if _caption_re.match(roh):
            funktion = "caption"
        elif paare:
            funktion = "daten"
        elif not roh.strip():
            funktion = "leer"
        elif zellen and len(zellen) >= 2 and sum(ch.isdigit() for ch in roh) <= 4:
            funktion = "kopf?"
        else:
            funktion = "prosa?"
        ausgabe.append({
            "zeile": nummer,
            "text": roh.strip()[:120],
            "funktion": funktion,
            "zellen": [{"text": t, "start": s, "ende": e} for s, e, t in zellen],
        })
    return ausgabe


def visitor_zeilen(page) -> list[dict]:
    stuecke: list[dict] = []

    def sammle(text, cm, tm, font_dict, font_size):  # noqa: ANN001
        if text and text.strip():
            stuecke.append({"text": text.strip(), "x": round(tm[4], 1),
                            "y": round(tm[5], 1), "size": round(float(font_size), 2)})

    try:
        page.extract_text(visitor_text=sammle)
    except Exception as exc:  # noqa: BLE001
        return [{"fehler": repr(exc)}]
    stuecke.sort(key=lambda s: (-s["y"], s["x"]))
    zeilen: list[dict] = []
    for stueck in stuecke:
        if zeilen and abs(zeilen[-1]["y"] - stueck["y"]) <= 2.0:
            zeilen[-1]["stuecke"].append(stueck)
        else:
            zeilen.append({"y": stueck["y"], "stuecke": [stueck]})
    for z in zeilen:
        z["text"] = " ".join(s["text"] for s in z["stuecke"])[:120]
        z["groessen"] = sorted({s["size"] for s in z["stuecke"]})
        z["study"] = "study" in z["text"].lower()
    return zeilen


def main() -> int:
    from pypdf import PdfReader
    reader = PdfReader(str(PDF))
    bericht = {"pdf": str(PDF.relative_to(ROOT)), "tabellen": []}
    for nummer in SEITEN:
        page = reader.pages[nummer - 1]
        layout = layout_zeilen(page)
        visitor = visitor_zeilen(page)
        study_zeilen = [z for z in visitor if z.get("study")]
        bericht["tabellen"].append({
            "seite": nummer,
            "layout": layout,
            "visitor": [{"y": z["y"], "text": z["text"], "groessen": z["groessen"],
                         "study": z["study"]} for z in visitor],
            "study_zeilen": study_zeilen,
            "leerzeilen": [z["zeile"] for z in layout if z["funktion"] == "leer"],
        })
        print("\n=== Seite %d | %d Layoutzeilen | %d Visitor-Zeilen | %d mit 'Study'"
              % (nummer, len(layout), len(visitor), len(study_zeilen)))
        print("Leerzeilen bei:", [z["zeile"] for z in layout if z["funktion"] == "leer"])
        for z in study_zeilen:
            print("  STUDY-ZEILE y=%.1f  groessen=%s  %s"
                  % (z["y"], z["groessen"], z["text"][:90]))
        print("  --- Layoutzeilen mit Text, ohne Datenpaare ---")
        for z in layout:
            if z["funktion"] in ("kopf?", "prosa?", "caption", "leer"):
                print("  %3d %-8s %s" % (z["zeile"], z["funktion"], z["text"][:100]))

    ZIEL.write_text(json.dumps(bericht, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\ngeschrieben:", ZIEL)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
