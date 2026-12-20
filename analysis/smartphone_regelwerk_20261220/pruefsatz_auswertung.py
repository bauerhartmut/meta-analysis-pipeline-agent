"""Vergleicht einen Schattenlauf mit den Handurteilen. Aufruf: ... <lauf-ordner>"""
import csv
import sys
from pathlib import Path

HIER = Path(__file__).parent
ist = {z["pmcid"]: z for z in csv.DictReader(open(HIER / sys.argv[1] / "entscheidungen.csv", encoding="utf-8"))}
z_ = {"richtig": 0, "zurückhaltend": 0, "falsch": 0}
for s in csv.DictReader(open(HIER / "pruefsatz_handurteile.csv", encoding="utf-8")):
    e, soll = ist[s["pmcid"]], s["erwartet"]
    if e["urteil"].startswith("kandidat"):
        ok = soll == e["urteil"] and float(e["r"]) == float(s["r"]) and e["n"] == s["n"]
        art = "richtig" if ok else "falsch"
    elif soll.startswith("kandidat") or soll == "unsicher":
        art = "richtig" if e["urteil"] == soll else "zurückhaltend" if e["urteil"] == "unsicher" else "falsch"
    else:
        art = "zurückhaltend" if e["urteil"] == "unsicher" else "richtig"
    z_[art] += 1
    pop = "" if e["population"] == s["population"] else f" POP hand={s['population']} ist={e['population']}"
    if art != "richtig" or pop:
        print(art, s["pmcid"], "hand:", soll, s["r"], s["n"], "| ist:", e["urteil"], e["r"], e["n"], e["gruende"], pop)
print(z_)
