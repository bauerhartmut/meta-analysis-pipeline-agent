#!/usr/bin/env python3
"""Kompakte Sicht auf verknuepfung_roh.csv (nur Lesen)."""
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
for r in csv.DictReader((HERE / "verknuepfung_roh.csv").open(encoding="utf-8")):
    print("=" * 100)
    print(f"{r['nct']} | PMID {r['pmid']} | {r['pmcid']} | eigene NCT im Text: {r['nct_treffer']} | fremd: {r['fremde_ncts'] or '-'}")
    print(f"CT.gov: {r['ctgov_titel'][:150]}")
    print(f"Arme:   {r['ctgov_arme'][:150]}")
    print(f"Marker: {r['publikationstyp_marker'] or '-'}")
    print(f"Kopf:   {r['paper_kopf'][:330]}")
