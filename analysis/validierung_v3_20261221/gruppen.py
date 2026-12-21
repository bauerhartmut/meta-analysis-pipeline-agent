"""Gruppen K1, K2, O und F nach REGELN.md. K1 und O entscheidet unveraendert die Einsamkeits-Auswahl. Kein Code der Version 2 oder 3."""
import hashlib
import re
import sys
from collections import Counter
from contextlib import contextmanager
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "validierung_einsamkeit_20261221"))
import auswahl as regeln

FREMD = ("gratitude", "body mass index", "hand grip strength", "perfectionism", "religiosity", "blood pressure", "impulsivity", "chronotype", "empathy", "working memory", "humor", "creativity")
AUCH = {"body mass index": r"\bbmi\b|obes", "humor": r"humour", "religiosity": r"religio|spiritu", "blood pressure": r"hypertens|systol", "chronotype": r"morningness|circadian", "creativity": r"creativ"}
HOECHSTENS = {"K1": 24, "K2": 10, "O": 10, "F": 10}
JE_DATENSATZ = {"K": 8, "E": 5}


@contextmanager
def suchwoerter(muster, teil):
    alt = regeln.EINSAM, regeln.TEILMASS
    regeln.EINSAM, regeln.TEILMASS = muster, teil
    try:
        yield
    finally:
        regeln.EINSAM, regeln.TEILMASS = alt


def _sha(text) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def felder_mit(d, betrag: str) -> list:
    """Alle Felder der Korrelationstabellen, die genau diesen Betrag und sonst keine Zahl nennen."""
    aus = []
    for t in regeln.korrelationstabellen(d):
        for z in t.datenzeilen():
            for s, zelle in enumerate(t.gitter[z - 1], 1):
                if len(regeln.basis.zahlen(zelle)) == 1 and regeln.basis.gleich(betrag, regeln.basis.koeffizient(zelle).lstrip("-")):
                    aus.append((t, z, s))
    return aus


def suche_k2(d, mass: str, betrag: str) -> list:
    """Stellen, wenn genau ein Feld (oder zwei gespiegelte) den Betrag nennt und eine Achse A oder B."""
    if len(betrag.partition(".")[2]) < 2:
        return []
    f = felder_mit(d, betrag)
    if len(f) == 2:
        (t1, z1, s1), (t2, z2, s2) = f
        if t1 is not t2 or s1 - z2 != s2 - z1 or z1 == z2 or s1 == s2:
            return []
        if regeln.basis.koeffizient(t1.zelle(z1, s1)) != regeln.basis.koeffizient(t2.zelle(z2, s2)):
            return []
    elif len(f) != 1:
        return []
    namen = [n for t, z, s in f for n in (regeln.zeilenname(t, z), regeln.spaltenname(t, s)) if n]
    if any(re.search(regeln.TEILMASS, n) or re.search(regeln.WELLE, n) for n in namen):
        return []
    if not any(re.search(regeln.EINSAM, n) or regeln.passt(mass, n, d.text) for n in namen):
        return []
    return [(t.kennung, z, s) for t, z, s in f]


def fremdes_mass(xml: str, pmcid: str) -> str:
    """Erstes Mass der Liste, von dem kein Inhaltswort im Dokument steht. Reihenfolge je Arbeit nach SHA-256."""
    text = re.sub(r"<[^>]+>", " ", xml).lower()
    for m in sorted(FREMD, key=lambda m: _sha(f"v3:{pmcid}:{m}")):
        if not any(re.search(rf"\b{re.escape(w)}", text) for w in regeln.worte(m)) and not (m in AUCH and re.search(AUCH[m], text)):
            return m
    return ""


def a_in_matrix(d) -> bool:
    for t in regeln.korrelationstabellen(d):
        namen = [regeln.zeilenname(t, z) for z in t.datenzeilen()] + [regeln.spaltenname(t, s) for s in range(1, max(map(len, t.gitter)) + 1)]
        if any(re.search(regeln.EINSAM, n) and not re.search(regeln.TEILMASS, n) for n in namen if n):
            return True
    return False


def ordne(d, xml: str, pmcid: str, zeilen: list, muster: str, teil: str) -> dict:
    """Eine Arbeit: Gruppe, Zeile der Datei, Stellen, Grund und Gegenproben fuer K1 und K2."""
    aus = {"gruppe": "", "effect_id": "", "mass": "", "stellen": [], "grund": "", "probe_k1": (0, 0), "probe_k2": (0, 0)}
    with suchwoerter(muster, teil):
        g, z, stellen, grund, f, n = regeln.pruefe_studie(d, zeilen)
        aus["probe_k1"] = (f, n)
        if g:
            return {**aus, "gruppe": {"K": "K1"}.get(g, g), "effect_id": z["effect_id"], "mass": z["Columna1"], "stellen": stellen}
        treffer, falsch, proben = None, 0, 0
        for z in sorted(zeilen, key=regeln.rang):
            betrag = regeln.basis.koeffizient(z["ri"]).lstrip("-")
            if regeln.suche_k(d, z["Columna1"], betrag)[1] not in ("kein Feld mit passender Beschriftung", "mehrere Felder passen zum Paar"):
                continue
            if treffer is None and (o := suche_k2(d, z["Columna1"], betrag)):
                treffer = (z, o)
            for v in regeln.verschoben(betrag):
                proben += 1
                falsch += bool(suche_k2(d, z["Columna1"], v))
        aus["probe_k2"] = (falsch, proben)
        if treffer:
            return {**aus, "gruppe": "K2", "effect_id": treffer[0]["effect_id"], "mass": treffer[0]["Columna1"], "stellen": treffer[1]}
        if a_in_matrix(d) and (m := fremdes_mass(xml, pmcid)):
            return {**aus, "gruppe": "F", "effect_id": min(zeilen, key=regeln.rang)["effect_id"], "mass": m}
        return {**aus, "grund": grund}


def begrenze(faelle: list) -> list:
    """Hoechstzahlen je Datensatz und Gruppe; es entscheidet die kleinste SHA-256 von `v3:` + PMCID."""
    aus, je, gesamt = [], Counter(), Counter()
    for f in sorted(faelle, key=lambda f: _sha("v3:" + f["pmcid"])):
        art = (f["datensatz"], "K" if f["gruppe"][0] == "K" else "E")
        if gesamt[f["gruppe"]] < HOECHSTENS[f["gruppe"]] and je[art] < JE_DATENSATZ[art[1]]:
            aus.append(f)
            je[art] += 1
            gesamt[f["gruppe"]] += 1
    return aus


def urteil(faelle: list, probe_k1: tuple, probe_k2: tuple) -> dict:
    """Schranken aus REGELN.md. Faellt K2 durch die Gegenprobe, entfaellt K2 ganz."""
    k2_gilt = probe_k2[0] <= 0.05 * probe_k2[1]
    z = Counter(f["gruppe"] for f in faelle if k2_gilt or f["gruppe"] != "K2")
    punkte = {"K1 + K2 mindestens 20": z["K1"] + z["K2"] >= 20, "K1 mindestens 15": z["K1"] >= 15, "O + F mindestens 12": z["O"] + z["F"] >= 12, "O mindestens 5": z["O"] >= 5,
              "F mindestens 5": z["F"] >= 5, "Gegenprobe K1 höchstens 2 %": probe_k1[0] <= 0.02 * probe_k1[1]}
    return {"anzahl": dict(z), "k2_gilt": k2_gilt, "punkte": punkte, "erreicht": all(punkte.values())}
