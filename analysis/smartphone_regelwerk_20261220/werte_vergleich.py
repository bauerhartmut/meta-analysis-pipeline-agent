"""Vergleicht jeden von der Regel notierten r-Wert mit der Lesung, auch bei
`unsicher` und `ausschluss`. Aufruf: python werte_vergleich.py <lauf-ordner>"""
import csv
import re
import sys
from collections import Counter
from pathlib import Path

HIER = Path(__file__).parent


def lies(p):
    return list(csv.DictReader(open(p, encoding="utf-8")))


hand = {z["pmcid"]: z["r_original"] for z in lies("analysis/smartphone_audit_20261220/02_studien.csv")}
for name in ("pruefsatz_handurteile.csv", "handurteile_rest.csv"):
    hand.update({z["pmcid"]: z["r"] for z in lies(HIER / name)})
c = Counter()
for z in lies(HIER / sys.argv[1] / "entscheidungen.csv"):
    ist = [float(x) for x in z["r"].split("; ") if x]
    text = hand[z["pmcid"]].replace("−", "-")
    soll = [float(x) for x in re.findall(r"-?\d\.\d+", text)]
    if not ist:
        art = "Lesung hat Wert, Regel keinen" if soll or text == "mehrere" else "beide ohne Wert"
    elif not soll:
        art = "nicht vergleichbar (Lesung ohne Einzelwert)"
    else:
        passt = [any(abs(i - s) < 0.005 for s in soll) for i in ist]
        art = "gleich" if all(passt) else "richtiger Wert plus fremde Werte" if any(passt) else "falscher Wert"
    c[art, "klar" if z["urteil"].startswith("kandidat") else z["urteil"]] += 1
    if art not in ("gleich", "beide ohne Wert"):
        print(f"{art:45} {z['pmcid']} {z['urteil']:12} regel {z['r']} | lesung {text}")
for k, v in sorted(c.items()):
    print(v, *k)
