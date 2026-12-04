#!/usr/bin/env python
"""Zieht die vorregistrierte Phase-2-Stichprobe.

Verfahren (siehe `vorregistrierung.md`, committed vor der Ziehung):

* Grundgesamtheit ist `phase1_zellen.csv`, Lauf `V2 (32k, Volltext)`.
* Rang je Zelle: sha256("20261204:" + record_id + ":" + field), aufsteigend.
* Gruppen A, B, C in dieser Reihenfolge; je Gruppe die kleinsten Raenge.
* Hoechstens eine Zelle pro Record ueber alle Gruppen.

Das Skript liest nur IDs, Felder und Status. Es oeffnet keine Dokumenttexte
und uebertraegt keine Gold- oder Modellwerte in die Stichprobe.
"""
from __future__ import annotations

import csv
import hashlib
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PHASE1 = REPO / "analysis/yun_phase1_diagnose_20261201/phase1_zellen.csv"
PHASE1_RECORDS = REPO / "analysis/yun_phase1_diagnose_20261201/phase1_records.csv"
OUT = Path(__file__).resolve().parent / "stichprobe.csv"

SEED = "20261204"
LAUF = "V2 (32k, Volltext)"
ZIELE = {"nie_genannt": 20, "falsch": 20, "korrekt": 10}
ERWARTET = {"nie_genannt": 273, "falsch": 359, "korrekt": 2025}


def rang(record_id: str, field: str) -> str:
    return hashlib.sha256(f"{SEED}:{record_id}:{field}".encode("utf-8")).hexdigest()


def main() -> int:
    with PHASE1.open(encoding="utf-8", newline="") as handle:
        rows = [row for row in csv.DictReader(handle, delimiter=";") if row["lauf"] == LAUF]

    # Nachtrag 1: Gruppe A nur aus Records mit nutzbarer Antwort.
    with PHASE1_RECORDS.open(encoding="utf-8", newline="") as handle:
        gruppe_je_record = {
            row["record_id"]: row["gruppe"]
            for row in csv.DictReader(handle, delimiter=";")
            if row["lauf"] == LAUF
        }

    groups: dict[str, list[dict]] = {name: [] for name in ZIELE}
    for row in rows:
        if row["status"] not in groups:
            continue
        if row["status"] == "nie_genannt" and gruppe_je_record.get(row["record_id"]) != "vollstaendig":
            continue
        groups[row["status"]].append(row)

    for name, erwartet in ERWARTET.items():
        if len(groups[name]) != erwartet:
            raise SystemExit(f"Grundgesamtheit {name}: {len(groups[name])} statt {erwartet}")

    used_records: set[str] = set()
    gezogen: list[dict] = []
    for name, ziel in ZIELE.items():
        kandidaten = sorted(groups[name], key=lambda row: rang(row["record_id"], row["field"]))
        genommen = 0
        for row in kandidaten:
            if row["record_id"] in used_records:
                continue
            gezogen.append({
                "gruppe": name,
                "record_id": row["record_id"],
                "field": row["field"],
                "arm": row["arm"],
                "outcome_typ": row["outcome_typ"],
                "rang": rang(row["record_id"], row["field"]),
            })
            used_records.add(row["record_id"])
            genommen += 1
            if genommen == ziel:
                break
        if genommen != ziel:
            raise SystemExit(f"Gruppe {name}: nur {genommen} statt {ziel} Zellen ziehbar")

    with OUT.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(gezogen[0].keys()), delimiter=";")
        writer.writeheader()
        writer.writerows(gezogen)

    print(f"gezogen: {len(gezogen)} Zellen aus {len(used_records)} Records")
    for name, ziel in ZIELE.items():
        print(f"  {name:12} {sum(1 for z in gezogen if z['gruppe'] == name):2d}/{ziel}")
    print(f"geschrieben: {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
