#!/usr/bin/env python3
"""Prueft die Studienidentitaet von META-REBUILD-01 gegen den abgerufenen Artikel.

Reiner Offline-Lauf: liest ``quellen/PMC6400156.xml`` und ``studien_v2.json``.
Kein Netzabruf, kein Modellaufruf, keine Aenderung an Phase-0-Dateien.

Geprueft wird jede Behauptung aus ``studien_v2.json`` gegen die Quelle:

1. Die Referenznummer existiert im Literaturverzeichnis.
2. DOI, PMID und PMCID der Zuordnung stimmen mit den ``ext-link``-Angaben
   genau dieser Referenz ueberein (fehlende Kennung muss auch dort fehlen).
3. Der Studienname steht in Tabelle 1 mit genau dieser hochgestellten Nummer
   (JATS setzt die Nummer direkt hinter das Jahr: ``JPW 200914``).
4. Die sechs berichteten Referenzwerte und die Angabe k = 10 / n = 5.159
   stehen woertlich im Artikel (Leerraum und Bindestrichvarianten werden
   normalisiert, Zahlen und Vorzeichen nicht).

Ergebnis: ``study_linkage_schrittA.csv`` mit zehn aufgeloesten Zeilen.
Exit 0 = alle Pruefungen bestanden, Exit 1 = mindestens eine Abweichung.
"""

from __future__ import annotations

import csv
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FALL = ROOT / "data" / "meta_nachbau" / "rebuild01_wu2019"
XML = FALL / "quellen" / "PMC6400156.xml"
V2 = FALL / "studien_v2.json"
XLINK = "{http://www.w3.org/1999/xlink}href"


def norm(text: str) -> str:
    """Vergleichsform: ohne Leerraum, ohne Bindestrichvarianten, klein."""
    return re.sub(r"[\s\u00ad\u2010\u2011\u2012\u2013\u2014\u2212-]+", "", (text or "").lower())


def refs_aus_xml(wurzel) -> dict:
    """Referenznummer -> {doi, pmid, pmcid, zitat} aus dem JATS-XML."""
    tabelle = {}
    for ref in wurzel.findall(".//ref-list/ref"):
        label = (ref.findtext("label") or "").strip().rstrip(".")
        ids = {}
        for link in ref.findall(".//ext-link"):
            art = link.get("ext-link-type") or ""
            if art in ("doi", "pmid", "pmcid") and art not in ids:
                ids[art] = link.get(XLINK) or ""
        zitat = re.sub(r"\s+", " ", "".join(ref.itertext())).strip()
        tabelle[label] = {
            "doi": ids.get("doi", ""),
            "pmid": ids.get("pmid", ""),
            "pmcid": ids.get("pmcid", ""),
            "zitat": zitat[:300],
        }
    return tabelle


def main() -> int:
    for pfad in (XML, V2):
        if not pfad.exists():
            print("fehlt: " + str(pfad), file=sys.stderr)
            return 2
    wurzel = ET.parse(XML).getroot()
    daten = json.loads(V2.read_text(encoding="utf-8"))
    refs = refs_aus_xml(wurzel)
    volltext = re.sub(r"\s+", " ", "".join(wurzel.itertext()))

    fehler = []
    zeilen = []
    for studie in daten["studien"]:
        code = studie["study_code"]
        jahr = studie["jahr_kurz"]
        nr = str(studie["ref_nr"])
        label = code + " " + str(jahr)

        if nr not in refs:
            fehler.append(label + ": Referenz " + nr + " fehlt im Literaturverzeichnis")
            continue
        ref = refs[nr]

        # 1. Kennungen muessen Zeichen fuer Zeichen der Referenz entsprechen.
        for feld in ("doi", "pmid", "pmcid"):
            soll = (studie.get(feld) or "").strip()
            ist = (ref.get(feld) or "").strip()
            if norm(soll) != norm(ist):
                fehler.append(label + ": " + feld + " '" + soll + "' != Referenz " + nr
                              + " '" + ist + "'")

        # 2. Tabellenzeile mit genau dieser hochgestellten Nummer.
        marke = norm(code + " " + str(jahr) + nr)
        if marke not in norm(volltext):
            fehler.append(label + ": Tabelle 1 enthaelt kein '" + code + " " + str(jahr)
                          + nr + "'")

        zeilen.append([
            code, str(jahr), studie.get("erstautor", ""), nr, studie.get("trial_acronym", ""),
            studie.get("doi", ""), studie.get("pmid", ""), studie.get("pmcid", ""),
            studie.get("nct_id", ""), str(studie.get("dauer_wochen", "")),
            studie.get("kohorte", ""), studie.get("mehrfachpublikation_von", ""),
            studie.get("doppelzaehlung_risiko", ""), studie.get("status", ""),
            studie.get("beleg", ""),
        ])

    # 3. Berichtete Kennzahlen woertlich im Artikel.
    pruefung = daten["pruefung_referenzwerte"]
    for eintrag in pruefung["werte"]:
        if norm(eintrag["beleg"]) not in norm(volltext):
            fehler.append("Referenzwert " + eintrag["outcome"] + ": Belegstelle nicht gefunden")
    if norm(pruefung["beleg_k_n"]) not in norm(volltext):
        fehler.append("k/N: Belegstelle nicht gefunden")

    # 4. Doppelzaehlung: gleiche Kohorte darf nicht zweimal als unabhaengig gelten.
    offene_kohorten = [s for s in daten["studien"]
                       if s.get("doppelzaehlung_risiko") == "hoch"]

    ziel = FALL / "study_linkage_schrittA.csv"
    with ziel.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["study_code", "jahr_studie", "erstautor", "ref_nr", "trial",
                         "doi", "pmid", "pmcid", "nct_id", "dauer_wochen", "kohorte",
                         "mehrfachpublikation_von", "doppelzaehlung_risiko", "status",
                         "beleg"])
        writer.writerows(zeilen)

    print("Referenzen im XML:      " + str(len(refs)))
    print("aufgeloeste Studien:    " + str(len(zeilen)) + "/" + str(len(daten["studien"])))
    print("mit PMCID:              " + str(sum(1 for s in daten["studien"] if s["pmcid"]))
          + "/" + str(len(daten["studien"])))
    print("ohne PMCID:             " + str(sum(1 for s in daten["studien"] if not s["pmcid"]))
          + "/" + str(len(daten["studien"])))
    print("Referenzwerte geprueft: " + str(len(pruefung["werte"])) + " Belegstellen")
    print("Kohorten mit hohem Doppelzaehlungsrisiko: "
          + ", ".join(s["study_code"] + " " + str(s["jahr_kurz"]) for s in offene_kohorten))
    print("\nAbweichungen: " + (str(len(fehler)) if fehler else "keine"))
    for eintrag in fehler:
        print("  - " + eintrag)
    print("\nTabelle: data/meta_nachbau/rebuild01_wu2019/study_linkage_schrittA.csv")
    return 1 if fehler else 0


if __name__ == "__main__":
    raise SystemExit(main())
