"""Probe des berichtigten Lesers an den verbrauchten Arbeiten des ersten Satzes: Wie viele Matrizen bestaetigen die Rohdaten jetzt? Kein Modell, kein Netz."""
import json
import os
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ALT = Path(__file__).resolve().parent.parent / "validierung_rohdaten_20261222"
os.environ["SATZ_ORDNER"] = str(ALT)
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pruefen

if __name__ == "__main__":
    alt = {x["pmcid"]: x for n in ("haupt", "haupt2") for x in json.loads((ALT / f"zwischenspeicher/abgleich_{n}.json").read_text(encoding="utf-8"))}
    ids = sorted(alt)[::int(sys.argv[1]) if len(sys.argv) > 1 else 1]
    with ProcessPoolExecutor(6) as e:
        neu = {x["pmcid"]: x for x in e.map(pruefen.eine, ids, chunksize=2)}
    print(len(ids), Counter((alt[p]["stufe"], neu[p]["stufe"]) for p in ids), "Gegenproben", sum(x["gegentreffer"] for x in neu.values()), "von", sum(x["gegenproben"] for x in neu.values()))
    print("verloren:", [p for p in ids if alt[p]["stufe"] == "bestaetigt" != neu[p]["stufe"]])
    print("Namen geaendert:", [p for p in ids if alt[p]["stufe"] == neu[p]["stufe"] == "bestaetigt" and {alt[p]["bestes"]["namen"][int(v)]: s for v, s in alt[p]["bestes"]["zuordnung"].items()} != {neu[p]["bestes"]["namen"][int(v)]: s for v, s in neu[p]["bestes"]["zuordnung"].items()}])
