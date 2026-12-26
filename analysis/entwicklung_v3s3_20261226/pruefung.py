"""Dritte Fassung von v3s gegen die eingefrorene zweite (d973047). Kein Modell, kein Netz. Regeln in PLAN.md.
Aufruf: python pruefung.py nachspielen | bestaetigt | griffe | fremd | breit [Anteil 0..1]. Schreibt je pruefung_<name>.json. Die 18 ungesehenen Faelle sind ausgeschlossen."""
import csv
import importlib
import importlib.util
import json
import random
import re
import subprocess
import sys
import tempfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations
from pathlib import Path

sys.dont_write_bytecode = True
HIER = Path(__file__).resolve().parent
ANALYSE, WURZEL = HIER.parent, HIER.parents[1]
sys.path[:0] = [str(WURZEL), str(ANALYSE / "vergleich_v3_v2")]
S0, S1, S2 = ("entwicklung_v3s_20261222", "validierung_rohdaten_20261222", "validierung_rohdaten2_20261222")
PAKET, ALT = "research_agent/meta/extraktion_skills/v3s", "d973047"
ARBEITER = 10


def modul(name, datei):
    s = importlib.util.spec_from_file_location(name, datei)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def alter_ordner():
    o = Path(tempfile.gettempdir()) / f"v3s_{ALT}"
    (o / "v3s_alt2").mkdir(parents=True, exist_ok=True)
    for n in ("__init__.py", "lader.py", "zuordnung.py", "aufbau.py", "finden.md"):
        (o / "v3s_alt2" / n).write_bytes(subprocess.run(["git", "show", f"{ALT}:{PAKET}/{n}"], capture_output=True, check=True, cwd=WURZEL).stdout)
    return str(o)


def beide(ordner):
    """(alt, neu), je mit .lader und .aufbau."""
    import research_agent.meta.extraktion_skills as p
    if ordner not in p.__path__:
        p.__path__.append(ordner)
    basis = "research_agent.meta.extraktion_skills."
    return [{n: importlib.import_module(f"{basis}{v}.{n}") for n in ("lader", "aufbau", "zuordnung")} for v in ("v3s_alt2", "v3s")]


def ungesehen():
    w2 = modul("wortlaut2", ANALYSE / S2 / "fragen_wortlaut.py")
    with open(ANALYSE / S2 / "fragen.csv", encoding="utf-8", newline="") as f:
        benutzt = {z["pmcid"] for z in csv.DictReader(f, delimiter=";")}
    alle = {p for n, x in vars(w2).items() if isinstance(x, dict) and not n.startswith("_") for p in x if str(p).startswith("PMC")}
    return (alle - benutzt) | {"PMC8341574", "PMC13102236", "PMC5744960", "PMC6197659", "PMC4370856"}


def fragen(*saetze):
    from research_agent.meta.extraktion_skills import dokument
    for s in saetze:
        o = ANALYSE / s
        ref = json.loads((o / "referenz.json").read_text(encoding="utf-8"))
        with open(o / "fragen.csv", encoding="utf-8", newline="") as f:
            for z in csv.DictReader(f, delimiter=";"):
                p = z["pmcid"]
                yield s, p, ref[p], dokument.lade((o / "volltexte" / f"{p}.xml").read_text(encoding="utf-8")), z["variable_a"], z["variable_b"]


def antwort(s, p):
    return next((d.read_text(encoding="utf-8") for d in (ANALYSE / s / "antworten" / f"{p}_v3s.txt", ANALYSE / s / "antworten" / f"{p}.txt") if d.exists()), "")


def schreibe(name, aus):
    (HIER / f"pruefung_{name}.json").write_text(json.dumps(aus, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(aus["zahl"], ensure_ascii=False, indent=1))
    for k, v in aus.items():
        if isinstance(v, list):
            print(k, len(v))
            for x in v[:45]:
                print("  ", x)


def nachspielen():
    import wertung as w
    from research_agent.meta.extraktion_skills import dokument
    alt, neu = beide(alter_ordner())
    als_v3 = modul("spiel1", ANALYSE / S0 / "nachspielen.py").als_v3
    zahl, geaendert = {}, []
    for s, p, r, d, a, b in fragen(S0, S1, S2):
        texte = {t.stem[len(p) + 1:] or "v3s": t for t in (ANALYSE / s / "antworten").glob(f"{p}*.txt") if t.stem == p or t.stem.startswith(p + "_")}
        if s == S0:
            texte["probelauf"] = ANALYSE / f"probelauf_v3_20261222/antworten/{p}.txt"
            texte.update({f"offene_meta_{x}": ANALYSE / f"validierung_offene_meta_20261221/antworten/{p}_{x}.txt" for x in ("v2", "neutral")})
        for arm, datei in texte.items():
            if not datei.exists() or not (text := datei.read_text(encoding="utf-8")):
                continue
            text = als_v3(d, text) if arm.startswith("offene_meta") else text
            ea, en = (v["lader"].lies(d, text, a, b) for v in (alt, neu))
            x, y = w._urteile(ea, r["gruppe"], r["r"]), w._urteile(en, r["gruppe"], r["r"])
            for n, u in (("alt", x), ("neu", y)):
                zahl.setdefault(f"{s} / {arm}", {}).setdefault(n, Counter())[u["urteil"]] += 1
            if (x["zustand"], x["wert"]) != (y["zustand"], y["wert"]):
                geaendert.append([s[:23], arm, p, r["gruppe"], r["r"], x["zustand"], x["wert"], x["urteil"], "->", y["zustand"], y["wert"], y["urteil"], en["grund"][:90]])
    schreibe("nachspielen", {"zahl": zahl, "neu_falsch": [x for x in geaendert if x[11] == w.FALSCH and x[7] != w.FALSCH],
                             "verloren": [x for x in geaendert if x[7] == w.RICHTIG and x[11] != w.RICHTIG], "geaendert": geaendert})


def _bestaetigt(ordner, s, p, tabelle, nr, belegt):
    from research_agent.meta.extraktion_skills import dokument
    from research_agent.meta.extraktion_skills.v2.pruefung import koeffizient
    from research_agent.meta.extraktion_skills.v3 import ablesen
    alt, neu = beide(ordner)
    matrix = modul("matrix_" + s, ANALYSE / s / "matrix.py")
    pfad = next((q for q in (ANALYSE / s / "zwischenspeicher/ncbi" / f"{p}.xml", ANALYSE / s / "volltexte" / f"{p}.xml") if q.exists()), None)
    if pfad is None:
        return Counter({"kein Volltext": 1}), []
    xml = pfad.read_text(encoding="utf-8")
    alle = matrix.matrizen(xml)
    if nr >= len(alle):
        return Counter({"Matrix nicht wiedergefunden": 1}), []
    m, d = alle[nr], dokument.lade(xml)
    beschriftung = re.match(r"(?i)\s*(table\s*\S+?)[.:\s]", m["titel"] + " ")
    kandidaten = [t for t in d.tabellen.values() if beschriftung and dokument.normal(t.label) == dokument.normal(beschriftung[1])]
    if len(kandidaten) != 1:
        return Counter({"Tabelle nicht zugeordnet": 1}), []
    t = kandidaten[0]
    kurz = neu["aufbau"].ohne_intervalle(t)
    wege = {"Version 3": t, "alt": alt["aufbau"].benenne(t), "neu": neu["aufbau"].benenne(kurz)}
    z, ab = Counter({"Tabellen": 1, **{f"Tabellen mit Beweis {n}": int(wege[n] is not None) for n in ("alt", "neu")}}), []
    for i, j in combinations(sorted(belegt), 2):
        q = (max(i, j), min(i, j))
        if q not in m["zellen"] or q in m["zweierlei"] or m["namen"][i] == m["namen"][j]:
            continue
        soll, urteil = m["zellen"][q][0], {}
        for weg, tab in wege.items():
            if tab is None:
                continue
            e = ablesen.lies_tabelle(tab, m["namen"][i], m["namen"][j])
            u = e.zustand if e.zustand != ablesen.GELESEN else "richtig" if abs(float(koeffizient(e.wert)) - soll) < 1e-9 else "FALSCH"
            urteil[weg] = u
            z[f"{weg}: {u}"] += 1
            if u == "FALSCH":
                ab.append([p, t.kennung, weg, m["namen"][i], m["namen"][j], soll, e.wert, e.zellen])
        z["alt richtig, neu nicht"] += urteil.get("alt") == "richtig" != urteil.get("neu")
        z["neu offen, alt ohne Beweis"] += urteil.get("neu") == "offen" and "alt" not in urteil
        if urteil.get("alt") == "richtig" != urteil.get("neu"):
            ab.append([p, t.kennung, "VERLOREN", m["namen"][i], m["namen"][j], soll])
    return z, ab


def bestaetigt():
    auf, weg, gesehen = [], ungesehen(), set()
    for s, namen in ((S1, ("pilot", "haupt", "haupt2")), (S2, ("andere", "one", "one2", "dritt", "dritt2", "dritt3"))):
        for n in namen:
            for x in json.loads((ANALYSE / s / f"zwischenspeicher/abgleich_{n}.json").read_text(encoding="utf-8")):
                if x["stufe"] == "bestaetigt" and x["pmcid"] not in weg | gesehen:
                    gesehen.add(x["pmcid"])
                    b = x["bestes"]
                    auf.append((s, x["pmcid"], b["tabelle"], int(b["matrix"]), [int(k) for k in b["zuordnung"]]))
    zahl, ab, o = Counter({"Arbeiten": len(auf)}), [], alter_ordner()
    with ProcessPoolExecutor(4) as pool:
        for z, a in pool.map(_bestaetigt, [o] * len(auf), *zip(*auf), chunksize=4):
            zahl += z
            ab += a
    schreibe("bestaetigt", {"zahl": dict(sorted(zahl.items())), "falsch": ab})


def verteilt(aufgabe, teile=8):
    """Dieselben Faelle auf mehrere Prozesse; jeder nimmt jeden `teile`-ten."""
    o, zahl, liste = alter_ordner(), Counter(), []
    with ProcessPoolExecutor(teile) as pool:
        for z, x in pool.map(aufgabe, [o] * teile, range(teile), [teile] * teile):
            zahl += z
            liste += x
    return dict(sorted(zahl.items())), sorted(liste, key=str, reverse=True)


def _griffe(ordner, teil, teile):
    alt, neu = beide(ordner)
    z, durch = Counter(), []
    for s, p, r, d, a, b in list(fragen(S1, S2))[teil::teile]:
        x = neu["lader"].v2.lies(antwort(s, p)) if r["gruppe"] == "K1" else None
        o = ((x or {}).get("correlation") or {}).get("location")
        if not o or not o.get("table") or neu["lader"].lies(d, json.dumps(x), a, b)["zustand"] != "gelesen":
            continue
        vorher = alt["lader"].lies(d, json.dumps(x), a, b)["zustand"] == "gelesen"
        normal = neu["lader"].zuordnung.normal
        zeilen = [" ".join(m) for m in neu["aufbau"]._zeilen(d.tabellen[o["table"]]).values()]
        for seite, var in (("label_a", a), ("label_b", b)):
            echt = o[seite]
            for m in zeilen:
                if echt is None or normal(m) in (normal(o["label_a"] or ""), normal(o["label_b"] or "")):
                    continue
                o[seite] = m
                ra, rn = (v["lader"].lies(d, json.dumps(x), a, b) for v in (alt, neu))
                art = "vorher lesbar" if vorher else "erst jetzt lesbar"
                z[f"{s[:23]} / {art} / alt {'liest' if ra['zustand'] == 'gelesen' else 'stoppt'} / neu {'liest' if rn['zustand'] == 'gelesen' else 'stoppt'}"] += 1
                if rn["zustand"] == "gelesen" and ra["zustand"] != "gelesen":
                    durch.append([art, p, var, echt, m, rn["zuordnung"], ra["grund"][:110]])
            o[seite] = echt
    return z, durch


def griffe():
    zahl, durch = verteilt(_griffe)
    schreibe("griffe", {"zahl": zahl, "neu_durchgelassen": durch})


def _fremd(ordner, teil, teile):
    """Eine gefragte Variable stammt aus einer anderen Arbeit; die Beschriftungen bleiben. Richtig waere immer: kein Wert."""
    import wertung as w
    alt, neu = beide(ordner)
    faelle = [f for f in fragen(S1, S2) if f[2]["gruppe"] == "K1"]
    andere = [v for f in faelle for v in f[4:6]]
    zo, z, echt = neu["zuordnung"], Counter(), []

    def halb(d, v):
        f = [x for x in zo._fassungen(v, d) if x]
        da = {y[:6] for y in zo.normal(" ".join([d.titel, d.text, *(c for t in d.tabellen.values() for r in t.gitter for c in r)])).split()}
        return bool(f) and max(len(x & da) / len(x) for x in f) < .5
    for i, (s, p, r, d, a, b) in list(enumerate(faelle))[teil::teile]:
        text = antwort(s, p)
        e = neu["lader"].lies(d, text, a, b)
        if w._urteile(e, "K1", r["r"])["urteil"] != w.RICHTIG:
            continue
        z["echte Fragen gelesen"] += 1
        if e["zuordnung"] == "unbelegt":
            z["echte Fragen unbelegt"] += 1
            if halb(d, a) or halb(d, b):
                z["echte Fragen, schaerfere Form stoppt"] += 1
                echt.append([p, a, b])
        for v in random.Random(i).sample(andere, 12):
            if v in (a, b):
                continue
            for x, y in ((v, b), (a, v)):
                ea, en = (k["lader"].lies(d, text, x, y) for k in (alt, neu))
                z["fremde Fragen"] += 1
                z["fremde Fragen, alt liest"] += ea["zustand"] == "gelesen"
                z["fremde Fragen, neu liest"] += en["zustand"] == "gelesen"
                z["fremde Fragen, schaerfere Form liest"] += en["zustand"] == "gelesen" and not (en["zuordnung"] == "unbelegt" and (halb(d, x) or halb(d, y)))
    return z, echt


def fremd():
    zahl, echt = verteilt(_fremd)
    schreibe("fremd", {"zahl": zahl, "schaerfere_form_verliert": echt})


def _name(t):
    return re.sub(r"[^a-z0-9]", "", t.lower())


def _breit(ordner, pfad):
    p = Path(pfad)
    xml = p.read_text(encoding="utf-8", errors="replace")
    if not re.search(r"(?i)correlat|pearson|spearman", xml):
        return Counter(), []
    from research_agent.meta.extraktion_skills import dokument
    from research_agent.meta.extraktion_skills.v2.pruefung import koeffizient
    from research_agent.meta.extraktion_skills.v3 import ablesen
    alt, neu = (v["aufbau"] for v in beide(ordner))
    z, ab, unabh = Counter(), [], None
    try:
        d = dokument.lade(xml)
    except Exception as e:
        return Counter({"nicht lesbar " + type(e).__name__: 1}), []
    for t in d.tabellen.values():
        if not ablesen.ist_korrelationstabelle(t):
            continue
        z["Korrelationstabellen"] += 1
        kurz = neu.ohne_intervalle(t)
        zn, za = neu.zuordnung(kurz), alt.zuordnung(t)
        z["Beweis alt"] += bool(za)
        z["Beweis neu"] += bool(zn)
        if za and any(zn.get(s) != r for s, r in za.items()):
            z["Beweis verloren oder anders"] += 1
            ab.append(["BEWEIS", p.stem, t.kennung, "verloren" if not zn else "anders", za, zn])
        if not zn or zn == za:
            continue
        z["Tabellen mit neuem Beweis"] += 1
        tn = neu.benenne(kurz, zn)
        namen = {i: " ".join(tn.zeilenkopf(i)) for i in zn.values()}
        eigene = {i: _name(neu._eigen(t, i)[-1]) for i in namen}
        gelesen = {}
        paare = list(combinations(sorted(namen), 2))
        random.Random(1).shuffle(paare)
        for i, j in paare[:40]:
            e = ablesen.lies_tabelle(tn, namen[i], namen[j])
            z["Paare " + e.zustand] += 1
            if e.zustand == ablesen.GELESEN:
                gelesen[i, j] = float(koeffizient(e.wert))
                v = ablesen.lies_tabelle(t, namen[i], namen[j])
                z["Version 3 " + ("ohne Wert" if v.zustand != ablesen.GELESEN else "gleich" if float(koeffizient(v.wert)) == gelesen[i, j] else "ANDERS")] += 1
        if unabh is None:
            try:
                unabh = modul("matrix_u", ANALYSE / S2 / "matrix.py").matrizen(xml)
            except Exception:
                unabh = []
        bester = None
        for m in unabh:
            wo = {}
            for k, n in enumerate(m["namen"]):
                wo.setdefault(_name(n), []).append(k)
            vgl = []
            for (i, j), w in gelesen.items():
                x, y = wo.get(eigene[i], []), wo.get(eigene[j], [])
                if len(x) == len(y) == 1 and (q := (max(x + y), min(x + y))) in m["zellen"]:
                    vgl.append((namen[i], namen[j], w, m["zellen"][q][0]))
            falsch = [v for v in vgl if abs(v[2] - v[3]) > 1e-9]
            if len(vgl) >= 3 and (bester is None or len(falsch) / len(vgl) < len(bester[1]) / len(bester[0])):
                bester = (vgl, falsch)
        if not bester:
            z["Tabellen ohne unabhaengige Lesung"] += 1
            continue
        z["Tabellen verglichen"] += 1
        z["Zellen gleich"] += len(bester[0]) - len(bester[1])
        z["Zellen verschieden"] += len(bester[1])
        if bester[1]:
            ab.append(["ZELLEN", p.stem, t.kennung, len(bester[0]), len(bester[1]), bester[1][:2]])
    return z, ab


def breit(anteil=1.0):
    weg = ungesehen()
    dateien = sorted(str(x) for x in (ANALYSE / S2 / "zwischenspeicher/ncbi").glob("*.xml") if x.stem not in weg)
    dateien = random.Random(0).sample(dateien, int(len(dateien) * anteil))
    zahl, ab, o = Counter({"Arbeiten": len(dateien), "ausgeschlossen": len(weg)}), [], alter_ordner()
    with ProcessPoolExecutor(ARBEITER) as pool:
        for z, a in pool.map(_breit, [o] * len(dateien), dateien, chunksize=25):
            zahl += z
            ab += a
    schreibe("breit", {"zahl": dict(sorted(zahl.items())), "abweichend": sorted(ab, key=str)})


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    {"nachspielen": nachspielen, "bestaetigt": bestaetigt, "griffe": griffe, "fremd": fremd, "breit": breit}[sys.argv[1]](*map(float, sys.argv[2:]))
