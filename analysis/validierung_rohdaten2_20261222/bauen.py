"""Baut fragen.csv und referenz.json aus Kandidaten, Wortlaut und Werten. `python bauen.py`. Laedt die Volltexte von Europe PMC."""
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

ZIEL = 110
VON_HAND = {"PMC10032508"}                                       # Zelle am Original angesehen, Werte verdeckt; Nummern fehlen in der Tabelle ("[]")


def main():
    k = json.loads((HIER / "zwischenspeicher/kandidaten.json").read_text(encoding="utf-8"))
    werte = json.loads((HIER / "zwischenspeicher/werte.json").read_text())
    titel = json.loads((HIER / "zwischenspeicher/titel.json").read_text(encoding="utf-8"))
    ref, namen = {}, {}
    ist_one = lambda p: titel.get(p, {}).get("zeitschrift", "").lower() == "plos one"
    brauchbar = [x for x in k["K1"] if "a" in x and x["pmcid"] not in w.VERWORFEN]
    one, andere = ([x for x in brauchbar if ist_one(x["pmcid"]) == b] for b in (True, False))
    andere = andere[:ZIEL]
    one = one[:ZIEL - len(andere)]                                 # andere Zeitschriften zuerst; ueber 66 nur, wenn sie nicht reichen
    for x in andere + one:
        p = x["pmcid"]
        v = werte[p]
        ref[p] = {"gruppe": "K1", "r": v["wert"], "tabelle": x["tabelle"], "zeile_spalte": [x["a"], x["b"]], "teilmass": p in w.TEILMASS, "plos_one": ist_one(p), "art_nachgerechnet": v["art"], "beweis_bit": v["bit"], "daten_sha256": v["sha256"], "quelle": "aus Rohdaten nachgerechnet und gedruckt gefunden"}
        namen[p] = w.K1[p]                                          # fehlt der Wortlaut, bricht der Bau ab
    of = {x["pmcid"]: x for x in k["OF"]}
    for g, liste in (("O", w.O), ("F", w.F)):
        for p, a in liste.items():
            assert of[p]["gruppe"] == g and p not in ref, p
            ref[p] = {"gruppe": g, "r": None, "plos_one": ist_one(p), "zeile_spalte": [of[p]["a"], None], "quelle": "Regel: Paar im ganzen Text nicht berichtet"}
            namen[p] = (a, of[p]["b"])
    ids = sorted(ref, key=lambda p: hashlib.sha256(("satz2:frage:" + p).encode()).hexdigest())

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
            if p in VON_HAND and ref[p]["zugang"] == "nicht gefunden":
                ref[p]["zugang"] = "von Hand"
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
