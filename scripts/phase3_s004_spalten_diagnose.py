#!/usr/bin/env python3
"""Phase 1 (Folgeauftrag): reale Spaltenkoordinaten der S004-Tabellen.

Read-only. Aendert keine Schwelle und kein Modul. Gibt je Tabelle aus:

- Kopfzeilen-Kandidaten mit x-Intervall jeder Zelle
- Datenzeilen mit x-Intervall jedes M(SD)-Paares
- Ueberlappungsmatrix Messspalte x Gruppenlabel
- Mehrdeutigkeiten (mehrere Gruppenlabel ueber derselben Messspalte)

Aufruf:
    .venv/bin/python.exe scripts/phase3_s004_spalten_diagnose.py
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
ZIEL = BASE / "daten" / "phase3_s004_spalten.json"


def seiten() -> list[tuple[int, list[str]]]:
    from pypdf import PdfReader
    reader = PdfReader(str(PDF))
    ausgabe = []
    for nummer, page in enumerate(reader.pages, start=1):
        layout = page.extract_text(extraction_mode="layout") or ""
        ausgabe.append((nummer, layout.splitlines()))
    return ausgabe


def main() -> int:
    tabellen = []
    for nummer, zeilen in seiten():
        caption = ""
        kopf: list[dict] = []
        daten: list[dict] = []
        for roh in zeilen:
            if _caption_re.match(roh):
                if caption and (kopf or daten):
                    tabellen.append({"seite": nummer, "caption": caption,
                                     "kopf": kopf, "daten": daten})
                caption = roh.strip()[:60]
                kopf, daten = [], []
                continue
            zellen = _split_cols(roh)
            if not zellen:
                continue
            paare = [z for z in zellen if ist_paar(z[2])]
            if paare:
                daten.append({
                    "label": " ".join(z[2] for z in zellen if not ist_paar(z[2])).strip(),
                    "paare": [{"text": t, "start": s, "ende": e} for s, e, t in paare],
                })
            elif len(zeilen) and len(zellen) >= 2 and sum(
                    ch.isdigit() for ch in roh) <= 4:
                kopf.append({"text": roh.strip()[:100],
                             "zellen": [{"text": t, "start": s, "ende": e}
                                        for s, e, t in zellen]})
        if caption and (kopf or daten):
            tabellen.append({"seite": nummer, "caption": caption,
                             "kopf": kopf, "daten": daten})

    with_daten = [t for t in tabellen if t["daten"]]
    for t in with_daten:
        letzte_kopf = t["kopf"][-1]["zellen"] if t["kopf"] else []
        mess = [z for z in letzte_kopf]
        gruppen = [z for k in t["kopf"][:-1] for z in k["zellen"]]
        matrix = []
        for m in mess:
            zeile = {"messspalte": m["text"], "start": m["start"], "ende": m["ende"],
                     "ueberlappungen": []}
            for g in gruppen:
                ueber = min(m["ende"], g["ende"]) - max(m["start"], g["start"])
                if ueber > 0:
                    zeile["ueberlappungen"].append(
                        {"label": g["text"], "start": g["start"], "ende": g["ende"],
                         "ueberlappung": ueber,
                         "anteil_der_messspalte": round(ueber / max(m["ende"] - m["start"], 1), 2)})
            zeile["eindeutig"] = len({u["label"] for u in zeile["ueberlappungen"]}) == 1
            matrix.append(zeile)
        t["matrix"] = matrix

    bericht = {"pdf": str(PDF.relative_to(ROOT)), "tabellen": with_daten}
    ZIEL.write_text(json.dumps(bericht, ensure_ascii=False, indent=2), encoding="utf-8")

    print("Tabellen mit M(SD)-Zeilen:", len(with_daten))
    for t in with_daten:
        print("\n=== Seite %d | %s | %d Kopfzeilen, %d Datenzeilen"
              % (t["seite"], t["caption"], len(t["kopf"]), len(t["daten"])))
        for k in t["kopf"]:
            print("  KOPF:", " | ".join("%s[%d-%d]" % (z["text"], z["start"], z["ende"])
                                         for z in k["zellen"]))
        for d in t["daten"][:2]:
            print("  ZEILE %-24s %s" % (d["label"][:24],
                                        " | ".join("%s[%d-%d]" % (p["text"], p["start"], p["ende"])
                                                   for p in d["paare"])))
        for m in t.get("matrix", []):
            treffer = ", ".join("%s (%.0f%%)" % (u["label"][:18], 100 * u["anteil_der_messspalte"])
                                for u in m["ueberlappungen"]) or "keine"
            print("  MESSSPALTE %-14s [%d-%d] -> %s | %s"
                  % (m["messspalte"][:14], m["start"], m["ende"], treffer,
                     "eindeutig" if m["eindeutig"] else "MEHRDEUTIG"))
    print("\ngeschrieben:", ZIEL)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
