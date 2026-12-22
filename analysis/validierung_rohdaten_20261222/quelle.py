"""Suche und Abruf nach PILOT.md. `python -I quelle.py bekannt|suche|hole ANFANG ANZAHL [pilot|haupt]`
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
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
HIER = Path(__file__).resolve().parent
REPO = HIER.parents[1]
ZW = HIER / "zwischenspeicher"
EPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest/"
DATEN = '("within the paper and its Supporting Information" OR "within the manuscript and its Supporting Information" OR "raw data are available in the Supplemental" OR "raw data is available in the Supplemental" OR "raw measurements are available in the Supplemental" OR "raw data are provided in the Supplementa" OR "minimal data set")'
KORR = '("correlation matrix" OR "bivariate correlations" OR "Pearson correlations" OR "intercorrelations" OR "zero-order correlations" OR "correlations among" OR "correlations between")'
FELD = '(questionnaire OR scale OR inventory)'
GRUND = f"OPEN_ACCESS:y AND IN_EPMC:y AND HAS_SUPPL:y AND {DATEN} AND {KORR} AND {FELD}"
JAHRE = [(2006, 2015), (2016, 2017), (2018, 2019), (2020, 2020), (2021, 2021), (2022, 2022), (2023, 2023), (2024, 2024), (2025, 2026)]
ABFRAGEN = [f"{GRUND} AND FIRST_PDATE:[{a}-01-01 TO {b}-12-31]" for a, b in JAHRE]
ENDUNG = re.compile(r"(?i)\.(sav|zsav|csv|tsv|xlsx)$")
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


def bekannt():
    """Jede PMCID, die ausserhalb dieses Ordners in einem Dateinamen oder Dateiinhalt des Repos steht."""
    muster, aus, dateien = re.compile(rb"PMC\d{5,9}"), set(), []
    for o, ordner, namen in os.walk(REPO):
        ordner[:] = [x for x in ordner if x not in (".git", ".venv", "node_modules", "__pycache__") and Path(o, x) != HIER]
        for n in namen:
            aus.update(re.findall(rb"PMC\d{5,9}", (o + "/" + n).encode("utf-8", "replace")))
            if not re.search(r"(?i)\.(pdf|png|jpe?g|gif|exe|dll|pyc|zip|gz|whl|mp4|woff2?)$", n):
                dateien.append(Path(o, n))

    def eins(p):
        x, rest = set(), b""
        try:
            with open(p, "rb") as f:
                while b := f.read(1 << 24):
                    x.update(muster.findall(rest + b))
                    rest = b[-12:]
        except OSError:
            return x, str(p)
        return x, ""
    with ThreadPoolExecutor(6) as e:
        fehler = []
        for x, g in e.map(eins, dateien):
            aus |= x
            fehler += [g] if g else []
    ZW.mkdir(exist_ok=True)
    (ZW / "bekannt.json").write_text(json.dumps(sorted(x.decode() for x in aus)))
    print("Dateien:", len(dateien), "nicht lesbar:", len(fehler), "| bekannte PMCIDs:", len(aus))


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
    alt = set(json.loads((ZW / "bekannt.json").read_text()))
    neu = sorted(set(alle) - alt, key=lambda p: hashlib.sha256(("pilot:" + p).encode()).hexdigest())
    (ZW / "titel.json").write_text(json.dumps(alle, ensure_ascii=False), encoding="utf-8")
    (HIER / "suche.json").write_text(json.dumps({"abfragen": protokoll, "verschiedene": len(alle), "schon_bekannt": len(set(alle) & alt), "reihenfolge": neu}, indent=0), encoding="utf-8", newline="\n")
    print("verschiedene:", len(alle), "schon bekannt:", len(set(alle) & alt), "neu:", len(neu))


def eine_arbeit(p, muss_matrix):
    d = HIER / "volltexte" / f"{p}.xml"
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


def hole_viele(anfang, anzahl, name):
    sys.path.insert(0, str(HIER))
    import matrix
    (HIER / "volltexte").mkdir(exist_ok=True)
    ids = json.loads((HIER / "suche.json").read_text())["reihenfolge"][anfang:anfang + anzahl]

    def eins(p):
        try:
            return eine_arbeit(p, matrix.matrizen)
        except Exception as e:
            return {"stufe": "Fehler", "fehler": f"{type(e).__name__}: {e}"[:200]}
    aus = {}
    with ThreadPoolExecutor(6) as e:
        for i, (p, x) in enumerate(zip(ids, e.map(eins, ids)), 1):
            aus[p] = x
            if i % 40 == 0:
                print(i, flush=True)
    (HIER / f"abruf_{name}.json").write_text(json.dumps(aus, indent=0), encoding="utf-8", newline="\n")
    from collections import Counter
    print(Counter(x["stufe"] for x in aus.values()))


if __name__ == "__main__":
    a = sys.argv[1:]
    {"bekannt": bekannt, "suche": suche}[a[0]]() if a[0] != "hole" else hole_viele(int(a[1]), int(a[2]), a[3])
