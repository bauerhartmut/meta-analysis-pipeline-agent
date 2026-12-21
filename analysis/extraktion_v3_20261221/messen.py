"""Rundlauf und gespeicherte Antworten nach ENTWURF.md. Ohne Modell, ohne Netz. Schreibt messung.json (keine Tabelleninhalte)."""
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
HIER = Path(__file__).resolve().parent
sys.path[:0] = [str(HIER.parents[1]), str(HIER.parent / "skill_benchmark_20261220")]
from gold import GOLD
from lauf import doku, lies_json
from research_agent.meta.extraktion_skills import pruefung as v1
from research_agent.meta.extraktion_skills.v2 import pruefung as v2
from research_agent.meta.extraktion_skills.v3 import ablesen, auswertung


def rundlauf(t):
    """Beschriftungen kommen aus dem Leser der Version 2, nicht aus dem neuen Code. Jede Zelle mit Dezimalzahl zaehlt, auch p-Werte."""
    aus, falsch, gruende = Counter(), [], Counter()
    for z in t.datenzeilen():
        for s in range(1, len(t.gitter[z - 1]) + 1):
            if not re.fullmatch(r"[-−–]?\s?[01]?\.\d+\W*[a-e]?", t.zelle(z, s) or ""):
                continue
            zeile, (spalte, _) = v2.zeilenname(t, z), v2.spaltenname(t, s)
            if not zeile or not spalte or t.zelle(z, s) in zeile:
                aus["ohne Beschriftung"] += 1
                continue
            # eine blosse, nicht aufloesbare Spaltennummer bleibt so stehen: der Ableser muss sich dann enthalten
            for name, x, y in (("gerade", " ".join(zeile), " ".join(spalte)), ("vertauscht", " ".join(spalte), " ".join(zeile)), ("kurz", zeile[-1], spalte[-1])):
                e = ablesen.lies_tabelle(t, x, y)
                gut = (z, s) in e.zellen
                aus[f"{name}: {'enthalten' if e.zustand != 'gelesen' else 'richtig' if gut else 'FALSCH'}"] += 1
                if e.zustand == "gelesen" and not gut:
                    falsch.append([t.kennung, z, s, name, e.zellen])
                if e.zustand != "gelesen" and name == "gerade":
                    gruende[e.grund.split(":")[0]] += 1
    return aus, falsch, gruende


def paare(t):
    """Jedes Paar von Zeilennamen. In voll gedruckten Matrizen muessen dabei beide Haelften uebereinstimmen."""
    namen, aus = list(dict.fromkeys(n[0] for z in t.datenzeilen() if (n := v2.zeilenname(t, z)))), Counter()
    for i, x in enumerate(namen):
        for y in namen[i + 1:]:
            e = ablesen.lies_tabelle(t, x, y)
            aus["beide Hälften gleich" if len(e.zellen) == 2 and e.zustand == "gelesen" else "eine Hälfte" if e.zustand == "gelesen" else e.grund.split(":")[0]] += 1
    return aus


def alte_antwort(p, d, g):
    k = lies_json((HIER.parent / f"skill_benchmark_20261220/roh/{p}_skill.txt").read_text(encoding="utf-8"))
    k = (k or {}).get("correlation") or {}
    ort = k.get("location") or {}
    ort = ort if isinstance(ort, dict) else {}
    if ort.get("table"):
        labels = [ort.get("row_label"), ort.get("column_label")]
        t = d.tabellen.get(ort["table"])
        for i, x in enumerate(labels):              # die neue Anweisung verlangt den Namen neben der Nummer
            if t and re.fullmatch(r"\(?\d{1,2}\)?\.?", str(x or "").strip()):
                treffer = [n for z in t.datenzeilen() if (n := v2.zeilenname(t, z)) and re.match(rf"{re.sub(r'[^0-9]', '', x)}\b", n[0])]
                name = ablesen.spalten(t)[0].get(ort.get("column"), []) if i else []
                labels[i] = treffer[0][0] if len(treffer) == 1 else name[1] if len(name) > 1 else x
        neu = {"table": ort["table"], "label_a": labels[0], "label_b": labels[1], "other_labels": []}
    elif ort.get("paragraph"):
        neu = {"paragraph": ort["paragraph"], "quote": ort.get("quote"), "coefficient": k.get("coefficient")}
    else:
        neu = None
    e = auswertung.lies(d, json.dumps({"correlation": {"status": k.get("status"), "location": neu, "reason": k.get("reason")}}), g["a"], g["b"])
    soll = v1.koeffizient(g["r"]) if g["r"] else None
    urteil = ("richtig" if v1.koeffizient(e["wert"]) == soll else "FALSCH") if e["wert"] else e["zustand"]
    return {"weg": "Tabelle" if ort.get("table") else "Text" if ort.get("paragraph") else "keiner", "wert_gedruckt": bool(g["r"]), "urteil": urteil, "grund": e["grund"], "kandidaten": len(e["kandidaten"])}


if __name__ == "__main__":
    summe, tabellen, falsch, gruende, faelle = Counter(), Counter(), [], Counter(), {}
    je_tabelle = {}
    for p, g in GOLD.items():
        d = doku(p)
        for t in d.tabellen.values():
            korr = ablesen.ist_korrelationstabelle(t)
            tabellen["Korrelation" if korr else "andere"] += 1
            c, f, gr = rundlauf(t)
            falsch += [[p, *x] for x in f]
            summe.update({f"{'Korrelation' if korr else 'andere'} / {k}": n for k, n in c.items()})
            if korr:
                je_tabelle[f"{p} {t.kennung}"] = dict(paare(t))
                gruende.update(gr)
        faelle[p] = alte_antwort(p, d, g)
    ergebnis = {"tabellen": dict(tabellen), "zellen": dict(sorted(summe.items())), "falsche_zellen": falsch, "enthaltungsgruende": dict(gruende.most_common()),
                "namenspaare": je_tabelle, "alte_antworten": dict(Counter(f"{f['weg']}: {f['urteil']}" for f in faelle.values())), "faelle": faelle}
    (HIER / (sys.argv[1] if len(sys.argv) > 1 else "messung.json")).write_text(json.dumps(ergebnis, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(json.dumps({k: v for k, v in ergebnis.items() if k != "faelle"}, ensure_ascii=False, indent=1))
    for p, f in faelle.items():
        print(p, f)
