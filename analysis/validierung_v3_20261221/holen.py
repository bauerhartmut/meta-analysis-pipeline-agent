"""Zuordnung zu PMC und Abruf der Volltexte nach REGELN.md. `python -I holen.py zuordnen|volltexte`
Hoechstens 3 Versuche je Abruf (Pausen 10 und 40 s). Schon benutzte Arbeiten werden gar nicht erst geladen. Titel bleiben lokal."""
import csv
import hashlib
import json
import re
import sys
import time
import unicodedata
import urllib.parse
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

sys.dont_write_bytecode = True
HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER))
import datensaetze as ds

ds.suche.VERSUCHE = 1
FELDER = ["datensatz", "schluessel", "weg", "pmcid", "frei_lizenziert", "grund"]


def abruf(url):
    for pause in (10, 40, 0):
        b, g = ds.suche.hole(url)
        if b is not None or g.startswith("HTTP 4") and g != "HTTP 429":
            break
        time.sleep(pause)
    return b, g


def ascii_klein(t) -> str:
    return unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower().strip()


def vergleich(k: str) -> str:
    """Erstautor|Jahr ohne Binde-, Trenn- und Satzzeichen, weil Verlage sie verschieden setzen."""
    return re.sub(r"[^a-z0-9|]", "", k)


def literatur(xml: str) -> dict:
    """{Erstautor|Jahr: [Angaben]} der Literaturliste. Fehlen Felder, gelten Text und Suchlink des Verlags."""
    aus = defaultdict(list)
    for ref in ET.fromstring(xml).iter("ref"):
        text = " ".join("".join(ref.itertext()).split())
        ziele = {v: next((w for k, w in e.attrib.items() if k.endswith("href")), "") for e in ref.iter("ext-link") if (v := e.get("ext-link-type")) in ("pmid", "doi")}
        links = [v for e in ref.iter() for k, v in e.attrib.items() if k.endswith("href")]
        such = next((urllib.parse.parse_qs(v, separator="&") for v in links if "publication_year=" in v), {})
        name, jahr, titel = (ref.find(".//" + f) for f in ("surname", "year", "article-title"))
        name = "".join(name.itertext()) if name is not None else re.sub(r"^[\d.\s]+", "", text)
        jahr = "".join(jahr.itertext()) if jahr is not None else such.get("publication_year", [""])[0]
        titel = "".join(titel.itertext()) if titel is not None else such.get("title", [""])[0]
        ids = ziele | {i.get("pub-id-type"): (i.text or "").strip() for i in ref.iter("pub-id")}
        doi = ids.get("doi") or next((urllib.parse.unquote(v.split("doi.org/")[1]) for v in links if "doi.org/" in v), "")
        j = re.search(r"(?:19|20)\d\d", jahr)
        erst = re.split(r"[\s,_&]", ascii_klein(name.lstrip("*† ")))[0]
        if j and erst:
            aus[vergleich(f"{erst}|{j[0]}")].append({"pmid": ids.get("pmid", ""), "doi": doi, "titel": titel})
    return aus


def suche_pmc(angabe: dict):
    """(Weg, Treffer oder None, Fehler). PMID, dann DOI, dann gleicher normalisierter Titel."""
    fragen = [("pmid", f'EXT_ID:{angabe["pmid"]} AND SRC:MED')] if angabe.get("pmid", "").isdigit() else []
    fragen += [("doi", f'DOI:"{angabe["doi"]}"')] if angabe.get("doi") else []
    titel = re.sub(r"<[^>]+>|[\"\\]", " ", angabe.get("titel", "")).strip(" .")
    fragen += [("titel", f'TITLE:"{titel}"')] if len(titel) > 15 else []
    for weg, q in fragen:
        b, g = abruf(ds.suche.EPMC + "search?" + urllib.parse.urlencode({"query": q, "format": "json", "pageSize": 25}))
        if b is None:
            return weg, None, g
        t = json.loads(b)["resultList"]["result"]
        if weg == "titel":
            t = [x for x in t if ds.erweitert.norm(x.get("title", "")) == ds.erweitert.norm(titel)]
        if t:
            return weg, next((x for x in t if x.get("pmcid")), t[0]), ""
    return "", None, ""


def zuordnen():
    """Schon zugeordnete Datensaetze bleiben unveraendert stehen; gefragt wird nur nach neuen."""
    aus, gesehen = liste() if (HIER / "zuordnung_pmc.csv").exists() else [], {}
    fertig = {z["datensatz"] for z in aus}
    for name, s in ds.SAETZE.items():
        if name in fertig:
            continue
        roh = ds.lies(s)
        titel = {ds.schluessel(s, z): s["titel"](z) for z in roh} if "titel" in s else {}
        lit = {} if titel else literatur((HIER / "zwischenspeicher" / f"{s['meta']}.xml").read_text(encoding="utf-8"))
        for k in ds.zeilen(name, s, roh):
            f = dict.fromkeys(FELDER, "") | {"datensatz": name, "schluessel": hashlib.sha256(k.encode()).hexdigest()[:16]}
            angaben = [{"titel": titel[k]}] if titel else lit.get(vergleich(k), [])
            if len(angaben) != 1:
                f["grund"] = "nicht in der Literaturliste" if not angaben else "Erstautor und Jahr treffen mehrere Arbeiten"
            else:
                a = json.dumps(angaben[0], sort_keys=True)
                if a not in gesehen:
                    gesehen[a] = suche_pmc(angaben[0])
                weg, t, fehler = gesehen[a]
                f["weg"] = weg
                f["grund"] = f"Abruf gescheitert: {fehler}" if fehler else "nicht in Europe PMC gefunden" if not t else "" if t.get("pmcid") else "kein Volltext in PMC"
                if t and t.get("pmcid"):
                    f |= {"pmcid": t["pmcid"], "frei_lizenziert": t.get("isOpenAccess", "")}
            aus.append(f)
        print(name, Counter(x["grund"] or "in PMC" for x in aus if x["datensatz"] == name), flush=True)
    with open(HIER / "zuordnung_pmc.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, FELDER, delimiter=";", lineterminator="\n")
        w.writeheader()
        w.writerows(aus)


def liste():
    return list(csv.DictReader(open(HIER / "zuordnung_pmc.csv", encoding="utf-8"), delimiter=";"))


def zugelassen(zeilen: list) -> set:
    """REGELN.md, Aufnahme Nr. 4: Metaanalysen mit mindestens 3 verschiedenen frei lizenzierten Arbeiten in PMC (frueher benutzte zaehlen hier mit)."""
    je = defaultdict(set)
    for z in zeilen:
        if z["frei_lizenziert"] == "Y":
            je[ds.SAETZE[z["datensatz"]]["meta"]].add(z["pmcid"])
    return {m for m, p in je.items() if len(p) >= 3}


def genutzt() -> set:
    return set((HIER / "zwischenspeicher/genutzt.txt").read_text(encoding="utf-8").split())


def volltexte():
    (HIER / "volltexte").mkdir(exist_ok=True)
    alt, stand, summen = genutzt(), {}, {}
    dabei = zugelassen(liste())
    for p in sorted({z["pmcid"] for z in liste() if z["frei_lizenziert"] == "Y" and ds.SAETZE[z["datensatz"]]["meta"] in dabei}):
        datei = HIER / "volltexte" / f"{p}.xml"
        if p in alt:
            stand[p] = "schon früher verwendet"
            continue
        if not datei.exists():
            b, g = abruf(ds.suche.EPMC + f"{p}/fullTextXML")
            if b is None:
                stand[p] = f"Abruf gescheitert: {g}"
                continue
            datei.write_bytes(b)
        stand[p], summen[p] = "geladen", hashlib.sha256(datei.read_bytes()).hexdigest()
    ds.suche.schreib("volltexte.json", {"schon_benutzt_gesamt": len(alt), "schon_benutzt_sha256": hashlib.sha256("\n".join(sorted(alt)).encode()).hexdigest(), "stand": stand, "sha256": summen})
    print(Counter(stand.values()))


if __name__ == "__main__":
    {"zuordnen": zuordnen, "volltexte": volltexte}[sys.argv[1]]()
