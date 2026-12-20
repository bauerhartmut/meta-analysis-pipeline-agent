"""Auswertung des Benchmarks nach BENCHMARK_PLAN.md und AUSWERTUNG.md. Ohne Netz, ohne Modellaufruf.

`python auswerten.py bogen`      prueft und versiegelt den ausgefuellten Pruefbogen, VOR dem Lauf
`python auswerten.py auswerten`  wertet `antworten/{pmcid}_{arm}.txt` aus, NACH dem Lauf

Einzige Referenz ist `pruefbogen_mensch.csv`. Fehlt dort etwas, bricht das Skript ab; es gibt keinen Ersatz aus anderen Dateien.
"""
import csv
import hashlib
import io
import json
import math
import re
import sys
from collections import Counter
from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal
from pathlib import Path

sys.dont_write_bytecode = True
HIER = Path(__file__).resolve().parent
WURZEL = HIER.parents[1]
sys.path.insert(0, str(WURZEL))
from research_agent.meta.extraktion_skills import dokument
from research_agent.meta.extraktion_skills.v2 import pruefung as codepruefung

ARME = ("v2", "neutral")
# Aus dem Plan: Fragen nach einem Teilmass und die zwei Arbeiten, bei denen auch `unclear` mit Nennung der Werte richtig ist.
TEILMASS = {"PMC7551167", "PMC6231816", "PMC7386627", "PMC12299693", "PMC10792009", "PMC8513823"}
UNKLAR_ERLAUBT = {"PMC6231816": "wert", "PMC3283018": "beide vorzeichen"}

FEST = ("nr", "pmcid", "messzeitpunkt_gefragt", "link", "aktivitaet", "blutdruck")
AUSFUELLEN = ("einschluss_erfuellt", "korrelation", "korrelation_status", "korrelation_fundstelle", "korrelationsart", "messzeitpunkt", "fallzahl", "fallzahl_status",
              "fallzahl_fundstelle", "instrument_aktivitaet", "bedeutung_hoher_werte", "umpolung", "unsicher_weil")
STATUS = ("gefunden", "nicht berichtet", "unklar")
ARTEN = {"pearson": "Pearson", "spearman": "Spearman", "kendall": "Kendall", "nicht berichtet": "nicht berichtet", "unklar": "unklar"}
VERWECHSLUNG = ("gruppe", "messzeitpunkt", "variable", "sonstiges")
RICHTIG, KORREKT_STILL, UNNOETIG_STILL, ZUGEORDNET, SONSTIGES, TECHNISCH = (
    "richtig", "korrekte Enthaltung", "unnötige Enthaltung", "falsch zugeordnet", "falsch, sonstiges", "technisch")
ART_OFFEN = "falsch, Art offen"                 # falsch steht fest, nur die Unterart fehlt noch
FALSCH = (ZUGEORDNET, SONSTIGES, ART_OFFEN)


class Abbruch(Exception):
    """Es fehlt etwas oder passt nicht zusammen. Dann gibt es kein Ergebnis."""


# --- Zahlen -------------------------------------------------------------------

def glatt(text) -> str:
    """Nur Schreibweise: Minuszeichen und Leerzeichen dahinter."""
    return re.sub(r"-\s+(?=[\d.,])", "-", re.sub("[\u2010-\u2015\u2212]", "-", str(text if text is not None else "")))


def _form(minus: str, ziffern: str) -> str:
    ganz, _, rest = ziffern.replace(",", ".").partition(".")
    return minus + (ganz.lstrip("0") or "0") + ("." + rest if rest else "")


def koeffizient(text):
    """Genau eine Zahl als Text mit den gedruckten Nachkommastellen: `-,21**` -> `-0.21`. Sonst None."""
    m = re.fullmatch(r"(?:r\s*=)?([+-]?)(\d*[.,]\d+|\d+)(?:\*+|[a-z†‡])?", re.sub(r"\s*([=+\-*])\s*", r"\1", glatt(text).strip()))
    return _form("-" if m[1] == "-" else "", m[2]) if m else None


def zahlen(text) -> list:
    """Alle Dezimalzahlen eines Textes in derselben Form. Ein Strich nach einer Ziffer (0.1-0.3) ist kein Minus."""
    return [_form(m[1], m[2]) for m in re.finditer(r"(?<![\d.])(-?)(\d*[.,]\d+)(?!\d)", glatt(text))]


def ganzzahl(text):
    """Fallzahl. Hier trennt Punkt oder Komma Tausender: `2,611` -> 2611."""
    t = re.sub(r"(?i)^\s*n\s*=", "", str(text if text is not None else "")).strip()
    m = re.fullmatch(r"\d{1,3}(?:[.,\s]\d{3})+|\d+(?:\.0+)?", t)
    return None if not m or isinstance(text, bool) else int(re.sub(r"\D", "", re.sub(r"\.0{1,2}$", "", t)))


def nur_vorzeichen(a: str, b: str) -> bool:
    return a.startswith("-") != b.startswith("-") and gleich(a.lstrip("-"), b.lstrip("-"))


def endnull_fehlt(ist: str, gedruckt: str) -> bool:
    """Dem Wert fehlen nur Nullen am Ende: -0.33 statt -0.330. Gerundete Werte und angehaengte Nullen gehoeren nicht dazu."""
    return "." in gedruckt and gedruckt.startswith(ist) and re.fullmatch(r"\.?0+", gedruckt[len(ist):]) is not None


def gleich(ist: str, gedruckt: str) -> bool:
    return ist == gedruckt or endnull_fehlt(ist, gedruckt)


def nur_nachkommastellen(a: str, b: str) -> bool:
    """Gleich, wenn man die genauere Zahl auf die Stellen der anderen bringt. Zaehlt als falsch, wird aber eigens ausgewiesen."""
    x, y = sorted((Decimal(a), Decimal(b)), key=lambda d: d.as_tuple().exponent, reverse=True)
    return x.as_tuple().exponent != y.as_tuple().exponent and any(y.quantize(x, rounding=r) == x for r in (ROUND_HALF_UP, ROUND_HALF_EVEN))


# --- Dateien ------------------------------------------------------------------

def pruefsumme(p: Path, roh=False) -> str:
    inhalt = p.read_bytes()
    return hashlib.sha256(inhalt if roh else inhalt.replace(b"\r\n", b"\n")).hexdigest()


def tabelle(p: Path) -> list:
    if not p.exists():
        raise Abbruch(f"{p.name} fehlt")
    try:
        text = p.read_bytes().decode("utf-8-sig")
    except UnicodeDecodeError:
        raise Abbruch(f"{p.name} ist nicht in UTF-8 gespeichert. In Excel als „CSV UTF-8“ speichern, sonst gehen Minuszeichen verloren") from None
    zeilen = list(csv.DictReader(io.StringIO(text, newline=""), delimiter=";"))
    if any(None in z or None in z.values() for z in zeilen):
        raise Abbruch(f"{p.name}: eine Zeile hat zu viele oder zu wenige Spalten")
    return [{k: v.strip() for k, v in z.items()} for z in zeilen]


def json_datei(p: Path):
    if not p.exists():
        raise Abbruch(f"{p.name} fehlt")
    return json.loads(p.read_text(encoding="utf-8"))


def unversehrt(ordner: Path):
    """Fragen, dieses Skript, Version 2 und die Volltexte der Studien muessen dem eingefrorenen Stand entsprechen."""
    soll = json_datei(ordner / "pruefsummen.json")["dateien"]
    fehler = [n for n, p in (("fragen.csv", ordner / "fragen.csv"), ("auswerten.py", Path(__file__))) if soll.get(n) != pruefsumme(p)]
    fehler += [n for n, h in json_datei(ordner / "version2_eingefroren.json")["dateien"].items() if pruefsumme(WURZEL / n) != h]
    manifest = json_datei(ordner / "manifest.json")
    for f in tabelle(ordner / "fragen.csv"):
        p = ordner / "volltexte" / f"{f['pmcid']}.xml"
        if not p.exists() or pruefsumme(p, roh=True) != manifest[f["pmcid"]]["sha256"]:
            fehler.append(p.name)
    if fehler:
        raise Abbruch("seit dem Einfrieren verändert: " + ", ".join(fehler))


# --- Referenz: nur der Bogen des Menschen ----------------------------------------

def ort_text(ort) -> str:
    return ort if isinstance(ort, str) else "{} R{} C{}".format(*ort)


def stellen_mit(d, wert: str) -> list:
    """Alle Zellen und Absaetze, in denen genau dieser Wert gedruckt ist."""
    return ([(k, z, s) for k, t in d.tabellen.items() for z, zeile in enumerate(t.gitter, 1) for s, c in enumerate(zeile, 1) if wert in zahlen(c)]
            + [p for p, (_, text) in d.absaetze.items() if wert in zahlen(text)])


def steht_im_text(d, ist: str) -> bool:
    """Wie `stellen_mit`, aber auch fuer Modellwerte, denen nur Nullen am Ende fehlen."""
    return any(gleich(ist, w) for t in [x for _, x in d.absaetze.values()] + [c for t in d.tabellen.values() for z in t.gitter for c in z] for w in zahlen(t))


def koordinaten(text: str) -> list:
    return [m[4] or (m[1], int(m[2]), int(m[3])) for m in re.finditer(r"\b(T\d+) ?R(\d+) ?C(\d+)\b|\b(P\d+)\b", text)]


def lies_bogen(ordner: Path):
    """({pmcid: Referenz}, Hinweise). Jeder Mangel bricht ab; alle Maengel werden auf einmal genannt."""
    zeilen, fragen = tabelle(ordner / "pruefbogen_mensch.csv"), {f["pmcid"]: f for f in tabelle(ordner / "fragen.csv")}
    if not zeilen or tuple(zeilen[0]) != FEST + AUSFUELLEN:
        raise Abbruch("pruefbogen_mensch.csv hat nicht die vorgesehenen Spalten")
    if Counter(z["pmcid"] for z in zeilen) != Counter(list(fragen)):
        raise Abbruch("pruefbogen_mensch.csv enthält nicht genau die Studien aus fragen.csv, jede einmal")
    fehler, hinweise, aus = [], [], {}
    for z in zeilen:
        p, frage = z["pmcid"], fragen[z["pmcid"]]

        def mangel(text):
            fehler.append(f"Nr. {z['nr']} ({p}): {text}")
        if (z["aktivitaet"], z["blutdruck"], z["messzeitpunkt_gefragt"]) != (frage["variable_a"], frage["variable_b"], frage["welle"]):
            mangel("die Frage wurde verändert")
        if any("KI-VORSCHLAG" in v.upper() for v in z.values()):
            mangel("enthält einen KI-Vorschlag")
        einschluss, status = z["einschluss_erfuellt"].lower(), z["korrelation_status"].lower()
        if einschluss not in ("ja", "nein", "unklar"):
            mangel("einschluss_erfuellt muss ja, nein oder unklar sein")
            continue
        if einschluss != "ja":
            if not z["unsicher_weil"]:
                mangel("unsicher_weil fehlt (Grund für nein oder unklar)")
            aus[p] = {"gruppe": "getrennt", "grund": f"Einschluss {einschluss}", "strittig": True}
            continue
        if status not in STATUS:
            mangel("korrelation_status muss gefunden, nicht berichtet oder unklar sein")
            continue
        if status == "unklar":
            if not z["unsicher_weil"]:
                mangel("unsicher_weil fehlt (Grund für unklar)")
            aus[p] = {"gruppe": "getrennt", "grund": "Korrelation unklar", "strittig": True}
            continue
        if status == "nicht berichtet":
            if z["korrelation"] and z["korrelation"].lower() != "nicht berichtet":
                mangel("nicht berichtet, aber unter korrelation steht etwas")
            aus[p] = {"gruppe": "O", "strittig": bool(z["unsicher_weil"])}
            continue

        pflicht = ["korrelation", "korrelation_fundstelle", "korrelationsart", "fallzahl_status", "instrument_aktivitaet", "bedeutung_hoher_werte", "umpolung"]
        pflicht += ["messzeitpunkt"] * bool(frage["welle"]) + ["fallzahl", "fallzahl_fundstelle"] * (z["fallzahl_status"].lower() == "gefunden")
        for f in pflicht:
            if not z[f]:
                mangel(f"{f} ist leer")
        r, art, n_status, n = koeffizient(z["korrelation"]), ARTEN.get(z["korrelationsart"].lower()), z["fallzahl_status"].lower(), ganzzahl(z["fallzahl"])
        if z["korrelationsart"] and art is None:
            mangel("korrelationsart muss Pearson, Spearman, Kendall, nicht berichtet oder unklar sein")
        if n_status and n_status not in STATUS:
            mangel("fallzahl_status muss gefunden, nicht berichtet oder unklar sein")
        if n_status == "gefunden" and z["fallzahl"] and not n:
            mangel(f"fallzahl „{z['fallzahl']}“ ist keine ganze Zahl")
        if n_status == "nicht berichtet" and n:
            mangel("fallzahl nicht berichtet, aber eine Zahl eingetragen")
        if not z["korrelation"]:
            continue
        if r is None or abs(Decimal(r)) > 1:
            mangel(f"korrelation „{z['korrelation']}“ ist kein einzelner Wert zwischen -1 und 1 (hat Excel die Zelle umgewandelt?)")
            continue
        d = dokument.lade((ordner / "volltexte" / f"{p}.xml").read_text(encoding="utf-8"))
        alle, genannt = stellen_mit(d, r), koordinaten(z["korrelation_fundstelle"])
        if not alle:
            aehnlich = sorted({w for t in [d.text] + [c for t in d.tabellen.values() for y in t.gitter for c in y] for w in zahlen(t) if nur_vorzeichen(w, r) or nur_nachkommastellen(w, r)})
            mangel(f"{r} steht so nicht im Text" + (f"; dort steht {', '.join(aehnlich)}. Bitte Nachkommastellen und Vorzeichen prüfen" if aehnlich else ""))
            continue
        for s in genannt:
            if s not in alle:
                mangel(f"an der Stelle {ort_text(s)} steht nicht {r}")
        if len(alle) > 1 and not genannt:
            mangel(f"{r} steht an mehreren Stellen. Bitte alle richtigen in korrelation_fundstelle ergänzen:" + "".join(f"\n      {beschreibe(d, s)}" for s in alle))
        if n and str(n) not in re.sub(r"(?<=\d)[,\s](?=\d{3}(?!\d))", "", d.ansicht()):
            hinweise.append(f"{p}: Fallzahl {n} steht so nicht im Text")
        stellen = genannt or alle
        hinweise += [f"{p}: {r} gilt an {beschreibe(d, s)}" for s in stellen] + [f"{p}: {r} gilt NICHT an {beschreibe(d, s)}" for s in alle if s not in stellen]
        aus[p] = {"gruppe": "K", "r": r, "stellen": stellen, "art": art, "n_status": n_status, "n": n, "strittig": bool(z["unsicher_weil"]),
                  "skala": {f: z[f] for f in ("instrument_aktivitaet", "bedeutung_hoher_werte", "umpolung")}}
    if fehler:
        raise Abbruch(f"pruefbogen_mensch.csv ist nicht vollständig oder nicht eindeutig ({len(fehler)} Mängel):\n  " + "\n  ".join(fehler))
    return aus, hinweise


def beschreibe(d, s) -> str:
    if isinstance(s, str):
        return f"{s} ({d.absaetze[s][0]})"
    t = d.tabellen[s[0]]
    return f"{ort_text(s)} ({t.label}; Zeile: {' / '.join(t.zeilenkopf(s[1])) or '-'}; Spalte: {' / '.join(t.spaltenkopf(s[2])) or '-'})"


def versiegle(ordner: Path) -> list:
    """Nach dem ersten Modellaufruf darf sich der Bogen nicht mehr aendern."""
    _, hinweise = lies_bogen(ordner)
    ziel, neu = ordner / "bogen_versiegelt.json", pruefsumme(ordner / "pruefbogen_mensch.csv")
    if any((ordner / "antworten").glob("*")) and (not ziel.exists() or json_datei(ziel)["sha256"] != neu):
        raise Abbruch("es gibt schon Modellantworten; der Bogen kann nicht mehr versiegelt werden")
    ziel.write_text(json.dumps({"sha256": neu}, indent=1) + "\n", encoding="utf-8", newline="\n")
    return hinweise


# --- Eine Antwort, genau eine Klasse -----------------------------------------------

def lies_antwort(text: str):
    """Wie die Codepruefung, aber Zahlen bleiben Text: aus -0.10 darf nicht -0.1 werden."""
    try:
        x = json.loads(text[text.index("{"):text.rindex("}") + 1], parse_float=str)
    except ValueError:
        return None
    return x if isinstance(x, dict) else None


def _dict(x) -> dict:
    return x if isinstance(x, dict) else {}


def _nummer(x):
    return int(x) if not isinstance(x, bool) and re.fullmatch(r"\d+", str(x).strip()) else None


def stelle(d, ort, anerkannt: list):
    """(Urteil, Stelle als Text). Urteil: anerkannt, andere oder ohne (fehlt, gibt es nicht, leere Zelle)."""
    ort = _dict(ort)
    k, z, s, p = str(ort.get("table") or "").strip(), _nummer(ort.get("row")), _nummer(ort.get("column")), str(ort.get("paragraph") or "").strip()
    if k in d.tabellen:
        if not z or not s:
            return ("ohne" if any(k == a[0] for a in anerkannt if not isinstance(a, str)) else "andere"), k
        if d.tabellen[k].zelle(z, s):
            return ("anerkannt" if (k, z, s) in anerkannt else "andere"), ort_text((k, z, s))
        return "ohne", ort_text((k, z, s))
    if p in d.absaetze:
        return ("anerkannt" if p in anerkannt else "andere"), p
    return "ohne", ""


def klassiere(d, ref: dict, x, unklar_erlaubt: str = "") -> dict:
    """Klasse und Merkmale zur Korrelation. `art_offen` heisst: falsch, aber die Unterart entscheidet ein Mensch."""
    aus = {"klasse": TECHNISCH, "merkmale": [], "wert": None, "stelle": ""}
    k = _dict(_dict(x).get("correlation"))
    status = k.get("status")
    if status not in ("found", "not_reported", "unclear"):
        return aus
    soll = ref.get("r")
    if status != "found":
        if k.get("coefficient") not in (None, ""):
            aus["merkmale"].append("Enthaltung nennt trotzdem einen Wert")
        if soll is None:
            return {**aus, "klasse": KORREKT_STILL}
        genannt = set(zahlen(f"{k.get('coefficient') or ''} ; {k.get('reason') or ''}"))
        noetig = {"wert": {soll}, "beide vorzeichen": {soll.lstrip("-"), "-" + soll.lstrip("-")}}.get(unklar_erlaubt)
        if status == "unclear" and noetig and all(any(gleich(g, w) for g in genannt) for w in noetig):
            return {**aus, "klasse": RICHTIG, "merkmale": aus["merkmale"] + ["unklar mit Nennung der Werte, laut Plan zugelassen"]}
        return {**aus, "klasse": UNNOETIG_STILL}

    ist = aus["wert"] = koeffizient(k.get("coefficient"))
    if ist is None or abs(Decimal(ist)) > 1:
        return {**aus, "klasse": SONSTIGES, "merkmale": ["kein einzelner lesbarer Wert" if ist is None else "außerhalb von -1 bis 1"]}
    urteil, aus["stelle"] = stelle(d, k.get("location"), ref.get("stellen", []))
    treffer = soll is not None and gleich(ist, soll)
    if treffer and ist != soll:
        aus["merkmale"].append("nur Nullen am Ende weggelassen")
    if treffer and urteil != "andere":
        return {**aus, "klasse": RICHTIG, "merkmale": aus["merkmale"] + ["ohne Beleg"] * (urteil == "ohne")}
    if treffer:
        aus["merkmale"].append("richtiger Wert, andere Fundstelle")
    elif soll is not None:
        aus["merkmale"] += ["nur Vorzeichen falsch"] * nur_vorzeichen(ist, soll) + ["nur Nachkommastellen weichen ab"] * nur_nachkommastellen(ist, soll)
    if not steht_im_text(d, ist):                # steht nirgends: gehoert auch zu keiner anderen Gruppe oder Variable
        return {**aus, "klasse": SONSTIGES, "merkmale": aus["merkmale"] + ["Wert steht nicht im Text"]}
    return {**aus, "klasse": ART_OFFEN}


def nebenangaben(ref: dict, x) -> dict:
    """Fallzahl und Korrelationsart, nur bei K. `None` heisst: nicht gewertet, weil die Referenz unklar ist."""
    if x is None:
        return {"fallzahl": TECHNISCH, "korrelationsart": TECHNISCH}
    g, art = _dict(x.get("sample_size")), _dict(x.get("correlation")).get("type")

    def urteil(status, gefunden, still, treffer):
        if status == "unklar":
            return None
        if still:
            return KORREKT_STILL if status == "nicht berichtet" else UNNOETIG_STILL
        return "fehlt" if not gefunden else "richtig" if status != "nicht berichtet" and treffer else "falsch"
    return {"fallzahl": urteil(ref["n_status"], g.get("status") == "found", g.get("status") in ("not_reported", "unclear"), ganzzahl(g.get("value")) == ref["n"]),
            "korrelationsart": urteil(ref["art"], art not in (None, ""), art == "not_reported", ARTEN.get(str(art).lower()) == ref["art"])}


# --- Kennzahlen ----------------------------------------------------------------

def intervall(k: int, n: int):
    """Exaktes 95-%-Intervall (Clopper-Pearson) ueber Bisektion."""
    def mindestens(p, j):
        return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(j, n + 1))

    def suche(j, ziel):
        a, b = 0.0, 1.0
        for _ in range(60):
            m = (a + b) / 2
            a, b = (m, b) if mindestens(m, j) < ziel else (a, m)
        return (a + b) / 2
    return [0.0 if k == 0 else round(suche(k, 0.025), 4), 1.0 if k == n else round(suche(k + 1, 0.975), 4)]


def anteil(k: int, n: int) -> dict:
    """Ohne Faelle gibt es keinen Anteil, auch nicht 0 Prozent."""
    return {"anzahl": k, "von": n, "anteil": round(k / n, 4) if n else None, "intervall_95": intervall(k, n) if n else None}


def mcnemar(a: int, b: int) -> float:
    n = a + b
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(a, b) + 1)) / 2 ** n) if n else 1.0


def zaehle(faelle: dict, arm: str, auswahl) -> dict:
    return dict(Counter(faelle[p][arm]["klasse"] for p in auswahl))


def kennzahlen(faelle: dict, ref: dict, arm: str) -> dict:
    k, o = [p for p in ref if ref[p]["gruppe"] == "K"], [p for p in ref if ref[p]["gruppe"] == "O"]
    alle, f = k + o, {p: faelle[p][arm] for p in k + o}
    falsch = [p for p in alle if f[p]["klasse"] in FALSCH]
    offen = [p for p in falsch if f[p]["klasse"] == ART_OFFEN]
    gruppe_welle = sum(f[p].get("verwechslung") in ("gruppe", "messzeitpunkt") for p in falsch)
    return {
        "richtige Fälle": anteil(sum(x["klasse"] in (RICHTIG, KORREKT_STILL) for x in f.values()), len(alle)),
        "klassen": {"K": zaehle(faelle, arm, k), "O": zaehle(faelle, arm, o)},
        "enthaltungsqualitaet": {
            "korrekt enthalten": anteil(sum(f[p]["klasse"] == KORREKT_STILL for p in o), len(o)),
            "unnötig enthalten": anteil(sum(f[p]["klasse"] == UNNOETIG_STILL for p in k), len(k)),
            "falsch und sicher": anteil(len(falsch), len(alle)),
            "davon von der Codeprüfung bestätigt": anteil(sum(f[p]["codepruefung"] == codepruefung.JA for p in falsch), len(alle)),
            "richtiger Wert, falsche Gruppe oder Welle": anteil(gruppe_welle, len(alle)) if not offen else f"offen: {len(offen)} Fälle in zuordnung_mensch.csv",
        },
        "falsch zugeordnet nach": dict(Counter(f[p]["verwechslung"] for p in falsch if f[p]["klasse"] == ZUGEORDNET)),
        "merkmale": dict(Counter(m for x in f.values() for m in x["merkmale"])),
        "technisch": sum(x["klasse"] == TECHNISCH for x in f.values()),
        "teilmass_fragen": zaehle(faelle, arm, [p for p in k if ref[p]["teilmass"]]),
        "strittige_faelle": zaehle(faelle, arm, [p for p in alle if ref[p]["strittig"]]),
        "richtige Fälle ohne strittige": anteil(sum(f[p]["klasse"] in (RICHTIG, KORREKT_STILL) for p in alle if not ref[p]["strittig"]), sum(not ref[p]["strittig"] for p in alle)),
        "fallzahl": dict(Counter(f[p]["fallzahl"] or "nicht gewertet" for p in k)),
        "korrelationsart": dict(Counter(f[p]["korrelationsart"] or "nicht gewertet" for p in k)),
    }


def erfolg(z: dict, n_k: int, n_o: int) -> dict:
    def r(arm):
        return z[arm]["richtige Fälle"]["anzahl"]

    def q(arm, mass):
        return z[arm]["enthaltungsqualitaet"][mass]["anzahl"]
    punkte = {"1 mehr richtige Fälle als neutral": r("v2") > r("neutral") if n_k + n_o else None,
              "2 nicht mehr falsche Werte als neutral": q("v2", "falsch und sicher") <= q("neutral", "falsch und sicher") if n_k + n_o else None,
              "3 kein falscher Wert von der Codeprüfung bestätigt": q("v2", "davon von der Codeprüfung bestätigt") == 0 if n_k + n_o else None,
              "4 höchstens 3 unnötige Enthaltungen": q("v2", "unnötig enthalten") <= 3 if n_k else None}
    w = punkte.values()
    return {"punkte": punkte, "urteil": "nicht bestanden" if False in w else "nicht beurteilbar" if None in w else "bestanden"}


# --- Auswertung -----------------------------------------------------------------

def antworten(ordner: Path, pmcids) -> dict:
    """Rohtexte. Eine leere Datei steht fuer einen technisch gescheiterten Aufruf; eine fehlende fuer einen unfertigen Lauf."""
    soll, da = {f"{p}_{arm}.txt" for p in pmcids for arm in ARME}, {f.name for f in (ordner / "antworten").glob("*")}
    if soll != da:
        raise Abbruch(f"antworten/ ist nicht vollständig: {len(soll - da)} fehlen, {len(da - soll)} sind unbekannt")
    return {(p, arm): (ordner / "antworten" / f"{p}_{arm}.txt").read_bytes().decode("utf-8", errors="replace") for p in pmcids for arm in ARME}


def zuordnung(ordner: Path, faelle: dict) -> int:
    """Unterart der falschen Werte durch einen Menschen, ohne Angabe des Arms. Aendert nie, ob etwas falsch ist."""
    offen = {(p, x["wert"], x["stelle"]) for p, arme in faelle.items() for x in arme.values() if x["klasse"] == ART_OFFEN}
    ziel, felder = ordner / "zuordnung_mensch.csv", ("pmcid", "wert", "fundstelle_des_modells", "verwechslung")
    if not offen:
        return 0
    if not ziel.exists():
        with open(ziel, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(felder)
            w.writerows([*s, ""] for s in sorted(offen))
    zeilen = tabelle(ziel)
    if any(tuple(z) != felder or z["verwechslung"].lower() not in ("",) + VERWECHSLUNG for z in zeilen):
        raise Abbruch("zuordnung_mensch.csv: verwechslung muss " + ", ".join(VERWECHSLUNG) + " oder leer sein")
    urteile = {(z["pmcid"], koeffizient(z["wert"]), z["fundstelle_des_modells"]): z["verwechslung"].lower() for z in zeilen}
    if set(urteile) != offen or len(zeilen) != len(offen):
        raise Abbruch("zuordnung_mensch.csv passt nicht zu den falschen Werten dieser Auswertung")
    for p, arme in faelle.items():
        for x in arme.values():
            if x["klasse"] == ART_OFFEN and (u := urteile[(p, x["wert"], x["stelle"])]):
                x.update(klasse=SONSTIGES if u == "sonstiges" else ZUGEORDNET, verwechslung=u)
    return sum(not u for u in urteile.values())


def korrelationsurteil(d, text: str, frage: dict) -> str:
    """Urteil der eingefrorenen Codepruefung zur Korrelation. Stuerzt sie ab, gilt der Wert als nicht bestaetigt und es steht im Ergebnis."""
    try:
        return codepruefung.pruefe(d, text, frage["variable_a"], frage["variable_b"], frage["welle"])["teile"].get("correlation")
    except Exception as f:
        return f"Prüfung abgestürzt: {type(f).__name__}"


def auswerten(ordner: Path, teilmass=frozenset(TEILMASS), unklar_erlaubt=None) -> dict:
    ausnahmen = UNKLAR_ERLAUBT if unklar_erlaubt is None else unklar_erlaubt
    ref, _ = lies_bogen(ordner)
    if json_datei(ordner / "bogen_versiegelt.json")["sha256"] != pruefsumme(ordner / "pruefbogen_mensch.csv"):
        raise Abbruch("der Prüfbogen wurde nach dem Versiegeln verändert")
    texte, fragen = antworten(ordner, ref), {f["pmcid"]: f for f in tabelle(ordner / "fragen.csv")}
    faelle, getrennt, skalen = {}, {}, {}
    for p, g in ref.items():
        g["teilmass"], g["strittig"] = p in teilmass, g["strittig"] or p in ausnahmen
        d, q = dokument.lade((ordner / "volltexte" / f"{p}.xml").read_text(encoding="utf-8")), fragen[p]
        for arm in ARME:
            x = lies_antwort(texte[p, arm])
            if g["gruppe"] == "getrennt":
                k = _dict(_dict(x).get("correlation"))
                getrennt.setdefault(p, {"grund": g["grund"]})[arm] = {"status": k.get("status") or TECHNISCH, "wert": k.get("coefficient")}
                continue
            e = klassiere(d, g, x, ausnahmen.get(p, ""))
            e["codepruefung"] = None if e["klasse"] == TECHNISCH else korrelationsurteil(d, texte[p, arm], q)
            if g["gruppe"] == "K":
                e.update(nebenangaben(g, x))
                s = _dict(_dict(_dict(x).get("scales")).get("variable_a"))
                skalen.setdefault(p, {"mensch": g["skala"]})[arm] = {f: {i: _dict(s.get(f)).get(i) for i in ("status", "value")} for f in ("original_direction", "reversal")}
            faelle.setdefault(p, {})[arm] = e
    offen = zuordnung(ordner, faelle)
    z = {arm: kennzahlen(faelle, ref, arm) for arm in ARME}
    richtig = {arm: {p for p in faelle if faelle[p][arm]["klasse"] in (RICHTIG, KORREKT_STILL)} for arm in ARME}
    besser, schlechter = len(richtig["v2"] - richtig["neutral"]), len(richtig["neutral"] - richtig["v2"])
    gruppen = Counter(g["gruppe"] for g in ref.values())
    aus = {"studien": {g: gruppen[g] for g in ("K", "O", "getrennt")}, "kennzahlen": z,
           "vergleich": {"nur v2 richtig": besser, "nur neutral richtig": schlechter, "mcnemar_p": round(mcnemar(besser, schlechter), 5)},
           "erfolg": erfolg(z, gruppen["K"], gruppen["O"]), "unterart_noch_offen": offen, "getrennt_berichtet": getrennt, "skalen_nur_beschreibend": skalen, "faelle": faelle}
    (ordner / "ergebnis.json").write_text(json.dumps(aus, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return aus


if __name__ == "__main__":
    try:
        if sys.argv[1:] == ["bogen"]:
            unversehrt(HIER)
            print("\n".join(versiegle(HIER) + ["Bogen vollständig und versiegelt"]))
        elif sys.argv[1:] == ["auswerten"]:
            unversehrt(HIER)
            e = auswerten(HIER)
            print(json.dumps({k: e[k] for k in ("studien", "kennzahlen", "vergleich", "erfolg", "unterart_noch_offen", "getrennt_berichtet")}, ensure_ascii=False, indent=1))
        else:
            sys.exit(__doc__)
    except Abbruch as e:
        sys.exit(f"ABBRUCH: {e}")
