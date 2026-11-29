#!/usr/bin/env python3
"""Liest Data_final.xlsx (Autoren-Repo) ohne openpyxl und legt effects.csv ab.

xlsx ist ein ZIP mit XML; fuer eine Tabelle mit wenigen Zeilen reicht das.
"""

from __future__ import annotations

import csv
import json
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

BASE = Path("data/meta_nachbau/arxiv_2512.01431")
XLSX = BASE / "quellen" / "Data_final.xlsx"
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


def spalte(ref: str) -> str:
    return re.match(r"([A-Z]+)", ref).group(1)


def lesen(pfad: Path) -> dict[str, list[list[str]]]:
    with zipfile.ZipFile(pfad) as z:
        shared = []
        if "xl/sharedStrings.xml" in z.namelist():
            root = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in root.findall("m:si", NS):
                shared.append("".join(t.text or "" for t in si.iter(
                    "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t")))
        wb = ET.fromstring(z.read("xl/workbook.xml"))
        namen = [(s.get("name"), s.get("sheetId")) for s in wb.iter(
            "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}sheet")]
        blaetter = {}
        for i, (name, _) in enumerate(namen, start=1):
            pfad_blatt = "xl/worksheets/sheet%d.xml" % i
            if pfad_blatt not in z.namelist():
                continue
            root = ET.fromstring(z.read(pfad_blatt))
            zeilen = []
            for row in root.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}row"):
                werte = {}
                for c in row.findall("m:c", NS):
                    v = c.find("m:v", NS)
                    if v is None:
                        t = c.find("m:is/m:t", NS)
                        wert = t.text if t is not None else ""
                    elif c.get("t") == "s":
                        wert = shared[int(v.text)]
                    else:
                        wert = v.text
                    werte[spalte(c.get("r"))] = (wert or "").strip()
                zeilen.append(werte)
            blaetter[name] = zeilen
        return blaetter


def main() -> int:
    if not XLSX.exists():
        print("fehlt:", XLSX)
        return 2
    blaetter = lesen(XLSX)
    for name, zeilen in blaetter.items():
        print("Blatt %r: %d Zeilen" % (name, len(zeilen)))
        if zeilen:
            print("  Spalten:", sorted(zeilen[0].keys()))
            print("  Kopf:", [zeilen[0].get(k, "") for k in sorted(zeilen[0].keys())])

    # Hauptblatt mit Effektstaerken: das mit den meisten Zeilen
    name = max(blaetter, key=lambda n: len(blaetter[n]))
    zeilen = blaetter[name]
    kopf = zeilen[0]
    spalten = sorted(kopf.keys(), key=lambda s: (len(s), s))
    (BASE / "daten").mkdir(parents=True, exist_ok=True)
    with (BASE / "daten" / "effects_raw.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, delimiter=";")
        w.writerow([kopf.get(s, s) for s in spalten])
        for z in zeilen[1:]:
            w.writerow([z.get(s, "") for s in spalten])
    print("\ngeschrieben:", BASE / "daten" / "effects_raw.csv")
    print("Blatt:", name, "| Datenzeilen:", len(zeilen) - 1)
    for z in zeilen[1:6]:
        print(" ", [z.get(s, "")[:22] for s in spalten][:8])
    (BASE / "daten" / "xlsx_meta.json").write_text(json.dumps(
        {"blaetter": {n: len(v) for n, v in blaetter.items()}, "hauptblatt": name},
        ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
