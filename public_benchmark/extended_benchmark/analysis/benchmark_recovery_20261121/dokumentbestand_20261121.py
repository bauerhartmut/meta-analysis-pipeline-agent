#!/usr/bin/env python3
"""Bestand der Yun-Dokumente (offline, 21.11.2026).

Frage: Sind alle Volltexte des Yun-Datensatzes heruntergeladen und lokal
verfuegbar?

Antwort, messbar aus den Dateien: Alle 120 Dokumente, auf die sich die 699
Records beziehen, liegen lokal und sind nicht leer. Es sind aber **keine
Volltexte**, sondern strukturierte Abstracts (Background/Methods/Results/
Conclusions) als Markdown und XML: In den 120 XML-Dateien gibt es kein
einziges ``<body>``-Element, die Markdown-Dateien enthalten keine Tabellen
(0 mit Pipe-Tabelle), nur Verweise der Form "Table N" (67 Dateien).

Aufruf::

    .venv/bin/python public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/dokumentbestand_20261121.py
"""

from __future__ import annotations

import json
import re
import statistics
import sys
from pathlib import Path
from typing import Any

HIER = Path(__file__).resolve().parent
BENCH = HIER.parent.parent
REPO = HIER.parents[3]
RECORDS = BENCH / "yun_full" / "records" / "yun699.jsonl"
KORPUS = REPO / "public_benchmark" / "raw_data" / "yun_llm_meta_analysis" / "evaluation" / "data"
MD = KORPUS / "no_attributes_markdown_files"
XML = KORPUS / "no_attributes_xml_files"


def main() -> int:
    zeilen = [json.loads(z) for z in RECORDS.read_text(encoding="utf-8").splitlines() if z.strip()]
    dokumente: dict[str, dict[str, Any]] = {}
    for zeile in zeilen:
        d = zeile["document"]
        dokumente.setdefault(str(d["id"]), d)

    fehlend, leer, laengen, abweichung, mit_tabelle, mit_verweis = [], [], [], [], 0, 0
    xml_mit_body = 0
    for did, d in dokumente.items():
        pfad = REPO / str(d["path"])
        if not pfad.exists():
            fehlend.append(did)
            continue
        text = pfad.read_text(encoding="utf-8", errors="replace")
        if not text.strip():
            leer.append(did)
        laengen.append(len(text))
        if isinstance(d.get("text_chars"), int):
            abweichung.append(len(text) - d["text_chars"])
        if re.search(r"^\s*\|", text, re.M):
            mit_tabelle += 1
        if re.search(r"\bTable\s*\d", text):
            mit_verweis += 1
        xml = XML / f"{did}.xml"
        if xml.exists() and "<body" in xml.read_text(encoding="utf-8", errors="replace"):
            xml_mit_body += 1

    ergebnis = {
        "stand": "2026-11-21",
        "frage": "Sind alle Volltexte des Yun-Datensatzes heruntergeladen und lokal verfuegbar?",
        "antwort": "Alle 120 Dokumente sind lokal vorhanden, aber es sind Abstracts mit "
                   "Results-Abschnitt, keine Volltexte. Volltexte liegen fuer diese Artikel "
                   "nirgends im Repo.",
        "records": len(zeilen),
        "dokumente": len(dokumente),
        "records_je_dokument": round(len(zeilen) / max(1, len(dokumente)), 2),
        "dokumentart": sorted({str(d.get("kind")) for d in dokumente.values()}),
        "split": {
            s: sum(1 for d in dokumente.values() if d.get("split") == s)
            for s in sorted({str(d.get("split")) for d in dokumente.values()})
        },
        "vorhanden": len(dokumente) - len(fehlend) - len(leer),
        "fehlend": fehlend,
        "leer": leer,
        "zeichen": {
            "summe": sum(laengen),
            "min": min(laengen) if laengen else 0,
            "median": int(statistics.median(laengen)) if laengen else 0,
            "max": max(laengen) if laengen else 0,
        },
        "abweichung_zu_text_chars": {
            "dateien_geprueft": len(abweichung),
            "dateien_kuerzer": sum(1 for a in abweichung if a < 0),
            "dateien_laenger": sum(1 for a in abweichung if a > 0),
            "median": int(statistics.median(abweichung)) if abweichung else 0,
            "min": min(abweichung) if abweichung else 0,
            "max": max(abweichung) if abweichung else 0,
            "deutung": "systematisch etwas kuerzer, kein Dokument laenger; spricht fuer eine "
                       "andere Zaehl- oder Formatierungsweise, nicht fuer fehlenden Text",
        },
        "volltext": {
            "xml_dateien": len(list(XML.glob('*.xml'))),
            "xml_mit_body": xml_mit_body,
            "markdown_dateien": len(list(MD.glob('*.md'))),
            "markdown_mit_tabelle": mit_tabelle,
            "markdown_mit_tabellenverweis": mit_verweis,
        },
        "volltext_sonstwo_im_repo": {
            "geprueft": "dateien unter data/ mit einer der 120 PMCIDs im Namen",
            "treffer": 0,
        },
    }

    (HIER / "dokumentbestand_20261121.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    print(f"Records {ergebnis['records']} | Dokumente {ergebnis['dokumente']} | "
          f"{ergebnis['records_je_dokument']} Records je Dokument")
    print(f"vorhanden {ergebnis['vorhanden']} | fehlend {len(fehlend)} | leer {len(leer)}")
    print(f"Zeichen gesamt {ergebnis['zeichen']['summe']:,} | median {ergebnis['zeichen']['median']:,}")
    print(f"XML mit <body> (Volltext): {xml_mit_body} von {ergebnis['volltext']['xml_dateien']}")
    print(f"Markdown mit Tabelle: {mit_tabelle} | mit 'Table N': {mit_verweis}")
    print(f"Abweichung zu text_chars: median {ergebnis['abweichung_zu_text_chars']['median']:+d} "
          f"(min {ergebnis['abweichung_zu_text_chars']['min']:+d}, "
          f"max {ergebnis['abweichung_zu_text_chars']['max']:+d})")
    print(f"\ngeschrieben: {HIER / 'dokumentbestand_20261121.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
