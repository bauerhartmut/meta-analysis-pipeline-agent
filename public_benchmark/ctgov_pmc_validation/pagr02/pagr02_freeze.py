#!/usr/bin/env python3
"""PAGR-02: Hash-Manifest und Nachweis, dass der alte Benchmark unveraendert ist.

Hasht jede Datei unter `pagr02/` (ausser dem Manifest selbst) und prueft jede
Datei aus `../freeze.json` gegen ihren dort festgehaltenen Hash. Eine Abweichung
beendet das Skript mit Fehlercode.

Aufruf (aus `pagr02/`)::

    ../../../.venv/bin/python pagr02_freeze.py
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
MANIFEST = HERE / "pagr02_manifest.json"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    eigene: dict[str, str] = {}
    for pfad in sorted(HERE.rglob("*")):
        if not pfad.is_file() or pfad.name == MANIFEST.name or "__pycache__" in pfad.parts:
            continue
        eigene[str(pfad.relative_to(HERE)).replace("\\", "/")] = sha256(pfad)
    eigene["../paper_anchored_report.md"] = sha256(BASE / "paper_anchored_report.md")

    alt = json.loads(ALT_FREEZE.read_text(encoding="utf-8"))
    alt_pruefung: dict[str, Any] = {}
    abweichungen: list[str] = []
    for name, erwartet in alt["dateien"].items():
        pfad = (BASE / name).resolve()
        if not pfad.exists():
            alt_pruefung[name] = "fehlt"
            abweichungen.append(f"{name}: fehlt")
            continue
        ist = sha256(pfad)
        alt_pruefung[name] = "unveraendert" if ist == erwartet else "ABWEICHUNG"
        if ist != erwartet:
            abweichungen.append(name)

    manifest = {
        "version": "PAGR-02",
        "erstellt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "basis_commit": "8c18617",
        "alter_freeze": {
            "datei": "../freeze.json",
            "geprueft": len(alt["dateien"]),
            "unveraendert": sum(1 for v in alt_pruefung.values() if v == "unveraendert"),
            "abweichungen": abweichungen,
            "je_datei": alt_pruefung,
        },
        "neue_dateien": eigene,
        "neue_dateien_anzahl": len(eigene),
        "hinweis": "paper_anchored_report.md wurde um einen PAGR-02-Nachtrag ergaenzt; der PAGR-01-Hash dort ist ein Stand vom Commit 8c18617.",
    }
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"Dateien gehasht: {len(eigene)}")
    print(f"Alter Freeze: {manifest['alter_freeze']['unveraendert']}/{manifest['alter_freeze']['geprueft']} unveraendert")
    if abweichungen:
        print("ABWEICHUNGEN:", abweichungen)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
