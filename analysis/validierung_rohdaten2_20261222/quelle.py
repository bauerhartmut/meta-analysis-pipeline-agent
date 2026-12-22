"""Suche und Abruf nach REGELN.md. `python quelle.py suche|haupt ANFANG ANZAHL NAME`
Downloads sind ungepruefte Daten: Sie werden nur gelesen, nie ausgefuehrt. Volltexte und Rohdaten bleiben lokal."""
import hashlib
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
HIER = Path(__file__).resolve().parent
REPO = HIER.parents[1]
ZW = HIER / "zwischenspeicher"
EPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest/"
ALT = HIER.parent / "validierung_rohdaten_20261222"
DATEN = '("within the paper and its Supporting Information" OR "within the manuscript and its Supporting Information" OR "raw data are available in the Supplemental" OR "raw data is available in the Supplemental" OR "raw measurements are available in the Supplemental" OR "raw data are provided in the Supplementa" OR "minimal data set")'
DATEN2 = '("S1 Dataset" OR "S1 Data" OR "S2 Dataset" OR "S1 Raw data" OR "minimal dataset" OR "data are available as supplementary" OR "dataset is available as a supplementary" OR "dataset supporting the conclusions of this article is included within the article and its additional files" OR "data are included in the additional files" OR "raw data file" OR "dataset is provided as supplementary")'
KORR = '("correlation matrix" OR "bivariate correlations" OR "Pearson correlations" OR "intercorrelations" OR "zero-order correlations" OR "correlations among" OR "correlations between")'
FELD = '(questionnaire OR scale OR inventory)'
GRUND = "OPEN_ACCESS:y AND IN_EPMC:y AND HAS_SUPPL:y"
ABFRAGEN = [f"{GRUND} AND {DATEN} AND {KORR} NOT {FELD}", f"{GRUND} AND {DATEN2} AND {KORR} NOT {DATEN}"]
KORR2 = '("correlation analysis" OR "correlation coefficients" OR "Pearson correlation" OR "Spearman correlation" OR "correlations of" OR "inter-correlations" OR "correlation table")'
JAHRE = [(2006, 2015), (2016, 2017), (2018, 2018), (2019, 2019), (2020, 2020), (2021, 2021), (2022, 2022), (2023, 2023), (2024, 2024), (2025, 2026)]
ABFRAGEN2 = [f"{GRUND} AND {DATEN} AND {KORR2} NOT {KORR} AND FIRST_PDATE:[{a}-01-01 TO {b}-12-31]" for a, b in JAHRE]          # Nachtrag in REGELN.md: nur mehr Vorrat, gleiche Auswahl
ENDUNG = re.compile(r"(?i)\.(sav|zsav|dta|csv|tsv|xlsx)$")
MAX = 15_000_000


def hole(url, grenze=60_000_000):
    grund = ""
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "python-urllib", "Accept": "*/*"}), timeout=60) as a:
                b = a.read(grenze + 1)
                return (b, "") if len(b) <= grenze else (None, "zu gross")
        except urllib.error.HTTPError as e:
            grund = f"HTTP {e.code}"
            if e.code != 429 and e.code < 500:
                break
        except Exception as e:
            grund = type(e).__name__
        time.sleep(3 * (i + 1))
    return None, grund


MUSTER = re.compile(rb"PMC\d{5,9}")
PROGRAMME = re.compile(r"^(\.git|\.venv.*|\.r-env.*|\.R-cran|node_modules|__pycache__)$")


def suche():
    protokoll, alle = [], {}

    def eine(q):
        zeiger, aus, gesamt = "*", {}, None
        while True:
            b, g = hole(EPMC + "search?" + urllib.parse.urlencode({"query": q, "format": "json", "pageSize": 1000, "cursorMark": zeiger}))
            if b is None:
                return aus, gesamt, g
            x = json.loads(b)
            gesamt, tr = x["hitCount"], x["resultList"]["result"]
            aus.update({t["pmcid"]: {"titel": t.get("title", ""), "zeitschrift": t.get("journalTitle", ""), "jahr": t.get("pubYear", "")} for t in tr if t.get("pmcid")})
            if len(tr) < 1000 or x.get("nextCursorMark") in (None, zeiger):
                return aus, gesamt, ""
            zeiger = x["nextCursorMark"]
    with ThreadPoolExecutor(3) as e:
        for q, (aus, n, g) in zip(ABFRAGEN, e.map(eine, ABFRAGEN)):
            protokoll.append({"abfrage": q, "treffer": n, "gelesen": len(aus), "fehler": g})
            alle.update(aus)
            print(n, len(aus), g)
    a = json.loads((ALT / "suche.json").read_text())["reihenfolge"]
    titel = {**json.loads((ALT / "zwischenspeicher/titel.json").read_text(encoding="utf-8")), **alle}
    gesperrt = set(json.loads((ALT / "zwischenspeicher/bekannt.json").read_text())) | set(a[:6120])
    neu = (set(alle) | set(a[6120:])) - gesperrt
    ist_one = lambda p: titel.get(p, {}).get("zeitschrift", "").lower() == "plos one"
    neu = sorted(neu, key=lambda p: (ist_one(p), hashlib.sha256(("satz2:" + p).encode()).hexdigest()))
    ZW.mkdir(exist_ok=True)
    (ZW / "titel.json").write_text(json.dumps({p: titel.get(p, {}) for p in neu}, ensure_ascii=False), encoding="utf-8")
    (HIER / "suche.json").write_text(json.dumps({"abfragen": protokoll, "aus_alter_suche": len(set(a[6120:])), "gesperrt_getroffen": len(set(alle) & gesperrt), "ohne_plos_one": sum(not ist_one(p) for p in neu), "reihenfolge": neu}, indent=0), encoding="utf-8", newline="\n")
    print("neu:", len(neu), "davon nicht PLOS ONE:", sum(not ist_one(p) for p in neu), "gesperrt getroffen:", len(set(alle) & gesperrt))


def suche2():
    """Dritter Vorrat nach dem Nachtrag in REGELN.md. Ergebnis in suche2.json, eigene Reihenfolge nach demselben Hash."""
    def eine(q):
        marke, treffer, n = "*", {}, 0
        while True:
            b, g = hole(EPMC + "search?" + urllib.parse.urlencode({"query": q, "format": "json", "pageSize": 1000, "cursorMark": marke}))
            if b is None:
                sys.exit(f"Suche gescheitert: {g}")
            x = json.loads(b)
            r = x["resultList"]["result"]
            n += len(r)
            treffer.update({y["pmcid"]: {"titel": y.get("title", ""), "zeitschrift": y.get("journalTitle", ""), "jahr": y.get("pubYear", "")} for y in r if y.get("pmcid")})
            if len(r) < 1000 or x.get("nextCursorMark") in (None, marke):
                return treffer, {"abfrage": q, "treffer": x["hitCount"], "geladen": n}
            marke = x["nextCursorMark"]
    alle, protokoll = {}, []
    with ThreadPoolExecutor(4) as e:
        for treffer, p in e.map(eine, ABFRAGEN2):
            alle.update(treffer)
            protokoll.append(p)
            print(p["treffer"], p["geladen"], flush=True)
    a = json.loads((ALT / "suche.json").read_text())["reihenfolge"]
    weg = set(json.loads((ALT / "zwischenspeicher/bekannt.json").read_text())) | set(a) | set(json.loads((HIER / "suche.json").read_text())["reihenfolge"])
    neu = sorted(set(alle) - weg, key=lambda p: hashlib.sha256(("satz2:" + p).encode()).hexdigest())
    titel = json.loads((ZW / "titel.json").read_text(encoding="utf-8"))
    (ZW / "titel.json").write_text(json.dumps({**titel, **{p: alle[p] for p in neu}}, ensure_ascii=False), encoding="utf-8")
    (HIER / "suche2.json").write_text(json.dumps({"abfragen": protokoll, "reihenfolge": neu}, indent=0), encoding="utf-8", newline="\n")
    print(sum(p["treffer"] for p in protokoll), "Treffer, neu:", len(neu), "nicht PLOS ONE:", sum(alle[p]["zeitschrift"].lower() != "plos one" for p in neu))


PLOS = {"pone": "plosone", "pcbi": "ploscompbiol", "pntd": "plosntds", "pgen": "plosgenetics", "pbio": "plosbiology", "ppat": "plospathogens", "pmed": "plosmedicine"}


def vom_verlag(xml):
    """Archiv mit den verlinkten Datendateien einer PLOS-Arbeit, direkt vom Verlag. None, wenn das nicht geht."""
    namen = sorted(set(re.findall(r'(?i)href="((?:%s)\.\d+\.s\d+\.(?:sav|zsav|dta|csv|tsv|xlsx|zip))"' % "|".join(PLOS), xml)))[:20]
    if not namen:
        return None
    aus = io.BytesIO()
    with zipfile.ZipFile(aus, "w") as z:
        for n in namen:
            b, g = hole(f"https://journals.plos.org/{PLOS[n[:4].lower()]}/article/file?type=supplementary&id=10.1371/journal.{n.rsplit('.', 1)[0]}")
            if b is None and g != "zu gross":
                return None
            if b is not None:
                z.writestr(n, b)
    return aus.getvalue()


def eine_arbeit(p, muss_matrix):
    d = HIER / "volltexte" / f"{p}.xml"
    if not d.exists() and (ZW / "ncbi" / f"{p}.xml").exists():
        d = ZW / "ncbi" / f"{p}.xml"
    if not d.exists():
        b, g = hole(EPMC + f"{p}/fullTextXML")
        if b is None:
            return {"stufe": "kein Volltext", "fehler": g}
        d.write_bytes(b)
    b = d.read_bytes()
    if muss_matrix and not muss_matrix(b.decode("utf-8", "replace")):
        return {"stufe": "keine Matrix erkannt"}
    o = HIER / "zusatz" / p
    if not (o / "liste.json").exists():
        b = vom_verlag(b.decode("utf-8", "replace"))
        if b is None:
            b, g = hole(EPMC + f"{p}/supplementaryFiles?includeInlineImage=no", 80_000_000)
        if b is None:
            return {"stufe": "Zusatzmaterial nicht abrufbar", "fehler": g}
        o.mkdir(parents=True, exist_ok=True)
        liste = []

        def packe(b, tiefe=0):
            try:
                with zipfile.ZipFile(io.BytesIO(b)) as z:
                    for i in z.infolist():
                        n = i.filename.rsplit("/", 1)[-1]
                        if tiefe == 0:
                            liste.append({"name": n, "groesse": i.file_size})
                        if i.file_size > MAX:
                            continue
                        if ENDUNG.search(n):
                            x = z.read(i)
                            ziel = f"d{len(liste)}_{hashlib.sha256(x).hexdigest()[:12]}.{n.rsplit('.', 1)[1].lower()}"
                            (o / ziel).write_bytes(x)
                            liste.append({"name": n, "datei": ziel, "sha256": hashlib.sha256(x).hexdigest()})
                        elif n.lower().endswith(".zip") and tiefe == 0:
                            packe(z.read(i), 1)
            except (zipfile.BadZipFile, RuntimeError, NotImplementedError):
                liste.append({"name": "?", "fehler": "kein lesbares Archiv"})
        packe(b)
        (o / "liste.json").write_text(json.dumps(liste, ensure_ascii=False), encoding="utf-8")
    liste = json.loads((o / "liste.json").read_text(encoding="utf-8"))
    n = sum("datei" in x for x in liste)
    return {"stufe": "Datendatei" if n else "keine Datendatei", "dateien": n}


def buendel(ids):
    """Volltexte zu je 50 Arbeiten vom NCBI, nur zur Vorauswahl. Je Arbeit eine Datei in zwischenspeicher/ncbi."""
    import xml.etree.ElementTree as ET
    ziel = ZW / "ncbi"
    ziel.mkdir(parents=True, exist_ok=True)
    offen = [p for p in ids if not (ziel / f"{p}.xml").exists()]
    for i in range(0, len(offen), 50):
        b, g = hole("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pmc&retmode=xml&id=" + ",".join(p[3:] for p in offen[i:i + 50]), 300_000_000)
        if b is None:
            print("Buendel", i, g, flush=True)
            continue
        for a in ET.fromstring(b).findall("article"):
            k = next((x.text or "" for x in a.iter("article-id") if x.get("pub-id-type") in ("pmc", "pmcid", "pmcaid")), "")
            if k:
                (ziel / f"PMC{k.replace('PMC', '')}.xml").write_text(ET.tostring(a, encoding="unicode"), encoding="utf-8")
        time.sleep(0.4)


DATEIVERWEIS = re.compile(r'(?i)href="[^"]+\.(?:sav|zsav|dta|csv|tsv|xlsx|zip)"')


def vorauswahl(p):
    import matrix
    d = ZW / "ncbi" / f"{p}.xml"
    if not d.exists():
        return {"stufe": "kein Volltext"}
    t = d.read_text(encoding="utf-8")
    try:
        if not matrix.matrizen(t):
            return {"stufe": "keine Matrix erkannt"}
    except Exception as e:
        return {"stufe": "Fehler", "fehler": repr(e)[:150]}
    return {"stufe": "weiter"} if DATEIVERWEIS.search(t) else {"stufe": "keine Datendatei verlinkt"}


def haupt(anfang, anzahl, name, liste="suche.json"):
    from collections import Counter
    sys.path.insert(0, str(HIER))
    ids = json.loads((HIER / liste).read_text())["reihenfolge"][anfang:anfang + anzahl]
    buendel(ids)
    with ProcessPoolExecutor(6) as e:
        aus = dict(zip(ids, e.map(vorauswahl, ids, chunksize=50)))
    print(Counter(x["stufe"] for x in aus.values()), flush=True)
    (HIER / "volltexte").mkdir(exist_ok=True)
    weiter = [p for p in ids if aus[p]["stufe"] == "weiter"]

    def eins(p):
        try:
            return eine_arbeit(p, None)
        except Exception as e:
            return {"stufe": "Fehler", "fehler": repr(e)[:150]}
    with ThreadPoolExecutor(5) as e:
        for i, (p, x) in enumerate(zip(weiter, e.map(eins, weiter)), 1):
            aus[p] = x
            if i % 40 == 0:
                print(i, "von", len(weiter), flush=True)
    (HIER / f"abruf_{name}.json").write_text(json.dumps(aus, indent=0), encoding="utf-8", newline="\n")
    print(Counter(x["stufe"] for x in aus.values()))


if __name__ == "__main__":
    a = sys.argv[1:]
    suche() if a == ["suche"] else suche2() if a == ["suche2"] else haupt(int(a[1]), int(a[2]), *a[3:])
