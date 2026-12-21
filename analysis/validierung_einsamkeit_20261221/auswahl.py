"""Auswahl nach AUSWAHLREGELN.md. Nur Code entscheidet; ausgegeben werden Zaehlungen und Stellen, nie Werte. Ohne Modell, ohne Netz."""
import csv
import hashlib
import io
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

sys.dont_write_bytecode = True
HIER = Path(__file__).resolve().parent
sys.path[:0] = [str(HIER.parents[1]), str(HIER.parent / "validierung_blutdruck_20261220")]
import auswerten as basis                                    # eingefrorene Zahlenfunktionen
from research_agent.meta.extraktion_skills import dokument

ALLGEMEIN = set("""health self rated reported report score scores scale scales total index item items single measure measures questionnaire inventory survey status general
overall physical level levels number symptoms problems quality functional subscale with from based test time times past year years the and for of in on""".split())
EINSAM = r"(?i)lonel|\bUCLA\b"
TEILMASS = r"(?i)social|emotional|romantic|family|\bitem|subscale"
WELLE = r"(?i)\b[TW]\d\b|\bwave|baseline|follow-?\s?up|\btime\s?\d"
KORRELATION = r"(?i)correlat|pearson|spearman"
ANDERE_TABELLE = r"(?i)regress|partial|loading|odds|hazard|mediat|path (?:model|coeff|analy)"
SELBST = r"(?i)self[- ]?(?:rated|reported|perceived) health"
SELBST_GLEICH = SELBST + r"|(?:general|subjective|perceived) health|health status"
KOEFFIZIENT_IM_TEXT = r"(?i)correlation coefficient|(?<![a-z])(?:r|rs|ρ|rho)\s?(?:\(\d+\))?\s?[=<>]\s?[-−–]?\s?[01]?[.,]\d"
VERSCHIEBUNG = ("0.07", "0.11", "0.13", "-0.07")


def worte(text) -> set:
    return {w[:5] for w in re.findall(r"[a-z]{3,}", str(text).lower()) if w not in ALLGEMEIN}


def passt(mass: str, name: str, text: str) -> bool:
    """Gemeinsames Inhaltswort, im Artikel eingefuehrtes Kuerzel oder selbst eingeschaetzte Gesundheit als Ganzes."""
    if re.search(SELBST, mass) and re.search(SELBST_GLEICH, name) or worte(mass) & worte(name):
        return True
    for k in re.findall(r"\b[A-Z][A-Za-z]*[A-Z]\b", name):
        for m in re.finditer(r"((?:[\w'’-]+\s+){1,%d})\(\s?%s\b" % (len(k) + 2, re.escape(k)), text):
            if worte(mass) & worte(m[1]) or re.search(SELBST, mass) and re.search(SELBST_GLEICH, m[1]):
                return True
    return False


def zeilenname(t, z: int) -> str:
    return " / ".join(t.zeilenkopf(z))


def spaltenname(t, s: int) -> str:
    """Nummern nur ueber eine gleich nummerierte Zeile derselben Tabelle."""
    kopf = t.spaltenkopf(s)
    m = re.fullmatch(r"\(?(\d{1,2})\)?\.?", kopf[-1]) if kopf else None
    if not m:
        return " / ".join(kopf)
    ziele = [n for n in map(lambda z: zeilenname(t, z), t.datenzeilen()) if re.match(rf"\(?{m[1]}(?!\d)", n)]
    return " / ".join(kopf[:-1] + ziele) if len(ziele) == 1 else ""


def korrelationstabellen(d) -> list:
    def text(t):
        return " ".join([t.label, t.titel, t.fuss] + [" ".join(z) for z in t.gitter[:max(1, t.kopfzeilen)]])
    return [t for t in d.tabellen.values() if re.search(KORRELATION, text(t)) and not re.search(ANDERE_TABELLE, t.titel)]


def paarfelder(d, mass: str) -> dict:
    """{(Tabelle, beide Namen): [(Stelle, Wert)]} fuer alle Zahlenfelder zu Einsamkeit und diesem Mass."""
    aus = defaultdict(list)
    for t in korrelationstabellen(d):
        spalten = {s: spaltenname(t, s) for s in range(1, max(map(len, t.gitter)) + 1)}
        for z in t.datenzeilen():
            zn = zeilenname(t, z)
            for s, zelle in enumerate(t.gitter[z - 1], 1):
                sn, w = spalten[s], basis.zahlen(zelle)
                if not w or not zn or not sn or bool(re.search(EINSAM, zn)) == bool(re.search(EINSAM, sn)):
                    continue
                einsam, anderes = (zn, sn) if re.search(EINSAM, zn) else (sn, zn)
                if passt(mass, anderes, d.text):
                    aus[(t.kennung, einsam, anderes)].append(((t.kennung, z, s), basis.koeffizient(zelle) if len(w) == 1 else None))
    return aus


def suche_k(d, mass: str, betrag: str):
    """(Stellen, "") oder ([], Grund)."""
    felder = paarfelder(d, mass)
    if not felder:
        return [], "kein Feld mit passender Beschriftung"
    if len(felder) > 1:
        return [], "mehrere Felder passen zum Paar"
    (_, einsam, anderes), treffer = next(iter(felder.items()))
    if re.search(TEILMASS, einsam):
        return [], "Teilmaß der Einsamkeit"
    if re.search(WELLE, einsam + " " + anderes):
        return [], "Beschriftung mit Messzeitpunkt"
    werte = {w for _, w in treffer}
    if len(werte) != 1 or None in werte:
        return [], "Feld nennt mehrere Werte"
    if not basis.gleich(betrag.lstrip("-"), werte.pop().lstrip("-")):
        return [], "Betrag stimmt nicht mit der Zelle überein"
    return [o for o, _ in treffer], ""


def ohne_korrelation(d) -> bool:
    voll = d.text + "\n" + "\n".join(" ".join(z) for t in d.tabellen.values() for z in t.gitter)
    saetze = [s for _, t in d.absaetze.values() for s in re.split(r"(?<=[.!?])\s+", t)]
    return not (any(re.search(KORRELATION, " ".join([t.titel, t.fuss] + [" ".join(z) for z in t.gitter])) for t in d.tabellen.values())
                or re.search(KOEFFIZIENT_IM_TEXT, voll) or any(re.search(r"(?i)correlat", s) and re.search(r"\d?[.,]\d", s) for s in saetze))


def absaetze_mit(d, wert: str) -> list:
    """Weitere anerkannte Fundstellen: der Satz nennt den Wert und Einsamkeit."""
    return [p for p, (_, t) in d.absaetze.items() if any(wert in basis.zahlen(s) and re.search(EINSAM, s) for s in re.split(r"(?<=[.!?])\s+", t))]


def mass_ok(mass: str) -> bool:
    return bool(mass) and len(mass) <= 60 and not re.search(r"[()]", re.sub(r"\([A-Z][A-Za-z-]{1,9}\)", "", mass))


# --- Dateien ---

def csv_datei(p: Path) -> list:
    b = p.read_bytes()
    try:
        t = b.decode("utf-8-sig")
    except UnicodeDecodeError:
        t = b.decode("cp1252")
    kopf = t.split("\n", 1)[0]
    return [{k: (v or "").strip() for k, v in z.items() if k} for z in csv.DictReader(io.StringIO(t, newline=""), delimiter=";" if kopf.count(";") > kopf.count(",") else ",")]


def schluessel(z) -> tuple:
    name = unicodedata.normalize("NFKD", z["author"]).encode("ascii", "ignore").decode().lower().strip()
    return re.split(r"[\s,_&]", name)[0], z["year"]


def gute_zeilen(ausfuehrlich: list, veroeffentlicht: list) -> list:
    zahl, zahl2 = Counter(z["effect_id"] for z in ausfuehrlich), Counter(z["effect_id"] for z in veroeffentlicht)
    pub = {z["effect_id"]: (z["ri"], z["ni"]) for z in veroeffentlicht}
    return [z for z in ausfuehrlich if z["effect_id"] and zahl[z["effect_id"]] == zahl2[z["effect_id"]] == 1 and pub[z["effect_id"]] == (z["ri"], z["ni"])
            and basis.koeffizient(z["ri"]) and abs(Decimal(basis.koeffizient(z["ri"]))) <= 1
            and not re.search(r"(?i)delete", z["notes"] + " " + " ".join(v for k, v in z.items() if k.startswith("Columna") and k != "Columna1")) and mass_ok(z["Columna1"])]


def verschoben(betrag: str) -> list:
    stellen = max(2, len(betrag.partition(".")[2]))
    return [str(abs(Decimal(betrag) + Decimal(v)).quantize(Decimal(1).scaleb(-stellen))) for v in VERSCHIEBUNG]


def rang(z) -> str:
    return hashlib.sha256(("einsamkeit:" + z["effect_id"]).encode()).hexdigest()


def pruefe_studie(d, zeilen: list):
    """(Gruppe, CSV-Zeile, Stellen, Grund, Gegenproben bestanden, Gegenproben gesamt)."""
    ohne = ohne_korrelation(d)
    k, gruende, falsch, proben = [], [], 0, 0
    for z in sorted(zeilen, key=rang):
        betrag = basis.koeffizient(z["ri"]).lstrip("-")
        stellen, grund = suche_k(d, z["Columna1"], betrag)
        gruende.append(grund)
        if stellen:
            k.append((z, stellen))
        for v in verschoben(betrag):
            proben += 1
            falsch += bool(suche_k(d, z["Columna1"], v)[0])
    if k:
        return "K", k[0][0], k[0][1], "", falsch, proben
    if ohne:
        return "O", min(zeilen, key=rang), [], "", falsch, proben
    if not korrelationstabellen(d):
        return "", None, [], "keine auswertbare Korrelationstabelle, aber Korrelation im Text oder in anderer Tabelle", falsch, proben
    return "", None, [], Counter(gruende).most_common(1)[0][0], falsch, proben


def main():
    manifest = json.loads((HIER / "manifest.json").read_text(encoding="utf-8"))
    for n, x in manifest["csv"].items():
        assert hashlib.sha256((HIER / "quelle" / n).read_bytes()).hexdigest() == x["sha256"], n
    genutzt = set(json.loads((HIER / "fruehere_nutzung.json").read_text(encoding="utf-8"))["pmcids"])
    roh = csv_datei(HIER / "quelle" / "ausfuehrlich.csv")
    gut, artikel = defaultdict(list), defaultdict(set)
    for z in roh:
        artikel[schluessel(z)].add(z["article_id"])
    for z in gute_zeilen(roh, csv_datei(HIER / "quelle" / "veroeffentlicht.csv")):
        gut[schluessel(z)].append(z)
    liste, satz, falsch, proben = [], [], 0, 0
    for s in csv.DictReader(open(HIER / "zuordnung_pmc.csv", encoding="utf-8"), delimiter=";"):
        p, k, gruppe, grund = s["pmcid"], (s["erstautor"], s["jahr"]), "", ""
        datei = HIER / "volltexte" / f"{p}.xml"
        if s["frei_lizenziert"] != "Y":
            grund = "nicht frei lizenziert"
        elif not datei.exists() or "<body" not in (text := datei.read_text(encoding="utf-8")):
            grund = "kein Volltext"
        elif p in genutzt:
            grund = "schon früher verwendet"
        elif len(artikel[k]) != 1:
            grund = "Autor und Jahr in der CSV nicht eindeutig"
        elif not gut[k]:
            grund = "keine verwendbare CSV-Zeile"
        else:
            assert hashlib.sha256(datei.read_bytes()).hexdigest() == manifest["volltexte"][p]["sha256"], p
            d = dokument.lade(text)
            gruppe, z, stellen, grund, f, n = pruefe_studie(d, gut[k])
            falsch, proben = falsch + f, proben + n
            if gruppe:
                if stellen:
                    t, a, b = stellen[0]
                    stellen = [basis.ort_text(o) for o in stellen] + absaetze_mit(d, basis.koeffizient(d.tabellen[t].zelle(a, b)))
                satz.append({"pmcid": p, "gruppe": gruppe, "effect_id": z["effect_id"], "variable_a": "loneliness", "variable_b": z["Columna1"], "stellen": " | ".join(stellen)})
        liste.append({**s, "status": f"aufgenommen ({gruppe})" if gruppe else "ausgeschlossen", "grund": grund})
    for name, zeilen in (("studienliste.csv", liste), ("satz.csv", satz)):
        with open(HIER / name, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, list(zeilen[0]), delimiter=";", lineterminator="\n")
            w.writeheader()
            w.writerows(zeilen)
    zahl = Counter(x["gruppe"] for x in satz)
    print(Counter((x["status"], x["grund"]) for x in liste))
    print("K:", zahl["K"], "O:", zahl["O"], "| Gegenprobe:", falsch, "von", proben, "bestanden")
    print("Schranken:", "erfüllt" if zahl["K"] >= 8 and zahl["O"] >= 5 and falsch <= 0.02 * proben else "NICHT erfüllt, stoppen")


if __name__ == "__main__":
    main()
