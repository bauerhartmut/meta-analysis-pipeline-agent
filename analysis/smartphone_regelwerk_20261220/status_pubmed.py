"""Fragt den Publikationsstatus der 109 Studien bei PubMed ab (eine Abfrage).

Schreibt status_pubmed.json mit Quelle und Zeitpunkt. Gesendet werden nur PMIDs.
"""
import glob
import json
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, ".")
from research_agent.meta import regelwerk as rw

ORDNER = Path(glob.glob("data/projekte/smartphone-sucht-und-schlafqualitaet/laeufe/20261219_231601/fulltext")[0])
pmid = {}
for p in sorted(ORDNER.glob("PMC*.txt")):
    a = rw.lies(p.with_suffix(".xml").read_text(encoding="utf-8"))
    pmid[p.stem] = next((x.text for x in a.findall("front/article-meta/article-id") if x.get("pub-id-type") == "pmid"), None)
url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
daten = urllib.parse.urlencode({"db": "pubmed", "retmode": "xml", "id": ",".join(x for x in pmid.values() if x)}).encode()
wurzel = ET.fromstring(urllib.request.urlopen(url, data=daten, timeout=120).read())
zeit = datetime.now(timezone.utc).isoformat(timespec="seconds")
eintraege = {}
for a in wurzel.iter("PubmedArticle"):
    eintraege[a.findtext("MedlineCitation/PMID")] = {
        "arten": [x.text for x in a.iter("PublicationType")],
        "verweise": [{"typ": x.get("RefType", ""), "ziel": (x.findtext("RefSource") or "")[:120], "pmid": x.findtext("PMID")}
                     for x in a.findall("MedlineCitation/CommentsCorrectionsList/CommentsCorrections") if x.get("RefType") != "Cites"],
        "quelle": url + " (db=pubmed)", "abgerufen": zeit}
aus = {p: {"pmid": n, **(eintraege.get(n) or {"fehlt": True})} for p, n in pmid.items()}
(Path(__file__).parent / "status_pubmed.json").write_text(json.dumps(aus, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(aus), "Studien, ohne PubMed-Eintrag:", [p for p, e in aus.items() if e.get("fehlt")])
for p, e in aus.items():
    if e.get("verweise") or any("etract" in x or "oncern" in x for x in e.get("arten", [])):
        print(p, [x for x in e["arten"] if "etract" in x], e["verweise"])
