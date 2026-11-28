#!/usr/bin/env python3
"""Phase 1: automatisiertes Screening von Meta-Analysen nach Volltextzugang.

Zweistufig, damit kein Kandidat auf einem OA-Etikett hin freigegeben wird:

1. ``--entdecken`` sucht in Europe PMC offene Meta-Analysen zu den
   Wunschthemen, liest ihre Referenzliste aus dem JATS-Volltext und filtert
   Referenzen, die wie randomisierte Studien aussehen. Ergebnis: eine
   Kandidatenliste mit Studienzahl und OA-Anteil der Primaerstudien.
2. ``--pruefen DOI`` laedt fuer einen Kandidaten jede Primaerstudie, validiert
   PDF/XML, bildet SHA-256 und weist zwei Raten getrennt aus:
   * automatische Zugangsquote (eine erlaubte Fundstelle war da),
   * verifizierte Zugangsquote (Datei liegt lokal, ist lesbar und gehasht).

Die Referenzliste ist ein Filter, kein Beweis: sie kann Hintergrundstudien
enthalten. Die tatsaechliche Studienzahl des Forest Plots wird deshalb erst
bei der Pruefung gegen den Volltext gehalten.

Keine Modellaufrufe, keine Extraktion, keine Aenderung an Phase-0-Artefakten.

Aufruf::

    python scripts/phase1_screening.py --entdecken
    python scripts/phase1_screening.py --pruefen 10.xxxx/yyy
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASIS = ROOT / "data" / "meta_nachbau" / "phase1_screening"
MAIL = os.environ.get("OPENALEX_MAILTO") or "research@freebuff.ai"
UA = "AIResearch-Phase1-Screening/1.0 (Forschungsprojekt, lokal; " + MAIL + ")"

EPMC_SEARCH = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
EPMC_XML = "https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML"
UNPAYWALL = "https://api.unpaywall.org/v2/{doi}?email={mail}"
OPENALEX = "https://api.openalex.org/works/doi:{doi}?mailto={mail}"

# Die Abfrage muss klinische Studien treffen. Ohne den Zusatz auf
# "randomized/trial" im Titel landen genomweite oder diagnostische
# Meta-Analysen in der Liste, die keinen Forest Plot mit RCT-Zeilen haben.
RCT_TITEL = '(TITLE:"randomized" OR TITLE:"randomised" OR TITLE:"trial" OR TITLE:"RCT")'
THEMEN = {
    "diabetes": '(TITLE:"meta-analysis") AND ' + RCT_TITEL + ' AND (ABSTRACT:diabetes)',
    "ernaehrung": '(TITLE:"meta-analysis") AND ' + RCT_TITEL + ' AND (ABSTRACT:diet OR ABSTRACT:nutrition)',
    "praevention": '(TITLE:"meta-analysis") AND ' + RCT_TITEL + ' AND (ABSTRACT:prevention)',
    "digital_health": '(TITLE:"meta-analysis") AND ' + RCT_TITEL + ' AND (ABSTRACT:telemedicine OR ABSTRACT:"digital health" OR ABSTRACT:mHealth)',
    "kardiovaskulaer": '(TITLE:"meta-analysis") AND ' + RCT_TITEL + ' AND (ABSTRACT:cardiovascular)',
}

# Referenzen, die wie eingeschlossene RCT aussehen. Bewusst weit: der Filter
# soll lieber zu viel behalten, weil die Verifikation danach entscheidet.
RCT_MUSTER = re.compile(r"randomi[sz]ed|randomised|\btrial\b|placebo", re.I)
CC_ERLAUBT = ("cc0", "cc-by", "cc-by-sa", "cc-by-nc", "cc-by-nc-sa", "cc-by-nc-nd")
# ebi.ac.uk gehoert dazu: der Europe-PMC-Volltext laeuft ueber www.ebi.ac.uk und
# war ohne diesen Eintrag nie erlaubt (Fehlschlag ohne Abrufversuch).
TREUE_HOSTS = ("europepmc.org", "ebi.ac.uk", "ncbi.nlm.nih.gov",
               "pmc.ncbi.nlm.nih.gov", "arxiv.org", "zenodo.org", "osf.io",
               "hal.science", "hal.archives-ouvertes.fr", "biorxiv.org",
               "medrxiv.org")


def hole(url: str, accept: str, timeout: int = 60) -> tuple:
    anfrage = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept})
    try:
        with urllib.request.urlopen(anfrage, timeout=timeout) as antwort:
            return int(antwort.status), antwort.read(), ""
    except Exception as e:                                        # noqa: BLE001
        return 0, b"", type(e).__name__ + ": " + str(e)[:120]


def hole_json(url: str, timeout: int = 45) -> tuple:
    status, roh, fehler = hole(url, "application/json", timeout)
    if status != 200 or not roh:
        return status, None, fehler or ("http " + str(status))
    try:
        return status, json.loads(roh.decode("utf-8", "replace")), ""
    except json.JSONDecodeError as e:
        return status, None, "kein JSON: " + str(e)[:80]


def host(url: str) -> str:
    try:
        return (urllib.parse.urlparse(url).hostname or "").lower()
    except ValueError:
        return ""


def lizenz_kurz(roh) -> str:
    text = str(roh or "").lower()
    for cc in ("cc-by-nc-sa", "cc-by-nc-nd", "cc-by-nc", "cc-by-sa", "cc-by", "cc0"):
        if cc in text:
            return cc
    return text[:30]


def erlaubt(url: str, host_typ: str, lizenz: str) -> tuple:
    """Policy wie FULLTEXT_ACQUISITION.md: Verlags-Host nie automatisch."""
    h = host(url)
    if not url:
        return False, "keine URL"
    if host_typ == "publisher":
        return False, "Verlags-Host"
    if h.endswith("doi.org"):
        return False, "DOI-Resolver"
    if any(h.endswith(t) for t in TREUE_HOSTS):
        return True, "PMC/Repositorium"
    if lizenz and any(cc in lizenz for cc in CC_ERLAUBT):
        return True, "Repositorium mit CC-Lizenz"
    return False, "Host/Lizenz unverifiziert"


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def dateiname(text: str, endung: str) -> str:
    sauber = re.sub(r"[^a-zA-Z0-9.\-]", "_", text.lower())
    return sauber[:120] + "." + endung


def ohne_tags(roh: str) -> str:
    text = re.sub(r"<[^>]+>", " ", roh)
    text = text.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
    return re.sub(r"\s+", " ", text).strip()


def referenzen(xml: str) -> list:
    """Referenzliste aus JATS ziehen: Titel, DOI, Jahr, Journal."""
    treffer = []
    for block in re.findall(r"<ref\b.*?</ref>", xml, flags=re.S):
        titel = ""
        m = re.search(r"<article-title>(.*?)</article-title>", block, flags=re.S)
        if m:
            titel = ohne_tags(m.group(1))
        doi = ""
        m = re.search(r'<pub-id pub-id-type="doi">(.*?)</pub-id>', block, flags=re.S)
        if m:
            doi = ohne_tags(m.group(1))
        jahr = ""
        m = re.search(r"<year>(\d{4})</year>", block)
        if m:
            jahr = m.group(1)
        journal = ""
        m = re.search(r"<source>(.*?)</source>", block, flags=re.S)
        if m:
            journal = ohne_tags(m.group(1))
        if titel or doi:
            treffer.append({"titel": titel[:200], "doi": doi.lower(), "jahr": jahr,
                            "journal": journal[:80]})
    return treffer


K_MUSTER = [
    r"(?:total of |overall,? |finally,? |a total of )?(\d{1,3})\s+(?:RCTs|randomized controlled trials|randomised controlled trials|randomized trials|randomised trials|studies)\s+(?:were|was)?\s*(?:included|met the inclusion)",
    r"(?:included|pooled|analy[sz]ed)\s+(\d{1,3})\s+(?:RCTs|randomized controlled trials|studies)",
]


def studienzahl(xml: str) -> tuple:
    """Studienzahl des Reviews aus dem Fliesstext (k des Forest Plots)."""
    text = ohne_tags(xml)
    for muster in K_MUSTER:
        treffer = re.findall(muster, text, flags=re.I)
        if treffer:
            zahlen = [int(z) for z in treffer if 2 <= int(z) <= 60]
            if zahlen:
                return zahlen[0], treffer[0]
            return 0, ""
    return 0, ""


def referenzen_crossref(doi: str) -> list:
    """Fallback, wenn das Europe-PMC-XML keine Referenzliste enthaelt."""
    url = "https://api.crossref.org/works/" + urllib.parse.quote(doi, safe="")
    status, daten, fehler = hole_json(url, timeout=60)
    if not daten:
        return []
    nachricht = daten.get("message") or {}
    treffer = []
    for ref in (nachricht.get("reference") or []):
        titel = ref.get("article-title") or ref.get("unstructured") or ""
        jahr = str(ref.get("year") or "")
        treffer.append({"titel": ohne_tags(titel)[:200],
                        "doi": (ref.get("DOI") or "").lower(), "jahr": jahr,
                        "journal": (ref.get("journal-title") or "")[:80]})
    return treffer


def epmc_suche(query: str, seit: int = 2015, n: int = 25) -> list:
    """Relevanzsortierung; eine Sortierung nach Zitierungen zieht alte Uebersichten."""
    frage = (query + ' AND OPEN_ACCESS:y AND PUB_TYPE:"review"'
             + " AND FIRST_PDATE:[" + str(seit) + " TO 2026]")
    url = EPMC_SEARCH + "?" + urllib.parse.urlencode(
        {"query": frage, "format": "json", "resultType": "core", "pageSize": n})
    status, daten, fehler = hole_json(url)
    if not daten:
        return []
    return ((daten.get("resultList") or {}).get("result") or [])


def ref_doi_status(doi: str) -> dict:
    """OA-Lage einer Primaerstudie: Europe PMC, Unpaywall, OpenAlex."""
    befund = {"doi": doi, "pmcid": "", "epmc_oa": "", "unpaywall": "", "openalex": "",
              "fundstellen": []}
    status, daten, _ = hole_json(EPMC_SEARCH + "?" + urllib.parse.urlencode(
        {"query": 'DOI:"' + doi + '"', "format": "json", "resultType": "core",
         "pageSize": 1}))
    if daten:
        r = ((daten.get("resultList") or {}).get("result") or [{}])[0]
        befund["pmcid"] = r.get("pmcid") or ""
        befund["epmc_oa"] = r.get("isOpenAccess") or ""
        befund["titel"] = (r.get("title") or "")[:160]
        if befund["pmcid"]:
            befund["fundstellen"].append(
                {"url": EPMC_XML.format(pmcid=befund["pmcid"]), "host_typ": "repository",
                 "lizenz": r.get("license") or ""})
    status, daten, _ = hole_json(UNPAYWALL.format(
        doi=urllib.parse.quote(doi, safe=""), mail=MAIL))
    if daten:
        befund["unpaywall"] = daten.get("oa_status") or ""
        orte = list(daten.get("oa_locations") or [])
        if daten.get("best_oa_location"):
            orte.insert(0, daten["best_oa_location"])
        for ort in orte:
            befund["fundstellen"].append({
                "url": ort.get("url_for_pdf") or ort.get("url") or "",
                "host_typ": ort.get("host_type") or "",
                "lizenz": lizenz_kurz(ort.get("license"))})
    status, daten, _ = hole_json(OPENALEX.format(
        doi=urllib.parse.quote(doi, safe=""), mail=MAIL))
    if daten:
        befund["openalex"] = (daten.get("open_access") or {}).get("oa_status") or ""
        for ort in (daten.get("locations") or []):
            if not ort.get("is_oa"):
                continue
            befund["fundstellen"].append({
                "url": ort.get("pdf_url") or ort.get("landing_page_url") or "",
                "host_typ": "repository" if (ort.get("source") or {}).get("type") == "repository" else "publisher",
                "lizenz": lizenz_kurz(ort.get("license"))})
    for f in befund["fundstellen"]:
        f["erlaubt"], f["begruendung"] = erlaubt(f["url"], f["host_typ"], f["lizenz"])
    return befund


def lade(url: str, ziel: Path) -> dict:
    ergebnis = {"datei": "", "sha256": "", "bytes": 0, "status": "nicht_abgerufen", "fehler": ""}
    if ziel.exists():
        ergebnis.update({"datei": str(ziel.relative_to(ROOT)).replace("\\", "/"),
                         "sha256": sha256_of(ziel), "bytes": ziel.stat().st_size,
                         "status": "bereits_archiviert"})
        return ergebnis
    status, roh, fehler = hole(url, "application/pdf,application/xml,text/xml", timeout=120)
    if status != 200 or len(roh) < 5000:
        ergebnis.update({"status": "fehlgeschlagen",
                         "fehler": fehler or ("http " + str(status) + " / " + str(len(roh)) + " B")})
        return ergebnis
    kopf = roh[:2048].lstrip()
    if kopf.startswith(b"%PDF"):
        typ = "pdf"
    elif kopf.startswith(b"<?xml") or b"<article" in kopf[:4096]:
        typ = "xml"
    else:
        ergebnis.update({"status": "fehlgeschlagen", "fehler": "kein PDF/XML"})
        return ergebnis
    ziel.parent.mkdir(parents=True, exist_ok=True)
    ziel.write_bytes(roh)
    ergebnis.update({"datei": str(ziel.relative_to(ROOT)).replace("\\", "/"),
                     "sha256": sha256_of(ziel), "bytes": len(roh), "status": "geladen_" + typ})
    return ergebnis


def entdecken(min_studien: int, max_studien: int, pro_thema: int) -> int:
    BASIS.mkdir(parents=True, exist_ok=True)
    protokoll = {"stand": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                 "modus": "entdecken", "kandidaten": [], "themen": {}, "grenzen": [],
                 "abfragen": THEMEN}
    for thema, query in THEMEN.items():
        treffer = epmc_suche(query, n=pro_thema)
        protokoll["themen"][thema] = len(treffer)
        print("== " + thema + ": " + str(len(treffer)) + " offene Meta-Analysen ==", flush=True)
        for r in treffer:
            pmcid = r.get("pmcid") or ""
            if not pmcid:
                continue
            status, roh, fehler = hole(EPMC_XML.format(pmcid=pmcid), "application/xml", 90)
            if status != 200 or b"<article" not in roh[:4096]:
                continue
            xml = roh.decode("utf-8", "replace")
            refs = referenzen(xml)
            quelle = "epmc_xml"
            k_text, k_satz = studienzahl(xml)
            rct = [x for x in refs if x["doi"] and RCT_MUSTER.search(x["titel"])]
            rct_neu = [x for x in rct if x["jahr"].isdigit() and int(x["jahr"]) >= 2015]
            zeile = {"thema": thema, "doi": (r.get("doi") or "").lower(),
                     "pmcid": pmcid, "titel": (r.get("title") or "")[:180],
                     "journal": r.get("journalTitle") or "",
                     "jahr": r.get("pubYear") or "",
                     "refs": len(refs), "refs_quelle": quelle,
                     "k_text": k_text, "k_satz": k_satz[:160],
                     "rct_refs": len(rct), "rct_ab2015": len(rct_neu),
                     "studien": [{"doi": x["doi"], "titel": x["titel"], "jahr": x["jahr"]}
                                 for x in rct_neu]}
            protokoll["kandidaten"].append(zeile)
            (BASIS / "kandidaten.json").write_text(
                json.dumps(protokoll, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
            print("  " + (zeile["doi"] or "-").ljust(32) + zeile["jahr"]
                  + "  k_text=" + str(k_text).rjust(3)
                  + "  refs=" + str(len(refs)) + "  RCT-Refs=" + str(len(rct))
                  + "  ab2015=" + str(len(rct_neu)), flush=True)
            time.sleep(0.2)
    protokoll["grenzen"].append(
        "RCT-Filter arbeitet auf Referenztiteln; die Liste kann Hintergrundstudien "
        "enthalten und eingeplottete Studien ohne DOI-Schluessel verfehlen.")
    (BASIS / "kandidaten.json").write_text(
        json.dumps(protokoll, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    im_rahmen = [k for k in protokoll["kandidaten"]
                 if min_studien <= k.get("k_text", 0) <= max_studien]
    protokoll["im_rahmen"] = [k["doi"] for k in im_rahmen]
    print("\n  Kandidaten gesamt: " + str(len(protokoll["kandidaten"]))
          + "   im Rahmen " + str(min_studien) + "-" + str(max_studien) + ": " + str(len(im_rahmen)))
    return 0


def pruefen(doi: str, max_studien: int) -> int:
    kandidaten = json.loads((BASIS / "kandidaten.json").read_text(encoding="utf-8"))
    k = next((x for x in kandidaten["kandidaten"] if x["doi"] == doi.lower()), None)
    if not k:
        print("Kandidat nicht in kandidaten.json: " + doi, file=sys.stderr)
        return 2
    zielordner = BASIS / "primaerstudien" / dateiname(doi, "d").rstrip(".")
    ergebnis = {"stand": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "modus": "pruefen", "kandidat": k, "studien": [],
                "raten": {}, "grenzen": []}
    print("== Pruefung " + doi + " (" + k["titel"][:60] + ") ==")
    for s in k["studien"][:max_studien]:
        befund = ref_doi_status(s["doi"])
        erlaubte = [f for f in befund["fundstellen"] if f["erlaubt"]]
        # Jede erlaubte Fundstelle der Reihe nach probieren: eine vorhandene
        # PMCID heisst nicht, dass der Volltext im OA-Subset liegt.
        abruf = {"status": "keine_erlaubte_quelle"}
        versuche = 0
        for erste in erlaubte:
            endung = "xml" if "fullTextXML" in erste["url"] else "pdf"
            versuche += 1
            abruf = lade(erste["url"], zielordner / dateiname(s["doi"], endung))
            if abruf["status"].startswith(("geladen", "bereits")):
                break
        abruf["versuche"] = versuche
        befund["titel_ref"] = s["titel"]
        befund["abruf"] = abruf
        befund["supplemente"] = ""
        if abruf.get("status", "").startswith(("geladen_xml", "bereits")) and abruf["datei"].endswith(".xml"):
            roh = (ROOT / abruf["datei"]).read_text(encoding="utf-8", errors="replace")
            befund["supplemente"] = str(len(re.findall(r"<supplementary-material", roh)))
        ergebnis["studien"].append(befund)
        print("  " + s["doi"].ljust(34) + (befund["pmcid"] or "-").ljust(12)
              + " erlaubt=" + str(len(erlaubte)) + "  " + abruf["status"]
              + ("  sup=" + befund["supplemente"] if befund["supplemente"] else ""))
        time.sleep(0.5)

    n = len(ergebnis["studien"])
    auto = sum(1 for s in ergebnis["studien"]
               if s["abruf"]["status"] != "keine_erlaubte_quelle")
    veri = sum(1 for s in ergebnis["studien"]
               if s["abruf"]["status"].startswith(("geladen", "bereits")))
    ergebnis["raten"] = {"n": n, "automatisch": auto, "verifiziert": veri,
                         "auto_quote": round(auto / n, 3) if n else 0,
                         "veri_quote": round(veri / n, 3) if n else 0}
    (BASIS / ("pruefung_" + dateiname(doi, "json"))).write_text(
        json.dumps(ergebnis, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("\n  automatisch " + str(auto) + "/" + str(n) + "   verifiziert " + str(veri) + "/" + str(n))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--entdecken", action="store_true")
    parser.add_argument("--pruefen", metavar="DOI")
    parser.add_argument("--min-studien", type=int, default=6)
    parser.add_argument("--max-studien", type=int, default=10)
    parser.add_argument("--pro-thema", type=int, default=15)
    args = parser.parse_args()
    if args.entdecken:
        return entdecken(args.min_studien, args.max_studien, args.pro_thema)
    if args.pruefen:
        return pruefen(args.pruefen, args.max_studien)
    parser.error("--entdecken oder --pruefen DOI angeben")
    return 2


if __name__ == "__main__":
    sys.exit(main())
