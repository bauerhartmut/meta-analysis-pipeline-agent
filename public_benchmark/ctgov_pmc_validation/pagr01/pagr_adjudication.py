#!/usr/bin/env python3
"""PAGR-01: Zweitpruefung einsammeln und Uebereinstimmung auswerten.

Liest die ausgefuellten Blaetter aus ``pruefpaket/`` und schreibt
``pagr_adjudication.csv`` (Zelle, Status Erstpruefer, Status Zweitpruefer,
Uebereinstimmung) sowie ``pagr_adjudication.json`` mit Zaehlung.

Solange die Spalten leer sind, meldet das Skript nur den offenen Stand — es
erfindet keine Zweitpruefung. Eine Zelle gilt erst dann als doppelt geprueft,
wenn ``pruefer2_status`` gesetzt ist.

Aufruf::

    python pagr_adjudication.py
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAKET = HERE / "pruefpaket"
GOLD_SHEET = PAKET / "pruefblatt_gold.csv"
NICHT_GOLD_SHEET = PAKET / "pruefblatt_nicht_gold.csv"
AUDIT = HERE / "pagr_audit.csv"
AUS = HERE / "pagr_adjudication.csv"
AUS_JSON = HERE / "pagr_adjudication.json"


def lies(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def main() -> int:
    audit = {row["cell_id"]: row for row in lies(AUDIT)}
    gold_sheet = lies(GOLD_SHEET)
    nicht_gold_sheet = lies(NICHT_GOLD_SHEET)

    # Blind-IDs zurueck auf cell_ids abbilden: Reihenfolge der Blaetter folgt dem Audit.
    reihenfolge_gold = [cid for cid, row in audit.items() if row["solvability_status"] in {"R1", "R2"}]
    reihenfolge_nicht = [cid for cid, row in audit.items() if row["solvability_status"] not in {"R1", "R2"}]

    zeilen = []
    for cid, sheet in list(zip(reihenfolge_gold, gold_sheet)) + list(zip(reihenfolge_nicht, nicht_gold_sheet)):
        erst = audit[cid]["solvability_status"]
        zweit = (sheet.get("pruefer2_status") or "").strip()
        wert_ok = (sheet.get("pruefer2_wert_korrekt") or "").strip()
        arm_ok = (sheet.get("pruefer2_arm_zeitpunkt_korrekt") or "").strip()
        zeilen.append({
            "cell_id": cid,
            "blind_id": sheet.get("blind_id", ""),
            "status_reviewer_1": erst,
            "status_reviewer_2": zweit,
            "wert_korrekt_reviewer_2": wert_ok,
            "arm_zeitpunkt_korrekt_reviewer_2": arm_ok,
            "uebereinstimmung": ("ja" if zweit and zweit == erst else ("nein" if zweit else "offen")),
            "anmerkung": sheet.get("pruefer2_anmerkung", ""),
        })

    with AUS.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(zeilen[0].keys()) if zeilen else ["cell_id"])
        writer.writeheader()
        writer.writerows(zeilen)

    doppelt = [z for z in zeilen if z["status_reviewer_2"]]
    einig = [z for z in doppelt if z["uebereinstimmung"] == "ja"]
    summary = {
        "zellen": len(zeilen),
        "doppelt_geprueft": len(doppelt),
        "uebereinstimmung": len(einig),
        "abweichungen": len(doppelt) - len(einig),
        "offen": len(zeilen) - len(doppelt),
        "status": "vollstaendig_zweitgeprueft" if doppelt and len(doppelt) == len(zeilen) else "unvollstaendig",
    }
    AUS_JSON.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
