"""Schattenlauf gegen alle Handurteile: 30 Entwicklung, 20 Pruefsatz, 59 Rest.

`richtig`: gleiches Urteil (bei Kandidaten auch r und n gleich).
`zurückhaltend`: Regel sagt unsicher, Hand entscheidet klar.
`übersehen`: Hand sieht Kandidat oder offene Stelle, Regel verwirft.
`falsch`: Regel gibt einen Kandidaten, den die Hand so nicht stützt.
Aufruf: python vergleich_hand.py <lauf-ordner>
"""
import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

HIER = Path(__file__).parent
ist = {z["pmcid"]: z for z in csv.DictReader(open(HIER / sys.argv[1] / "entscheidungen.csv", encoding="utf-8"))}


def stufe(e, soll, r, n):
    raus = ("ausschluss", "kein_kandidat")
    if e["urteil"].startswith("kandidat"):
        return "richtig" if e["urteil"] == soll and abs(float(e["r"]) - float(r)) < 0.005 and e["n"] == n else "falsch"
    if e["urteil"] == "unsicher":
        return "richtig" if soll == "unsicher" else "zurückhaltend"
    return "richtig" if soll in raus else "übersehen"


z = defaultdict(Counter)
for name in ("pruefsatz_handurteile.csv", "handurteile_rest.csv"):
    for s in csv.DictReader(open(HIER / name, encoding="utf-8")):
        e = ist[s["pmcid"]]
        st = stufe(e, s["erwartet"], s["r"], s["n"])
        z[name][st] += 1
        if st != "richtig":
            print(f"{st:14} {s['pmcid']} hand {s['erwartet']} {s['r']} {s['n']} | regel {e['urteil']} {e['r']} {e['n']} {e['gruende'][:110]}")
for k, v in z.items():
    print(k, dict(v))
