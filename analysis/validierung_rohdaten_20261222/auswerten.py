"""Auswertung nach PLAN.md, geschrieben vor dem Lauf. `python auswerten.py`. Ohne Netz, ohne Modell. Schreibt ergebnis.json (lokal) und druckt Zahlen."""
import csv
import json
import math
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
HIER = Path(__file__).resolve().parent
sys.path[:0] = [str(HIER.parents[1]), str(HIER.parent / "vergleich_v3_v2")]
import wertung as w
from research_agent.meta.extraktion_skills import dokument


def binom_cdf(k, n, p):
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))


def obergrenze(k, n, alpha):
    """Exakte obere Grenze (Clopper-Pearson), einseitig zum Niveau alpha."""
    if not n or k >= n:
        return 1.0
    a, b = k / n, 1.0
    for _ in range(60):
        m = (a + b) / 2
        a, b = (m, b) if binom_cdf(k, n, m) > alpha else (a, m)
    return b


def bereich(k, n):
    return round(1 - obergrenze(n - k, n, .025), 3), round(obergrenze(k, n, .025), 3)


def main():
    ref = json.loads((HIER / "referenz.json").read_text(encoding="utf-8"))
    text = lambda k: p.read_text(encoding="utf-8") if (p := HIER / "antworten" / f"{k}.txt").exists() else None
    faelle = {}
    with open(HIER / "fragen.csv", encoding="utf-8", newline="") as f:
        fragen = list(csv.DictReader(f, delimiter=";"))
    for z in fragen:
        p, a, b = z["pmcid"], z["variable_a"], z["variable_b"]
        g, r = ref[p]["gruppe"], ref[p]["r"]
        d = dokument.lade((HIER / "volltexte" / f"{p}.xml").read_text(encoding="utf-8"))
        faelle[p] = {"gruppe": g, "teilmass": ref[p].get("teilmass", False), "referenz": r, "a": a, "b": b, "v3": w.v3_fall(d, text(f"{p}_v3") or "", g, r, a, b),
                     "vorher": w.v3s_fall(d, text(f"{p}_v3s") or "", None, g, r, a, b), "v3s": w.v3s_fall(d, text(f"{p}_v3s") or "", text(f"{p}_v3s_rueck"), g, r, a, b)}
    aus = {}
    for arm in ("v3", "vorher", "v3s"):
        x = [(f["gruppe"], f[arm]) for f in faelle.values()]
        gelesen = [y for _, y in x if y["zustand"] == "gelesen"]
        falsch = sum(y["urteil"] == w.FALSCH for y in gelesen)
        k = sum(g == "K1" and y["urteil"] == w.RICHTIG for g, y in x)
        n = sum(g == "K1" for g, _ in x)
        aus[arm] = {"ausgegeben": len(gelesen), "falsch": falsch, "falsch_K1": sum(g == "K1" and y["urteil"] == w.FALSCH for g, y in x), "obergrenze_95": round(obergrenze(falsch, len(gelesen), .05), 3),
                    "gefunden_K1": f"{k} von {n}", "bereich_95": bereich(k, n),
                    "gefunden_nach_art": {n2: f"{sum(f[arm]['urteil'] == w.RICHTIG for f in t)} von {len(t)}" for n2, t in (("Gesamtwerte", [f for f in faelle.values() if f["gruppe"] == "K1" and not f["teilmass"]]), ("Teilmass", [f for f in faelle.values() if f["teilmass"]]))}, "enthalten_O": sum(g == "O" and y["urteil"] == w.RICHTIG for g, y in x), "enthalten_F": sum(g == "F" and y["urteil"] == w.RICHTIG for g, y in x),
                    "richtig_gesamt": sum(y["urteil"] == w.RICHTIG for _, y in x), "zustaende_K1": dict(Counter(y["zustand"] for g, y in x if g == "K1")), "zustaende_OF": dict(Counter(y["zustand"] for g, y in x if g != "K1"))}
    besser = sum(f["v3s"]["urteil"] == w.RICHTIG != f["v3"]["urteil"] for f in faelle.values())
    schlechter = sum(f["v3"]["urteil"] == w.RICHTIG != f["v3s"]["urteil"] for f in faelle.values())
    aus["vergleich"] = {"nur_v3s_richtig": besser, "nur_v3_richtig": schlechter, "p": round(w.mcnemar(besser, schlechter), 4)}
    aus["rueckfragen"] = dict(Counter(f"{f['vorher']['urteil']} -> {f['v3s']['urteil']}" for f in faelle.values() if f["v3s"].get("runde") == 2))
    (HIER / "ergebnis.json").write_text(json.dumps({**aus, "faelle": faelle}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(aus, ensure_ascii=False, indent=1))
    for p, f in faelle.items():
        if any(f[a]["urteil"] != w.RICHTIG for a in ("v3", "v3s")):
            print(p, f["gruppe"], f["referenz"], "|", f["a"][:40], "x", f["b"][:40], "|", *(f"{a}: {f[a]['zustand']} {f[a]['wert'] or ''} {f[a]['urteil']};" for a in ("v3", "v3s")))


if __name__ == "__main__":
    main()
