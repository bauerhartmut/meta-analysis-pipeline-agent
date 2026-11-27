#!/usr/bin/env python3
"""Zeigt die CT.gov-Gruppengroessen und Populationstexte fuer ausgewaehlte Studien."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
KAND = HERE.parent / "pool_kandidaten.jsonl"
ZIELE = {"NCT02963935", "NCT05780424", "NCT04817176", "NCT03646487", "NCT00139997"}

for zeile in KAND.read_text(encoding="utf-8").splitlines():
    e = json.loads(zeile)
    if e["nct"] not in ZIELE:
        continue
    print("=" * 90)
    print(e["nct"], "|", e["titel"][:100])
    for o in e["primary_outcomes"]:
        print(f"  Outcome: {o['title'][:110]}")
        print(f"    Zeitpunkt: {o['time_frame']} | Einheit: {o['unit']}")
        print(f"    Population: {o['population'][:220]}")
        print(f"    Gruppen: {[(g['titel'], g['n'], g['wert']) for g in o['groups']]}")
