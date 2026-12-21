"""Suche nach offenen Metaanalysen mit Datendatei, nach REGELN.md. `python -I suche.py metas|links|dateien|sichten`
Schreibt nur Kennungen, Dateinamen und Spaltennamen, keine Werte. Downloads werden nur gelesen, nie ausgefuehrt."""
import csv
import hashlib
import io
import json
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
sys.path.insert(0, str(HIER.parent / "validierung_offene_meta_20261221"))
from xlsx_lesen import blaetter

EPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest/"
ABLAGE = '("osf.io" OR "zenodo" OR "figshare" OR "github.com" OR "data.mendeley.com")'
KORR = '("Pearson" OR "Fisher\'s z" OR "correlation coefficient" OR "correlation coefficients" OR "zero-order")'
META = 'TITLE:("meta-analysis" OR "meta-analytic" OR "meta-analyses") AND OPEN_ACCESS:y AND IN_EPMC:y'
THEMEN = ('relationship OR relationships OR relation OR relations OR link OR links', 'association OR associations OR associated', 'correlates OR correlation OR correlations OR correlational',
          'predictors OR antecedents OR "individual differences" OR personality OR intelligence', '"multilevel" OR "three-level" OR "between" OR "related to"',
          'depression OR anxiety OR stress OR "well-being" OR sleep OR burnout', 'achievement OR motivation OR learning OR reading OR self-efficacy OR engagement')
ABFRAGEN = [f"{META} AND {ABLAGE} AND {KORR} AND TITLE:({t})" for t in THEMEN]
JE_ABFRAGE, VERSUCHE, MAX_MB, JE_ABLAGE = 300, 3, 10, 25
BENUTZT = {"PMC12988346", "PMC12266414", "PMC13316355", "PMC10824263", "PMC9971160", "PMC11488715", "PMC8162535", "PMC12999920"}
ENDUNG = re.compile(r"(?i)\.(csv|tsv|xlsx)$")
R_SPALTE = re.compile(r"(?i)^(?:r|ri|rs|cor|corr|correlation|correlations?[ _.]?(?:coefficient|r)?|pearson.*|r[ _.](?:value|xy|raw|obs|obt|orig\w*|effect\w*|study)|raw[ _.]?r|effect[ _.]?size[ _.]?\(?r\)?|es[ _.]?r|r_?yi|zero.?order.*|.*[_ .](?:r|cor|corr))$")
ID_SPALTE = re.compile(r"(?i)\bdoi\b|pmid|pmcid|pubmed|^title$|article[ _.]?title|study[ _.]?title|paper[ _.]?title|title")
AUTOR_SPALTE = re.compile(r"(?i)author|^study|citation|reference|^paper|^article|^source")


def hole(url, grenze=30_000_000):
    """(Bytes, "") oder (None, Grund). Hoechstens VERSUCHE Versuche, 4xx ausser 429 sofort Schluss."""
    grund = ""
    for i in range(VERSUCHE):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "python-urllib", "Accept": "*/*"}), timeout=60) as a:
                b = a.read(grenze + 1)
                return (b, "") if len(b) <= grenze else (None, "zu groß")
        except urllib.error.HTTPError as e:
            grund = f"HTTP {e.code}"
            if e.code != 429 and e.code < 500:
                break
        except Exception as e:                                       # Zeitueberschreitung, Verbindungsabbruch
            grund = type(e).__name__
        time.sleep(3 * (i + 1))
    return None, grund


def js(url):
    b, g = hole(url)
    try:
        return (json.loads(b), "") if b is not None else (None, g)
    except ValueError:
        return None, "kein JSON"


def schreib(name, x):
    (HIER / name).write_text(json.dumps(x, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")


def les(name):
    return json.loads((HIER / name).read_text(encoding="utf-8"))


def metas():
    aus, protokoll = {}, []
    for q in ABFRAGEN:
        zeiger, n, fehler, gesamt = "*", 0, "", None
        while n < JE_ABFRAGE:
            x, fehler = js(EPMC + "search?" + urllib.parse.urlencode({"query": q, "format": "json", "pageSize": 100, "cursorMark": zeiger}))
            if x is None:
                break
            gesamt, treffer = x["hitCount"], x["resultList"]["result"]
            for t in treffer[:JE_ABFRAGE - n]:
                if t.get("pmcid") and t["pmcid"] not in BENUTZT:
                    aus.setdefault(t["pmcid"], t.get("title", ""))
            n += len(treffer)
            if len(treffer) < 100 or x.get("nextCursorMark") in (None, zeiger):
                break
            zeiger = x["nextCursorMark"]
        protokoll.append({"abfrage": q, "treffer": gesamt, "gelesen": min(n, JE_ABFRAGE), "fehler": fehler})
        print(gesamt, n, fehler)
    (HIER / "zwischenspeicher").mkdir(exist_ok=True)
    schreib("zwischenspeicher/titel.json", aus)                      # Titel bleiben lokal
    schreib("metas.json", {"abfragen": protokoll, "metaanalysen": sorted(aus)})
    print("verschiedene:", len(aus))


def parallel(f, liste):
    with ThreadPoolExecutor(3) as e:
        return dict(zip(liste, e.map(f, liste)))


LINKS = {"osf": r"osf\.io/(?!preprints|registries|meetings)([a-z0-9]{5})\b", "zenodo": r"zenodo(?:\.org/records?/|\.)(\d{5,9})", "figshare": r"figshare\.(\d{6,9})|figshare\.com/articles/[^\s\"<]*?/(\d{6,9})",
         "github": r"github\.com/([\w.-]+/[\w.-]+?)(?:\.git)?(?=[/\s\"<).,;]|$)", "mendeley": r"(?:data\.mendeley\.com/datasets/|10\.17632/)([a-z0-9]{10})"}


def links():
    (HIER / "zwischenspeicher").mkdir(exist_ok=True)

    def eins(p):
        d = HIER / "zwischenspeicher" / f"{p}.xml"
        if not d.exists():
            b, g = hole(EPMC + f"{p}/fullTextXML")
            if b is None:
                return {"fehler": g}
            d.write_bytes(b)
        t = d.read_text(encoding="utf-8", errors="replace")
        return {k: sorted({next(filter(None, m.groups())).lower() if k != "github" else m[1] for m in re.finditer(r if k == "github" else "(?i)" + r, t)})[:6] for k, r in LINKS.items()}
    x = parallel(eins, list(les("metas.json")["metaanalysen"]))
    schreib("links.json", x)
    print("Volltexte:", sum("fehler" not in v for v in x.values()), "von", len(x), "| mit Ablage:", sum(any(v.get(k) for k in LINKS) for v in x.values()))


def osf(k, tiefe=0, url=None):
    """[(Name, Groesse, Adresse)] eines Projekts samt Unterordnern und direkten Teilprojekten."""
    x, g = js(url or f"https://api.osf.io/v2/nodes/{k}/files/osfstorage/?page%5Bsize%5D=100")
    if x is None:
        if url is None and g.startswith("HTTP 4"):
            f, g2 = js(f"https://api.osf.io/v2/files/{k}/")
            if f and f.get("data", {}).get("attributes", {}).get("kind") == "file":
                a = f["data"]["attributes"]
                return [(a["name"], a.get("size") or 0, f["data"]["links"]["download"])], ""
        return [], g
    aus = []
    for f in x.get("data", []):
        a = f["attributes"]
        if a["kind"] == "file":
            aus.append((a["name"], a.get("size") or 0, f["links"]["download"]))
        elif tiefe < 3:
            aus += osf(k, tiefe + 1, f["relationships"]["files"]["links"]["related"]["href"])[0]
    if tiefe == 0:
        kinder, _ = js(f"https://api.osf.io/v2/nodes/{k}/children/")
        for c in (kinder or {}).get("data", [])[:8]:
            aus += osf(c["id"], 1, f"https://api.osf.io/v2/nodes/{c['id']}/files/osfstorage/")[0]
    return aus, ""


def verzeichnis(art, k):
    if art == "osf":
        return osf(k)
    if art == "zenodo":
        x, g = js(f"https://zenodo.org/api/records/{k}")
        return [(f["key"], f["size"], f["links"]["self"]) for f in (x or {}).get("files", [])], g
    if art == "figshare":
        x, g = js(f"https://api.figshare.com/v2/articles/{k}")
        return [(f["name"], f["size"], f["download_url"]) for f in (x or {}).get("files", [])], g
    if art == "mendeley":
        x, g = js(f"https://data.mendeley.com/public-api/datasets/{k}/files?folder_id=root&version=1")
        return [(f["filename"], f["size"], f["content_details"]["download_url"]) for f in (x if isinstance(x, list) else [])], g
    x, g = js(f"https://api.github.com/repos/{k}/git/trees/HEAD?recursive=1")
    return [(f["path"], f.get("size", 0), f"https://raw.githubusercontent.com/{k}/HEAD/" + urllib.parse.quote(f["path"])) for f in (x or {}).get("tree", []) if f["type"] == "blob"], g


def dateien():
    alle = les("links.json")
    stand = HIER / "zwischenspeicher/dateien.json"
    fertig = json.loads(stand.read_text(encoding="utf-8")) if stand.exists() else {}

    def lege(p, quelle, name, b):
        h = hashlib.sha256(b).hexdigest()
        o = HIER / "kandidaten" / h[:16]
        o.mkdir(parents=True, exist_ok=True)
        (o / ("datei." + name.rsplit(".", 1)[1].lower())).write_bytes(b)
        return {"meta": p, "quelle": quelle, "name": name, "sha256": h}

    def eins(p):
        if p in fertig:
            return fertig[p]
        aus, fehler = [], []
        for art in LINKS:
            for k in alle[p].get(art, []):
                try:
                    liste, g = verzeichnis(art, k)
                except (KeyError, TypeError, AttributeError) as e:
                    liste, g = [], type(e).__name__
                if g:
                    fehler.append(f"{art}:{k}: {g}")
                for name, groesse, url in [f for f in liste if ENDUNG.search(f[0]) and f[1] <= MAX_MB * 1e6][:JE_ABLAGE]:
                    b, g = hole(url, int(MAX_MB * 1e6))
                    if b is None:
                        fehler.append(f"{art}:{k}/{name}: {g}")
                    else:
                        aus.append(lege(p, f"{art}:{k}", name, b))
        b, g = hole(EPMC + f"{p}/supplementaryFiles?includeInlineImage=no", 60_000_000)
        if b is None:
            if g != "HTTP 404":
                fehler.append(f"zusatz: {g}")
        else:
            try:
                with zipfile.ZipFile(io.BytesIO(b)) as z:
                    for i in z.infolist():
                        if ENDUNG.search(i.filename) and i.file_size <= MAX_MB * 1e6:
                            aus.append(lege(p, "zusatz", i.filename.rsplit("/", 1)[-1], z.read(i)))
            except (zipfile.BadZipFile, RuntimeError, NotImplementedError):
                pass
        fertig[p] = {"dateien": aus, "fehler": fehler}
        if len(fertig) % 20 == 0:
            stand.write_text(json.dumps(dict(fertig)), encoding="utf-8")
            print(len(fertig), "von", len(alle), flush=True)
        return fertig[p]
    x = parallel(eins, [p for p in alle if "fehler" not in alle[p]])
    stand.write_text(json.dumps(x), encoding="utf-8")
    schreib("dateien.json", x)
    print("Dateien:", sum(len(v["dateien"]) for v in x.values()), "| Fehler:", sum(len(v["fehler"]) for v in x.values()))


def tabellen(p: Path):
    """[(Blatt, Kopf, Zeilen)] einer Datei. Der Kopf ist die erste Zeile."""
    if p.suffix == ".xlsx":
        for name, zz in blaetter(p.read_bytes()):
            zz = [{c: str(v).strip() for c, v in z.items()} for z in zz]
            if len(zz) > 1:
                yield name, {c: k for c, k in zz[0].items() if k}, zz[1:]
        return
    b = p.read_bytes()
    try:
        t = b.decode("utf-8-sig")
    except UnicodeDecodeError:
        t = b.decode("cp1252", errors="replace")
    zeile = t.split("\n", 1)[0]
    trenner = max("\t;,", key=zeile.count)
    zz = [dict(enumerate(x.strip() for x in z)) for z in csv.reader(io.StringIO(t, newline=""), delimiter=trenner)]
    if len(zz) > 1:
        yield "", {c: k for c, k in zz[0].items() if k}, zz[1:]


def ist_r(werte) -> bool:
    zahlen = []
    for w in werte:
        try:
            zahlen.append(float(w.replace(",", ".").replace("−", "-")))
        except ValueError:
            pass
    return len(zahlen) >= 5 and len(zahlen) >= 0.5 * len(werte) and sum(abs(z) <= 1 for z in zahlen) >= 0.95 * len(zahlen) and any(z != int(z) for z in zahlen)


def sichten():
    aus, gesehen, unlesbar = [], set(), 0
    for p, x in les("dateien.json").items():
        for d in x["dateien"]:
            if d["sha256"] in gesehen:
                continue
            gesehen.add(d["sha256"])
            pfad = next((HIER / "kandidaten" / d["sha256"][:16]).glob("datei.*"))
            try:
                for blatt, kopf, zeilen in tabellen(pfad):
                    r = [k for c, k in kopf.items() if R_SPALTE.match(k.strip()) and ist_r([z[c] for z in zeilen if z.get(c)])]
                    i = [k for k in kopf.values() if ID_SPALTE.search(k)]
                    a = [k for k in kopf.values() if AUTOR_SPALTE.search(k)]
                    if r and (i or a):
                        aus.append({**d, "blatt": blatt, "zeilen": len(zeilen), "r": r, "kennung": i, "autor": a, "spalten": [k[:60] for k in kopf.values()][:80]})
            except Exception as e:                                   # beschaedigte oder ungewoehnliche Datei
                unlesbar += 1
    schreib("sichtung.json", {"verschiedene_dateien": len(gesehen), "unlesbar": unlesbar, "moeglich": aus})
    print("Dateien:", len(gesehen), "unlesbar:", unlesbar, "| mit r und Kennung:", len(aus), "aus", len({x["meta"] for x in aus}), "Metaanalysen")


if __name__ == "__main__":
    {"metas": metas, "links": links, "dateien": dateien, "sichten": sichten}[sys.argv[1]]()
