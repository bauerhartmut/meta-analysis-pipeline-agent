"""Wo der berichtigte Leser denselben Namen einer anderen Datenspalte zuordnet als der alte: Welche Spalte passt dem Namen nach besser? Nur verbrauchte Arbeiten."""
import difflib
import json
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ALT = Path(__file__).resolve().parent.parent / "validierung_rohdaten_20261222"
os.environ["SATZ_ORDNER"] = str(ALT)
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pruefen


def karte(b):
    return {b["namen"][int(v)]: (str(s), str(b["texte"].get(v, b["texte"].get(int(v), "")))) for v, s in b["spalten"].items()}


if __name__ == "__main__":
    alt = {x["pmcid"]: x for n in ("haupt", "haupt2") for x in json.loads((ALT / f"zwischenspeicher/abgleich_{n}.json").read_text(encoding="utf-8"))}
    ids = [p for p in sorted(alt) if alt[p]["stufe"] == "bestaetigt"]
    with ProcessPoolExecutor(6) as e:
        neu = {x["pmcid"]: x for x in e.map(pruefen.eine, ids, chunksize=2)}
    k = lambda t: re.sub(r"[^a-z]", "", t.lower())
    g = lambda n, s: max(difflib.SequenceMatcher(None, k(n), k(t)).ratio() for t in s)
    for p in (p for p in ids if "bestes" in neu[p]):
        a, b = karte(json.loads(json.dumps(alt[p]["bestes"]))), karte(json.loads(json.dumps(neu[p]["bestes"])))
        x = [(n, a[n], b[n]) for n in a if n in b and a[n] != b[n]]
        if x:
            print(p, neu[p]["stufe"], len(x), "von", len(b), "| Passung alt", round(sum(g(n, s) for n, s, _ in x) / len(x), 2), "neu", round(sum(g(n, s) for n, _, s in x) / len(x), 2), "|", [(n[:18], s[0][:14], t[0][:14]) for n, s, t in x[:3]])
