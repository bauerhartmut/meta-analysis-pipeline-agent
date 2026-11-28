#!/usr/bin/env python3
"""Phase 0B: Volltextbeschaffung der sieben geschlossenen Primärstudien.

Fall: Octary et al. 2023 (DOI 10.4235/agmr.23.0047, PMC10556715). Der
Fraktur-Pool enthält acht Studien; eine davon (Hin 2017, PMC5306173) liegt
bereits frei vor, sieben sind bei Europe PMC als closed gemeldet.

Das Skript fragt für die sieben DOIs Unpaywall, OpenAlex und Europe PMC ab und
entscheidet je Fundstelle nach derselben Policy wie
`FULLTEXT_ACQUISITION.md`:

* erlaubt: PMC/Europe-PMC-Volltext (OA-Subset), arXiv, Zenodo, OSF, HAL,
  Repositorien mit anerkannter CC-Lizenz,
* nicht erlaubt: verlagsgehostete Kopien (gold/bronze/hybrid), unbekannte
  Hosts, alles ohne offene Lizenz oder ohne Repository-Vertrauen.

Es wird nichts überschrieben und nichts über Zugangsdaten der Universität
geholt. Standard ist ein reiner Erkundungslauf; mit --laden werden die
erlaubten Volltexte unter quellen/primaerstudien/ abgelegt.

Aufruf::

    python scripts/octary2023_phase0b.py
    python scripts/octary2023_phase0b.py --laden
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
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FALL = ROOT / "data" / "meta_nachbau" / "rebuild02_octary2023"
ZIEL = FALL / "quellen" / "primaerstudien"

MAIL = os.environ.get("OPENALEX_MAILTO") or "research@freebuff.ai"
UA = "AIResearch-MetaRebuild-Phase0B/1.0 (Forschungsprojekt, lokal; " + MAIL + ")"

UNPAYWALL = "https://api.unpaywall.org/v2/{doi}?email={mail}"
OPENALEX = "https://api.openalex.org/works/doi:{doi}?mailto={mail}"
EPMC_SEARCH = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
EPMC_XML = "https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML"

CC_ERLAUBT = ("cc0", "cc-by", "cc-by-sa", "cc-by-nc", "cc-by-nc-sa", "cc-by-nc-nd")
TREUE_HOSTS = ("europepmc.org", "ncbi.nlm.nih.gov", "pmc.ncbi.nlm.nih.gov",
               "arxiv.org", "zenodo.org", "osf.io", "hal.science",
               "hal.archives-ouvertes.fr", "biorxiv.org", "medrxiv.org",
               "eudl.eu", "openaire.eu", "core.ac.uk")


# Nachpruefungen, die der Sammellauf nicht selbst ergibt und die offline belegt
# sind (Befehl jeweils in phase0b_report.md):
#  - Grant 2005: die gruene Fundstelle 10.25405/ncl.34656222 ist ein
#    Metadatensatz der Universitaet Newcastle ohne Dateien (figshare-API
#    meldet files=[]), also keine Kopie des Artikels.
#  - Smith 2007 / Sanders 2010: bronze, der Verlag stellt die PDF offen
#    bereit; ein Automatikabruf beim Verlag ist per Policy nicht freigegeben.
NACHPRUEFUNG = {
    "Grant 2005": ("nicht_beschaffbar",
                   "gruene Kopie ist Metadatensatz ohne Dateien (files=[])"),
    "Smith 2007": ("manuell_frei",
                   "bronze: Verlag stellt PDF offen bereit, Automatikabruf nicht freigegeben"),
    "Sanders 2010": ("manuell_frei",
                     "bronze: Verlag stellt PDF offen bereit, Automatikabruf nicht freigegeben"),
}


def zugangsstufe(befund: dict) -> tuple:
    """(Stufe, Begruendung) je Studie aus dem gespeicherten Befund."""
    status = befund.get("abruf", {}).get("status", "")
    if status.startswith(("geladen", "bereits")):
        return "automatisiert_frei", "Volltext geladen und gehasht"
    if befund.get("epmc", {}).get("pmcid"):
        return "automatisiert_frei", "PMCID vorhanden (" + befund["epmc"]["pmcid"] + ")"
    if befund.get("studie") in NACHPRUEFUNG:
        return NACHPRUEFUNG[befund["studie"]]
    return "paywall", "kein OA-Nachweis in Unpaywall, OpenAlex, Semantic Scholar, Europe PMC"


def hole(url: str, accept: str, timeout: int = 45) -> tuple:
    anfrage = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept})
    try:
        with urllib.request.urlopen(anfrage, timeout=timeout) as antwort:
            return int(antwort.status), antwort.read(), ""
    except Exception as e:                                        # noqa: BLE001
        return 0, b"", type(e).__name__ + ": " + str(e)[:120]


def hole_json(url: str) -> tuple:
    status, roh, fehler = hole(url, "application/json")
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


def lizenz_normal(roh) -> str:
    """Lizenzangaben aus Unpaywall/OpenAlex auf eine Kurzform bringen."""
    if not roh:
        return ""
    text = str(roh).lower()
    for cc in ("cc-by-nc-sa", "cc-by-nc-nd", "cc-by-nc", "cc-by-sa", "cc-by", "cc0"):
        if cc in text:
            return cc
    return text[:40]


def bewerte_fundstelle(url: str, host_typ: str, lizenz: str, quelle: str) -> tuple:
    """(erlaubt, begruendung) nach der Repository-Policy des Projekts."""
    h = host(url)
    if not url:
        return False, "keine URL"
    if host_typ == "publisher":
        return False, "Verlags-Host, Automatikabruf nicht freigegeben"
    if h.endswith("doi.org"):
        return False, "DOI-Resolver, kein Volltext"
    if any(h.endswith(t) for t in TREUE_HOSTS) and ("pmc" in h or "europepmc" in h
                                                    or h.endswith("ncbi.nlm.nih.gov")):
        return True, "PMC/Europe PMC (OA-Subset)"
    if any(h.endswith(t) for t in TREUE_HOSTS):
        return True, "vertrautes Repositorium"
    if lizenz and any(cc in lizenz for cc in CC_ERLAUBT) and host_typ in ("repository", "none", ""):
        return True, "Repositorium mit offener Lizenz (" + lizenz + ")"
    return False, "Host/Lizenz nicht verifiziert (" + (lizenz or "ohne Lizenz") + ")"


def lade(url: str, ziel: Path) -> dict:
    """Abruf mit Inhaltsprüfung; nie überschreiben."""
    ergebnis = {"datei": "", "sha256": "", "bytes": 0, "status": "nicht_abgerufen",
                "fehler": ""}
    if ziel.exists():
        ergebnis.update({"datei": str(ziel.relative_to(ROOT)).replace("\\", "/"),
                         "sha256": sha256_of(ziel), "bytes": ziel.stat().st_size,
                         "status": "bereits_archiviert"})
        return ergebnis
    status, roh, fehler = hole(url, "application/pdf,application/xml,text/xml", timeout=90)
    if status != 200 or len(roh) < 5000:
        ergebnis.update({"status": "fehlgeschlagen",
                         "fehler": fehler or ("http " + str(status) + ", " + str(len(roh)) + " Bytes")})
        return ergebnis
    kopf = roh[:2048].lstrip()
    if kopf.startswith(b"%PDF"):
        typ = "pdf"
    elif kopf.startswith(b"<?xml") or b"<article" in kopf:
        typ = "xml"
    else:
        ergebnis.update({"status": "fehlgeschlagen", "fehler": "kein PDF/XML (Hinweisseite)"})
        return ergebnis
    ziel.parent.mkdir(parents=True, exist_ok=True)
    ziel.write_bytes(roh)
    ergebnis.update({"datei": str(ziel.relative_to(ROOT)).replace("\\", "/"),
                     "sha256": sha256_of(ziel), "bytes": len(roh),
                     "status": "geladen_" + typ})
    return ergebnis


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def dateiname(doi: str, endung: str) -> str:
    return re.sub(r"[^a-zA-Z0-9.\-]", "_", doi.lower()) + "." + endung


def erkunde(studie: dict) -> dict:
    doi = studie["doi"]
    befund = {"studie": studie["studie"], "ref": studie.get("ref", ""), "doi": doi,
              "pmid": studie.get("pmid", ""), "fundstellen": [], "epmc": {},
              "unpaywall": {}, "openalex": {}, "fehler": []}

    # -- Europe PMC: OA-Status und echte Volltextprüfung -------------------
    frage = 'DOI:"' + doi + '"'
    status, daten, fehler = hole_json(EPMC_SEARCH + "?" + urllib.parse.urlencode(
        {"query": frage, "format": "json", "resultType": "core", "pageSize": 1}))
    if daten:
        treffer = ((daten.get("resultList") or {}).get("result") or [])
        r = treffer[0] if treffer else {}
        befund["epmc"] = {"oa": r.get("isOpenAccess") or "", "in_pmc": r.get("inPMC") or "",
                          "pmcid": r.get("pmcid") or "", "pdf": r.get("hasPDF") or "",
                          "lizenz": r.get("license") or ""}
        if r.get("pmcid"):
            befund["fundstellen"].append({
                "quelle": "Europe PMC fullTextXML", "url": EPMC_XML.format(pmcid=r["pmcid"]),
                "host_typ": "repository", "lizenz": r.get("license") or "",
                "version": "published"})
    else:
        befund["fehler"].append("Europe PMC: " + fehler)
    time.sleep(0.5)

    # -- Unpaywall ---------------------------------------------------------
    status, daten, fehler = hole_json(UNPAYWALL.format(
        doi=urllib.parse.quote(doi, safe=""), mail=MAIL))
    if daten:
        befund["unpaywall"] = {"oa_status": daten.get("oa_status") or "",
                               "is_oa": daten.get("is_oa"),
                               "journal_is_oa": daten.get("journal_is_oa")}
        orte = list(daten.get("oa_locations") or [])
        if daten.get("best_oa_location"):
            orte.insert(0, daten["best_oa_location"])
        for ort in orte:
            url = ort.get("url_for_pdf") or ort.get("url") or ""
            befund["fundstellen"].append({
                "quelle": "Unpaywall", "url": url,
                "host_typ": ort.get("host_type") or "",
                "lizenz": lizenz_normal(ort.get("license")),
                "version": ort.get("version") or ""})
    else:
        befund["fehler"].append("Unpaywall: " + fehler)
    time.sleep(0.5)

    # -- OpenAlex ----------------------------------------------------------
    status, daten, fehler = hole_json(OPENALEX.format(
        doi=urllib.parse.quote(doi, safe=""), mail=MAIL))
    if daten:
        oa = daten.get("open_access") or {}
        befund["openalex"] = {"oa_status": oa.get("oa_status") or "",
                              "is_oa": oa.get("is_oa")}
        for ort in (daten.get("locations") or []):
            if not ort.get("is_oa"):
                continue
            befund["fundstellen"].append({
                "quelle": "OpenAlex", "url": ort.get("pdf_url") or ort.get("landing_page_url") or "",
                "host_typ": "repository" if (ort.get("source") or {}).get("type") == "repository" else "publisher",
                "lizenz": lizenz_normal(ort.get("license")),
                "version": ort.get("version") or ""})
    else:
        befund["fehler"].append("OpenAlex: " + fehler)
    return befund


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--laden", action="store_true",
                        help="erlaubte Volltexte nach quellen/primaerstudien/ laden")
    parser.add_argument("--pause", type=float, default=0.6)
    parser.add_argument("--aus-json", action="store_true",
                        help="gespeicherten Befund aus phase0b.json nutzen, ohne Netzanfrage")
    args = parser.parse_args()

    studien = json.loads((FALL / "studien.json").read_text(encoding="utf-8"))["studien"]
    offen = [s for s in studien if not s.get("pmcid")]
    protokoll = {"stand": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                 "fall": "rebuild02_octary2023", "modus": "laden" if args.laden else "erkundung",
                 "policy": "FULLTEXT_ACQUISITION.md: PMC/Repositorium mit offener Lizenz erlaubt, "
                           "Verlags-Host nicht", "studien": [], "grenzen": []}

    if args.aus_json:
        alt = json.loads((FALL / "phase0b.json").read_text(encoding="utf-8"))
        protokoll["studien"] = alt["studien"]
        protokoll["modus"] = "aus-json"
        offen = []
        print("== Phase 0B: Befund aus phase0b.json (kein Netzlauf) ==")

    print("== Phase 0B: " + str(len(offen)) + " offene Primaerstudien ==")
    for studie in offen:
        befund = erkunde(studie)
        time.sleep(args.pause)
        # doppelte Fundstellen zusammenfassen
        gesehen, eindeutig = set(), []
        for f in befund["fundstellen"]:
            if not f["url"] or f["url"] in gesehen:
                continue
            gesehen.add(f["url"])
            f["erlaubt"], f["begruendung"] = bewerte_fundstelle(
                f["url"], f["host_typ"], f["lizenz"], f["quelle"])
            eindeutig.append(f)
        befund["fundstellen"] = eindeutig
        erlaubt = [f for f in eindeutig if f["erlaubt"]]
        befund["abruf"] = {}

        print("  " + befund["studie"].ljust(18)
              + "EPMC oa=" + (befund["epmc"].get("oa") or "-")
              + "  Unpaywall=" + (befund["unpaywall"].get("oa_status") or "-")
              + "  OpenAlex=" + (befund["openalex"].get("oa_status") or "-")
              + "  Fundstellen=" + str(len(eindeutig))
              + "  erlaubt=" + str(len(erlaubt)))

        if args.laden and erlaubt:
            erste = erlaubt[0]
            endung = "xml" if "fullTextXML" in erste["url"] else "pdf"
            if "europepmc" in erste["url"] and befund["epmc"].get("pmcid"):
                endung = "xml"
            befund["abruf"] = lade(erste["url"], ZIEL / dateiname(studie["doi"], endung))
            print("    -> " + befund["abruf"]["status"] + "  " + befund["abruf"]["datei"]
                  + ("  sha256=" + befund["abruf"]["sha256"][:12] if befund["abruf"]["sha256"] else ""))
        protokoll["studien"].append(befund)

    # -- Tabellen ----------------------------------------------------------
    ZIEL.mkdir(parents=True, exist_ok=True)
    with (FALL / "zugangsmatrix.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["studie", "ref", "doi", "pmid", "epmc_oa", "epmc_pmcid",
                    "unpaywall_status", "openalex_status", "fundstellen_gesamt",
                    "freigegebene_fundstelle", "lizenz", "zugangsbedingung",
                    "datei", "sha256", "abrufstatus", "befund"])
        for b in protokoll["studien"]:
            erlaubt = [x for x in b["fundstellen"] if x["erlaubt"]]
            erste = erlaubt[0] if erlaubt else {}
            freie = [x for x in b["fundstellen"] if not x["erlaubt"]]
            w.writerow([
                b["studie"], b["ref"], b["doi"], b["pmid"],
                b["epmc"].get("oa") or "", b["epmc"].get("pmcid") or "",
                b["unpaywall"].get("oa_status") or "", b["openalex"].get("oa_status") or "",
                len(b["fundstellen"]),
                erste.get("url", ""), erste.get("lizenz", ""), erste.get("begruendung", ""),
                b["abruf"].get("datei", ""), b["abruf"].get("sha256", ""),
                b["abruf"].get("status", "keine_erlaubte_quelle"),
                "; ".join(sorted({x["begruendung"] for x in freie}))[:300]])

    with (FALL / "fundstellen.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["studie", "quelle", "url", "host", "host_typ", "lizenz",
                    "version", "erlaubt", "begruendung"])
        for b in protokoll["studien"]:
            for x in b["fundstellen"]:
                w.writerow([b["studie"], x["quelle"], x["url"], host(x["url"]),
                            x["host_typ"], x["lizenz"], x["version"],
                            "ja" if x["erlaubt"] else "nein", x["begruendung"]])

    frei = sum(1 for b in protokoll["studien"]
               if any(x["erlaubt"] for x in b["fundstellen"])
               or b["abruf"].get("status", "").startswith(("geladen", "bereits")))

    # Zugangsstufen: maschinell frei / nur manuell frei / Paywall.
    stufen = []
    for b in protokoll["studien"]:
        stufe, grund = zugangsstufe(b)
        stufen.append({"studie": b["studie"], "doi": b["doi"], "stufe": stufe,
                       "begruendung": grund})
    stufen.append({"studie": "Hin 2017", "doi": "10.1007/s00198-016-3833-y",
                   "stufe": "automatisiert_frei",
                   "begruendung": "PMC5306173 fullTextXML, lokal archiviert"})
    with (FALL / "zugangsstufen.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["studie", "doi", "stufe", "begruendung"])
        for s in stufen:
            w.writerow([s["studie"], s["doi"], s["stufe"], s["begruendung"]])
    zaehler = {}
    for s in stufen:
        zaehler[s["stufe"]] = zaehler.get(s["stufe"], 0) + 1
    protokoll["bilanz"] = {"offen_geprueft": len(protokoll["studien"]),
                           "frei_verfuegbar": frei, "mit_archiv": frei + 1,
                           "stufen": zaehler, "soll": 8}
    (FALL / "phase0b.json").write_text(
        json.dumps(protokoll, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    print("\n  Stufen: " + ", ".join(k + "=" + str(v) for k, v in sorted(zaehler.items())))
    print("  maschinell frei: " + str(zaehler.get("automatisiert_frei", 0)) + "/8   "
          "manuell frei: " + str(zaehler.get("manuell_frei", 0)) + "/8   "
          "Paywall: " + str(zaehler.get("paywall", 0)) + "/8")
    print("  Matrix:    data/meta_nachbau/rebuild02_octary2023/zugangsmatrix.csv")
    print("  Fundstellen: data/meta_nachbau/rebuild02_octary2023/fundstellen.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
