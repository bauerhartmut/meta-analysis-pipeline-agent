"""Ein Auswahllauf ueber alle geladenen Arbeiten mit gruppen.py. Ausgegeben werden Zaehlungen, nie Werte. Ohne Modell, ohne Netz."""
import csv
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.dont_write_bytecode = True
HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER))
import datensaetze as ds
import holen
from gruppen import begrenze, ordne, regeln, urteil

VORRANG = {"K1": 0, "K2": 1, "O": 2, "F": 3}


def beste(faelle: list) -> dict:
    """Je Arbeit eine Frage: K1 vor K2 vor O vor F, dann die kleinste SHA-256 der Kennung."""
    return min(faelle, key=lambda f: (VORRANG[f["gruppe"]], regeln.rang(f)))


def stelle_zusammen(je: dict, probe: dict):
    """(alle geeigneten, Satz, Urteil). Besteht K2 die Gegenprobe nicht, faellt es vor Vorrang und Hoechstzahlen weg und verdraengt nichts."""
    k2_gilt = urteil([], tuple(probe["k1"]), tuple(probe["k2"]))["k2_gilt"]
    offen = [[f for f in faelle if k2_gilt or f["gruppe"] != "K2"] for faelle in je.values()]
    alle = [beste(f) for f in offen if f]
    satz = sorted(begrenze(alle), key=lambda f: f["pmcid"])
    return alle, satz, urteil(satz, tuple(probe["k1"]), tuple(probe["k2"]))


def main():
    stand = json.loads((HIER / "volltexte.json").read_text(encoding="utf-8"))
    alt, dabei = holen.genutzt(), holen.zugelassen(holen.liste())
    je, probe, liste = defaultdict(list), {"k1": [0, 0], "k2": [0, 0]}, []
    zeilen = {n: {hashlib.sha256(k.encode()).hexdigest()[:16]: v for k, v in ds.zeilen(n, s).items()} for n, s in ds.SAETZE.items()}
    for z in holen.liste():
        p, s, gruppe, grund = z["pmcid"], ds.SAETZE[z["datensatz"]], "", z["grund"]
        if grund:
            pass
        elif z["frei_lizenziert"] != "Y":
            grund = "nicht frei lizenziert"
        elif s["meta"] not in dabei:
            grund = "Metaanalyse mit weniger als 3 frei lizenzierten Arbeiten"
        elif p in alt or stand["stand"][p] != "geladen":
            grund = "schon früher verwendet" if p in alt else stand["stand"][p]
        else:
            b = (HIER / "volltexte" / f"{p}.xml").read_bytes()
            assert hashlib.sha256(b).hexdigest() == stand["sha256"][p], p
            xml = b.decode("utf-8")
            if "<body" not in xml:
                grund = "kein Volltext"
            else:
                e = ordne(regeln.dokument.lade(xml), xml, p, zeilen[z["datensatz"]][z["schluessel"]], s["muster"], s["teil"])
                for k in ("k1", "k2"):
                    probe[k] = [x + y for x, y in zip(probe[k], e["probe_" + k])]
                gruppe, grund = e["gruppe"], e["grund"]
                if gruppe:
                    je[p].append({"pmcid": p, "datensatz": s["meta"], "gruppe": gruppe, "effect_id": e["effect_id"], "variable_a": s["a"], "variable_b": e["mass"], "stellen": " | ".join(regeln.basis.ort_text(o) for o in e["stellen"])})
        liste.append({**z, "gruppe": gruppe, "grund": grund})
    alle, satz, u = stelle_zusammen(je, probe)
    aus = {"geeignet_vor_hoechstzahlen": dict(Counter(f["gruppe"] for f in alle)), "je_metaanalyse": {m: dict(Counter(f["gruppe"] for f in alle if f["datensatz"] == m)) for m in sorted({f["datensatz"] for f in alle})},
           "gegenprobe": probe, "gruende": dict(Counter(z["grund"] for z in liste if z["grund"]).most_common()), **u}
    ds.suche.schreib("auswahl.json", aus)
    for name, zz in (("studienliste.csv", liste), ("satz.csv", satz)):
        if zz:
            with open(HIER / name, "w", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(f, list(zz[0]), delimiter=";", lineterminator="\n")
                w.writeheader()
                w.writerows(zz)
    print(json.dumps(aus, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
