"""Kandidaten zum Formulieren, ohne Werte. `python zeige.py ANFANG ENDE`"""
import json
import sys

k = [x for x in json.load(open("zwischenspeicher/kandidaten.json", encoding="utf-8"))["K1"] if "a" in x]
for i, x in list(enumerate(k))[int(sys.argv[1]):int(sys.argv[2])]:
    print(f"\n#{i} {x['pmcid']} | A: {x['a']} | B: {x['b']} | {x['titel_tabelle'][:150]}")
    print("  Anm:", x["anmerkung"][:330])
    print("  Spalten:", "; ".join(f"{n[:28]}={s[:22]}" + (f" ({t[:24]})" if t else "") for n, s, t in x["spalten"])[:800])
    if len(x["alle"]) > len(x["spalten"]):
        print("  ohne Spalte:", [n[:20] for n in x["alle"] if n[:28] not in {q[0][:28] for q in x["spalten"]}][:10])
    for n, ss in x["stellen"].items():
        print("  *", n[:30], "::", " || ".join(s[:170] for s in ss[:2]))
