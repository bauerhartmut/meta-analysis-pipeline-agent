"""Baut Studienliste, KI-Vorschlaege, Fundstellen und den leeren Pruefbogen. Ohne Netz, ohne Modell.

Jede vorgeschlagene Zahl muss an der genannten Stelle im Original stehen, sonst bricht das Skript ab.
Ein schon ausgefuellter Pruefbogen wird nie ueberschrieben.
"""
import csv
import hashlib
import json
import re

from kandidaten_k import spuren
from lesen import AKTIV, DRUCK, HIER, LISTE, VOLL, dokument
from referenz_ki import REFERENZ

GRUND = {  # von der KI gelesen; alle uebrigen Gruende sind Regeln unten
    7: "Korrelation nur mit einem Gesundheitsindex, nicht mit Aktivität",
    14: "Belastungstest, keine Alltagsaktivität gemessen", 16: "nur Pulsdruck, kein systolischer Blutdruck als Ergebnis", 20: "Mindestalter nicht belegt (Diabetesregister)",
    26: "Teilnehmende unter 18", 29: "Teilnehmende unter 18", 31: "Teilnehmende unter 18", 37: "Teilnehmende unter 18 eingeschlossen", 38: "Teilnehmende unter 18", 41: "Teilnehmende unter 18",
    55: "Teilnehmende unter 18", 67: "Gruppen nach Bewegungsmuster aus Schlaf, Sitzen und Aktivität, nicht nach Aktivität", 74: "Teilnehmende unter 18", 75: "Teilnehmende unter 18",
    76: "Teilnehmende unter 18", 79: "Teilnehmende unter 18", 64: "nur Diagnose Bluthochdruck, kein Blutdruckwert", 82: "nur Diagnose Bluthochdruck, kein Blutdruckwert",
    88: "Gruppe O schon voll (nur partielle Korrelation)", 96: "Teilnehmende ab 17 Jahren", 98: "Gruppe O schon voll (nur Korrelation von Veränderungen)",
    105: "Gruppe O schon voll (nur Regression)", 159: "Gruppe O schon voll (nur Korrelation mit Veränderung)",
    170: "Gruppe O schon voll (nur Werte nach Vierteln)", 191: "Gruppe O schon voll (systolischer Wert nicht gedruckt)", 205: "Gruppe O schon voll (nur Veränderungen)",
    208: "Gruppe O schon voll (Korrelation angekündigt, Zahl nicht gedruckt)", 226: "Gruppe O schon voll (nur standardisierte Regression)", 230: "Gruppe O schon voll (nur Regression)",
    240: "Gruppe O schon voll (nur Veränderungen)", 278: "nur nächtlicher Blutdruckabfall", 287: "Gruppe O schon voll (nur signifikante Werte gedruckt)",
    294: "Gruppe O schon voll (systolischer Wert nur in Abbildung)", 326: "Gruppe O schon voll (nur partielle Korrelation)", 380: "Ergebnis nur in Abbildung",
    385: "Gruppe O schon voll (nur Veränderungen)", 60: "Aktivität nur nach Blutdruckstufen beschrieben, kein Blutdruckwert",
    225: "Teilnehmende unter 18 (Schulkinder)", 312: "Länderdaten, Aktivität nicht je Person gemessen", 410: "dieselbe Stichprobe wie Rang 161 (Ningbo, PFIC)",
}
VOLL_O, VOLL_K = 84, 434
WELLE = dict.fromkeys(("PMC13429174", "PMC7386627", "PMC11999803"), "baseline")   # Arbeiten mit mehreren Wellen
N_ERGEBNIS = {"PMC6231816", "PMC7386627", "PMC12299693", "PMC9914767", "PMC8513823", "PMC13027997"}   # sonst gilt die endgueltige Stichprobe
KINDER = r"(?i)\b(child|children|adolescen\w*|youths?|school|boys|girls|p(a)?ediatric|infants?)\b"
glatt = lambda x: re.sub(r"-\s+(?=[\d.])", "-", re.sub("[−–]", "-", str(x)))


def schreibe(name, zeilen):
    with open(HIER / name, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(zeilen[0]), delimiter=";")
        w.writeheader()
        w.writerows(zeilen)


def lade(p):
    return dokument.lade((VOLL / f"{p}.xml").read_text(encoding="utf-8"))


def steht_da(d, wert, stelle):
    """Zelle oder Absatz muss die Zahl als ganze Zahl samt Vorzeichen enthalten."""
    text = d.absaetze[stelle][1] if isinstance(stelle, str) else d.tabellen[stelle[0]].zelle(*stelle[1:])
    return re.search(r"(?<![\d.\-])" + re.escape(glatt(wert)) + r"(?![\d])", glatt(text)) is not None


def ort(s):
    return s if isinstance(s, str) else f"{s[0]} R{s[1]} C{s[2]}" if s else ""


def pruefe_vorschlaege():
    for x in REFERENZ:
        d = lade(x["pmcid"])
        if x["r"]:
            assert steht_da(d, x["r"], x["stelle"]), (x["pmcid"], x["r"])
        if x["n"] and (isinstance(x["n_beleg"], tuple) or x["n_beleg"].startswith("P")):
            stelle = x["n_beleg"]
            text = d.absaetze[stelle][1] if isinstance(stelle, str) else d.tabellen[stelle[0]].zelle(*stelle[1:])
            assert re.search(rf"(?<!\d){x['n']}(?!\d)", text.replace(",", "")), (x["pmcid"], "n", x["n"])
        for wert, stelle, _ in x["andere"]:
            assert steht_da(d, wert, stelle), (x["pmcid"], wert, stelle)


def grund(z, gewaehlt):
    r, p = z["rang"], z["pmcid"]
    if r in gewaehlt:
        return "aufgenommen", f"Gruppe {gewaehlt[r]}", "gelesen"
    if r > VOLL_K:
        return "nicht mehr geprüft", "Satz war mit Rang 434 voll", "-"
    if not (VOLL / f"{p}.xml").exists():
        return "ausgeschlossen", "kein Volltext als XML abrufbar", "maschinell"
    if r in GRUND:
        return "ausgeschlossen", GRUND[r], "gelesen"
    if re.search(KINDER, z["title"]):
        return "ausgeschlossen", "Teilnehmende unter 18 (laut Titel)", "Titel"
    d = lade(p)
    gemeinsam = any(re.search(DRUCK, t) and re.search(AKTIV, t) for t in
                    [" ".join([t.titel, t.fuss] + [" ".join(y) for y in t.gitter]) for t in d.tabellen.values()]
                    + [s for o, t in d.absaetze.values() if not re.search(r"(?i)introduction|background", o) for s in re.split(r"(?<=[.!?])\s+", t)])
    if not gemeinsam:
        return "ausgeschlossen", "kein Ergebnis nennt Aktivität und Blutdruck zusammen", "maschinell"
    if r <= VOLL_O:
        return "ausgeschlossen", "kein Zusammenhang zwischen Aktivität und Blutdruck berichtet", "Fundstellen gelesen"
    if spuren(p):
        return "ausgeschlossen", "keine einfache Korrelation zwischen Aktivität und systolischem Blutdruck gedruckt (Gruppe O voll)", "vorsortiert, Treffer gesichtet"
    return "ausgeschlossen", "kein Hinweis auf eine gedruckte Korrelation (Gruppe O voll)", "maschinell"


if __name__ == "__main__":
    pruefe_vorschlaege()
    titel = {z["pmcid"]: z for z in LISTE}
    assert all(titel[x["pmcid"]]["rang"] == x["rang"] for x in REFERENZ)
    gruppen = [x["gruppe"] for x in REFERENZ]
    zeitschriften = [titel[x["pmcid"]]["journal"] for x in REFERENZ]
    assert (gruppen.count("K"), gruppen.count("O")) == (14, 6) and max(map(zeitschriften.count, zeitschriften)) <= 3
    assert sum(x["design"] != "Querschnitt" for x in REFERENZ) >= 4
    assert sum(any(a[2] == "gruppe" for a in x["andere"]) or x["pmcid"] == "PMC11189183" for x in REFERENZ) >= 3

    gewaehlt = {x["rang"]: x["gruppe"] for x in REFERENZ}
    liste = []
    for z in LISTE:
        s, g, wie = grund(z, gewaehlt)
        liste.append({"rang": z["rang"], "pmcid": z["pmcid"], "doi": z["doi"], "jahr": z["pubYear"], "zeitschrift": z["journal"], "titel": z["title"], "lizenz": z["license"], "status": s, "grund": g, "geprueft": wie})
    schreibe("studienliste.csv", liste)

    schreibe("referenzwerte_ki_vorschlag.csv", [{
        "status": "KI-VORSCHLAG, UNGEPRUEFT", "pmcid": x["pmcid"], "gruppe": x["gruppe"], "variable_a": x["a"], "variable_b": x["b"], "design": x["design"],
        "korrelation": x["r"] or "nicht berichtet", "grund_wenn_nicht_berichtet": x.get("warum", ""), "korrelationsart": x["art"] if x["r"] else "entfällt (keine Korrelation)", "fallzahl": x["n"] or "entfällt (keine Korrelation)", "fallzahl_bezug": "" if not x["n"] else "dieses Ergebnis" if x["pmcid"] in N_ERGEBNIS else "ganze Stichprobe",
        "instrument_aktivitaet": x["instrument"], "skalenrichtung_aktivitaet": x["richtung"], "skalenrichtung_blutdruck": "nicht anwendbar", "umpolung": "nicht berichtet", "strittig": x["strittig"]} for x in REFERENZ])
    schreibe("fundstellen_ki_vorschlag.csv", [f for x in REFERENZ for f in (
        ([{"pmcid": x["pmcid"], "angabe": "korrelation", "wert": x["r"], "stelle": ort(x["stelle"]), "verwechslung": ""}] if x["r"] else [])
        + ([{"pmcid": x["pmcid"], "angabe": "korrelationsart", "wert": x["art"], "stelle": ort(x["art_beleg"]), "verwechslung": ""}] if x["art_beleg"] else [])
        + ([{"pmcid": x["pmcid"], "angabe": "fallzahl", "wert": x["n"], "stelle": ort(x["n_beleg"]), "verwechslung": ""}] if x["n"] else [])
        + [{"pmcid": x["pmcid"], "angabe": "anderer wert", "wert": w, "stelle": ort(s), "verwechslung": a} for w, s, a in x["andere"]])])

    schreibe("fragen.csv", [{"pmcid": x["pmcid"], "variable_a": x["a"], "variable_b": x["b"], "welle": WELLE.get(x["pmcid"], "")} for x in sorted(REFERENZ, key=lambda x: x["rang"])])
    bogen = HIER / "pruefbogen_mensch.csv"
    leer = ["einschluss_erfuellt", "korrelation", "korrelation_status", "korrelation_fundstelle", "korrelationsart", "messzeitpunkt", "fallzahl", "fallzahl_status", "fallzahl_fundstelle", "instrument_aktivitaet",
            "bedeutung_hoher_werte", "umpolung", "unsicher_weil"]
    if bogen.exists() and any(any(z.get(f) for f in leer) for z in csv.DictReader(open(bogen, encoding="utf-8-sig"), delimiter=";")):
        print("Pruefbogen ist schon ausgefuellt und bleibt unveraendert")
    else:
        misch = sorted(REFERENZ, key=lambda x: hashlib.sha256(("bogen:" + x["pmcid"]).encode()).hexdigest())   # verraet die Gruppe nicht
        schreibe("pruefbogen_mensch.csv", [{"nr": i, "pmcid": x["pmcid"], "messzeitpunkt_gefragt": WELLE.get(x["pmcid"], ""), "link": f"https://pmc.ncbi.nlm.nih.gov/articles/{x['pmcid']}/", "aktivitaet": x["a"], "blutdruck": x["b"], **dict.fromkeys(leer, "")} for i, x in enumerate(misch, 1)])

    # Manifest: beide Teilprotokolle zusammenfuehren und gegen die Dateien pruefen
    m = {}
    for f in (VOLL / "manifest_b.json", HIER / "manifest.json"):
        m.update(json.loads(f.read_text(encoding="utf-8")) if f.exists() else {})
    m = {p: x for p, x in m.items() if p in titel}
    for f in sorted(VOLL.glob("PMC*.xml")):
        roh = f.read_bytes()
        m.setdefault(f.stem, {"url": "Europe PMC oder NCBI, Adresse nicht protokolliert", "bytes": len(roh), "sha256": hashlib.sha256(roh).hexdigest()})
        assert m[f.stem]["sha256"] == hashlib.sha256(roh).hexdigest(), f.stem
    (HIER / "manifest.json").write_text(json.dumps(dict(sorted(m.items())), indent=1), encoding="utf-8", newline="\n")
    from collections import Counter
    print(Counter(z["status"] for z in liste), sum((VOLL / f"{p}.xml").exists() for p in titel), "Volltexte der Liste;", sum("nicht protokolliert" in x["url"] for x in m.values()), "ohne Adresse")
    for g, n in Counter((z["grund"], z["geprueft"]) for z in liste).most_common(14):
        print(n, g)
