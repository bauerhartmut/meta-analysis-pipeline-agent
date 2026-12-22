"""Steht der belegte Wert wirklich in Zeile und Spalte der gefragten Variablen? Prueft Kopf und Zeile der Zelle, unabhaengig von der Stellung in der Matrix.
Ausgabe je Kandidat: "name", "nummer" oder "stellung" (nur aus der Reihenfolge erschlossen). Zeigt nie den Wert."""
import re

import matrix
import waehle


def weg(xml, tabelle, a, b, wert):
    import xml.etree.ElementTree as ET
    aus = set()
    for w in (x for x in ET.fromstring(xml).iter() if matrix.lokal(x) == "table-wrap" and (x.get("id") or "") == tabelle):
        for t in (x for x in w.iter() if matrix.lokal(x) == "table"):
            g = matrix.gitter(t)
            nr = {waehle.sauber(z[0]): matrix.nummer(z[0]) for z in g if z[0]}
            for x, y in ((a, b), (b, a)):
                for i, z in enumerate(g):
                    if waehle.sauber(z[0]) != x and waehle.sauber(z[1] if len(z) > 1 else "") != x:
                        continue
                    for s in range(1, len(z)):
                        k = matrix.koeffizient(z[s])
                        if not k or k[2] != wert:
                            continue
                        kopf = [q[s] for q in g[:i] if q[s] and matrix.koeffizient(q[s]) is None or re.fullmatch(r"\W*\d{1,2}\W*", q[s])]
                        if any(matrix.norm(waehle.sauber(c)) == matrix.norm(y) or matrix.norm(c) and re.search(rf"\({re.escape(c.strip())}\)", y) for c in kopf):
                            aus.add("name")
                        elif nr.get(y) and any(matrix.nummer(c) == nr[y] for c in kopf):
                            aus.add("nummer")
                        else:
                            aus.add("stellung")
    return "name" if "name" in aus else "nummer" if "nummer" in aus else "stellung" if aus else "nicht gefunden"
