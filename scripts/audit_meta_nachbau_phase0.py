#!/usr/bin/env python3
"""Phase-0-Audit fuer META-REBUILD-01: Quellen- und Reproduzierbarkeitspruefung.

Fall: Wu et al. 2019, SGLT2-Hemmer zusaetzlich zu Insulin bei Typ-2-Diabetes
(DOI 10.1111/jdi.12876, PMC6400156), zehn eingeschlossene RCTs.

Das Skript erzeugt vier Tabellen und ein JSON-Protokoll:

    source_inventory.csv        jede Quelle mit Rolle, Kennung und Status
    study_linkage.csv           Aufloesung der zehn Kuerzel in DOI/PMID/NCT
    fulltext_availability.csv   OA-Status und tatsaechlicher Volltextzugriff
    extractability_audit.csv    Verfuegbarkeit der Zielwerte je Studie

Standard ist ein reiner Offline-Lauf: geprueft wird nur der lokale Bestand
(Inbox, Metadaten, Volltext-Cache, Lauf-Datenbanken). Ohne --netz geht keine
Anfrage hinaus. Mit --netz kommen Europe PMC (resultType=core) und Crossref
hinzu, und eine vorhandene PMCID wird durch einen echten Abruf des
fullTextXML geprueft; mit --sichern wird der Artikel zusaetzlich unter
quellen/ abgelegt (PMC-OA-Subset, Policy siehe FULLTEXT_ACQUISITION.md).

Die Kuerzel der Studienuebersicht lassen sich ohne das Literaturverzeichnis
der Meta-Analyse nicht aufloesen. Das Skript behauptet deshalb nie eine
Zuordnung, die es nicht belegen kann: ohne DOI bleibt die Zeile offen.

Kein Modellaufruf, keine Statistik, keine Aenderung an Benchmark oder
Goldwerten. Exit 0 = Audit gelaufen, Exit 2 = Eingabefehler. Ob Gate G0
bestanden ist, steht im Protokoll und in der Ausgabe, nicht im Exit-Code.

Aufruf::

    python scripts/audit_meta_nachbau_phase0.py
    python scripts/audit_meta_nachbau_phase0.py --netz
    python scripts/audit_meta_nachbau_phase0.py --netz --sichern
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sqlite3
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FALL = ROOT / "data" / "meta_nachbau" / "rebuild01_wu2019"
MANIFEST = FALL / "studien.json"
QUELLEN = FALL / "quellen"
INBOX = ROOT / "data" / "fulltext_inbox"
METADATA = ROOT / "data" / "fulltext_metadata"

EPMC_SEARCH = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
EPMC_XML = "https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML"
CROSSREF = "https://api.crossref.org/works/{doi}"
UA = "AIResearch-MetaRebuild-Phase0/1.0 (Forschungsprojekt, lokal)"

# Zielwerte des Nachbaus. "kontinuierlich" = Mittelwertdifferenz moeglich,
# "binaer" = Risk Ratio moeglich. Die Definition im Artikel ist noch offen.
ZIELWERTE = [
    ("hba1c", "HbA1c", "kontinuierlich"),
    ("fpg", "Nuechternblutzucker", "kontinuierlich"),
    ("blutdruck", "Blutdruck systolisch/diastolisch", "kontinuierlich"),
    ("gewicht", "Koerpergewicht", "kontinuierlich"),
    ("hypoglykaemie", "Hypoglykaemie", "binaer"),
    ("infektionen", "Genitalinfektionen", "binaer"),
]


# --------------------------------------------------------------------------- #
# Hilfsfunktionen
# --------------------------------------------------------------------------- #
def sanitize_doi(doi: str) -> str:
    """Derselbe Dateiname wie in scripts/fulltext_acquisition.py."""
    return re.sub(r"[^a-zA-Z0-9.\-]", "_", (doi or "").strip().lower())


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def hole(url: str, accept: str, versuche: int = 3, timeout: int = 60):
    """GET mit kleinem Backoff. Rueckgabe: (status, bytes, fehler)."""
    letzter = ""
    for i in range(versuche):
        anfrage = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept})
        try:
            with urllib.request.urlopen(anfrage, timeout=timeout) as antwort:
                return int(antwort.status), antwort.read(), ""
        except urllib.error.HTTPError as e:
            letzter = "http " + str(e.code)
            if 400 <= e.code < 500:
                return e.code, b"", letzter          # nicht wiederholen
        except Exception as e:                        # noqa: BLE001
            letzter = type(e).__name__ + ": " + str(e)
        if i + 1 < versuche:
            time.sleep(1.5 * (i + 1))
    return 0, b"", letzter


# --------------------------------------------------------------------------- #
# Offline: lokaler Bestand
# --------------------------------------------------------------------------- #
def bestand_zaehlen() -> dict:
    """Umfang der lokalen Caches. Ohne diese Zahl ist "0 Treffer" nicht belegbar."""
    zaehler = {}
    for name, pfad in (
        ("data/fulltext_inbox", INBOX),
        ("data/fulltext_metadata", METADATA),
        ("data/fulltext", ROOT / "data" / "fulltext"),
    ):
        if pfad.is_dir():
            zaehler[name] = sum(1 for p in pfad.iterdir() if p.is_file())
        else:
            zaehler[name] = 0
    return zaehler


def lokale_spuren(doi: str, pmcid: str, code: str, jahr) -> dict:
    """Alle lokal belegbaren Spuren zu einer Quelle, ohne Netz."""
    spuren = {"inbox": "", "metadaten": "", "volltext": "", "datenbanken": []}
    kandidaten = []
    if doi:
        kandidaten += [doi.replace("/", "-"), doi.replace("/", "_")]
    if pmcid:
        kandidaten.append(pmcid)
    for name in kandidaten:
        for suffix in (".xml", ".pdf", ".txt"):
            for variante in {name, name.lower()}:
                p = INBOX / (variante + suffix)
                if p.exists():
                    spuren["inbox"] = str(p.relative_to(ROOT)).replace("\\", "/")
                    break
            if spuren["inbox"]:
                break
        if spuren["inbox"]:
            break

    if doi:
        m = METADATA / (sanitize_doi(doi) + ".json")
        if m.exists():
            spuren["metadaten"] = str(m.relative_to(ROOT)).replace("\\", "/")

    # Erwartetes Namensschema im Fallordner: <code>_<jahr>.pdf|xml|txt
    muster = []
    if code:
        muster.append(code.lower() + "_" + str(jahr))
    for ordner in ("volltexte", "volltexte_txt"):
        ziel = FALL / ordner
        if not ziel.is_dir():
            continue
        for datei in sorted(ziel.iterdir()):
            if not datei.is_file() or datei.name == "README.md":
                continue
            if any(m and m in datei.stem.lower() for m in muster):
                spuren["volltext"] = str(datei.relative_to(ROOT)).replace("\\", "/")
                break
        if spuren["volltext"]:
            break

    if doi:
        for db in sorted((ROOT / "data").glob("*.db")):
            try:
                con = sqlite3.connect("file:" + str(db) + "?mode=ro", uri=True, timeout=5)
            except sqlite3.Error:
                continue
            try:
                hat = con.execute(
                    "select 1 from sqlite_master where type='table' and name='sources'"
                ).fetchone()
                if hat:
                    zeile = con.execute(
                        "select id from sources where lower(doi) = ? limit 1", (doi.lower(),)
                    ).fetchone()
                    if zeile:
                        spuren["datenbanken"].append(db.stem)
            except sqlite3.Error:
                pass
            finally:
                con.close()
    return spuren


# --------------------------------------------------------------------------- #
# Netz: Kennung, OA-Status, echter Volltextzugriff
# --------------------------------------------------------------------------- #
def epmc_suche(doi: str) -> dict | None:
    frage = 'DOI:"' + doi + '"'
    url = EPMC_SEARCH + "?" + urllib.parse.urlencode(
        {"query": frage, "format": "json", "resultType": "core", "pageSize": 1}
    )
    status, roh, fehler = hole(url, "application/json", timeout=30)
    if status != 200 or not roh:
        return {"_fehler": fehler or ("http " + str(status))}
    daten = json.loads(roh.decode("utf-8", "replace"))
    treffer = ((daten.get("resultList") or {}).get("result") or [])
    if not treffer:
        return None
    r = treffer[0]
    return {
        "pmid": r.get("pmid") or "",
        "pmcid": r.get("pmcid") or "",
        "doi": r.get("doi") or "",
        "titel": (r.get("title") or "")[:200],
        "journal": r.get("journalTitle") or "",
        "jahr": r.get("pubYear") or "",
        "is_open_access": r.get("isOpenAccess") or "",
        "in_pmc": r.get("inPMC") or "",
        "in_epmc": r.get("inEPMC") or "",
        "lizenz": r.get("license") or "",
    }


def crossref_suche(doi: str) -> dict | None:
    url = CROSSREF.format(doi=urllib.parse.quote(doi, safe=""))
    status, roh, fehler = hole(url, "application/json", timeout=30)
    if status != 200 or not roh:
        return None
    nachricht = (json.loads(roh.decode("utf-8", "replace")) or {}).get("message") or {}
    return {
        "titel": ((nachricht.get("title") or [""])[0] or "")[:200],
        "verlag": nachricht.get("publisher") or "",
        "lizenzen": [l.get("URL") for l in (nachricht.get("license") or []) if l.get("URL")],
    }


def pruefe_volltext(pmcid: str, sichern: bool) -> dict:
    """Echter Abrufversuch des Europe-PMC-Volltexts. Der einzige Beleg, der zaehlt."""
    url = EPMC_XML.format(pmcid=pmcid)
    status, roh, fehler = hole(url, "application/xml,text/xml", timeout=90)
    ergebnis = {
        "zugriff_verifiziert": "nein", "http_status": str(status),
        "bytes": str(len(roh)), "wurzel": "", "fehler": fehler,
        "datei": "", "sha256": "",
    }
    if status != 200 or len(roh) < 2000:
        return ergebnis
    kopf = roh.lstrip()[:200].decode("utf-8", "replace")
    if not kopf.startswith("<?xml"):
        ergebnis["fehler"] = "kein XML (vermutlich Hinweisseite)"
        return ergebnis
    treffer = re.search(r"<([A-Za-z][\w.-]*)", kopf.split("?>")[-1])
    wurzel = treffer.group(1) if treffer else ""
    ergebnis["wurzel"] = wurzel
    if wurzel != "article":
        ergebnis["fehler"] = "unerwartete Wurzel: " + (wurzel or "?")
        return ergebnis
    ergebnis["zugriff_verifiziert"] = "ja"
    if sichern:
        QUELLEN.mkdir(parents=True, exist_ok=True)
        ziel = QUELLEN / (pmcid + ".xml")
        if not ziel.exists():                      # nie ueberschreiben
            ziel.write_bytes(roh)
        ergebnis["datei"] = str(ziel.relative_to(ROOT)).replace("\\", "/")
        ergebnis["sha256"] = sha256_of(ziel)
    return ergebnis


# --------------------------------------------------------------------------- #
# Tabellen
# --------------------------------------------------------------------------- #
def schreibe_csv(name: str, kopf: list, zeilen: list, suffix: str = "") -> None:
    """CSV mit UTF-8-BOM, damit Excel unter Windows die Umlaute richtig zeigt."""
    ziel = FALL / name.replace(".csv", suffix + ".csv")
    with ziel.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(kopf)
        writer.writerows(zeilen)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--netz", action="store_true",
                        help="Europe PMC und Crossref abfragen, Volltextzugriff pruefen")
    parser.add_argument("--sichern", action="store_true",
                        help="erlaubte Volltexte unter quellen/ ablegen (braucht --netz)")
    parser.add_argument("--pause", type=float, default=0.6,
                        help="Pause zwischen Netzanfragen in Sekunden (Standard 0.6)")
    parser.add_argument("--suffix", default="",
                        help="Namenszusatz fuer Tabellen und Protokoll (z.B. _schrittA); "
                             "laesst den Phase-0-Stand unveraendert")
    args = parser.parse_args()

    if args.sichern and not args.netz:
        parser.error("--sichern braucht --netz")
    if not MANIFEST.exists():
        print("Manifest fehlt: " + str(MANIFEST), file=sys.stderr)
        return 2

    daten = json.loads(MANIFEST.read_text(encoding="utf-8"))
    meta = daten["meta_analysis"]
    studien = daten["studien"]

    protokoll = {
        "stand": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "modus": "netz" if args.netz else "offline",
        "fall": daten.get("case_id", ""),
        "lokaler_bestand": bestand_zaehlen(),
        "lokale_treffer": 0,
        "meta_analyse": {},
        "studien": [],
        "gate_g0": {},
        "befunde": [],
        "grenzen": [
            "Die Texte unter data/fulltext sind hash-benannt; eine Zuordnung ueber die "
            "DOI ist ohne Lauf-Datenbank nicht moeglich. Ein fehlender Treffer dort ist "
            "deshalb kein Nachweis der Abwesenheit.",
            "Ohne --netz wird kein OA-Status und kein Volltextzugriff geprueft.",
            "Die Kuerzel der Studienuebersicht sind ohne das Literaturverzeichnis der "
            "Meta-Analyse nicht aufloesbar; eine Vermutung waere kein Beleg.",
        ],
    }
    print("Lokaler Bestand: " + ", ".join(
        k + "=" + str(v) for k, v in protokoll["lokaler_bestand"].items()))

    # -- 1. Meta-Analyse selbst ---------------------------------------------
    print("== Meta-Analyse ==")
    doi_meta = meta.get("doi", "")
    pmcid_meta = meta.get("pmcid", "")
    spur_meta = lokale_spuren(doi_meta, pmcid_meta, "", "")
    eintrag_meta = {
        "quelle_id": "meta_analyse",
        "rolle": "meta-analyse",
        "label": "Wu 2019",
        "jahr": str(meta.get("jahr", "")),
        "zitat": meta.get("autoren", "") + " (" + str(meta.get("jahr", "")) + "). "
                 + meta.get("titel", "") + ". " + meta.get("zeitschrift", "") + ".",
        "doi": doi_meta,
        "pmid": meta.get("pmid", ""),
        "pmcid": pmcid_meta,
        "nct_id": "",
        "url": meta.get("url_pmc", ""),
        "beschaffungsweg": "PMC-OA-Subset (Europe PMC fullTextXML)" if pmcid_meta else "",
        "lizenz": "",
        "datei_lokal": spur_meta["volltext"] or spur_meta["inbox"] or "",
        "sha256": "",
        "status": "offen",
        "beleg": "",
    }
    if args.netz:
        treffer = epmc_suche(doi_meta)
        time.sleep(args.pause)
        if treffer and not treffer.get("_fehler"):
            eintrag_meta["lizenz"] = treffer.get("lizenz", "")
            if not eintrag_meta["pmcid"]:
                eintrag_meta["pmcid"] = treffer.get("pmcid", "")
            eintrag_meta["pmid"] = eintrag_meta["pmid"] or treffer.get("pmid", "")
            print("  Europe PMC: OA=" + (treffer.get("is_open_access") or "-")
                  + " inPMC=" + (treffer.get("in_pmc") or "-")
                  + " PMCID=" + (treffer.get("pmcid") or "-"))
        elif treffer and treffer.get("_fehler"):
            print("  Europe PMC nicht erreichbar: " + treffer["_fehler"])
        if eintrag_meta["pmcid"]:
            pruefung = pruefe_volltext(eintrag_meta["pmcid"], args.sichern)
            eintrag_meta["beleg"] = (eintrag_meta["pmcid"] + " fullTextXML: HTTP "
                                     + pruefung["http_status"] + ", "
                                     + pruefung["bytes"] + " Bytes, Wurzel "
                                     + (pruefung["wurzel"] or "-"))
            if pruefung["zugriff_verifiziert"] == "ja":
                eintrag_meta["status"] = "volltext_verifiziert"
                if pruefung["datei"]:
                    eintrag_meta["datei_lokal"] = pruefung["datei"]
                    eintrag_meta["sha256"] = pruefung["sha256"]
            else:
                eintrag_meta["status"] = "volltext_nicht_abrufbar"
                if pruefung["fehler"]:
                    eintrag_meta["beleg"] += " (" + pruefung["fehler"] + ")"
            print("  Volltext " + eintrag_meta["pmcid"] + ": "
                  + eintrag_meta["status"] + " (" + pruefung["http_status"] + ")")
    else:
        if eintrag_meta["datei_lokal"]:
            eintrag_meta["status"] = "lokal_vorhanden"
        eintrag_meta["beleg"] = ("offline: keine lokale Datei; Spuren: inbox="
                                 + (spur_meta["inbox"] or "-") + ", metadaten="
                                 + (spur_meta["metadaten"] or "-"))
    protokoll["meta_analyse"] = eintrag_meta

    # -- 2. Die zehn Studien -------------------------------------------------
    print("== Zehn Primaerstudien ==")
    quelle_zeilen = [[
        eintrag_meta["quelle_id"], eintrag_meta["rolle"], eintrag_meta["label"],
        eintrag_meta["jahr"], eintrag_meta["zitat"], eintrag_meta["doi"],
        eintrag_meta["pmid"], eintrag_meta["pmcid"], eintrag_meta["nct_id"],
        eintrag_meta["url"], eintrag_meta["beschaffungsweg"], eintrag_meta["lizenz"],
        eintrag_meta["datei_lokal"], eintrag_meta["sha256"], eintrag_meta["status"],
        eintrag_meta["beleg"],
    ]]
    linkage_zeilen = []
    volltext_zeilen = []
    extrakt_zeilen = []

    for studie in studien:
        code = studie.get("study_code", "")
        jahr = studie.get("jahr_kurz", "")
        label = code + " " + str(jahr)
        spur = lokale_spuren(studie.get("doi", ""), "", code, jahr)
        if spur["volltext"] or spur["inbox"] or spur["metadaten"]:
            protokoll["lokale_treffer"] += 1
        eintrag = {
            "study_code": code, "jahr": jahr, "aufgeloest": studie.get("aufgeloest", False),
            "doi": studie.get("doi", ""), "pmid": studie.get("pmid", ""),
            "nct_id": studie.get("nct_id", ""), "zitat": studie.get("zitat", ""),
            "epmc": None, "volltext": None, "lokal": spur,
        }
        if args.netz and eintrag["doi"]:
            eintrag["epmc"] = epmc_suche(eintrag["doi"])
            time.sleep(args.pause)
            if eintrag["epmc"] and not eintrag["epmc"].get("_fehler"):
                eintrag["pmid"] = eintrag["pmid"] or eintrag["epmc"].get("pmid", "")
                if eintrag["epmc"].get("pmcid"):
                    eintrag["volltext"] = pruefe_volltext(
                        eintrag["epmc"]["pmcid"], args.sichern)
                    time.sleep(args.pause)

        # Verifikation: nur ein echter Abruf oder eine lokale Datei zaehlt.
        verifiziert = "nein"
        if eintrag["volltext"] and eintrag["volltext"]["zugriff_verifiziert"] == "ja":
            verifiziert = "ja"
        elif spur["volltext"] or spur["inbox"]:
            verifiziert = "ja (lokal)"

        if not eintrag["doi"]:
            status = "offen"
            grund = "Kuerzel ohne DOI; Literaturverzeichnis nicht gelesen"
        elif verifiziert == "ja":
            status = "volltext_verifiziert"
            grund = "Europe PMC fullTextXML abgerufen und als article geparst"
        elif verifiziert == "ja (lokal)":
            status = "volltext_lokal"
            grund = "Datei liegt lokal; Netzabruf nicht versucht"
        else:
            status = "volltext_nicht_verifiziert"
            grund = "kein Volltextzugriff belegt"

        protokoll["studien"].append({
            "study_code": code, "jahr": jahr, "status": status,
            "doi": eintrag["doi"], "pmid": eintrag["pmid"],
            "epmc": eintrag["epmc"], "volltext": eintrag["volltext"],
        })

        # study_linkage.csv
        linkage_zeilen.append([
            code, str(jahr), eintrag["zitat"], eintrag["doi"], eintrag["pmid"],
            eintrag["nct_id"], "",
            "aufgeloest" if eintrag["doi"] else "offen",
            (eintrag["zitat"] or "Kuerzel noch keiner Publikation zugeordnet"),
        ])

        # fulltext_availability.csv
        epmc = eintrag["epmc"] or {}
        vt = eintrag["volltext"] or {}

        beleg_teile = [grund]
        if vt:
            beleg_teile.append("Europe PMC fullTextXML HTTP " + vt.get("http_status", "")
                               + ", " + vt.get("bytes", "") + " Bytes")
        elif spur["volltext"] or spur["inbox"]:
            beleg_teile.append("lokal: " + (spur["volltext"] or spur["inbox"]))

        volltext_zeilen.append([
            label, eintrag["doi"], epmc.get("is_open_access", ""), epmc.get("in_pmc", ""),
            "ja" if epmc.get("pmcid") else ("ja" if spur["inbox"] else ""),
            verifiziert, vt.get("http_status", ""), vt.get("bytes", ""),
            vt.get("wurzel", ""), spur["volltext"] or spur["inbox"] or vt.get("datei", ""),
            "nicht_geprueft", status, "; ".join(beleg_teile),
        ])

        # extractability_audit.csv - ohne Volltext ist jeder Wert "offen"
        hat_text = bool(verifiziert.startswith("ja"))
        extrakt_zeilen.append(
            [label] + [("zu_pruefen" if hat_text else "offen") for _ in ZIELWERTE]
            + ["", "offen" if not hat_text else "stichprobe_offen"]
        )

        print("  " + label.ljust(10) + " " + status.ljust(26) + " " + grund)

    # -- 3. Tabellen schreiben ----------------------------------------------
    schreibe_csv(
        "source_inventory.csv",
        ["quelle_id", "rolle", "label", "jahr", "zitat", "doi", "pmid", "pmcid",
         "nct_id", "url", "beschaffungsweg", "lizenz", "datei_lokal", "sha256",
         "status", "beleg"],
        quelle_zeilen, args.suffix,
    )
    schreibe_csv(
        "study_linkage.csv",
        ["study_code", "jahr_studie", "aufgeloeste_studie", "doi", "pmid", "nct_id",
         "mehrfachpublikation_von", "status", "beleg"],
        linkage_zeilen, args.suffix,
    )
    schreibe_csv(
        "fulltext_availability.csv",
        ["studie", "doi", "epmc_oa", "in_pmc", "hat_pmcid", "volltext_verifiziert",
         "http_status", "bytes", "wurzel", "datei", "ergaenzmaterial", "status",
         "beleg"],
        volltext_zeilen, args.suffix,
    )
    schreibe_csv(
        "extractability_audit.csv",
        ["studie"] + [k for k, _, _ in ZIELWERTE] + ["belegstelle", "status"],
        extrakt_zeilen, args.suffix,
    )

    # -- 4. Gate und Protokoll ----------------------------------------------
    aufgeloest = sum(1 for s in protokoll["studien"] if s["doi"])
    verifiziert = sum(1 for s in protokoll["studien"]
                      if s["status"] in ("volltext_verifiziert", "volltext_lokal"))
    protokoll["gate_g0"] = {
        "aufgeloest": aufgeloest,
        "volltext_verifiziert": verifiziert,
        "soll": len(studien),
        "bestanden": verifiziert == len(studien) and len(studien) == 10,
    }
    if not args.netz:
        protokoll["befunde"].append(
            "Offline-Lauf: kein OA-Status und kein Volltextzugriff geprueft. "
            "Die Spalten epmc_oa und volltext_verifiziert bleiben leer.")
    (FALL / ("audit" + args.suffix + ".json")).write_text(
        json.dumps(protokoll, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    print("\n=== Gate G0 ===")
    print("  aufgeloeste Studien:      " + str(aufgeloest) + "/" + str(len(studien)))
    print("  verifizierte Volltexte:   " + str(verifiziert) + "/" + str(len(studien)))
    print("  bestanden:                " + ("ja" if protokoll["gate_g0"]["bestanden"] else "nein"))
    print("  Tabellen:                 data/meta_nachbau/rebuild01_wu2019/*"
          + args.suffix + ".csv")
    print("  Protokoll:                data/meta_nachbau/rebuild01_wu2019/audit"
          + args.suffix + ".json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())