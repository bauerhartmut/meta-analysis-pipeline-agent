"""Nennt ein Satz mit beiden Namen einen Koeffizienten, der nicht der Referenz entspricht? Referenz erscheint als [REF]. `python satz_gegen_tabelle.py`"""
import csv
import json
import re
import sys

sys.dont_write_bytecode = True
import waehle

ref = json.load(open("referenz.json", encoding="utf-8"))
fragen = {z["pmcid"]: (z["variable_a"], z["variable_b"]) for z in csv.DictReader(open("fragen.csv", encoding="utf-8"), delimiter=";")}
worte = lambda y: {x[:6] for x in re.findall(r"[a-z]{4,}", re.sub(r"\(.*?\)", "", y.lower())) if x not in ("total", "score", "scale", "level", "number", "with", "from", "other")}
ZAHL = re.compile(r"(?i)\b(?:r|rs|rho|\u03c1|coefficient)\s*(?:\([^)]*\))?\s*(?:=|of|was)\s*([-\u2212\u2013]?\s?0?\.\d+)")
klar = lambda s: re.sub(r"[^\d.]", "", s).lstrip("0")

for p, x in ref.items():
    if x["gruppe"] != "K1":
        continue
    paare = [tuple(map(worte, x["zeile_spalte"])), tuple(map(worte, fragen[p]))]
    for s in waehle.saetze(waehle.volltext(p)):
        n = s.lower()
        z = ZAHL.findall(s)
        if z and any(a and b and all(w in n for w in a) and all(w in n for w in b) for a, b in paare):
            gleich = [klar(q) == klar(x["r"]) or klar(x["r"]).startswith(klar(q)) for q in z]
            if not any(gleich):
                print(p, fragen[p], "|", re.sub(r"\d*\.\d+", "#", s)[:420], "\n")
