"""Feste Suche in Europe PMC und feste Reihenfolge. Schreibt suche.json (nur Metadaten)."""
import hashlib
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

HIER, SAAT = Path(__file__).resolve().parent, "blutdruck-20261220:"
ABFRAGE = ('TITLE_ABS:"physical activity" AND TITLE_ABS:"blood pressure" AND OPEN_ACCESS:y AND IN_EPMC:y AND LANG:eng '
           'AND FIRST_PDATE:[2010-01-01 TO 2026-11-30] AND (LICENSE:"cc by" OR LICENSE:"cc0") '
           'AND (METHODS:pearson OR METHODS:spearman OR ABSTRACT:(correlation OR correlations OR correlated)) '
           'NOT PUB_TYPE:"review" NOT PUB_TYPE:"systematic-review" NOT PUB_TYPE:"meta-analysis" NOT PUB_TYPE:"preprint" NOT TITLE:protocol')

if __name__ == "__main__":
    ziel = HIER / "suche.json"
    if ziel.exists():
        raise SystemExit("suche.json gibt es schon; die Suche wird nicht wiederholt")
    marke, alle, soll = "*", [], None
    while True:
        u = "https://www.ebi.ac.uk/europepmc/webservices/rest/search?" + urllib.parse.urlencode(
            {"query": ABFRAGE, "format": "json", "pageSize": 500, "resultType": "core", "cursorMark": marke})
        x = json.load(urllib.request.urlopen(u, timeout=90))
        soll, teil, neu = x["hitCount"], x["resultList"]["result"], x.get("nextCursorMark")
        alle += teil
        if not teil or not neu or neu == marke:
            break
        marke = neu
        time.sleep(1)
    felder = ("pmcid", "pmid", "doi", "title", "pubYear", "license")
    zeilen = {t["pmcid"]: {**{f: t.get(f) for f in felder}, "journal": ((t.get("journalInfo") or {}).get("journal") or {}).get("title")} for t in alle if t.get("pmcid")}
    liste = sorted(zeilen.values(), key=lambda z: hashlib.sha256((SAAT + z["pmcid"]).encode()).hexdigest())
    for i, z in enumerate(liste, 1):
        z["rang"] = i
    ziel.write_text(json.dumps({"abfrage": ABFRAGE, "datum": time.strftime("%Y-%m-%d"), "treffer": soll, "mit_pmcid": len(liste), "liste": liste}, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(soll, len(liste))
