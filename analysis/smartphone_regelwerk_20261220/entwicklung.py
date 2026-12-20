"""Regelwerk auf dem Entwicklungssatz (30 Studien) gegen das Audit vom 2026-12-20."""
import csv
import glob
import sys
from pathlib import Path

sys.path.insert(0, ".")
from research_agent.meta import regelwerk as rw

LAUF = Path(glob.glob("data/projekte/smartphone-sucht-und-schlafqualitaet/laeufe/20261219_231601")[0])
falsch = 0
for z in csv.DictReader(open("analysis/smartphone_audit_20261220/02_studien.csv", encoding="utf-8")):
    e = rw.beurteile((LAUF / "fulltext" / (z["pmcid"] + ".xml")).read_text(encoding="utf-8"))
    soll = z["urteil"]
    if soll == "belegt":
        soll = "kandidat_" + z["korrelationsart"].lower()
    ok = e["urteil"] == soll or (soll == "ausschluss" and e["urteil"] == "kein_kandidat")
    if e["urteil"].startswith("kandidat"):
        ok = ok and abs(float(e["r"][0]) - float(z["r_original"])) < 0.005 and str(e["n"]) == z["n_geprueft"]
    falsch += not ok
    if not ok or "-v" in sys.argv:
        print("ok " if ok else "ABW", z["nr"], z["pmcid"], "soll", soll, z["r_original"], z["n_geprueft"], "| ist", e["urteil"], e["population"], e["r"], e["art"], e["n"], e["gruende"])
print("Abweichungen:", falsch, "von 30")
