"""Phase 1b: Volltext, Tabellen und Primaerzugang der Kandidaten pruefen.

Read-only Netzabruf, keine Modellaufrufe. Der Europe-PMC-Endpunkt
`fullTextXML` liefert fuer die neuen PMC-IDs HTTP 500 (09.12.2026 geprueft),
deshalb wird der Volltext ueber NCBI `efetch` geholt. Je Kandidat:

1. JATS-XML laden; ein Abstract-only-Treffer ist ein Verwurf.
2. `<table-wrap>` zaehlen.
3. die Referenzliste lesen und je Referenz die PMID sammeln.
4. in **einem** Europe-PMC-Aufruf pruefen, welche dieser PMIDs eine offene
   PMCID haben.
5. die offene Quote rechnen (offene Primaertexte / Referenzen mit PMID).

Rohantworten liegen unter `rohdaten/`. Ergebnis: `zugang.json` und `zugang.md`.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import xml.etree.ElementTree as ET

import requests

ZIEL = os.path.join("data", "meta_nachbau", "kandidaten_20261209")
ROH = os.path.join(ZIEL, "rohdaten")
EFETCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
EPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
UA = {"User-Agent": "meta-nachbau-kandidaten/1.0 (research; local)"}


def cache(name: str) -> str:
    return os.path.join(ROH, re.sub(r"[^A-Za-z0-9_.-]", "_", name))


def hole(url: str, params: dict, name: str, pause: float = 0.5,
         versuche: int = 3) -> str:
    pfad = cache(name)
    if os.path.exists(pfad):
        return open(pfad, encoding="utf-8", errors="replace").read()
    for versuch in range(versuche):
        try:
            antwort = requests.get(url, params=params, headers=UA, timeout=90)
            if antwort.status_code == 200 and antwort.text.strip():
                time.sleep(pause)
                with open(pfad, "w", encoding="utf-8") as datei:
                    datei.write(antwort.text)
                return antwort.text
        except requests.RequestException:
            pass
        time.sleep(2.0 * (versuch + 1))
    return ""


def volltext(pmcid: str) -> str:
    return hole(EFETCH, {"db": "pmc", "id": pmcid, "rettype": "xml"},
                "efetch_%s.xml" % pmcid)


def auswerten(xml: str) -> dict:
    aus = {"tabellen": 0, "pmids": [], "titel": []}
    try:
        baum = ET.fromstring(xml)
    except ET.ParseError:
        return aus
    aus["tabellen"] = len(baum.findall(".//table-wrap"))
    for ref in baum.findall(".//ref"):
        pid = ""
        for kennung in ref.findall(".//pub-id"):
            if (kennung.get("pub-id-type") or "").lower() == "pmid":
                pid = (kennung.text or "").strip()
        titel = " ".join((ref.findtext(".//article-title") or "").split())
        if pid:
            aus["pmids"].append(pid)
            aus["titel"].append(titel[:90])
        else:
            aus["titel"].append("")
    return aus


def offene_pmids(pmids: list, marke: str) -> dict:
    """Europe PMC: welche PMIDs haben eine offene PMCID?"""
    aus = {}
    for start in range(0, len(pmids), 40):
        block = pmids[start:start + 40]
        query = " OR ".join("EXT_ID:%s" % p for p in block)
        text = hole(EPMC, {"query": query, "format": "json",
                           "pageSize": 100, "resultType": "lite"},
                    "epmc_%s_%d.json" % (marke, start), pause=1.0)
        if not text:
            continue
        try:
            daten = json.loads(text)
        except json.JSONDecodeError:
            continue
        for satz in (daten.get("resultList") or {}).get("result") or []:
            pid = str(satz.get("pmid") or "")
            aus[pid] = {"pmcid": satz.get("pmcid", ""),
                        "oa": satz.get("isOpenAccess", ""),
                        "titel": (satz.get("title") or "")[:90]}
    return aus


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--nur", default="")
    args = parser.parse_args()
    os.makedirs(ROH, exist_ok=True)
    with open(os.path.join(ZIEL, "kandidaten.json"), encoding="utf-8") as datei:
        kandidaten = json.load(datei)["kandidaten"]

    ergebnis = []
    for satz in kandidaten:
        if satz["quelle"] != "europepmc":
            continue
        if args.nur and satz["id"] != args.nur:
            continue
        pmcid = satz["id"]
        xml = volltext(pmcid)
        stand = {"id": pmcid, "titel": satz["titel"],
                 "k_abstract": satz["k_abstract"]}
        if len(xml) < 20000:
            stand["grund"] = "kein Volltext-XML (%d Zeichen)" % len(xml)
            ergebnis.append(stand)
            continue
        gelesen = auswerten(xml)
        offen = offene_pmids(gelesen["pmids"], pmcid)
        mit = [p for p in gelesen["pmids"] if offen.get(p, {}).get("pmcid")]
        wirklich_offen = [p for p in gelesen["pmids"]
                          if offen.get(p, {}).get("oa") == "Y"]
        stand.update({
            "volltext_zeichen": len(xml), "tabellen": gelesen["tabellen"],
            "referenzen": len(gelesen["titel"]), "pmids": len(gelesen["pmids"]),
            "mit_pmcid": len(mit), "offen_oa": len(wirklich_offen),
            "quote_pmcid": (len(mit) / len(gelesen["pmids"])
                            if gelesen["pmids"] else 0.0),
            "quote_oa": (len(wirklich_offen) / len(gelesen["pmids"])
                         if gelesen["pmids"] else 0.0),
            "fehlend": [{"pmid": p, "titel": offen.get(p, {}).get("titel", "")}
                        for p in gelesen["pmids"] if p not in wirklich_offen][:20],
        })
        ergebnis.append(stand)
        print("%s: Tabellen %d, PMIDs %d, mit PMCID %d, davon OA %d"
              % (pmcid, gelesen["tabellen"], len(gelesen["pmids"]),
                 len(mit), len(wirklich_offen)))

    with open(os.path.join(ZIEL, "zugang.json"), "w", encoding="utf-8") as datei:
        json.dump(ergebnis, datei, ensure_ascii=False, indent=1)
    zeilen = [
        "# Zugang der Kandidaten (Phase 1b)",
        "",
        "Volltext ueber NCBI `efetch` (Europe PMC `fullTextXML` liefert fuer",
        "diese IDs HTTP 500). Die Quote zaehlt Referenzen mit PMID, deren",
        "Europe-PMC-Datensatz `isOpenAccess = Y` traegt.",
        "",
        "| Kandidat | k | Volltext | Tabellen | Refs | PMIDs | offen (OA) | Quote |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for satz in ergebnis:
        if satz.get("grund"):
            zeilen.append("| `%s` | %s | - | - | - | - | - | - |"
                          % (satz["id"], satz.get("k_abstract", "-")))
            continue
        zeilen.append("| `%s` | %s | %d | %d | %d | %d | %d | %.0f %% |"
                      % (satz["id"], satz["k_abstract"],
                         satz["volltext_zeichen"], satz["tabellen"],
                         satz["referenzen"], satz["pmids"],
                         satz["offen_oa"], 100 * satz["quote_oa"]))
    zeilen += ["",
               "Die Quote ist eine **Obergrenze**: sie zaehlt alle Referenzen,",
               "auch Hintergrundzitate. Fuer das Gate zaehlt die im Paper",
               "eingeschlossene Studienliste, die kleiner ist.", ""]
    with open(os.path.join(ZIEL, "zugang.md"), "w", encoding="utf-8") as datei:
        datei.write("\n".join(zeilen))
    print("geschrieben: zugang.json / zugang.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
