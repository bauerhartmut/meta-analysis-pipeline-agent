"""Wertet den Entwicklungslauf aus: Version 3 gegen Version 3 mit Skill, nach ../vergleich_v3_v2/wertung.py. Ohne Netz, ohne Modell.
`python auswerten.py [ORDNER]` liest ORDNER/antworten/ (Standard: dieser Ordner) und schreibt ORDNER/ergebnis.json. Nur beschreibend: alle 43 Studien sind gesehen."""
import csv
import json
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
HIER = Path(__file__).resolve().parent
sys.path[:0] = [str(HIER.parents[1]), str(HIER.parent / "vergleich_v3_v2")]
import wertung as w                                              # noqa: E402
from research_agent.meta.extraktion_skills import dokument       # noqa: E402


def text(ordner: Path, k: str):
    p = ordner / "antworten" / f"{k}.txt"
    return p.read_text(encoding="utf-8") if p.exists() else None


def auswerten(ordner: Path) -> dict:
    referenz = json.loads((HIER / "referenz.json").read_text(encoding="utf-8"))
    with open(HIER / "fragen.csv", encoding="utf-8", newline="") as f:
        fragen = list(csv.DictReader(f, delimiter=";"))
    faelle = {}
    for z in fragen:
        p, r = z["pmcid"], referenz[z["pmcid"]]
        d = dokument.lade((HIER / "volltexte" / f"{p}.xml").read_text(encoding="utf-8"))
        a, b = z["variable_a"], z["variable_b"]
        v3 = w.v3_fall(d, text(ordner, f"{p}_v3") or "", r["gruppe"], r["r"], a, b)
        v3s = w.v3s_fall(d, text(ordner, f"{p}_v3s") or "", text(ordner, f"{p}_v3s_rueck"), r["gruppe"], r["r"], a, b)
        vorher = w.v3s_fall(d, text(ordner, f"{p}_v3s") or "", None, r["gruppe"], r["r"], a, b)     # erste Antwort mit Skill, ohne Rueckfrage
        faelle[p] = {"gruppe": r["gruppe"], "satz": r["satz"], "offen_ok": r.get("offen_ok", False), "v2": v3, "v3": v3s, "vorher": vorher}     # urteil kennt v2/v3: hier v3 und v3s
    u = w.urteil(faelle)
    zahl = lambda arm, satz=None: dict(Counter(f[arm]["urteil"] for f in faelle.values() if satz in (None, f["satz"])))
    neben = {arm: {"fraglich_bei_K1": sum(f[arm]["zustand"] == "fraglich" for f in faelle.values() if f["gruppe"] == "K1"),
                   "offen_ok_unclear": [p for p, f in faelle.items() if f["offen_ok"] and f[arm]["zustand"] in ("enthalten", "fraglich")]} for arm in ("v2", "vorher", "v3")}
    def einigkeit(f):                                                # wie zwei unabhaengige Leser: nur gleiche Ergebnisse gelten
        x, y = f["v2"], f["v3"]
        if x["zustand"] == y["zustand"] == "gelesen":
            return "gleicher Wert" if w.gleich(x["wert"], y["wert"]) else "verschiedene Werte"
        return "beide enthalten" if x["zustand"] == y["zustand"] == "enthalten" else "nicht einig"
    einig = Counter(f"{einigkeit(f)}: {f['v3']['urteil']}" for f in faelle.values())
    unbelegt = Counter(f["v3"]["urteil"] for f in faelle.values() if f["v3"].get("zuordnung") == "unbelegt")
    return {"einigkeit_v3_und_v3s": dict(einig), "v3s_gelesen_aber_zuordnung_unbelegt": dict(unbelegt), "hinweis": "Entwicklungslauf auf 43 gesehenen Studien. Arm 'v2' in 'urteil' ist hier Version 3 ohne Skill, Arm 'v3' ist Version 3 mit Skill. Nichts davon ist ein Beleg.",
            "je_arm": {"v3": zahl("v2"), "v3s_vor_rueckfrage": zahl("vorher"), "v3s": zahl("v3")},
            "nebenbei": {"v3": neben["v2"], "v3s_vor_rueckfrage": neben["vorher"], "v3s": neben["v3"]},
            "je_satz": {s: {"v3": zahl("v2", s), "v3s": zahl("v3", s)} for s in ("smartphone", "offen_20261221")},
            "rueckfragen": {"gestellt": sum(f["v3"].get("runde") == 2 for f in faelle.values()),
                            "danach": dict(Counter(f"{f['gruppe']}: {f['v3']['urteil']}" for f in faelle.values() if f["v3"].get("runde") == 2))},
            "urteil": u,
            "faelle": {p: {"gruppe": f["gruppe"], "v3": {k: f["v2"][k] for k in ("zustand", "urteil")}, "v3s_vor": {k: f["vorher"][k] for k in ("zustand", "urteil")},
                        "v3s": {k: f["v3"].get(k) for k in ("zustand", "urteil", "runde")}} for p, f in faelle.items()},
            "fehlerkatalog": {p: {"v3": faelle[p]["v2"]["urteil"], "v3s": faelle[p]["v3"]["urteil"]} for p in ("PMC8008141", "PMC8961269", "PMC7455172", "PMC9243527") if p in faelle}}


if __name__ == "__main__":
    ordner = Path(sys.argv[1]).resolve() if sys.argv[1:] else HIER
    e = auswerten(ordner)
    (ordner / "ergebnis.json").write_text(json.dumps(e, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({k: e[k] for k in ("je_arm", "rueckfragen", "nebenbei", "einigkeit_v3_und_v3s", "v3s_gelesen_aber_zuordnung_unbelegt")}, ensure_ascii=False))
