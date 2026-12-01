#!/usr/bin/env python3
"""Phase 24A: unabhaengige Gegenrechnung des Pruefstandards mit pdftotext.

Der Parser nutzt pypdf. Dieses Skript prueft jeden Referenzzelltext gegen
die Ausgabe von `pdftotext -layout` (xpdf) auf derselben Seite. Damit ist
der Wert unabhaengig vom Parser und von pypdf belegt -- nicht die Auswahl
der Zellen, aber die Transkription. Kein Netz, keine Modellaufrufe.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ZIEL = ROOT / "data/meta_nachbau/phase24a_rekonstruktion"
PDFS = {
    "S001": ROOT / "data/meta_nachbau/arxiv_2512.01431/primaerstudien/S001.pdf",
    "S004": ROOT / "data/meta_nachbau/arxiv_2512.01431/primaerstudien/S004.pdf",
}


def seite(pdf: str, nr: int) -> str:
    out = subprocess.run(
        ["pdftotext", "-layout", "-f", str(nr), "-l", str(nr),
         str(PDFS[pdf]), "-"], capture_output=True)
    return out.stdout.decode("utf-8", "replace")


def n(s: str) -> str:
    return re.sub(r"\s+", " ", s.replace("\u2212", "-").replace("\u2013", "-")).strip()


def main() -> int:
    ref = json.loads((ZIEL / "pruefstandard.json").read_text(encoding="utf-8"))
    cache: dict[tuple[str, int], str] = {}
    gesamt = {"treffer": 0, "soll": 0}
    pro_tabelle: dict[str, dict] = {}
    fehlend: list[dict] = []
    for tid, t in ref["tabellen"].items():
        if tid.endswith("_abstinenz"):
            continue
        pdf, _ = tid.split("/")
        nr = t["seite"]
        key = (pdf, nr)
        if key not in cache:
            cache[key] = n(seite(pdf, nr))
        text = cache[key]
        treffer = soll = 0
        for z in t["zeilen"]:
            for c in z["zellen"]:
                if not c or c in ("\u2014", "\u2013", "-"):
                    continue
                soll += 1
                if n(c) in text:
                    treffer += 1
                else:
                    fehlend.append({"tabelle": tid, "zeile": z["label"],
                                    "wert": c})
        pro_tabelle[tid] = {"treffer": treffer, "soll": soll,
                            "seite": nr, "pdf": pdf}
        gesamt["treffer"] += treffer
        gesamt["soll"] += soll

    ziel = {}
    for name, z in ref["zielzeilen"].items():
        pdf, _ = z["tabelle"].split("/")
        nr = ref["tabellen"][z["tabelle"]]["seite"]
        text = cache.get((pdf, nr)) or n(seite(pdf, nr))
        ziel[name] = {arm: {"M": f"{v['M']:.2f}".rstrip("0").rstrip("."),
                            "SD": f"{v['SD']:.2f}".rstrip("0").rstrip("."),
                            "im_pdftotext": f"{v['M']:.2f} ({v['SD']:.2f})" in text}
                      for arm, v in z["erwartet"].items()}

    out = {
        "zweck": "Unabhaengige Gegenrechnung des Pruefstandards mit pdftotext -layout",
        "werkzeug": "pdftotext 4.06 (xpdf), -layout, eine Seite je Aufruf",
        "unabhaengig_von": "pypdf und phase24a_parser.py",
        "gesamt": gesamt, "pro_tabelle": pro_tabelle,
        "fehlend": fehlend[:20], "zielzeilen": ziel,
        "grenze": "belegt die Transkription der Werte, nicht die Auswahl der Zellen",
    }
    (ZIEL / "pdftotext_pruefung.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"pdftotext-Treffer: {gesamt['treffer']}/{gesamt['soll']}")
    for k, v in pro_tabelle.items():
        print(f"  {k:<10} {v['treffer']}/{v['soll']}")
    print(f"geschrieben: {ZIEL / 'pdftotext_pruefung.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
