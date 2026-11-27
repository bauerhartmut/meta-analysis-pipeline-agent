#!/usr/bin/env python3
"""PAGR-01: Hash-Manifest und Nachweis, dass der alte Benchmark unveraendert ist.

Schreibt ``pagr_manifest.json`` mit SHA-256 fuer alle Dateien dieser Version und
prueft zusaetzlich jede Datei, die im alten ``freeze.json`` steht, gegen ihren
dort festgehaltenen Hash. Weicht eine Datei ab, endet das Skript mit Fehlercode
— dann waere die Behauptung "alter Benchmark unveraendert" falsch.

Aufruf::

    python pagr_freeze.py
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
ALT_FREEZE = BASE / "freeze.json"
MANIFEST = HERE / "pagr_manifest.json"

EIGENE_DATEIEN = [
    "baue_pagr_gold.py", "pagr_scoring.py", "pagr_vergleich.py", "pagr_pruefpaket.py",
    "pagr_adjudication.py", "pagr_kontext.py", "pagr_kontext2.py", "pagr_lookup.py",
    "pagr_zellen.json", "pagr_gold.csv", "pagr_audit.csv", "records_pagr.jsonl",
    "pagr_summary.json", "pagr_scoring.json", "pagr_scoring.md", "pagr_vergleich.md",
    "pagr_vergleich.json", "pagr_adjudication.csv", "pagr_adjudication.json",
    "pruefpaket/ANLEITUNG.md", "pruefpaket/pruefblatt_gold.csv", "pruefpaket/pruefblatt_nicht_gold.csv",
    "..",  # Platzhalter, wird unten ersetzt
]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    dateien = [d for d in EIGENE_DATEIEN if d != ".."]
    dateien.append("../paper_anchored_report.md")

    eigene: dict[str, str] = {}
    fehlend: list[str] = []
    for name in dateien:
        pfad = (HERE / name).resolve()
        if not pfad.exists():
            fehlend.append(name)
            continue
        eigene[name] = sha256(pfad)

    alt = json.loads(ALT_FREEZE.read_text(encoding="utf-8"))
    alt_pruefung: dict[str, Any] = {}
    abweichungen: list[str] = []
    for name, erwartet in alt["dateien"].items():
        pfad = (BASE / name).resolve()
        if not pfad.exists():
            abweichungen.append(f"{name}: fehlt")
            alt_pruefung[name] = "fehlt"
            continue
        ist = sha256(pfad)
        alt_pruefung[name] = "unveraendert" if ist == erwartet else "ABWEICHUNG"
        if ist != erwartet:
            abweichungen.append(name)

    manifest = {
        "version": "PAGR-01",
        "erstellt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "basis_commit": "534dc01",
        "alter_freeze": {
            "datei": "../freeze.json",
            "geprueft": len(alt["dateien"]),
            "unveraendert": sum(1 for v in alt_pruefung.values() if v == "unveraendert"),
            "abweichungen": abweichungen,
            "je_datei": alt_pruefung,
        },
        "neue_dateien": eigene,
        "neue_dateien_anzahl": len(eigene),
        "fehlende_dateien": fehlend,
        "scoring": {
            "historisch": {"abs_tol": 1e-6, "funktion": "evaluate_extended.evaluate_numeric (unveraendert)"},
            "publikation": "Vergleich auf gedruckter Stellenzahl",
            "toleranz": "|delta| <= max(1e-3, 1e-3*|gold|)",
        },
    }
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"Neue Dateien gehasht: {len(eigene)} | fehlend: {fehlend or 'keine'}")
    print(f"Alter Freeze: {manifest['alter_freeze']['unveraendert']}/{manifest['alter_freeze']['geprueft']} unveraendert")
    if abweichungen:
        print("ABWEICHUNGEN:", abweichungen)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
