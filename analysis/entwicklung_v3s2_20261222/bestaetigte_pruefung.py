"""Alle Paare aller Matrizen, deren Zuordnung die Rohdaten bestaetigt haben: Liest die neue Fassung den gedruckten, nachgerechneten Wert? Kein Modell, kein Netz.
Schreibt bestaetigte_pruefung.json."""
import json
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


def eine(p, tabelle, nr, belegt):
    import matrix
    from research_agent.meta.extraktion_skills import dokument
    from research_agent.meta.extraktion_skills.v2.pruefung import koeffizient
    from research_agent.meta.extraktion_skills.v3 import ablesen
    from research_agent.meta.extraktion_skills.v3s import aufbau
    pfad = next((q for q in (ROH / "zwischenspeicher/ncbi" / f"{p}.xml", ROH / "volltexte" / f"{p}.xml") if q.exists()), None)
    if pfad is None:
        return p, Counter({"kein Volltext": 1}), []
    xml = pfad.read_text(encoding="utf-8")
    m = matrix.matrizen(xml)[nr]
    d = dokument.lade(xml)
    beschriftung = re.match(r"(?i)\s*(table\s*\S+?)[.:\s]", m["titel"] + " ")
    kandidaten = [t for t in d.tabellen.values() if beschriftung and dokument.normal(t.label) == dokument.normal(beschriftung[1])]
    if len(kandidaten) != 1:
        return p, Counter({"Tabelle nicht zugeordnet": 1}), []
    t = kandidaten[0]
    zu = aufbau.zuordnung(t)
    b = aufbau.benenne(t, zu)
    z, ab = Counter({"Tabellen": 1, "Tabellen mit Beweis": int(bool(zu))}), []
    for i, j in combinations(sorted(belegt), 2):
        q = (max(i, j), min(i, j))
        if q not in m["zellen"] or q in m["zweierlei"] or m["namen"][i] == m["namen"][j]:
            continue
        soll = m["zellen"][q][0]
        for weg, tab in (("Version 3", t), ("Aufbau", b)):
            if tab is None:
                continue
            e = ablesen.lies_tabelle(tab, m["namen"][i], m["namen"][j])
            u = e.zustand if e.zustand != ablesen.GELESEN else "richtig" if abs(float(koeffizient(e.wert)) - soll) < 1e-9 else "FALSCH"
            z[f"{weg}: {u}"] += 1
            if u == "FALSCH":
                ab.append([p, t.kennung, weg, m["namen"][i], m["namen"][j], soll, e.wert, e.zellen])
    return p, z, ab


if __name__ == "__main__":
    auf = []
    for n in ("pilot", "haupt", "haupt2"):
        for x in json.loads((ROH / f"zwischenspeicher/abgleich_{n}.json").read_text(encoding="utf-8")):
            if x["stufe"] == "bestaetigt":
                b = x["bestes"]
                auf.append((x["pmcid"], b["tabelle"], int(b["matrix"]), [int(k) for k in b["zuordnung"]]))
    zahl, ab = Counter(), []
    with ProcessPoolExecutor(6) as pool:
        for _, z, a in pool.map(eine, *zip(*auf), chunksize=4):
            zahl += z
            ab += a
    (HIER / "bestaetigte_pruefung.json").write_text(json.dumps({"arbeiten": len(auf), "zahl": dict(sorted(zahl.items())), "falsch": ab}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(len(auf), json.dumps(dict(sorted(zahl.items())), ensure_ascii=False))
    for x in ab[:40]:
        print(x)
