"""Baut fragen.csv und referenz.json aus Kandidaten, Wortlaut und Werten. `python -I bauen.py`. Laedt die 100 Volltexte von Europe PMC."""
import csv
import hashlib
import json
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER))
import fragen_wortlaut as w
import kopfpruefung
import matrix
import quelle
import waehle

ZIEL = {"K1": 75, "OF": 25}


def main():
    k = json.loads((HIER / "zwischenspeicher/kandidaten_haupt.json").read_text(encoding="utf-8"))
    werte = json.loads((HIER / "zwischenspeicher/werte_haupt.json").read_text())
    titel = json.loads((HIER / "zwischenspeicher/titel.json").read_text(encoding="utf-8"))
    ref, namen = {}, {}
    for x in (x for x in k["K1"] if "a" in x):
        p = x["pmcid"]
        if len(ref) == ZIEL["K1"]:
            break
        if p in w.VERWORFEN:
            continue
        v = werte[p]
        ref[p] = {"gruppe": "K1", "r": v["wert"], "tabelle": x["tabelle"], "zeile_spalte": [x["a"], x["b"]], "teilmass": p in w.TEILMASS, "art_nachgerechnet": v["art"], "beweis_bit": v["bit"], "daten_sha256": v["sha256"], "quelle": "aus Rohdaten nachgerechnet und gedruckt gefunden"}
        namen[p] = w.K1[p]                                          # fehlt der Wortlaut, bricht der Bau ab
    of = {x["pmcid"]: x for x in k["OF"]}
    for g, liste in (("O", w.O), ("F", w.F)):
        for p, a in liste.items():
            assert of[p]["gruppe"] == g and p not in ref, p
            ref[p] = {"gruppe": g, "r": None, "zeile_spalte": [of[p]["a"], None], "quelle": "Regel: Paar im ganzen Text nicht berichtet"}
            namen[p] = (a, of[p]["b"])
    ids = sorted(ref, key=lambda p: hashlib.sha256(("satz:" + p).encode()).hexdigest())

    def lade(p):
        d = HIER / "volltexte" / f"{p}.xml"
        if not d.exists():
            b, g = quelle.hole(quelle.EPMC + f"{p}/fullTextXML")
            if b is None:
                return p, g
            d.write_bytes(b)
        return p, ""
    with ThreadPoolExecutor(5) as e:
        fehlt = [(p, g) for p, g in e.map(lade, ids) if g]
    if fehlt:
        sys.exit(f"Volltexte fehlen: {fehlt}")
    for p in ids:
        xml = (HIER / "volltexte" / f"{p}.xml").read_text(encoding="utf-8")
        ref[p]["volltext_sha256"] = hashlib.sha256(xml.encode()).hexdigest()
        if ref[p]["gruppe"] == "K1":
            ref[p]["zugang"] = kopfpruefung.weg(xml, ref[p]["tabelle"], *ref[p]["zeile_spalte"], ref[p]["r"])
            assert ref[p]["zugang"] != "nicht gefunden", p
        else:
            neu = waehle.ohne_wert(p)
            assert neu["gruppe"] == ref[p]["gruppe"] and neu["b"] == namen[p][1], (p, neu)
    with open(HIER / "fragen.csv", "w", encoding="utf-8", newline="") as f:
        s = csv.writer(f, delimiter=";", lineterminator="\n")
        s.writerow(["pmcid", "variable_a", "variable_b", "welle"])
        s.writerows([p, *namen[p], ""] for p in ids)
    (HIER / "referenz.json").write_text(json.dumps({p: ref[p] for p in ids}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(Counter(x["gruppe"] for x in ref.values()), Counter(x.get("zugang") for x in ref.values()))
    print(Counter(titel.get(p, {}).get("zeitschrift", "?") for p in ids))
    print("Nachkommastellen:", Counter(len(x["r"].partition(".")[2]) for x in ref.values() if x["r"]), "negativ:", sum(x["r"].startswith("-") for x in ref.values() if x["r"]))


if __name__ == "__main__":
    main()
