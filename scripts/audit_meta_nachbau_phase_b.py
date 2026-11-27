#!/usr/bin/env python3
"""Phase B fuer META-REBUILD-01: OA-Zugangs- und Machbarkeitsaudit der zehn RCTs.

Fall: Wu et al. 2019 (DOI 10.1111/jdi.12876, PMC6400156). Geprueft werden die
zehn in Schritt A aufgeloesten Primaerstudien aus studien_v2.json.

Was das Skript tut
------------------
1. Europe PMC (resultType=core) je DOI: OA-Status, PMCID, Lizenz, hasSuppl,
   fullTextUrlList (welche legalen Volltextwege der Index kennt).
2. Bei vorhandener PMCID: echter Abruf des fullTextXML, Wurzelpruefung,
   Strukturzaehlung (Body-Zeichen, Tabellen, Abbildungen, Abschnitte).
3. Bei hasSuppl=Y: Abruf des Supplementary-ZIP, Eintragsliste, Pruefsumme.
4. OpenAlex je DOI: OA-Status und alle OA-Locations (Verlag, Repositorium)
   mit Lizenz und PDF-URL.
5. Nur wenn kein XML vorliegt und OpenAlex eine OA-PDF-Quelle ausweist:
   PDF-Abruf mit Signaturpruefung (%PDF), Seitenzahl und Identitaetsprobe
   (Erstautor + Jahr auf den ersten Seiten).
6. Lokale Spuren (Inbox, Metadaten, Volltextordner, Lauf-Datenbanken).

Was das Skript ausdruecklich nicht tut
--------------------------------------
Keine Extraktion von Ergebniswerten, keine Statistik, keine Modellaufrufe,
keine Aenderung an Benchmark, Goldwerten oder Piloten. Ein Abruf gilt nur als
Zugriff, wenn die Datei tatsaechlich lokal liegt und die Pruefsumme passt.

Keine Paywall-Umgehung: heruntergeladen wird nur, was Europe PMC als OA-XML
ausliefert oder was OpenAlex als OA-Location (is_oa=true) ausweist. Alles
andere wird als "nicht abrufbar" mit Grund protokolliert.

Aufruf::

    python scripts/audit_meta_nachbau_phase_b.py
    python scripts/audit_meta_nachbau_phase_b.py --ohne-download
"""

from __future__ import annotations

import argparse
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
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FALL = ROOT / "data" / "meta_nachbau" / "rebuild01_wu2019"
STUDIEN = FALL / "studien_v2.json"
QUELLEN = FALL / "quellen"
VOLLTEXTE = FALL / "volltexte"

EPMC_SEARCH = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
EPMC_XML = "https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML"
EPMC_SUPPL = "https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/supplementaryFiles"
OPENALEX = "https://api.openalex.org/works/https://doi.org/{doi}"
UA = "AIResearch-MetaRebuild-PhaseB/1.0 (Forschungsprojekt, lokal)"

MAX_BYTES = 25 * 1024 * 1024
ZAEHLER = {"anfragen": 0, "fehler": 0}


# --------------------------------------------------------------------------- #
# HTTP
# --------------------------------------------------------------------------- #
def hole(url: str, accept: str, timeout: int = 90, versuche: int = 3):
    """GET mit Backoff. Rueckgabe: (status, bytes, content_type, fehler)."""
    letzter = ""
    for i in range(versuche):
        anfrage = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept})
        ZAEHLER["anfragen"] += 1
        try:
            with urllib.request.urlopen(anfrage, timeout=timeout) as antwort:
                roh = antwort.read(MAX_BYTES + 1)
                if len(roh) > MAX_BYTES:
                    return 0, b"", "", "groesser als " + str(MAX_BYTES) + " Bytes"
                return (
                    int(antwort.status),
                    roh,
                    antwort.headers.get("Content-Type", ""),
                    "",
                )
        except urllib.error.HTTPError as e:
            letzter = "http " + str(e.code)
            ZAEHLER["fehler"] += 1
            if 400 <= e.code < 500:
                return e.code, b"", "", letzter
        except Exception as e:  # noqa: BLE001
            letzter = type(e).__name__ + ": " + str(e)
            ZAEHLER["fehler"] += 1
        if i + 1 < versuche:
            time.sleep(1.5 * (i + 1))
    return 0, b"", "", letzter


def hole_json(url: str, accept: str = "application/json"):
    status, roh, _kopf, fehler = hole(url, accept, timeout=45)
    if status != 200 or not roh:
        return None, fehler or ("http " + str(status))
    try:
        return json.loads(roh.decode("utf-8", "replace")), ""
    except Exception as e:  # noqa: BLE001
        return None, "JSON nicht lesbar: " + str(e)


def sha256_bytes(roh: bytes) -> str:
    return hashlib.sha256(roh).hexdigest()


# --------------------------------------------------------------------------- #
# Europe PMC
# --------------------------------------------------------------------------- #
def epmc_core(doi: str) -> dict:
    url = EPMC_SEARCH + "?" + urllib.parse.urlencode(
        {"query": 'DOI:"' + doi + '"', "format": "json",
         "resultType": "core", "pageSize": 1}
    )
    daten, fehler = hole_json(url)
    if fehler:
        return {"fehler": fehler}
    treffer = ((daten or {}).get("resultList") or {}).get("result") or []
    if not treffer:
        return {"fehler": "kein Europe-PMC-Treffer"}
    r = treffer[0]
    wege = []
    for u in ((r.get("fullTextUrlList") or {}).get("fullTextUrl") or []):
        wege.append({
            "availability": u.get("availability", ""),
            "availability_code": u.get("availabilityCode", ""),
            "document_style": u.get("documentStyle", ""),
            "site": u.get("site", ""),
            "url": u.get("url", ""),
        })
    return {
        "pmid": r.get("pmid", ""),
        "pmcid": r.get("pmcid", ""),
        "doi": r.get("doi", ""),
        "titel": (r.get("title") or "")[:250],
        "journal": r.get("journalTitle", ""),
        "jahr": r.get("pubYear", ""),
        "is_open_access": r.get("isOpenAccess", ""),
        "in_pmc": r.get("inPMC", ""),
        "in_epmc": r.get("inEPMC", ""),
        "lizenz": r.get("license", ""),
        "has_suppl": r.get("hasSuppl", ""),
        "has_pdf": r.get("hasPDF", ""),
        "wege": wege,
    }


def tag_von(element) -> str:
    return element.tag.split("}")[-1]


def xml_struktur(roh: bytes) -> dict:
    """Strukturmerkmale des JATS-Volltexts, ohne Ergebniswerte zu lesen."""
    import xml.etree.ElementTree as ET

    # Europe PMC liefert JATS ohne XML-Deklaration, aber mit DOCTYPE-Zeile.
    text = roh.decode("utf-8", "replace")
    text = re.sub(r"<\?xml[^>]*\?>", "", text, count=1)
    text = re.sub(r"<!DOCTYPE[^>]*>", "", text, count=1)
    try:
        wurzel = ET.fromstring(text)
    except Exception as e:  # noqa: BLE001
        return {"fehler": "XML nicht parsebar: " + str(e)}
    if tag_von(wurzel) != "article":
        return {"fehler": "unerwartete Wurzel: " + tag_von(wurzel)}

    zaehler = {"table-wrap": 0, "fig": 0, "ref": 0, "sec": 0,
               "supplementary-material": 0, "disp-formula": 0}
    for element in wurzel.iter():
        name = tag_von(element)
        if name in zaehler:
            zaehler[name] += 1

    body = None
    for element in wurzel.iter():
        if tag_von(element) == "body":
            body = element
            break
    text = " ".join("".join(body.itertext()).split()) if body is not None else ""

    abschnitte = []
    if body is not None:
        for element in body.iter():
            if tag_von(element) != "sec":
                continue
            titel = ""
            for kind in element:
                if tag_von(kind) == "title":
                    titel = " ".join("".join(kind.itertext()).split())
                    break
            if titel:
                abschnitte.append(titel[:80])

    klein = " | ".join(abschnitte).lower()
    return {
        "body_zeichen": len(text),
        "tables": zaehler["table-wrap"],
        "figures": zaehler["fig"],
        "referenzen": zaehler["ref"],
        "abschnitte": zaehler["sec"],
        "suppl_elemente": zaehler["supplementary-material"],
        "formeln": zaehler["disp-formula"],
        "hat_methoden": "method" in klein,
        "hat_ergebnisse": "result" in klein,
        "hat_diskussion": "discussion" in klein,
        # Aeltere JATS-Texte schliessen mit CONCLUSIONS statt DISCUSSION.
        "hat_fazit": "discussion" in klein or "conclusion" in klein,
        "abschnittstitel": abschnitte[:12],
    }


def epmc_volltext(pmcid: str) -> dict:
    status, roh, kopf, fehler = hole(EPMC_XML.format(pmcid=pmcid),
                                    "application/xml,text/xml", timeout=120)
    ergebnis = {"quelle": "Europe PMC fullTextXML", "http_status": status,
                "content_type": kopf, "bytes": len(roh), "fehler": fehler,
                "datei": "", "sha256": "", "struktur": {}}
    if status != 200 or len(roh) < 2000:
        ergebnis["fehler"] = fehler or "zu klein oder kein 200"
        return ergebnis
    kopftext = roh[:600].decode("utf-8", "replace").lstrip("\ufeff \r\n\t")
    # Gueltiges JATS kommt mit oder ohne XML-Deklaration, immer aber mit article-Wurzel.
    if not (kopftext.startswith("<?xml") or kopftext.startswith("<!DOCTYPE article")
            or kopftext.startswith("<article")):
        ergebnis["fehler"] = ("kein JATS (Kopf: "
                              + kopftext[:80].replace("\n", " ") + ")")
        return ergebnis
    struktur = xml_struktur(roh)
    ergebnis["struktur"] = struktur
    if struktur.get("fehler"):
        ergebnis["fehler"] = struktur["fehler"]
        return ergebnis
    ziel = QUELLEN / (pmcid + ".xml")
    QUELLEN.mkdir(parents=True, exist_ok=True)
    if ziel.exists() and ziel.stat().st_size == len(roh) and sha256_bytes(ziel.read_bytes()) == sha256_bytes(roh):
        pass  # identisch vorhanden, nicht neu schreiben
    else:
        ziel.write_bytes(roh)
    ergebnis["datei"] = str(ziel.relative_to(ROOT)).replace("\\", "/")
    ergebnis["sha256"] = sha256_bytes(ziel.read_bytes())
    return ergebnis


def epmc_supplement(pmcid: str) -> dict:
    status, roh, kopf, fehler = hole(EPMC_SUPPL.format(pmcid=pmcid),
                                    "application/zip,application/octet-stream", timeout=120)
    ergebnis = {"quelle": "Europe PMC supplementaryFiles", "http_status": status,
                "content_type": kopf, "bytes": len(roh), "fehler": fehler,
                "dateien": [], "datei": "", "sha256": ""}
    if status != 200 or not roh.startswith(b"PK"):
        ergebnis["fehler"] = fehler or "kein ZIP"
        return ergebnis
    try:
        with zipfile.ZipFile(io.BytesIO(roh)) as archiv:
            ergebnis["dateien"] = [
                {"name": i.filename, "bytes": i.file_size}
                for i in archiv.infolist() if not i.is_dir()
            ]
    except Exception as e:  # noqa: BLE001
        ergebnis["fehler"] = "ZIP nicht lesbar: " + str(e)
        return ergebnis
    ziel = QUELLEN / (pmcid + "_suppl.zip")
    ziel.write_bytes(roh)
    ergebnis["datei"] = str(ziel.relative_to(ROOT)).replace("\\", "/")
    ergebnis["sha256"] = sha256_bytes(roh)
    return ergebnis


# --------------------------------------------------------------------------- #
# OpenAlex
# --------------------------------------------------------------------------- #
def openalex(doi: str) -> dict:
    url = OPENALEX.format(doi=doi)
    daten, fehler = hole_json(url)
    if fehler:
        return {"fehler": fehler}
    oa = daten.get("open_access") or {}
    orte = []
    for ort in (daten.get("locations") or []):
        quelle = ort.get("source") or {}
        orte.append({
            "is_oa": bool(ort.get("is_oa")),
            "pdf_url": ort.get("pdf_url") or "",
            "landing_page_url": ort.get("landing_page_url") or "",
            "lizenz": ort.get("license") or "",
            "version": ort.get("version") or "",
            "host_type": quelle.get("type") or "",
            "quelle": quelle.get("display_name") or "",
        })
    best = daten.get("best_oa_location") or {}
    return {
        "is_oa": bool(oa.get("is_oa")),
        "oa_status": oa.get("oa_status") or "",
        "oa_url": oa.get("oa_url") or "",
        "best": {
            "is_oa": bool(best.get("is_oa")),
            "pdf_url": best.get("pdf_url") or "",
            "landing_page_url": best.get("landing_page_url") or "",
            "lizenz": best.get("license") or "",
            "version": best.get("version") or "",
        },
        "orte": orte,
    }


def semantic_scholar(doi: str) -> dict:
    """Dritter legaler Index: nennt oft eine OA-PDF, die OpenAlex nicht fuehrt."""
    url = ("https://api.semanticscholar.org/graph/v1/paper/DOI:"
           + urllib.parse.quote(doi, safe="") + "?fields=title,isOpenAccess,openAccessPdf")
    daten, fehler = hole_json(url)
    if fehler and "429" in fehler:          # Rate-Limit: einmal mit Wartezeit
        time.sleep(8)
        daten, fehler = hole_json(url)
    if fehler:
        return {"fehler": fehler}
    pdf = daten.get("openAccessPdf") or {}
    return {"is_open_access": bool(daten.get("isOpenAccess")),
            "pdf_url": pdf.get("url") or "",
            "lizenz": pdf.get("license") or "",
            "status": pdf.get("status") or ""}


# --------------------------------------------------------------------------- #
# PDF
# --------------------------------------------------------------------------- #
def pdf_pruefen(pfad: Path, nachname: str, jahr) -> dict:
    ergebnis = {"seiten": 0, "zeichen": 0, "identitaet": "nicht_pruefbar", "fehler": ""}
    try:
        from pypdf import PdfReader
        leser = PdfReader(str(pfad))
        ergebnis["seiten"] = len(leser.pages)
        text = ""
        for i in range(min(3, len(leser.pages))):
            try:
                text += leser.pages[i].extract_text() or ""
            except Exception:  # noqa: BLE001
                pass
        text = " ".join(text.split())
        ergebnis["zeichen"] = len(text)
        klein = text.lower()
        name_da = bool(nachname) and nachname.split()[-1].lower() in klein
        jahr_da = str(jahr) in klein
        if name_da and jahr_da:
            ergebnis["identitaet"] = "plausibel"
        elif name_da:
            ergebnis["identitaet"] = "name_ja_jahr_nein"
        elif text:
            ergebnis["identitaet"] = "unplausibel"
    except Exception as e:  # noqa: BLE001
        ergebnis["fehler"] = type(e).__name__ + ": " + str(e)
    return ergebnis


def lade_pdf(url: str, ziel: Path) -> dict:
    # Verlags-Hosts antworten teils gar nicht: ein Versuch, kurzer Timeout.
    status, roh, kopf, fehler = hole(url, "application/pdf", timeout=45, versuche=1)
    ergebnis = {"url": url, "http_status": status, "content_type": kopf,
                "bytes": len(roh), "fehler": fehler, "datei": "", "sha256": ""}
    if status != 200 or not roh:
        ergebnis["fehler"] = fehler or ("http " + str(status))
        return ergebnis
    if not roh.startswith(b"%PDF"):
        ergebnis["fehler"] = "keine PDF-Signatur (vermutlich HTML/Login)"
        return ergebnis
    ziel.parent.mkdir(parents=True, exist_ok=True)
    ziel.write_bytes(roh)
    ergebnis["datei"] = str(ziel.relative_to(ROOT)).replace("\\", "/")
    ergebnis["sha256"] = sha256_bytes(roh)
    return ergebnis


# --------------------------------------------------------------------------- #
# Bewertung
# --------------------------------------------------------------------------- #
def vollstaendigkeit_bewerten(xml: dict, pdf: dict) -> tuple[str, list]:
    hinweise = []
    if xml.get("struktur") and not xml["struktur"].get("fehler"):
        s = xml["struktur"]
        teile = [str(s["body_zeichen"]) + " Zeichen Fliesstext",
                 str(s["tables"]) + " Tabellen",
                 str(s["figures"]) + " Abbildungen"]
        if s["hat_methoden"] and s["hat_ergebnisse"] and s["hat_fazit"]:
            return "vollstaendig (Methoden, Ergebnisse, Diskussion/Fazit, " + ", ".join(teile) + ")", hinweise
        fehlend = [n for n, k in (("Methoden", "hat_methoden"),
                                  ("Ergebnisse", "hat_ergebnisse"),
                                  ("Diskussion/Fazit", "hat_fazit")) if not s[k]]
        hinweise.append("Abschnittstitel ohne " + "/".join(fehlend))
        return "eingeschraenkt (" + ", ".join(teile) + ")", hinweise
    if pdf.get("seiten"):
        return ("PDF mit " + str(pdf["seiten"]) + " Seiten, Textschicht "
                + str(pdf["zeichen"]) + " Zeichen auf den ersten 3 Seiten"), hinweise
    return "kein Volltext abrufbar", hinweise


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--ohne-download", action="store_true",
                        help="nur pruefen, nichts speichern")
    parser.add_argument("--pause", type=float, default=0.6,
                        help="Pause zwischen Netzanfragen in Sekunden")
    args = parser.parse_args()

    if not STUDIEN.exists():
        print("Studienliste fehlt: " + str(STUDIEN), file=sys.stderr)
        return 2
    studien = json.loads(STUDIEN.read_text(encoding="utf-8"))["studien"]

    # Lokale Spuren aus dem Phase-0-Audit wiederverwenden (kein doppelter Code).
    sys.path.insert(0, str(ROOT / "scripts"))
    import audit_meta_nachbau_phase0 as phase0  # noqa: PLC0415

    import logging
    logging.getLogger("pypdf").setLevel(logging.ERROR)   # fontTools-Hinweise stumm

    abruf = datetime.now(timezone.utc).isoformat(timespec="seconds")
    protokoll = {
        "stand": abruf,
        "phase": "B (OA-Zugangs- und Machbarkeitsaudit)",
        "fall": "rebuild01_wu2019",
        "grundlage": "studien_v2.json (Identitaet aus Schritt A)",
        "downloads": not args.ohne_download,
        "studien": [],
        "summe": {},
    }

    for studie in studien:
        code = studie["study_code"]
        jahr = studie["jahr_kurz"]
        label = code + " " + str(jahr)
        doi = studie.get("doi", "")
        print("== " + label + " (" + doi + ") ==")

        eintrag = {
            "studie": label, "doi": doi,
            "pmid_schritt_a": studie.get("pmid", ""),
            "pmcid_schritt_a": studie.get("pmcid", ""),
            "titel": studie.get("titel", ""),
            "erstautor": studie.get("erstautor", ""),
            "epmc": {}, "xml": {}, "suppl": {}, "openalex": {},
            "semantic_scholar": {}, "pdf": {}, "freikopien": [], "lokal": {},
            "zugang": "nein",
            "vollstaendigkeit": "", "tabellen": "nein",
            "ergaenzmaterial": "nein", "einschraenkungen": [],
            "belege": [],
        }

        eintrag["lokal"] = phase0.lokale_spuren(
            doi, studie.get("pmcid", ""), code, jahr)

        core = epmc_core(doi)
        eintrag["epmc"] = core
        time.sleep(args.pause)

        pmcid = core.get("pmcid", "") or studie.get("pmcid", "")
        if core.get("fehler"):
            eintrag["einschraenkungen"].append("Europe PMC: " + core["fehler"])
        else:
            eintrag["belege"].append(
                "Europe PMC: OA=" + (core.get("is_open_access") or "-")
                + ", inPMC=" + (core.get("in_pmc") or "-")
                + ", PMCID=" + (pmcid or "-")
                + ", Lizenz=" + (core.get("lizenz") or "-")
                + ", hasSuppl=" + (core.get("has_suppl") or "-"))
            if core.get("pmcid") and not studie.get("pmcid"):
                eintrag["einschraenkungen"].append(
                    "PMCID erst ueber Europe PMC gefunden: " + core["pmcid"])
            if not pmcid:
                eintrag["einschraenkungen"].append(
                    "kein PMCID: Europe-PMC-XML-Weg nicht verfuegbar")

        if pmcid and not args.ohne_download:
            xml = epmc_volltext(pmcid)
            eintrag["xml"] = xml
            time.sleep(args.pause)
            if xml.get("sha256"):
                eintrag["belege"].append(
                    "fullTextXML " + pmcid + ": HTTP " + str(xml["http_status"])
                    + ", " + str(xml["bytes"]) + " Bytes, sha256 "
                    + xml["sha256"][:16] + "…")
            else:
                eintrag["einschraenkungen"].append(
                    "fullTextXML " + pmcid + " nicht abrufbar: "
                    + (xml.get("fehler") or "unbekannt"))

            if core.get("has_suppl") == "Y":
                suppl = epmc_supplement(pmcid)
                eintrag["suppl"] = suppl
                time.sleep(args.pause)
                if suppl.get("sha256"):
                    eintrag["belege"].append(
                        "Supplementary " + pmcid + ": HTTP 200, "
                        + str(len(suppl["dateien"])) + " Dateien, "
                        + str(suppl["bytes"]) + " Bytes ZIP")
                else:
                    eintrag["einschraenkungen"].append(
                        "hasSuppl=Y, aber ZIP nicht abrufbar: "
                        + (suppl.get("fehler") or "unbekannt"))
            else:
                eintrag["suppl"] = {"http_status": 0,
                                    "fehler": "hasSuppl != Y (kein Versuch)"}
        elif pmcid:
            eintrag["xml"] = {"fehler": "Abruf uebersprungen (--ohne-download)"}

        oa = openalex(doi)
        eintrag["openalex"] = oa
        time.sleep(args.pause)
        s2 = semantic_scholar(doi)
        eintrag["semantic_scholar"] = s2
        time.sleep(args.pause)
        if s2.get("pdf_url"):
            eintrag["belege"].append(
                "Semantic Scholar: OA-PDF " + s2["pdf_url"][:80]
                + " (Lizenz " + (s2.get("lizenz") or "ohne Angabe") + ")")
        elif s2.get("fehler"):
            eintrag["einschraenkungen"].append("Semantic Scholar: " + s2["fehler"])
        if oa.get("fehler"):
            eintrag["einschraenkungen"].append("OpenAlex: " + oa["fehler"])
        else:
            eintrag["belege"].append(
                "OpenAlex: oa_status=" + (oa.get("oa_status") or "-")
                + ", " + str(len(oa.get("orte") or [])) + " Locations, "
                + str(sum(1 for o in (oa.get("orte") or []) if o["is_oa"]))
                + " davon OA")

        # PDF nur, wenn kein XML vorliegt und OpenAlex eine OA-Quelle nennt.
        if not eintrag["xml"].get("sha256") and not args.ohne_download:
            kandidaten = []
            best = oa.get("best") or {}
            if best.get("is_oa") and best.get("pdf_url"):
                kandidaten.append(best)
            for ort in (oa.get("orte") or []):
                if ort["is_oa"] and ort["pdf_url"] and ort not in kandidaten:
                    kandidaten.append(ort)
            if not kandidaten and s2.get("pdf_url"):
                kandidaten.append({"is_oa": True, "pdf_url": s2["pdf_url"],
                                   "lizenz": s2.get("lizenz", ""),
                                   "quelle": "Semantic Scholar"})
            if kandidaten:
                ziel = VOLLTEXTE / (code.lower() + "_" + str(jahr) + ".pdf")
                versuch = lade_pdf(kandidaten[0]["pdf_url"], ziel)
                versuch["lizenz"] = kandidaten[0].get("lizenz", "")
                versuch["host"] = kandidaten[0].get("quelle", "")
                if versuch.get("sha256"):
                    versuch.update(pdf_pruefen(ziel, studie.get("erstautor", ""), jahr))
                    eintrag["belege"].append(
                        "OA-PDF: " + str(versuch["seiten"]) + " Seiten, Identitaet "
                        + versuch["identitaet"] + ", Lizenz "
                        + (versuch["lizenz"] or "ohne Angabe"))
                else:
                    eintrag["einschraenkungen"].append(
                        "OA-PDF nicht abrufbar: " + (versuch.get("fehler") or "unbekannt")
                        + " (" + kandidaten[0]["pdf_url"] + ")")
                eintrag["pdf"] = versuch
                time.sleep(args.pause)
            else:
                eintrag["einschraenkungen"].append(
                    "kein OA-Volltextweg in OpenAlex (kein XML, keine OA-PDF-URL)")

        # Freikopien, die Europe PMC ueber Unpaywall meldet (Code F/F6):
        # einmal pruefen, ob der Verlag sie automatisiert ausliefert.
        if not eintrag["xml"].get("sha256") and not eintrag["pdf"].get("sha256") \
                and not args.ohne_download:
            proben = []
            for weg in (core.get("wege") or []):
                if weg.get("availability_code") not in ("F", "F6") or not weg.get("url"):
                    continue
                status, roh, kopf, fehler = hole(
                    weg["url"], "application/pdf,text/html", timeout=30, versuche=1)
                probe = {"url": weg["url"], "code": weg["availability_code"],
                         "http_status": status, "content_type": kopf,
                         "bytes": len(roh), "fehler": fehler,
                         "pdf_signatur": roh.startswith(b"%PDF")}
                if probe["pdf_signatur"]:
                    ziel = VOLLTEXTE / (code.lower() + "_" + str(jahr) + ".pdf")
                    ziel.write_bytes(roh)
                    probe.update(pdf_pruefen(ziel, studie.get("erstautor", ""), jahr))
                    probe["datei"] = str(ziel.relative_to(ROOT)).replace("\\", "/")
                    probe["sha256"] = sha256_bytes(roh)
                    eintrag["pdf"] = dict(probe, quelle="Verlags-Freikopie (" + weg["site"] + ")")
                proben.append(probe)
                time.sleep(args.pause)
                if probe["pdf_signatur"]:
                    break
            eintrag["freikopien"] = proben
            for probe in proben:
                if not probe["pdf_signatur"]:
                    eintrag["einschraenkungen"].append(
                        "Freikopie laut Europe PMC/Unpaywall (" + probe["code"] + ") "
                        + probe["url"] + ": HTTP " + str(probe["http_status"])
                        + " - automatischer Abruf verweigert")

        # Zugang und Vollstaendigkeit
        if eintrag["xml"].get("sha256"):
            eintrag["zugang"] = "ja"
            eintrag["tabellen"] = ("ja" if eintrag["xml"]["struktur"].get("tables")
                                   else "nein")
        elif eintrag["pdf"].get("sha256"):
            eintrag["zugang"] = "ja"
            eintrag["tabellen"] = "im PDF (nicht maschinell geprueft)"
        else:
            eintrag["zugang"] = "nein"

        eintrag["vollstaendigkeit"], hinweise = vollstaendigkeit_bewerten(
            eintrag["xml"], eintrag["pdf"])
        eintrag["einschraenkungen"].extend(hinweise)
        if eintrag["suppl"].get("sha256"):
            eintrag["ergaenzmaterial"] = "ja (" + str(len(eintrag["suppl"]["dateien"])) + " Dateien)"
        elif eintrag["xml"].get("struktur", {}).get("suppl_elemente"):
            eintrag["ergaenzmaterial"] = "im XML verlinkt, Datei nicht abgerufen"
        elif core.get("has_suppl") == "Y":
            eintrag["ergaenzmaterial"] = "angekuendigt, nicht abrufbar"
        else:
            eintrag["ergaenzmaterial"] = "nein"

        if eintrag["pdf"].get("identitaet") == "unplausibel":
            eintrag["einschraenkungen"].append(
                "PDF-Identitaetsprobe unplausibel (Erstautor nicht auf Seite 1-3)")

        protokoll["studien"].append(eintrag)
        print("  Zugang: " + eintrag["zugang"]
              + " | " + eintrag["vollstaendigkeit"]
              + " | Suppl: " + eintrag["ergaenzmaterial"])

    ja = sum(1 for s in protokoll["studien"] if s["zugang"] == "ja")
    suppl = sum(1 for s in protokoll["studien"]
                if s["ergaenzmaterial"].startswith("ja"))
    ohne = [s["studie"] for s in protokoll["studien"] if s["zugang"] != "ja"]
    protokoll["summe"] = {
        "volltext_verfuegbar": ja,
        "soll": len(studien),
        "ergaenzmaterial_verfuegbar": suppl,
        "fehlende_volltexte": ohne,
        "netzanfragen": ZAEHLER["anfragen"],
        "netzfehler": ZAEHLER["fehler"],
    }

    # -- Tabellen ---------------------------------------------------------- #
    zeilen = []
    for s in protokoll["studien"]:
        dateien = []
        hashes = []
        if s["xml"].get("datei"):
            dateien.append(s["xml"]["datei"])
            hashes.append(s["xml"]["sha256"])
        if s["pdf"].get("datei"):
            dateien.append(s["pdf"]["datei"])
            hashes.append(s["pdf"]["sha256"])
        if s["suppl"].get("datei"):
            dateien.append(s["suppl"]["datei"])
            hashes.append(s["suppl"]["sha256"])
        epmc = s["epmc"] or {}
        zeilen.append([
            s["studie"], s["doi"], s["pmid_schritt_a"] or epmc.get("pmid", ""),
            s["pmcid_schritt_a"] or epmc.get("pmcid", ""),
            "Europe PMC " + abruf[:10] + (", OpenAlex " + abruf[:10]),
            "OA=" + (epmc.get("is_open_access") or "-")
            + "; inPMC=" + (epmc.get("in_pmc") or "-")
            + "; Lizenz=" + (epmc.get("lizenz") or "-")
            + ("; PDF-Lizenz=" + s["pdf"].get("lizenz", "") if s["pdf"].get("lizenz") else ""),
            s["zugang"], s["vollstaendigkeit"], s["tabellen"], s["ergaenzmaterial"],
            "; ".join(dateien), "; ".join(hashes), "; ".join(s["einschraenkungen"]),
        ])
    with (FALL / "phase_b_zugang.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            "studie", "doi", "pmid", "pmcid", "quelle_und_abrufdatum",
            "lizenz_zugangsstatus", "volltext_abrufbar", "vollstaendigkeit_text",
            "tabellen_verfuegbar", "ergaenzmaterial_verfuegbar",
            "lokale_pfade", "sha256", "einschraenkungen"])
        writer.writerows(zeilen)

    (FALL / "phase_b_zugang.json").write_text(
        json.dumps(protokoll, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    print("\n=== Phase B ===")
    print("  Volltexte verfuegbar:  " + str(ja) + "/" + str(len(studien)))
    print("  Ergaenzmaterial:       " + str(suppl) + "/" + str(len(studien)))
    print("  fehlend:               " + (", ".join(ohne) if ohne else "keine"))
    print("  Netzanfragen:          " + str(ZAEHLER["anfragen"]))
    print("  Tabelle:               data/meta_nachbau/rebuild01_wu2019/phase_b_zugang.csv")
    print("  Protokoll:             data/meta_nachbau/rebuild01_wu2019/phase_b_zugang.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
