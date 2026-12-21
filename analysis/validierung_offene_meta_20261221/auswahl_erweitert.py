"""Auswahl nach REGELN_ERWEITERUNG.md. Die Pruefungen stammen unveraendert aus ../validierung_einsamkeit_20261221/auswahl.py;
hier stehen nur die Suchwoerter je Datensatz. Ausgegeben werden Zaehlungen, nie Werte. Ohne Modell, ohne Netz."""
import csv
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from contextlib import contextmanager
from decimal import Decimal
from pathlib import Path

sys.dont_write_bytecode = True
HIER = Path(__file__).resolve().parent
ALT = HIER.parent / "validierung_einsamkeit_20261221"
sys.path[:0] = [str(HIER), str(ALT)]
import auswahl as regeln
from xlsx_lesen import blaetter

KEINS = r"(?i)\bitem|subscale"
# datei, blatt, a (Wortlaut), a_muster (Beschriftung), teilmass, b (Wortlaut oder Spalte), r, n, titel | autor+jahr, filter
SAETZE = {
    "flow": dict(datei="flow.csv", a="flow", muster=r"(?i)\bflow\b", b="{Personality}", r="r", n="N", titel="Title", filter=lambda z: z["Flow"] == "Flow",
                 teil=KEINS + r"|concentrat|awareness|conscious|control|time|temporal|challenge|goal|feedback|reward|enjoy|absor"),
    "metakognition_positiv": dict(datei="metakognition.xlsx", blatt=1, a="positive metacognitive beliefs", muster=r"(?i)positive (?:metacog|meta-cog|belief)", b="health anxiety",
                                  r="corr_posMC_IA1", n="N_total", autor="author", jahr="year", filter=lambda z: not z.get("corr_posMC_IA2"), teil=KEINS),
    "metakognition_negativ": dict(datei="metakognition.xlsx", blatt=1, a="negative metacognitive beliefs", muster=r"(?i)negative (?:metacog|meta-cog|belief)", b="health anxiety",
                                  r="corr_negMC_IA1", n="N_total", autor="author", jahr="year", filter=lambda z: not z.get("corr_negMC_IA2"), teil=KEINS),
    "rueckenmark": dict(datei="rueckenmark.xlsx", a="pain", muster=r"(?i)\bpain\b", b="depression", r="r", n="n", autor="StudyID", jahr="StudyID", teil=KEINS + r"|catastroph|interfer|accept|efficacy"),
    "arbeit": dict(datei="arbeit.xlsx", a="loneliness", muster=regeln.EINSAM, b="{Correlate}", r="r", n="N", autor="Authors", jahr="Year", teil=regeln.TEILMASS),
    "lesen": dict(datei="lesen.csv", a="mind wandering", muster=r"(?i)mind[- ]?wander|task[- ]unrelated|\bTUTs?\b|\bMW\b", b="reading comprehension", r="MW_RC_corr", n="n", titel="Title",
                  teil=KEINS + r"|intentional|deliberate|spontaneous"),
    "fuehrung": dict(datei="fuehrung.xlsx", a="leadership", muster=r"(?i)leader", b="adaptive performance", r="pearson_r", n="n", titel="Title", filter=lambda z: z["Effect_size_type"] == "pearons_r", teil=KEINS),
    "kreativ": dict(datei="kreativ.csv", a="intelligence", muster=r"(?i)intelligence|\bIQ\b", b="creative achievement", r="ES", n="N", titel="Title", filter=lambda z: z["Aspect"] == "1",
                    teil=KEINS + r"|emotional|social|verbal|fluid|crystal"),
    **{f"aufschieben_{b}": dict(datei="aufschieben.xlsx", a="bedtime procrastination", muster=r"(?i)bedtime procrast|\bBPS?\b", b=b, r=f"Correlation BP {b.capitalize()}", n="Sample size correlation",
                                titel="Title", teil=KEINS) for b in ("depression", "anxiety", "stress")},
}


@contextmanager
def suchwoerter(s):
    alt = regeln.EINSAM, regeln.TEILMASS
    regeln.EINSAM, regeln.TEILMASS = s["muster"], s["teil"]
    try:
        yield
    finally:
        regeln.EINSAM, regeln.TEILMASS = alt


def zahl(roh) -> str:
    """Eine einzelne Zahl, sonst "". Excel speichert 0.36 teils als 0.35999999999999999; angezeigt werden 15 Stellen."""
    m = re.fullmatch(r"(?:r\s*=\s*)?([-−–]?\d*[.,]?\d+(?:[eE]-?\d+)?)", str(roh or "").strip())
    if not m:
        return ""
    t = re.sub("[−–]", "-", m[1]).replace(",", ".")
    if len(re.sub(r"\D", "", t)) > 15 or "e" in t.lower():
        t = format(Decimal(format(float(t), ".15g")), "f")
    return t


def norm(titel) -> str:
    return re.sub(r"[^a-z0-9]+", "", re.sub("<[^>]+>", "", str(titel)).lower())


def lies(s) -> list:
    p = HIER / "quelle" / s["datei"]
    if p.suffix == ".csv":
        return [{k.strip(): v for k, v in z.items()} for z in regeln.csv_datei(p)]
    kopf, *rest = list(blaetter(p.read_bytes()))[s.get("blatt", 0)][1]
    return [{kopf[c].strip(): str(v).strip() for c, v in z.items() if c in kopf} for z in rest]


def schluessel(s, z) -> str:
    if "titel" in s:
        return norm(z.get(s["titel"], ""))
    jahr = re.search(r"(?:19|20)\d\d", z.get(s["jahr"], ""))
    return "|".join(regeln.schluessel({"author": re.sub(r"([a-z])([A-Z])", r"\1 \2", z.get(s["autor"], "")), "year": jahr[0] if jahr else ""}))


def zeilen(name, s, roh) -> dict:
    """{Schluessel der Arbeit: [Zeile im Format der alten Pruefung]}; Kennung ist Datensatz und Zeilennummer der Datei."""
    aus = defaultdict(list)
    for nr, z in enumerate(roh, 2):
        r, b = zahl(z.get(s["r"])), re.sub(r"\{(.+)\}", lambda m: z.get(m[1], ""), s["b"])
        if s.get("filter", lambda z: True)(z) and r and abs(Decimal(r)) <= 1 and regeln.mass_ok(b):
            aus[schluessel(s, z)].append({"effect_id": f"{name}:{nr}", "ri": r, "ni": zahl(z.get(s["n"])), "Columna1": b})
    return aus


def main():
    manifest = json.loads((HIER / "manifest.json").read_text(encoding="utf-8"))
    for n, x in {**manifest["quelle"], **manifest["unveraendert"]}.items():
        p = HIER / "quelle" / n if n in manifest["quelle"] else HIER.parent / n
        assert hashlib.sha256(p.read_bytes()).hexdigest() == x["sha256"], n
    genutzt = set(json.loads((HIER / "fruehere_nutzung.json").read_text(encoding="utf-8"))["pmcids"])
    fest = list(csv.DictReader(open(ALT / "satz.csv", encoding="utf-8"), delimiter=";"))
    gute = {n: zeilen(n, s, lies(s)) for n, s in SAETZE.items()}
    wahl, liste, probe = {}, [], defaultdict(lambda: [0, 0])
    for a in csv.DictReader(open(HIER / "zuordnung_pmc.csv", encoding="utf-8"), delimiter=";"):
        p, n = a["pmcid"], a["datensatz"]
        s, datei, gruppe, grund = SAETZE[n], HIER / "volltexte" / f"{a['pmcid']}.xml", "", ""
        if a["frei_lizenziert"] != "Y":
            grund = "nicht frei lizenziert"
        elif not datei.exists() or "<body" not in (text := datei.read_text(encoding="utf-8")):
            grund = "kein Volltext"
        elif p in genutzt:
            grund = "schon früher verwendet"
        elif not gute[n].get(a["schluessel"]):
            grund = "keine verwendbare Zeile"
        else:
            assert hashlib.sha256(datei.read_bytes()).hexdigest() == manifest["volltexte"][p]["sha256"], p
            d = regeln.dokument.lade(text)
            with suchwoerter(s):
                gruppe, z, stellen, grund, f, m = regeln.pruefe_studie(d, gute[n][a["schluessel"]])
                if stellen:
                    t, x, y = stellen[0]
                    stellen = [regeln.basis.ort_text(o) for o in stellen] + regeln.absaetze_mit(d, regeln.basis.koeffizient(d.tabellen[t].zelle(x, y)))
            probe[n][0] += f
            probe[n][1] += m
            if gruppe:
                neu = {"pmcid": p, "gruppe": gruppe, "effect_id": z["effect_id"], "variable_a": s["a"], "variable_b": z["Columna1"], "stellen": " | ".join(stellen)}
                if p not in wahl or (neu["gruppe"], regeln.rang(z)) < (wahl[p]["gruppe"], regeln.rang(wahl[p])):
                    wahl[p] = neu
        liste.append({**a, "status": f"geeignet ({gruppe})" if gruppe else "ausgeschlossen", "grund": grund})
    satz = [{"datensatz": "einsamkeit", **z} for z in fest] + [{"datensatz": z["effect_id"].split(":")[0], **z} for _, z in sorted(wahl.items())]
    assert len({z["pmcid"] for z in satz}) == len(satz)
    for name, zz in (("studienliste.csv", liste), ("satz.csv", satz)):
        with open(HIER / name, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, list(zz[0]), delimiter=";", lineterminator="\n")
            w.writeheader()
            w.writerows(zz)
    z, f, m = Counter(x["gruppe"] for x in satz), sum(x[0] for x in probe.values()), sum(x[1] for x in probe.values())
    for k, v in sorted(Counter((x["datensatz"], x["status"], x["grund"]) for x in liste).items()):
        print(v, *k)
    print("K:", z["K"], "O:", z["O"], "| Gegenprobe neu:", f, "von", m, dict(probe))
    print("Schranken:", "erfüllt" if z["K"] >= 8 and z["O"] >= 5 and f <= 0.02 * m else "NICHT erfüllt, stoppen")


if __name__ == "__main__":
    main()
