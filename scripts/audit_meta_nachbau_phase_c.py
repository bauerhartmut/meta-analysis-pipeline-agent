#!/usr/bin/env python3
"""Phase C: systematische Kandidatenauswahl fuer eine reproduzierbare Metaanalyse.

Ausgangslage
------------
META-REBUILD-01 (Wu et al. 2019, SGLT2-Hemmer + Insulin, 10 RCTs) ist in
Phase B an der Mindestanforderung gescheitert: nur 6/10 Volltexte automatisiert
abrufbar. Phase C sucht deshalb einen neuen Kandidaten -- aber nicht den
bequemsten, sondern einen, der auch methodisch traegt.

Zwei Stufen
-----------
1. ``vorauswahl``: Europe PMC nach OA-Metaanalysen von RCTs durchsuchen, je
   Kandidat Register der zitierten RCTs aufloesen und daraus die tatsaechliche
   OA-Quote schaetzen. Ergebnis ist eine vergleichende Tabelle.
2. ``voll``: die vollstaendige Zugangspruefung (wie Phase B) ausschliesslich
   fuer den bestplatzierten Kandidaten, der alle harten Gates erfuellt.

Harte Gates (aus der Freigabe)
------------------------------
- 10 bis 20 identifizierbare Primaerstudien,
- mindestens 90 % automatisiert zugaengliche Volltexte (Schaetzung in Stufe 1,
  Nachweis durch echten Abruf in Stufe 2),
- Ergebnisdaten quantitativ extrahierbar (gepoolte Effekte mit KI im Abstract,
  mindestens drei Endpunkte),
- Studienidentitaeten aufloesbar (DOI/PMID fuer mindestens 90 % der Zitate),
- keine Netzwerk-Metaanalyse, keine Uebersichtsarbeit, kein IPD.

Keine stillschweigende Entfernung: jede gepruefte Studie erscheint im Bericht,
auch die nicht abrufbare.

Was das Skript nicht tut
------------------------
Keine Ergebnisextraktion, keine statistische Berechnung, keine Modellaufrufe,
keine Aenderung an Phase 0/A/B, Benchmark, Goldwerten oder Piloten. Herunter-
geladen wird nur, was Europe PMC als OA-XML liefert oder was ein Index als
OA-Ort ausweist -- keine Paywall-Umgehung, kein Konto, keine Anmeldung.

Aufruf::

    python scripts/audit_meta_nachbau_phase_c.py --stufe vorauswahl
    python scripts/audit_meta_nachbau_phase_c.py --stufe voll --slug <slug>
    python scripts/audit_meta_nachbau_phase_c.py --stufe alle
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
import time
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data" / "meta_nachbau" / "phase_c_kandidaten"
SR_CACHE = BASE / "sr_cache"

sys.path.insert(0, str(ROOT / "scripts"))
import audit_meta_nachbau_phase_b as pb  # noqa: E402

EPMC_SEARCH = pb.EPMC_SEARCH

# Suchfenster und Filter der Vorauswahl
JAHR_VON, JAHR_BIS = 2015, 2024
K_MIN, K_MAX = 10, 20
OA_GATE = 0.90
ENDPUNKTE_GATE = 3
ANZAHL_KANDIDATEN = 6

AUSSCHLUSS = (
    "network meta-analysis", "network meta analysis", "umbrella review",
    "overview of reviews", "scoping review", "diagnostic", "prognostic",
    "dose-response", "dose response", "individual participant",
    "individual patient data", "prevalence", "incidence", "biomarker",
)


# --------------------------------------------------------------------------- #
# Hilfen
# --------------------------------------------------------------------------- #
def tag(element) -> str:
    return element.tag.split("}")[-1]


def text_von(element) -> str:
    return " ".join("".join(element.itertext()).split())


def jats_oeffnen(roh: bytes):
    text = roh.decode("utf-8", "replace")
    text = re.sub(r"<\?xml[^>]*\?>", "", text, count=1)
    text = re.sub(r"<!DOCTYPE[^>]*>", "", text, count=1)
    return ET.fromstring(text)


def norm_titel(titel: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (titel or "").lower()).strip()


def k_aus_abstract(abstract: str) -> tuple[int, str]:
    """Studienzahl aus dem Abstract. Rueckgabe: (k, Belegsatz)."""
    saetze = re.split(r"(?<=[.;])\s+", abstract or "")
    muster = [
        r"\b(\d{1,3})\s+(?:randomi[sz]ed|randomized controlled|randomised controlled)"
        r"\s+(?:clinical\s+)?trials?\b",
        r"\b(\d{1,3})\s+RCTs?\b",
        r"\b(\d{1,3})\s+(?:trials|studies)\s+(?:were|was)\b",
    ]
    for satz in saetze:
        for m in muster:
            treffer = re.search(m, satz, re.IGNORECASE)
            if treffer:
                wert = int(treffer.group(1))
                if 3 <= wert <= 60:
                    return wert, satz.strip()[:300]
    return 0, ""


def k_hinweis(abstract: str) -> tuple[int, str]:
    """Grobe Studienzahl aus dem Abstract, auch ohne das Wort "randomized".

    Nur fuer die billige Vorab-Auslese gedacht: wer hier klar ausserhalb von
    10-20 liegt, wird nicht geprueft. Die belastbare Zahl kommt aus der
    Referenzliste (Stufe 1b), deshalb ist die Heuristik bewusst konservativ.
    """
    saetze = re.split(r"(?<=[.;])\s+", abstract or "")
    muster = [
        r"(?:included|pooled|analy[sz]\w*|identified|reviewed|synthesi[sz]\w*)"
        r"\D{0,60}?(\d{1,3})\s+(?:trials|studies|RCTs)",
        r"(\d{1,3})\s+(?:trials|studies|RCTs)\D{0,40}?(?:were|was)\s+"
        r"(?:included|pooled|analy[sz]ed|identified)",
    ]
    for satz in saetze:
        for m in muster:
            treffer = re.search(m, satz, re.IGNORECASE)
            if treffer:
                wert = int(treffer.group(1))
                if 3 <= wert <= 200:
                    return wert, satz.strip()[:280]
    return 0, ""


def endpunkte_zaehlen(abstract: str) -> int:
    return len(re.findall(r"95\s*%\s*(?:CI|confidence)", abstract or "", re.IGNORECASE))


# Domaenenfilter: Die 90-%-Anforderung ist nur dort strukturell erreichbar, wo
# die Primaerstudien selbst OA erscheinen (z. B. JMIR/PLOS/BMC-Trials).
DOMAENEN = {
    "keine": "",
    "digital": (' AND (ABSTRACT:"app-based" OR ABSTRACT:"smartphone app" '
                'OR ABSTRACT:"web-based" OR ABSTRACT:"internet-based" '
                'OR ABSTRACT:"mHealth" OR ABSTRACT:"telehealth" '
                'OR ABSTRACT:"digital intervention")'),
    "covid": ' AND ABSTRACT:"COVID-19"',
}


def sr_suche(domaene: str = "keine") -> tuple[list, str]:
    # Die ABSTRACT-Klausel ist der entscheidende Filter: ohne sie dominieren
    # Praevalenz- und Diagnose-Uebersichten das Ergebnis, die keine RCTs poolen.
    query = ('(TITLE:"meta-analysis" OR TITLE:"meta analysis") '
             'AND PUB_TYPE:"Meta-Analysis" AND OPEN_ACCESS:Y AND SRC:MED '
             'AND (ABSTRACT:"randomized controlled trials" '
             'OR ABSTRACT:"randomised controlled trials" '
             'OR ABSTRACT:"randomized controlled trial" '
             'OR ABSTRACT:"randomised controlled trial") '
             'AND (FIRST_PDATE:[' + str(JAHR_VON) + '-01-01 TO '
             + str(JAHR_BIS) + '-12-31])'
             + DOMAENEN.get(domaene, ""))
    treffer = []
    cursor = "*"
    while len(treffer) < 200:
        url = EPMC_SEARCH + "?" + urllib.parse.urlencode({
            "query": query, "format": "json", "resultType": "core",
            "pageSize": 100, "sort": "CITED desc", "cursorMark": cursor})
        daten, fehler = pb.hole_json(url)
        if fehler:
            return treffer, fehler
        seite = ((daten or {}).get("resultList") or {}).get("result") or []
        treffer.extend(seite)
        naechster = (daten or {}).get("nextCursorMark") or ""
        if not seite or not naechster or naechster == cursor or len(seite) < 100:
            break
        cursor = naechster
        time.sleep(0.3)
    return treffer, ""


def sr_volltext(pmcid: str) -> dict:
    status, roh, kopf, fehler = pb.hole(
        pb.EPMC_XML.format(pmcid=pmcid), "application/xml,text/xml", timeout=120)
    ergebnis = {"http_status": status, "bytes": len(roh), "fehler": fehler,
                "datei": "", "sha256": "", "refs": [], "kennzahlen": {}}
    if status != 200 or len(roh) < 2000:
        ergebnis["fehler"] = fehler or ("http " + str(status))
        return ergebnis
    try:
        wurzel = jats_oeffnen(roh)
    except Exception as e:  # noqa: BLE001
        ergebnis["fehler"] = "XML nicht parsebar: " + str(e)
        return ergebnis
    if tag(wurzel) != "article":
        ergebnis["fehler"] = "unerwartete Wurzel: " + tag(wurzel)
        return ergebnis

    refs = []
    for element in wurzel.iter():
        if tag(element) != "ref":
            continue
        eintrag = {"doi": "", "pmid": "", "titel": "", "jahr": "", "erstautor": ""}
        for kind in element.iter():
            name = tag(kind)
            if name == "pub-id":
                art = (kind.get("pub-id-type") or "").lower()
                if art == "doi" and not eintrag["doi"]:
                    eintrag["doi"] = text_von(kind)
                elif art == "pmid" and not eintrag["pmid"]:
                    eintrag["pmid"] = text_von(kind)
            elif name == "article-title" and not eintrag["titel"]:
                eintrag["titel"] = text_von(kind)
            elif name == "year" and not eintrag["jahr"]:
                eintrag["jahr"] = text_von(kind)
            elif name == "surname" and not eintrag["erstautor"]:
                eintrag["erstautor"] = text_von(kind)
        if eintrag["doi"] or eintrag["pmid"] or eintrag["titel"]:
            refs.append(eintrag)

    zaehler = {"table-wrap": 0, "fig": 0, "supplementary-material": 0}
    for element in wurzel.iter():
        name = tag(element)
        if name in zaehler:
            zaehler[name] += 1

    body = ""
    for element in wurzel.iter():
        if tag(element) == "body":
            body = text_von(element)
            break

    # Studienzahl im Fliesstext: zusaetzliche Kontrolle gegen die Zitatzahl.
    k_text = []
    for m in re.finditer(
            r"\b(\d{1,3})\s+(?:randomi[sz]ed|randomi[sz]ed controlled)\s+"
            r"(?:clinical\s+)?trials?\b", body, re.IGNORECASE):
        wert = int(m.group(1))
        if 3 <= wert <= 60 and wert not in k_text:
            k_text.append(wert)
    stelle = ""
    treffer = re.search(r"[^.]{0,200}\b\d{1,3}\s+(?:randomi[sz]ed|randomi[sz]ed controlled)"
                        r"\s+(?:clinical\s+)?trials?[^.]{0,120}\.", body, re.IGNORECASE)
    if treffer:
        stelle = " ".join(treffer.group(0).split())[:300]

    SR_CACHE.mkdir(parents=True, exist_ok=True)
    ziel = SR_CACHE / (pmcid + ".xml")
    ziel.write_bytes(roh)
    ergebnis["datei"] = str(ziel.relative_to(ROOT)).replace("\\", "/")
    ergebnis["sha256"] = hashlib.sha256(roh).hexdigest()
    ergebnis["refs"] = refs
    ergebnis["kennzahlen"] = {
        "refs": len(refs), "body_zeichen": len(body),
        "tables": zaehler["table-wrap"], "figures": zaehler["fig"],
        "suppl_elemente": zaehler["supplementary-material"],
        "k_im_text": k_text, "k_stelle": stelle,
    }
    return ergebnis


def epmc_referenzen(pmcid: str) -> dict:
    """Zitierte Arbeiten ueber den Referenzendpunkt -- mit PMIDs.

    Noetig, weil Cochrane-Artikel in Europe PMC Referenzlisten ohne DOI und
    ohne PMID im JATS tragen. Der Endpunkt loest sie serverseitig auf.
    """
    url = ("https://www.ebi.ac.uk/europepmc/webservices/rest/PMC/" + pmcid
           + "/references?" + urllib.parse.urlencode({"format": "json",
                                                      "pageSize": 1000}))
    daten, fehler = pb.hole_json(url)
    if fehler:
        return {"fehler": fehler, "refs": []}
    roh = ((daten or {}).get("referenceList") or {}).get("reference") or []
    refs = []
    for r in roh:
        quelle = (r.get("source") or "").upper()
        kennung = str(r.get("id") or "")
        doi = r.get("doi") or ""
        pmid = kennung if quelle in ("MED", "PMC", "PPR") else ""
        if quelle == "DOI" and not doi:
            doi = kennung
        refs.append({"doi": doi, "pmid": pmid,
                     "titel": (r.get("title") or "")[:250],
                     "jahr": str(r.get("pubYear") or ""),
                     "erstautor": (r.get("authorString") or "").split(",")[0][:60]})
    return {"fehler": "", "refs": refs}


def _rct_block(block: list, ergebnis: dict) -> bool:
    """Eine Batch-Abfrage ueber bis zu 40 Zitate.

    Ein leeres Ergebnis ist der Normalfall (die Arbeit zitiert keine RCTs),
    deshalb wird hier NICHT rekursiv halbiert -- das hatte im ersten Versuch
    hunderte unnoetige Anfragen erzeugt. Stattdessen werden nur Zitate mit
    sicheren Kennungen abgefragt.
    """
    teile = []
    for s in block:
        if s.get("doi") and '"' not in s["doi"]:
            teile.append('DOI:"' + s["doi"].strip() + '"')
        elif s.get("pmid"):
            teile.append("EXT_ID:" + str(s["pmid"]).strip())
    if not teile:
        return True
    query = "(" + " OR ".join(teile) + ') AND PUB_TYPE:"Randomized Controlled Trial"'
    url = EPMC_SEARCH + "?" + urllib.parse.urlencode({
        "query": query, "format": "json", "resultType": "lite", "pageSize": 100})
    daten, fehler = pb.hole_json(url)
    ergebnis["abgefragt"] += 1
    if fehler:
        ergebnis["fehler"] = fehler
        return False
    treffer = ((daten or {}).get("resultList") or {}).get("result") or []
    if not treffer:
        ergebnis["leere_bloecke"] = ergebnis.get("leere_bloecke", 0) + 1
    for r in treffer:
        info = {
            "pmcid": r.get("pmcid", ""), "pmid": r.get("pmid", ""),
            "doi": r.get("doi", ""),
            "is_open_access": r.get("isOpenAccess", ""),
            "in_pmc": r.get("inPMC", ""),
            "lizenz": r.get("license", ""),
            "has_suppl": r.get("hasSuppl", ""),
            "titel": (r.get("title") or "")[:250],
            "jahr": r.get("pubYear", ""),
            "autoren": (r.get("authorString") or "")[:120],
        }
        if info["doi"]:
            ergebnis["doi"][info["doi"].lower()] = info
        if info["pmid"]:
            ergebnis["pmid"][info["pmid"]] = info
    time.sleep(0.25)
    return True


def rct_pruefen(studien: list) -> dict:
    """Welche zitierten Arbeiten sind laut Europe PMC RCTs? In Bloecken von 40."""
    ergebnis = {"doi": {}, "pmid": {}, "abgefragt": 0, "fehler": ""}
    for i in range(0, len(studien), 40):
        if not _rct_block(studien[i:i + 40], ergebnis):
            break
    return ergebnis


def efetch_volltext(pmcid: str) -> dict:
    """Zweiter legaler XML-Weg: NCBI E-utilities (db=pmc).

    Noetig, weil Europe PMC bei einem Teil der OA-Artikel HTTP 500 liefert,
    obwohl der Volltext in PMC liegt. Ein 500er ist ein Abruffehler, keine
    Zugangsbeschraenkung -- er darf nicht als Paywall zaehlen.
    """
    nummer = pmcid.replace("PMC", "")
    url = ("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?"
           + urllib.parse.urlencode({"db": "pmc", "id": nummer,
                                     "retmode": "xml"}))
    status, roh, kopf, fehler = pb.hole(url, "application/xml,text/xml", timeout=90)
    ergebnis = {"quelle": "NCBI efetch (db=pmc)", "http_status": status,
                "content_type": kopf, "bytes": len(roh), "fehler": fehler,
                "datei": "", "sha256": "", "struktur": {}}
    if status != 200 or not roh:
        ergebnis["fehler"] = fehler or ("http " + str(status))
        return ergebnis
    try:
        wurzel = jats_oeffnen(roh)
    except Exception as e:  # noqa: BLE001
        ergebnis["fehler"] = "XML nicht parsebar: " + str(e)
        return ergebnis
    artikel = wurzel if tag(wurzel) == "article" else None
    if artikel is None:
        for element in wurzel.iter():
            if tag(element) == "article":
                artikel = element
                break
    if artikel is None:
        ergebnis["fehler"] = "kein article-Element in der Antwort"
        return ergebnis
    artikel_roh = ET.tostring(artikel, encoding="utf-8")
    struktur = pb.xml_struktur(artikel_roh)
    ergebnis["struktur"] = struktur
    if struktur.get("fehler"):
        ergebnis["fehler"] = struktur["fehler"]
        return ergebnis
    if struktur.get("body_zeichen", 0) < 3000:
        ergebnis["fehler"] = ("nur " + str(struktur.get("body_zeichen", 0))
                              + " Zeichen Fliesstext, vermutlich nur Abstract")
        return ergebnis
    ziel = pb.QUELLEN / (pmcid + "_efetch.xml")
    ziel.write_bytes(artikel_roh)
    ergebnis["datei"] = str(ziel.relative_to(ROOT)).replace("\\", "/")
    ergebnis["sha256"] = hashlib.sha256(artikel_roh).hexdigest()
    return ergebnis


def lokaler_volltext(pmcid: str) -> dict:
    """Bereits gespeicherten Volltext wiederverwenden (Wiederaufnahme).

    Macht den Lauf idempotent und schont das Rate-Limit: was schon geprueft
    auf der Platte liegt, wird nicht erneut geladen.
    """
    for name in (pmcid + ".xml", pmcid + "_efetch.xml"):
        pfad = pb.QUELLEN / name
        if not pfad.exists():
            continue
        roh = pfad.read_bytes()
        struktur = pb.xml_struktur(roh)
        if struktur.get("fehler") or struktur.get("body_zeichen", 0) < 3000:
            continue
        return {"quelle": "lokal vorhanden (Wiederaufnahme)", "http_status": 0,
                "content_type": "", "bytes": len(roh), "fehler": "",
                "datei": str(pfad.relative_to(ROOT)).replace("\\", "/"),
                "sha256": hashlib.sha256(roh).hexdigest(), "struktur": struktur}
    return {}


def slug_bauen(erstautor: str, jahr: str, pmid: str) -> str:
    name = re.sub(r"[^a-z0-9]+", "", (erstautor or "sr").split()[0].lower())[:14]
    return (name or "sr") + str(jahr or "") + "-" + str(pmid or "")


# --------------------------------------------------------------------------- #
# Stufe 1: Vorauswahl
# --------------------------------------------------------------------------- #
def filter_treffer(treffer: list) -> list:
    geprueft = []
    for r in treffer:
        abstract = r.get("abstractText") or ""
        titel = r.get("title") or ""
        if not r.get("pmcid"):
            continue
        if len(abstract) < 600:
            continue
        klein = (titel + " " + abstract).lower()
        # Zurueckgezogene Arbeiten sind als Kandidat unbrauchbar.
        if titel.lower().startswith("retracted") or "retracted publication" in klein:
            continue
        if any(wort in klein for wort in AUSSCHLUSS):
            continue
        if not ("randomi" in klein or "randomised" in klein):
            continue
        # Die Studienzahl wird NICHT hier gefiltert: sie steht nicht in jedem
        # Abstract. Verlaesslich ist erst die Zahl der zitierten RCTs aus der
        # Referenzliste (Stufe 1b). k_abstract bleibt nur Kreuzprobe.
        k, stelle = k_aus_abstract(abstract)
        hinweis, hinweis_stelle = k_hinweis(abstract)
        if not k and hinweis:
            k, stelle = hinweis, hinweis_stelle
        ep = endpunkte_zaehlen(abstract)
        if ep < 1:
            continue
        geprueft.append({
            "pmid": r.get("pmid", ""), "pmcid": r.get("pmcid", ""),
            "doi": r.get("doi", ""), "titel": titel[:250],
            "journal": r.get("journalTitle", ""),
            "jahr": r.get("pubYear", ""),
            "zitationen": int(r.get("citedByCount") or 0),
            "lizenz": r.get("license", ""),
            "has_suppl": r.get("hasSuppl", ""),
            "autoren": r.get("authorString", ""),
            "k_abstract": k, "k_stelle": stelle,
            "k_hinweis": hinweis,
            "endpunkte_abstract": ep,
            "kontinuierlich": bool(re.search(
                r"\b(?:MD|SMD|WMD)\b|mean difference|weighted mean",
                abstract, re.IGNORECASE)),
        })
    geprueft.sort(key=lambda x: -x["zitationen"])
    return geprueft


def vorauswahl(anzahl: int, domaene: str = "keine") -> tuple[list, dict]:
    print("== Suche in Europe PMC (Domaene: " + domaene + ") ==")
    treffer, fehler = sr_suche(domaene)
    if fehler:
        print("  Suchfehler: " + fehler)
    roh = {"stand": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "query": ("TITLE:meta-analysis AND PUB_TYPE:Meta-Analysis AND OPEN_ACCESS:Y "
                     "AND SRC:MED AND FIRST_PDATE:" + str(JAHR_VON) + "-"
                     + str(JAHR_BIS)),
           "treffer": len(treffer), "fehler": fehler}
    print("  Rohbefund: " + str(len(treffer)) + " Treffer, davon "
          + str(len(filter_treffer(treffer))) + " nach Abstractfilter")

    alle = filter_treffer(treffer)
    roh["gefiltert"] = len(alle)
    kandidaten = []
    uebersprungen = []
    for eintrag in alle:
        if len(kandidaten) >= anzahl:
            break
        # Wer im Abstract eine Studienzahl ausserhalb des Zielfensters nennt,
        # wird nicht geprueft: das spart Netzanfragen ohne Informationsverlust.
        if eintrag["k_abstract"] and not (K_MIN <= eintrag["k_abstract"] <= K_MAX):
            uebersprungen.append({"titel": eintrag["titel"], "k_abstract":
                                  eintrag["k_abstract"],
                                  "pmid": eintrag["pmid"]})
            continue
        kandidaten.append(eintrag)
    roh["uebersprungen_k_ausserhalb"] = len(uebersprungen)
    roh["uebersprungen_beispiele"] = uebersprungen[:10]

    ergebnisse = []
    for kandidat in kandidaten:
        slug = slug_bauen(kandidat["autoren"], kandidat["jahr"], kandidat["pmid"])
        kandidat["slug"] = slug
        print("== " + slug + " (k=" + str(kandidat["k_abstract"]) + "): "
              + kandidat["titel"][:70] + " ==")
        volltext = sr_volltext(kandidat["pmcid"])
        time.sleep(0.4)
        eintrag = dict(kandidat)
        eintrag["sr_xml"] = {"datei": volltext["datei"], "sha256": volltext["sha256"],
                             "http_status": volltext["http_status"],
                             "fehler": volltext["fehler"]}
        kenn = volltext.get("kennzahlen") or {}
        eintrag["sr_tables"] = kenn.get("tables", 0)
        eintrag["sr_figures"] = kenn.get("figures", 0)
        eintrag["sr_suppl_elemente"] = kenn.get("suppl_elemente", 0)
        eintrag["k_im_text"] = kenn.get("k_im_text", [])
        eintrag["k_stelle"] = kenn.get("k_stelle", "")

        refs_jats = volltext.get("refs") or []
        verweise = epmc_referenzen(kandidat["pmcid"])
        time.sleep(0.3)
        refs_epmc = verweise.get("refs") or []
        # Die Quelle mit mehr aufgeloesten Identitaeten gewinnt.
        if len([r for r in refs_epmc if r.get("doi") or r.get("pmid")]) >= \
                len([r for r in refs_jats if r.get("doi") or r.get("pmid")]):
            refs, refs_quelle = refs_epmc, "Europe-PMC-Referenzendpunkt"
        else:
            refs, refs_quelle = refs_jats, "JATS-Referenzliste"
        mit_id = [r for r in refs if r.get("doi") or r.get("pmid")]
        eintrag["refs"] = len(refs)
        eintrag["refs_mit_id"] = len(mit_id)
        eintrag["refs_quelle"] = refs_quelle

        rct = rct_pruefen(mit_id) if mit_id else {"doi": {}, "pmid": {}, "abgefragt": 0,
                                                  "fehler": "keine IDs"}
        eintrag["rct_anfragen"] = rct.get("abgefragt", 0)
        if rct.get("fehler"):
            eintrag["hinweis_rct"] = rct["fehler"]

        treffer_studien = {}
        for r in mit_id:
            info = None
            if r.get("doi"):
                info = rct["doi"].get(r["doi"].lower())
            if not info and r.get("pmid"):
                info = rct["pmid"].get(str(r["pmid"]))
            if not info:
                continue
            schluessel = (info["doi"] or info["pmid"]).lower()
            treffer_studien[schluessel] = {
                "doi": info["doi"], "pmid": info["pmid"], "pmcid": info["pmcid"],
                "erstautor": r.get("erstautor", ""), "jahr": info["jahr"],
                "titel": info["titel"], "is_oa": info["is_open_access"],
                "in_pmc": info["in_pmc"], "lizenz": info["lizenz"],
                "has_suppl": info["has_suppl"],
            }

        studien = list(treffer_studien.values())
        eintrag["rcts_erkannt"] = len(studien)
        mit_pmcid = [s for s in studien if s["pmcid"]]
        eintrag["rcts_mit_pmcid"] = len(mit_pmcid)
        eintrag["oa_quote_epmc"] = (round(len(mit_pmcid) / len(studien), 3)
                                    if studien else 0.0)
        eintrag["studien"] = studien
        eintrag["doi_quote"] = (round(len([r for r in refs if r.get("doi")]) / len(refs), 3)
                                if refs else 0.0)
        eintrag["id_quote"] = (round(len(mit_id) / len(refs), 3) if refs else 0.0)

        # Doppelzaehlungs-Verdacht: gleicher Erstautor + Jahr oder gleicher Titel.
        paare = {}
        for s in studien:
            schluessel = (s["erstautor"].lower(), str(s["jahr"]))
            paare.setdefault(schluessel, []).append(s["titel"][:60])
        doppelt = {k: v for k, v in paare.items() if len(v) > 1 and k[0]}
        titel_doppelt = len(studien) - len({norm_titel(s["titel"]) for s in studien})
        eintrag["doppelverdacht"] = len(doppelt) + max(0, titel_doppelt)
        # Ueberzaehlung: zitiert die Arbeit mehr RCTs, als sie berichtet, ist die
        # OA-Quote ein Naeherungswert auf zu grosser Bezugsmenge.
        k_text = eintrag.get("k_im_text") or []
        eintrag["zitatzahl_ueber_bericht"] = bool(
            k_text and eintrag["rcts_erkannt"] - k_text[0] > 3)
        eintrag["doppel_beispiele"] = [
            {"erstautor_jahr": list(k), "titel": v} for k, v in list(doppelt.items())[:3]]

        # Punkte
        punkte = 0.0
        gruende = []
        if K_MIN <= eintrag["k_abstract"] <= K_MAX:
            punkte += 2
            gruende.append("k im Zielbereich")
        if eintrag["oa_quote_epmc"] >= OA_GATE:
            punkte += 3
            gruende.append("OA-Quote >= 90 % (Metadaten)")
        elif eintrag["oa_quote_epmc"] >= 0.8:
            punkte += 1.5
            gruende.append("OA-Quote 80-90 %")
        if eintrag["has_suppl"] == "Y" or eintrag["sr_suppl_elemente"]:
            punkte += 1
            gruende.append("Supplementary vorhanden")
        if eintrag["endpunkte_abstract"] >= ENDPUNKTE_GATE:
            punkte += 1
            gruende.append(">= 3 Endpunkte mit KI im Abstract")
        if eintrag["kontinuierlich"]:
            punkte += 1
            gruende.append("kontinuierliche Effektmasse berichtet")
        if abs(eintrag["rcts_erkannt"] - eintrag["k_abstract"]) <= 2:
            punkte += 1
            gruende.append("Zitatzahl passt zur berichteten Studienzahl")
        if eintrag["id_quote"] >= 0.9:
            punkte += 1
            gruende.append(">= 90 % der Zitate mit DOI oder PMID")
        if eintrag["doppelverdacht"]:
            punkte -= 1
            gruende.append("Doppelzaehlungsverdacht")
        eintrag["punkte"] = round(punkte, 1)
        eintrag["gruende"] = gruende

        eintrag["gate_studien"] = K_MIN <= eintrag["rcts_erkannt"] <= K_MAX
        eintrag["gate_oa"] = eintrag["oa_quote_epmc"] >= OA_GATE
        eintrag["gate_endpunkte"] = eintrag["endpunkte_abstract"] >= ENDPUNKTE_GATE
        eintrag["gate_identitaet"] = eintrag["id_quote"] >= 0.9
        eintrag["alle_gates"] = all([eintrag["gate_studien"], eintrag["gate_oa"],
                                     eintrag["gate_endpunkte"],
                                     eintrag["gate_identitaet"]])

        print("  RCTs erkannt: " + str(len(studien)) + ", mit PMCID: "
              + str(len(mit_pmcid)) + " (OA-Quote "
              + ("%.0f %%" % (100 * eintrag["oa_quote_epmc"])) + ")"
              + ", Endpunkte: " + str(eintrag["endpunkte_abstract"])
              + ", Gates: " + ("alle erfuellt" if eintrag["alle_gates"] else "verfehlt"))
        ergebnisse.append(eintrag)

    # Zuerst die, die alle Gates erfuellen; dann die mit erfuellter Studienzahl
    # und OA-Quote; erst danach die blosse Punktzahl. Sonst gewinnen Reviews mit
    # zwei Studien und 100 % Quote gegen brauchbare Kandidaten.
    def rangschluessel(x: dict):
        if x["alle_gates"]:
            stufe = 0
        elif x["gate_studien"] and x["gate_oa"]:
            stufe = 1
        elif x["gate_studien"]:
            stufe = 2
        else:
            stufe = 3
        return (stufe, -x["punkte"], -x["oa_quote_epmc"], -x["zitationen"])

    ergebnisse.sort(key=rangschluessel)
    return ergebnisse, roh


def datei(name: str, endung: str, domaene: str) -> Path:
    """Eigener Dateiname je Domaene, damit sich Laeufe nicht ueberschreiben."""
    zusatz = "" if domaene in ("keine", "") else "_" + domaene
    return BASE / (name + zusatz + endung)


def vorauswahl_schreiben(ergebnisse: list, roh: dict, domaene: str = "keine") -> None:
    BASE.mkdir(parents=True, exist_ok=True)
    datei("phase_c_suche", ".json", domaene).write_text(
        json.dumps(dict(roh, kandidaten=[
            {k: v for k, v in e.items() if k != "studien"} for e in ergebnisse]),
            indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    datei("phase_c_kandidaten", ".json", domaene).write_text(
        json.dumps(ergebnisse, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    spalten = ["rang", "slug", "titel", "journal", "jahr", "doi", "pmcid", "lizenz",
               "zitationen", "k_abstract", "rcts_erkannt", "rcts_mit_pmcid",
               "oa_quote_epmc", "endpunkte_abstract", "kontinuierlich",
               "suppl", "refs", "refs_quelle", "id_quote", "doppelverdacht", "punkte",
               "gates", "gruende"]
    with datei("phase_c_vorauswahl", ".csv", domaene).open(
            "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(spalten)
        for rang, e in enumerate(ergebnisse, 1):
            writer.writerow([
                rang, e["slug"], e["titel"], e["journal"], e["jahr"], e["doi"],
                e["pmcid"], e["lizenz"], e["zitationen"], e["k_abstract"],
                e["rcts_erkannt"], e["rcts_mit_pmcid"], e["oa_quote_epmc"],
                e["endpunkte_abstract"], "ja" if e["kontinuierlich"] else "nein",
                e["has_suppl"] or "-", e["refs"], e["refs_quelle"], e["id_quote"],
                e["doppelverdacht"], e["punkte"],
                "ja" if e["alle_gates"] else "nein", "; ".join(e["gruende"]),
            ])

    zeilen = [
        "# Phase C -- vergleichende Vorauswahl",
        "",
        "Stand: " + roh["stand"][:10] + ". Suchfenster " + str(JAHR_VON) + "-"
        + str(JAHR_BIS) + ", Europe PMC, nur OA-Metaanalysen mit Abstract.",
        "Rohbefund " + str(roh["treffer"]) + " Treffer, nach Abstractfilter "
        + str(roh.get("gefiltert", 0)) + ", davon " + str(len(ergebnisse))
        + " Kandidaten vollstaendig geprueft.",
        "",
        "| Rang | Kandidat | k | RCTs erkannt | mit PMCID | OA-Quote | Endpunkte "
        "| Suppl | Punkte | Gates |",
        "|---:|---|---:|---:|---:|---:|---:|---|---:|---|",
    ]
    for rang, e in enumerate(ergebnisse, 1):
        zeilen.append(
            "| " + str(rang) + " | " + e["slug"] + " | " + str(e["k_abstract"])
            + " | " + str(e["rcts_erkannt"]) + " | " + str(e["rcts_mit_pmcid"])
            + " | " + ("%.0f %%" % (100 * e["oa_quote_epmc"]))
            + " | " + str(e["endpunkte_abstract"]) + " | " + (e["has_suppl"] or "-")
            + " | " + str(e["punkte"]) + " | "
            + ("alle" if e["alle_gates"] else "nicht alle") + " |")
    zeilen.append("")
    datei("phase_c_vorauswahl", ".md", domaene).write_text(
        "\n".join(zeilen) + "\n", encoding="utf-8")


# --------------------------------------------------------------------------- #
# Stufe 2: vollstaendige Zugangspruefung (wie Phase B)
# --------------------------------------------------------------------------- #
def kern(doi: str, pmid: str) -> dict:
    if doi:
        return pb.epmc_core(doi)
    query = "EXT_ID:" + str(pmid) + " AND SRC:MED"
    url = EPMC_SEARCH + "?" + urllib.parse.urlencode(
        {"query": query, "format": "json", "resultType": "core", "pageSize": 1})
    daten, fehler = pb.hole_json(url)
    if fehler:
        return {"fehler": fehler}
    treffer = ((daten or {}).get("resultList") or {}).get("result") or []
    if not treffer:
        return {"fehler": "kein Europe-PMC-Treffer"}
    r = treffer[0]
    return {"pmid": r.get("pmid", ""), "pmcid": r.get("pmcid", ""),
            "doi": r.get("doi", ""), "titel": (r.get("title") or "")[:250],
            "journal": r.get("journalTitle", ""), "jahr": r.get("pubYear", ""),
            "is_open_access": r.get("isOpenAccess", ""), "in_pmc": r.get("inPMC", ""),
            "in_epmc": r.get("inEPMC", ""), "lizenz": r.get("license", ""),
            "has_suppl": r.get("hasSuppl", ""), "has_pdf": r.get("hasPDF", ""),
            "wege": []}


def vollpruefung(kandidat: dict, pause: float, ohne_download: bool) -> dict:
    ziel = BASE / ("vollpruefung_" + kandidat["slug"])
    quellen = ziel / "quellen"
    volltexte = ziel / "volltexte"
    quellen.mkdir(parents=True, exist_ok=True)
    volltexte.mkdir(parents=True, exist_ok=True)
    pb.QUELLEN = quellen
    pb.VOLLTEXTE = volltexte

    abruf = datetime.now(timezone.utc).isoformat(timespec="seconds")
    studien = kandidat["studien"]
    protokoll = {
        "stand": abruf,
        "phase": "C (vollstaendige Zugangspruefung des gewaehlten Kandidaten)",
        "kandidat": {k: v for k, v in kandidat.items() if k != "studien"},
        "grundlage": "Referenzliste des OA-Volltexts " + kandidat["pmcid"]
                     + " (Europe PMC fullTextXML), gefiltert auf PMID-bzw. DOI-Treffer "
                       'mit Publikationstyp "Randomized Controlled Trial"',
        "soll": len(studien),
        "studien": [],
        "summe": {},
    }

    for nummer, studie in enumerate(studien, 1):
        label = (studie["erstautor"] or "Studie " + str(nummer)) + " " + str(studie["jahr"])
        print("  -- " + label + " (" + (studie["doi"] or studie["pmid"]) + ")")
        eintrag = {
            "studie": label, "doi": studie["doi"], "pmid": studie["pmid"],
            "pmcid": studie["pmcid"], "titel": studie["titel"],
            "erstautor": studie["erstautor"], "jahr": studie["jahr"],
            "epmc": {}, "xml": {}, "suppl": {}, "openalex": {},
            "semantic_scholar": {}, "pdf": {}, "zugang": "nein",
            "vollstaendigkeit": "", "tabellen": "nein", "ergaenzmaterial": "nein",
            "einschraenkungen": [], "belege": [],
        }
        core = kern(studie["doi"], studie["pmid"])
        eintrag["epmc"] = core
        time.sleep(pause)
        if core.get("fehler"):
            eintrag["einschraenkungen"].append("Europe PMC: " + core["fehler"])
            protokoll["studien"].append(eintrag)
            continue

        pmcid = core.get("pmcid") or studie["pmcid"]
        eintrag["belege"].append(
            "Europe PMC: OA=" + (core.get("is_open_access") or "-")
            + ", inPMC=" + (core.get("in_pmc") or "-") + ", PMCID="
            + (pmcid or "-") + ", Lizenz=" + (core.get("lizenz") or "-"))

        if pmcid and not ohne_download:
            xml = lokaler_volltext(pmcid)
            if xml:
                eintrag["belege"].append("Volltext bereits lokal: " + xml["datei"])
            else:
                # efetch zuerst: Europe PMC liefert bei einem Teil der OA-Artikel
                # HTTP 500, obwohl der Volltext in PMC liegt. Ein 500er ist ein
                # Abruffehler und darf nicht als Paywall zaehlen.
                xml = efetch_volltext(pmcid)
                time.sleep(pause)
                if not xml.get("sha256"):
                    efetch_fehler = xml.get("fehler") or "unbekannt"
                    xml = pb.epmc_volltext(pmcid)
                    time.sleep(pause)
                    if not xml.get("sha256"):
                        xml["fehler"] = ((xml.get("fehler") or "unbekannt")
                                         + "; NCBI efetch: " + efetch_fehler)
            eintrag["xml"] = xml
            if xml.get("sha256"):
                eintrag["belege"].append(
                    "Volltext " + pmcid + " via " + (xml.get("quelle") or "Europe PMC")
                    + ": HTTP " + str(xml["http_status"]) + ", "
                    + str(xml["bytes"]) + " Bytes")
            else:
                eintrag["einschraenkungen"].append(
                    "Volltext " + pmcid + ": " + (xml.get("fehler") or "unbekannt"))
            if core.get("has_suppl") == "Y":
                suppl = pb.epmc_supplement(pmcid)
                eintrag["suppl"] = suppl
                time.sleep(pause)
                if suppl.get("sha256"):
                    eintrag["belege"].append("Supplementary: " + str(len(suppl["dateien"]))
                                             + " Dateien")
                else:
                    eintrag["einschraenkungen"].append(
                        "hasSuppl=Y, ZIP nicht abrufbar: "
                        + (suppl.get("fehler") or "unbekannt"))
        elif not pmcid:
            eintrag["einschraenkungen"].append("kein PMCID")

        if not eintrag["xml"].get("sha256") and not ohne_download:
            oa = pb.openalex(studie["doi"]) if studie["doi"] else {"fehler": "keine DOI"}
            eintrag["openalex"] = oa
            time.sleep(pause)
            kandidaten = []
            best = (oa.get("best") or {})
            if best.get("is_oa") and best.get("pdf_url"):
                kandidaten.append(best)
            for ort in (oa.get("orte") or []):
                if ort.get("is_oa") and ort.get("pdf_url") and ort not in kandidaten:
                    kandidaten.append(ort)
            if not kandidaten:
                s2 = pb.semantic_scholar(studie["doi"]) if studie["doi"] else {}
                eintrag["semantic_scholar"] = s2
                time.sleep(pause)
                if s2.get("pdf_url"):
                    kandidaten.append({"is_oa": True, "pdf_url": s2["pdf_url"],
                                       "lizenz": s2.get("lizenz", ""),
                                       "quelle": "Semantic Scholar"})
            if kandidaten:
                ziel_pdf = volltexte / ((studie["erstautor"].split()[0].lower()
                                         if studie["erstautor"] else "studie")
                                        + str(studie["jahr"]) + ".pdf")
                versuch = pb.lade_pdf(kandidaten[0]["pdf_url"], ziel_pdf)
                versuch["lizenz"] = kandidaten[0].get("lizenz", "")
                if versuch.get("sha256"):
                    versuch.update(pb.pdf_pruefen(ziel_pdf, studie["erstautor"],
                                                  studie["jahr"]))
                    eintrag["belege"].append("OA-PDF: " + str(versuch["seiten"])
                                             + " Seiten, Identitaet "
                                             + versuch["identitaet"])
                else:
                    eintrag["einschraenkungen"].append(
                        "OA-PDF nicht abrufbar: " + (versuch.get("fehler") or "?")
                        + " (" + kandidaten[0]["pdf_url"] + ")")
                eintrag["pdf"] = versuch
                time.sleep(pause)
            elif oa.get("fehler"):
                eintrag["einschraenkungen"].append("OpenAlex: " + oa["fehler"])

        if eintrag["xml"].get("sha256"):
            eintrag["zugang"] = "ja"
            eintrag["tabellen"] = ("ja" if eintrag["xml"]["struktur"].get("tables")
                                   else "nein")
        elif eintrag["pdf"].get("sha256"):
            eintrag["zugang"] = "ja"
            eintrag["tabellen"] = "im PDF (nicht maschinell geprueft)"
        else:
            eintrag["zugang"] = "nein"

        eintrag["vollstaendigkeit"], hinweise = pb.vollstaendigkeit_bewerten(
            eintrag["xml"], eintrag["pdf"])
        eintrag["einschraenkungen"].extend(hinweise)
        if eintrag["suppl"].get("sha256"):
            eintrag["ergaenzmaterial"] = ("ja (" + str(len(eintrag["suppl"]["dateien"]))
                                          + " Dateien)")
        elif eintrag["xml"].get("struktur", {}).get("suppl_elemente"):
            eintrag["ergaenzmaterial"] = "im XML verlinkt, nicht geladen"
        elif core.get("has_suppl") == "Y":
            eintrag["ergaenzmaterial"] = "angekuendigt, nicht abrufbar"
        else:
            eintrag["ergaenzmaterial"] = "nein"

        protokoll["studien"].append(eintrag)

    ja = sum(1 for s in protokoll["studien"] if s["zugang"] == "ja")
    suppl = sum(1 for s in protokoll["studien"]
                if s["ergaenzmaterial"].startswith("ja"))
    tabellen = sum(1 for s in protokoll["studien"]
                   if s["tabellen"] == "ja" or s["tabellen"].startswith("im PDF"))
    ohne = [s["studie"] for s in protokoll["studien"] if s["zugang"] != "ja"]
    protokoll["summe"] = {
        "volltext_verfuegbar": ja, "soll": len(protokoll["studien"]),
        "quote": round(ja / len(protokoll["studien"]), 3) if protokoll["studien"] else 0,
        "ergaenzmaterial_verfuegbar": suppl, "mit_tabellen": tabellen,
        "fehlende_volltexte": ohne,
        "netzanfragen": pb.ZAEHLER["anfragen"], "netzfehler": pb.ZAEHLER["fehler"],
    }

    zeilen = []
    for s in protokoll["studien"]:
        dateien, hashes = [], []
        for schluessel in ("xml", "pdf", "suppl"):
            if s[schluessel].get("datei"):
                dateien.append(s[schluessel]["datei"])
                hashes.append(s[schluessel]["sha256"])
        epmc = s["epmc"] or {}
        zeilen.append([
            s["studie"], s["doi"], s["pmid"] or epmc.get("pmid", ""),
            s["pmcid"] or epmc.get("pmcid", ""),
            "Europe PMC " + abruf[:10] + ", OpenAlex " + abruf[:10],
            "OA=" + (epmc.get("is_open_access") or "-") + "; inPMC="
            + (epmc.get("in_pmc") or "-") + "; Lizenz=" + (epmc.get("lizenz") or "-"),
            s["zugang"], s["vollstaendigkeit"], s["tabellen"], s["ergaenzmaterial"],
            "; ".join(dateien), "; ".join(hashes), "; ".join(s["einschraenkungen"]),
        ])
    with (ziel / "phase_c_zugang.csv").open("w", encoding="utf-8-sig",
                                            newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["studie", "doi", "pmid", "pmcid", "quelle_und_abrufdatum",
                         "lizenz_zugangsstatus", "volltext_abrufbar",
                         "vollstaendigkeit_text", "tabellen_verfuegbar",
                         "ergaenzmaterial_verfuegbar", "lokale_pfade", "sha256",
                         "einschraenkungen"])
        writer.writerows(zeilen)
    (ziel / "phase_c_zugang.json").write_text(
        json.dumps(protokoll, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    print("\n=== Vollpruefung " + kandidat["slug"] + " ===")
    print("  Volltexte: " + str(ja) + "/" + str(len(protokoll["studien"]))
          + " (" + ("%.0f %%" % (100 * protokoll["summe"]["quote"])) + ")")
    print("  Supplementary: " + str(suppl) + ", mit Tabellen: " + str(tabellen))
    print("  fehlend: " + (", ".join(ohne) if ohne else "keine"))
    return protokoll


# --------------------------------------------------------------------------- #
def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--stufe", choices=["vorauswahl", "voll", "alle"],
                        default="alle")
    parser.add_argument("--slug", default="", help="Kandidat der Stufe 2 (Default: Rang 1)")
    parser.add_argument("--anzahl", type=int, default=ANZAHL_KANDIDATEN,
                        help="wie viele Kandidaten in Stufe 1 geprueft werden")
    parser.add_argument("--ohne-download", action="store_true")
    parser.add_argument("--domaene", choices=sorted(DOMAENEN), default="keine",
                        help="Zusatzfilter der Suche (z. B. digital)")
    parser.add_argument("--pause", type=float, default=0.4)
    args = parser.parse_args()

    BASE.mkdir(parents=True, exist_ok=True)

    import logging
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    logging.getLogger("pdfminer").setLevel(logging.ERROR)

    if args.stufe in ("vorauswahl", "alle"):
        ergebnisse, roh = vorauswahl(args.anzahl, args.domaene)
        vorauswahl_schreiben(ergebnisse, roh, args.domaene)
        print("\n=== Vorauswahl ===")
        for rang, e in enumerate(ergebnisse, 1):
            print("  " + str(rang) + ". " + e["slug"] + "  k=" + str(e["rcts_erkannt"])
                  + "  OA=" + ("%.0f %%" % (100 * e["oa_quote_epmc"]))
                  + "  Punkte " + str(e["punkte"])
                  + ("  [alle Gates]" if e["alle_gates"] else ""))
        if args.stufe == "vorauswahl":
            print("  Tabelle: " + str(datei("phase_c_vorauswahl", ".csv",
                                           args.domaene).relative_to(ROOT))
                  .replace("\\", "/"))
            return 0
        auswahl = [e for e in ergebnisse if e["alle_gates"]]
        if not auswahl:
            print("\nKein Kandidat erfuellt alle harten Gates. Keine Stufe 2.")
            return 0
        kandidat = auswahl[0] if not args.slug else next(
            (e for e in ergebnisse if e["slug"] == args.slug), auswahl[0])
    else:
        kandidaten = json.loads(datei("phase_c_kandidaten", ".json",
                                      args.domaene).read_text(encoding="utf-8"))
        if args.slug:
            kandidat = next((e for e in kandidaten if e["slug"] == args.slug), None)
        else:
            kandidat = next((e for e in kandidaten if e["alle_gates"]), None)
        if not kandidat:
            print("Kein Kandidat mit erfuellten Gates gefunden. Erst --stufe vorauswahl.")
            return 0

    vollpruefung(kandidat, args.pause, args.ohne_download)
    print("  Protokoll: data/meta_nachbau/phase_c_kandidaten/vollpruefung_"
          + kandidat["slug"] + "/phase_c_zugang.csv")
    print("  Netzanfragen gesamt: " + str(pb.ZAEHLER["anfragen"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
