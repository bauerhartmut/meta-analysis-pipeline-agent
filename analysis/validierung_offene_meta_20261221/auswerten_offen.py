"""Auswertung nach BENCHMARK_PLAN.md. Ohne Netz, ohne Modellaufruf. `python auswerten_offen.py referenz` prueft nur die Referenz, `auswerten` wertet `antworten/{pmcid}_{arm}.txt` aus.

Betrag: Datendatei der Metaanalyse. Vorzeichen: Originalzelle. Weicht der Betrag von der Zelle ab, gibt es kein Ergebnis.
Klassen und Statistik kommen unveraendert aus ../validierung_blutdruck_20261220/auswerten.py.
"""
import json
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
HIER = Path(__file__).resolve().parent
BLUTDRUCK = HIER.parent / "validierung_blutdruck_20261220"
sys.path[:0] = [str(HIER), str(BLUTDRUCK)]
import auswerten as basis
from auswerten import FALSCH, KORREKT_STILL, RICHTIG, TECHNISCH, UNNOETIG_STILL, Abbruch, anteil

ARME = basis.ARME
# PMC8677673: Spalte misst „mehr Einsamkeit im Homeoffice“, gefragt ist Einsamkeit. Die drei anderen: Regel b in kontrolle_ohne_wert.py.
STRITTIG = {"PMC8677673", "PMC8042595", "PMC8284859", "PMC10500194"}
ANDERE_STELLE = "richtiger Wert, andere Fundstelle"
RICHTIGE = (RICHTIG, KORREKT_STILL)


def referenz(satz: list, werte: dict, dokumente: dict) -> dict:
    """{pmcid: gruppe, r, stellen, umgekehrt, n}. Jeder Widerspruch zwischen Datei und Original bricht ab; alle werden auf einmal genannt."""
    aus, fehler = {}, []
    for z in satz:
        p, d = z["pmcid"], dokumente[z["pmcid"]]
        ref = aus[p] = {"gruppe": z["gruppe"], "r": None, "stellen": [], "datensatz": z["datensatz"], "strittig": p in STRITTIG}
        if z["gruppe"] == "O":
            continue
        if z["gruppe"] != "K" or z["effect_id"] not in werte:
            fehler.append(f"{p}: Gruppe oder Kennung unbekannt")
            continue
        roh, ref["n"] = basis.koeffizient(werte[z["effect_id"]][0]), basis.ganzzahl(werte[z["effect_id"]][1])
        stellen = basis.koordinaten(z["stellen"])
        zellen = [s for s in stellen if not isinstance(s, str)]
        gedruckt = {basis.koeffizient(d.tabellen[t].zelle(a, b)) if t in d.tabellen else None for t, a, b in zellen}
        if roh is None or len(gedruckt) != 1 or None in gedruckt:
            fehler.append(f"{p}: kein eindeutiger Wert in Datei oder Zelle")
            continue
        r = gedruckt.pop()
        if not basis.gleich(roh.lstrip("-"), r.lstrip("-")):
            fehler.append(f"{p}: Betrag der Datei steht nicht in der Zelle")
        if any(s not in d.absaetze or r not in basis.zahlen(d.absaetze[s][1]) for s in stellen if isinstance(s, str)):
            fehler.append(f"{p}: Absatz nennt den gedruckten Wert nicht")
        ref.update(r=r, stellen=stellen, umgekehrt=roh.startswith("-") != r.startswith("-"))
    if len(aus) != len(satz):
        fehler.append("eine Studie kommt doppelt vor")
    if fehler:
        raise Abbruch("Referenz nicht eindeutig:\n  " + "\n  ".join(fehler))
    return aus


def beurteile(d, ref: dict, x) -> dict:
    """Klasse wie im Blutdruck-Satz, ohne Menschen: die Unterart eines falschen Werts bestimmt nur der Code, soweit er kann."""
    e = basis.klassiere(d, ref, x)
    if e["klasse"] in FALSCH:
        e["klasse"] = "falsch"
        if e["wert"] and not {ANDERE_STELLE, "nur Vorzeichen falsch", "Wert steht nicht im Text"} & set(e["merkmale"]) and basis.steht_im_text(d, e["wert"]):
            e["merkmale"].append("Wert steht im Text, gehört aber nicht zur Frage")
    if ref["gruppe"] == "K":
        ist, soll = (e["wert"] or "").lstrip("-"), ref["r"].lstrip("-")
        e["betrag_richtig"] = bool(ist) and basis.gleich(ist, soll)
        e["vorzeichen_richtig"] = (e["wert"].startswith("-") == ref["r"].startswith("-")) if e["betrag_richtig"] else None
        if e["vorzeichen_richtig"] is False and ref["umgekehrt"]:
            e["merkmale"].append("Vorzeichen wie in der Datendatei, nicht wie gedruckt")
        g = x.get("sample_size") if isinstance(x, dict) else None
        n = basis.ganzzahl(g.get("value")) if isinstance(g, dict) else None
        e["fallzahl_wie_datei"] = None if n is None or not ref.get("n") else n == ref["n"]
    return e


def richtig(e: dict, streng: bool) -> bool:
    return e["klasse"] in RICHTIGE or not streng and ANDERE_STELLE in e["merkmale"]


def kennzahlen(faelle: dict, ref: dict, arm: str, streng=True) -> dict:
    f = {p: faelle[p][arm] for p in ref}
    k, o = ([p for p in ref if ref[p]["gruppe"] == g] for g in "KO")
    falsch = [p for p in f if f[p]["klasse"] == "falsch" and not richtig(f[p], streng)]
    betrag = [p for p in k if f[p]["betrag_richtig"]]
    return {
        "richtige Fälle": anteil(sum(richtig(x, streng) for x in f.values()), len(f)),
        "richtig bei gedrucktem Wert": anteil(sum(richtig(f[p], streng) for p in k), len(k)),
        "korrekt enthalten": anteil(sum(f[p]["klasse"] == KORREKT_STILL for p in o), len(o)),
        "unnötig enthalten": anteil(sum(f[p]["klasse"] == UNNOETIG_STILL for p in k), len(k)),
        "falsch und sicher": anteil(len(falsch), len(f)),
        "davon von der Codeprüfung bestätigt": anteil(sum(f[p]["codepruefung"] == basis.codepruefung.JA for p in falsch), len(f)),
        "technisch": sum(x["klasse"] == TECHNISCH for x in f.values()),
        "Betrag richtig": anteil(len(betrag), len(k)),
        "Vorzeichen richtig bei richtigem Betrag": anteil(sum(f[p]["vorzeichen_richtig"] for p in betrag), len(betrag)),
        "davon Studien mit umgekehrtem Vorzeichen in der Datei": anteil(sum(f[p]["vorzeichen_richtig"] for p in betrag if ref[p]["umgekehrt"]), sum(ref[p]["umgekehrt"] for p in betrag)),
        "Fallzahl wie Datei (nur beschreibend)": dict(Counter({True: "gleich", False: "anders", None: "ohne Angabe"}[f[p]["fallzahl_wie_datei"]] for p in k)),
        "merkmale": dict(Counter(m for x in f.values() for m in x["merkmale"])),
    }


def erfolg(z: dict, n_k: int, n_o: int) -> dict:
    def q(arm, mass):
        return z[arm][mass]["anzahl"]
    da, grenze = n_k + n_o, n_k // 5
    punkte = {"1 mehr richtige Fälle als neutral": q("v2", "richtige Fälle") > q("neutral", "richtige Fälle") if da else None,
              "2 nicht mehr falsche Werte als neutral": q("v2", "falsch und sicher") <= q("neutral", "falsch und sicher") if da else None,
              "3 kein falscher Wert von der Codeprüfung bestätigt": q("v2", "davon von der Codeprüfung bestätigt") == 0 if da else None,
              f"4 höchstens {grenze} unnötige Enthaltungen": q("v2", "unnötig enthalten") <= grenze if n_k else None}
    w = punkte.values()
    return {"punkte": punkte, "gleichstand bei Punkt 1": bool(da) and q("v2", "richtige Fälle") == q("neutral", "richtige Fälle"), "urteil": "nicht bestanden" if False in w else "nicht beurteilbar" if None in w else "bestanden"}


def rechne(faelle: dict, ref: dict, streng=True) -> dict:
    z = {arm: kennzahlen(faelle, ref, arm, streng) for arm in ARME}
    gut = {arm: {p for p in ref if richtig(faelle[p][arm], streng)} for arm in ARME}
    a, b = len(gut["v2"] - gut["neutral"]), len(gut["neutral"] - gut["v2"])
    n = Counter(x["gruppe"] for x in ref.values())
    return {"studien": {"K": n["K"], "O": n["O"]}, "kennzahlen": z, "vergleich": {"nur v2 richtig": a, "nur neutral richtig": b, "mcnemar_p": round(basis.mcnemar(a, b), 5)},
            "erfolg": erfolg(z, n["K"], n["O"])}


def auswerten(ordner: Path, satz: list, werte: dict, texte: dict) -> dict:
    """`texte`: {pmcid: Volltext-XML}. Schreibt ergebnis.json."""
    dok = {p: basis.dokument.lade(t) for p, t in texte.items()}
    ref, roh = referenz(satz, werte, dok), basis.antworten(ordner, [z["pmcid"] for z in satz])
    faelle = {}
    for z in satz:
        p, frage = z["pmcid"], {"variable_a": z["variable_a"], "variable_b": z["variable_b"], "welle": ""}
        for arm in ARME:
            e = beurteile(dok[p], ref[p], basis.lies_antwort(roh[p, arm]))
            e["codepruefung"] = None if e["klasse"] == TECHNISCH else basis.korrelationsurteil(dok[p], roh[p, arm], frage)
            faelle.setdefault(p, {})[arm] = e
    teil = {"nur Einsamkeit (erster Teil)": lambda x: x["datensatz"] == "einsamkeit", "nur neue Datensätze": lambda x: x["datensatz"] != "einsamkeit", "ohne strittige Studien": lambda x: not x["strittig"]}
    aus = {"hauptergebnis": rechne(faelle, ref),
           "nebenrechnung: andere Fundstelle zählt als richtig": rechne(faelle, ref, streng=False),
           "teilgruppen (nur beschreibend)": {n: rechne(faelle, {p: x for p, x in ref.items() if ja(x)}) for n, ja in teil.items()},
           "faelle": faelle}
    (ordner / "ergebnis.json").write_text(json.dumps(aus, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return aus


def echte_daten():
    """Satz, Werte je Kennung und Volltexte; vorher muss alles dem eingefrorenen Stand entsprechen."""
    import einfrieren_offen
    if fehler := einfrieren_offen.pruefe():
        raise Abbruch("seit dem Einfrieren verändert: " + ", ".join(fehler))
    import auswahl_erweitert as w
    satz = basis.tabelle(HIER / "satz.csv")
    werte = {z["effect_id"]: (z["ri"], z["ni"]) for z in w.regeln.csv_datei(w.ALT / "quelle" / "ausfuehrlich.csv")}
    for n, s in w.SAETZE.items():
        werte.update({z["effect_id"]: (z["ri"], z["ni"]) for zz in w.zeilen(n, s, w.lies(s)).values() for z in zz})
    return satz, werte, {z["pmcid"]: einfrieren_offen.volltext(z).read_text(encoding="utf-8") for z in satz}


if __name__ == "__main__":
    try:
        if sys.argv[1:] not in (["referenz"], ["auswerten"]):
            sys.exit(__doc__)
        satz, werte, texte = echte_daten()
        if sys.argv[1] == "referenz":
            ref = referenz(satz, werte, {p: basis.dokument.lade(t) for p, t in texte.items()})
            print("Referenz eindeutig:", dict(Counter(x["gruppe"] for x in ref.values())), "| Vorzeichen in der Datei umgekehrt:", sum(bool(x.get("umgekehrt")) for x in ref.values()))
        else:
            e = auswerten(HIER, satz, werte, texte)
            print(json.dumps({k: v for k, v in e.items() if k != "faelle"}, ensure_ascii=False, indent=1))
    except Abbruch as e:
        sys.exit(f"ABBRUCH: {e}")
