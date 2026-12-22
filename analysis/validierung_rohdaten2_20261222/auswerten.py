"""Auswertung nach PLAN.md, geschrieben vor dem Lauf. `python auswerten.py [ORDNER]`. Ohne Netz, ohne Modell. Schreibt ergebnis.json (lokal) nur fuer diesen Satz; ein anderer ORDNER dient der Probe."""
import csv
import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
HIER = Path(__file__).resolve().parent
sys.path[:0] = [str(HIER.parents[1]), str(HIER.parent / "vergleich_v3_v2")]
import wertung as w
from research_agent.meta.extraktion_skills import dokument


def modul(name, datei):
    s = importlib.util.spec_from_file_location(name, datei)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


grenzen = modul("grenzen", HIER.parent / "validierung_rohdaten_20261222" / "auswerten.py")
nachspielen = modul("nachspielen2", HIER.parent / "entwicklung_v3s2_20261222" / "nachspielen.py")


def zusammen(faelle, arm):
    x = [(f["gruppe"], f[arm]) for f in faelle]
    gelesen = [y for _, y in x if y["zustand"] == "gelesen"]
    falsch = sum(y["urteil"] == w.FALSCH for y in gelesen)
    r = lambda t: sum(f[arm]["urteil"] == w.RICHTIG for f in t)
    k1, teil = [f for f in faelle if f["gruppe"] == "K1"], [f for f in faelle if f["teilmass"]]
    return {"ausgegeben": len(gelesen), "falsch": falsch, "obergrenze_95": round(grenzen.obergrenze(falsch, len(gelesen), .05), 4),
            "gefunden_K1": f"{r(k1)} von {len(k1)}", "bereich_95": grenzen.bereich(r(k1), len(k1)) if k1 else None,
            "Gesamtwerte": f"{r(k1) - r(teil)} von {len(k1) - len(teil)}", "Teilmass": f"{r(teil)} von {len(teil)}",
            **{f"enthalten_{g}": f"{r([f for f in faelle if f['gruppe'] == g])} von {sum(f['gruppe'] == g for f in faelle)}" for g in "OF"},
            "richtig_gesamt": r(faelle), "zustaende_K1": dict(Counter(y["zustand"] for g, y in x if g == "K1")), "zustaende_OF": dict(Counter(y["zustand"] for g, y in x if g != "K1"))}


def main(ordner=HIER):
    ref = json.loads((ordner / "referenz.json").read_text(encoding="utf-8"))
    text = lambda k: p.read_text(encoding="utf-8") if (p := ordner / "antworten" / f"{k}.txt").exists() else None
    alt = nachspielen.alte_fassung()
    faelle = {}
    with open(ordner / "fragen.csv", encoding="utf-8", newline="") as f:
        fragen = list(csv.DictReader(f, delimiter=";"))
    for z in fragen:
        p, a, b = z["pmcid"], z["variable_a"], z["variable_b"]
        x, g, r = ref[p], ref[p]["gruppe"], ref[p]["r"]
        d = dokument.lade((ordner / "volltexte" / f"{p}.xml").read_text(encoding="utf-8"))
        eins = text(f"{p}_v3s") or ""
        faelle[p] = {"gruppe": g, "teilmass": x.get("teilmass", False), "plos_one": x.get("plos_one"), "referenz": r, "a": a, "b": b,
                     "alter_code": w._urteile(alt.lies(d, eins, a, b), g, r) if eins else {"zustand": "technisch", "wert": None, "urteil": w.NICHT},
                     "erste": w.v3s_fall(d, eins, None, g, r, a, b), "v3s": w.v3s_fall(d, eins, text(f"{p}_v3s_rueck"), g, r, a, b)}
    alle = list(faelle.values())
    aus = {"antworten_da": sum(text(f"{p}_v3s") is not None for p in faelle), "fragen": len(faelle), "HAUPT": zusammen(alle, "v3s"),
           "nur_plos_one": zusammen([f for f in alle if f["plos_one"]], "v3s"), "andere_zeitschriften": zusammen([f for f in alle if f["plos_one"] is False], "v3s"),
           "erste_antwort_neuer_code": zusammen(alle, "erste"), "erste_antwort_alter_code": zusammen(alle, "alter_code")}
    n, m = (sum(f[x]["urteil"] == w.RICHTIG != f[y]["urteil"] for f in alle) for x, y in (("erste", "alter_code"), ("alter_code", "erste")))
    aus["codevergleich"] = {"nur_neu_richtig": n, "nur_alt_richtig": m, "p": round(w.mcnemar(n, m), 4)}
    aus["rueckfragen"] = dict(Counter(f"{f['erste']['urteil']} -> {f['v3s']['urteil']}" for f in alle if f["v3s"].get("runde") == 2))
    if ordner == HIER:
        (HIER / "ergebnis.json").write_text(json.dumps({**aus, "faelle": faelle}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(aus, ensure_ascii=False, indent=1))
    for p, f in faelle.items():
        if f["v3s"]["urteil"] != w.RICHTIG:
            print(p, f["gruppe"], f["referenz"], "|", f["a"][:45], "x", f["b"][:45], "|", f["v3s"]["zustand"], f["v3s"]["wert"] or "", f["v3s"]["urteil"])


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HIER)
