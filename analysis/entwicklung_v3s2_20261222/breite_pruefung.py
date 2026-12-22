"""Jede Matrix der 6.000 durchgesehenen Arbeiten: Liest der neue Weg (aufbau.py) dieselben Zellen wie der unabhaengige Leser (matrix.py)? Kein Modell, kein Netz.
Schreibt breite_pruefung.json (Zahlen und abweichende Tabellen). Aufruf: python breite_pruefung.py [Anteil 0..1]"""
import json
import random
import re
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations
from pathlib import Path

sys.dont_write_bytecode = True
HIER = Path(__file__).resolve().parent
ROH = HIER.parent / "validierung_rohdaten_20261222"
sys.path[:0] = [str(HIER.parents[1]), str(ROH)]


def name(t):
    return re.sub(r"[^a-z0-9]", "", t.lower())


def eine(p):
    import matrix
    from research_agent.meta.extraktion_skills import dokument
    from research_agent.meta.extraktion_skills.v2.pruefung import koeffizient
    from research_agent.meta.extraktion_skills.v3 import ablesen
    from research_agent.meta.extraktion_skills.v3s import aufbau
    xml = p.read_text(encoding="utf-8", errors="replace")
    if not re.search(r"(?i)correlat|pearson|spearman", xml):
        return p.stem, Counter(), []
    try:
        d, unabh = dokument.lade(xml), matrix.matrizen(xml)
    except Exception as e:
        return p.stem, Counter({"nicht lesbar " + type(e).__name__: 1}), []
    z, ab = Counter(), []
    for t in d.tabellen.values():
        if not ablesen.ist_korrelationstabelle(t):
            continue
        z["Korrelationstabellen"] += 1
        zu = aufbau.zuordnung(t)
        if not zu:
            continue
        z["mit Beweis"] += 1
        b = aufbau.benenne(t, zu)
        namen = {i: " ".join(b.zeilenkopf(i)) for i in zu.values()}
        paare = list(combinations(sorted(namen), 2))
        random.Random(1).shuffle(paare)
        gelesen, stumm, art = {}, set(), "neu" if ablesen.spalten(t)[1] else "auch V3 benannt"
        for i, j in paare[:25]:
            e = ablesen.lies_tabelle(b, namen[i], namen[j])
            z["Paare " + e.zustand] += 1
            if e.zustand == ablesen.GELESEN:
                gelesen[i, j] = float(koeffizient(e.wert))
                alt = ablesen.lies_tabelle(t, namen[i], namen[j])
                if alt.zustand != ablesen.GELESEN:
                    stumm.add((namen[i], namen[j]))
                z["davon Version 3 " + ("gleich" if alt.zustand == ablesen.GELESEN and float(koeffizient(alt.wert)) == gelesen[i, j] else "ANDERS" if alt.zustand == ablesen.GELESEN else "ohne Wert")] += 1
        eigene = [m for m in unabh if sum(name(n) in {name(x) for x in namen.values()} for n in m["namen"]) >= 4]
        if not eigene or not gelesen:
            z["ohne unabhaengige Lesung"] += 1
            continue
        bester = None
        for m in eigene:
            wo = {}
            for k, n in enumerate(m["namen"]):
                wo.setdefault(name(n), []).append(k)
            vgl = []
            for (i, j), w in gelesen.items():
                x, y = wo.get(name(namen[i]), []), wo.get(name(namen[j]), [])
                if len(x) == len(y) == 1 and (q := (max(x + y), min(x + y))) in m["zellen"]:
                    vgl.append((namen[i], namen[j], w, m["zellen"][q][0]))
            falsch = [v for v in vgl if abs(v[2] - v[3]) > 1e-9]
            if vgl and (bester is None or len(falsch) < len(bester[1])):
                bester = (vgl, falsch)
        if bester:
            z["Tabellen verglichen"] += 1
            z["Zellen gleich"] += len(bester[0]) - len(bester[1])
            z["Zellen verschieden"] += len(bester[1])
            if bester[1]:
                ab.append([p.stem, t.kennung, len(bester[0]), len(bester[1]), sum(v[:2] in stumm for v in bester[1]), art, ([v for v in bester[1] if v[:2] in stumm] or bester[1])[:2]])
            z["Zellen gleich, Version 3 ohne Wert"] += sum(v[:2] in stumm and v not in bester[1] for v in bester[0])
    return p.stem, z, ab


if __name__ == "__main__":
    dateien = sorted((ROH / "zwischenspeicher" / "ncbi").glob("*.xml"))
    if len(sys.argv) > 1:
        dateien = random.Random(0).sample(dateien, int(len(dateien) * float(sys.argv[1])))
    zahl, ab = Counter(), []
    with ProcessPoolExecutor(6) as pool:
        for _, z, a in pool.map(eine, dateien, chunksize=20):
            zahl += z
            ab += a
    aus = {"arbeiten": len(dateien), "zahl": dict(sorted(zahl.items())), "abweichend": ab}
    (HIER / "breite_pruefung.json").write_text(json.dumps(aus, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(aus["zahl"], ensure_ascii=False, indent=1))
    for x in [y for y in ab if y[4]][:40]:
        print(x)
