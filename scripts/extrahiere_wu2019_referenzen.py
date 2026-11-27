#!/usr/bin/env python3
"""Liest das Literaturverzeichnis der Meta-Analyse Wu 2019 aus dem PMC-XML.

Eingabe ist ausschliesslich die lokal gesicherte Datei
``data/meta_nachbau/rebuild01_wu2019/quellen/PMC6400156.xml`` (Europe-PMC-
OA-Subset). Das Skript macht **keinen** Netzabruf und keinen Modellaufruf.

Es legt drei Artefakte an, ohne Phase-0-Dateien zu ueberschreiben:

    schritt_a_artikel.json      Metadaten und Abstract des Artikels
    schritt_a_referenzen.json   jede Referenz mit Zitat, DOI, PMID, PMCID
    schritt_a_referenzen.md     dieselbe Liste lesbar, zur manuellen Prufung

Die bibliografischen Felder (DOI, PMID, PMCID) werden nicht geraten: sie
stammen aus den ``ext-link``-Elementen des JATS-XML. Jahr und Erstautor sind
dagegen aus dem Zitatstring abgeleitet und im JSON als ``abgeleitet``
gekennzeichnet.
"""

from __future__ import annotations

import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FALL = ROOT / "data" / "meta_nachbau" / "rebuild01_wu2019"
XML = FALL / "quellen" / "PMC6400156.xml"
XLINK = "{http://www.w3.org/1999/xlink}href"


def text_von(knoten) -> str:
    """Klartext eines Elements, Leerraum normalisiert."""
    if knoten is None:
        return ""
    return re.sub(r"\s+", " ", "".join(knoten.itertext())).strip()


def artikel_meta(wurzel) -> dict:
    vorder = wurzel.find(".//front")
    journal = vorder.find(".//journal-meta/journal-title-group/journal-title")
    titel = vorder.find(".//article-meta/title-group/article-title")
    ids = {}
    for eintrag in vorder.findall(".//article-meta/article-id"):
        ids[eintrag.get("pub-id-type") or "?"] = text_von(eintrag)
    jahr = text_von(vorder.find(".//article-meta/pub-date/year"))
    band = text_von(vorder.find(".//article-meta/volume"))
    heft = text_von(vorder.find(".//article-meta/issue"))
    seiten = text_von(vorder.find(".//article-meta/fpage"))
    endseite = text_von(vorder.find(".//article-meta/lpage"))
    if endseite:
        seiten = seiten + "-" + endseite
    autoren = []
    for mit in vorder.findall(".//article-meta/contrib-group/contrib"):
        nach = text_von(mit.find("name/surname"))
        vor = text_von(mit.find("name/given-names"))
        if nach:
            autoren.append((vor + " " + nach).strip())
    return {
        "titel": text_von(titel),
        "zeitschrift": text_von(journal),
        "jahr": jahr,
        "band": band,
        "heft": heft,
        "seiten": seiten,
        "doi": ids.get("doi", ""),
        "pmid": ids.get("pmid", ""),
        "pmcid": ids.get("pmc", ""),
        "autoren": autoren,
        "abstract": text_von(vorder.find(".//article-meta/abstract")),
        "artikeltyp": [
            text_von(a) for a in vorder.findall(".//article-meta/article-categories/"
                                                "subject-group/subject")
        ],
    }


def referenzen(wurzel) -> list:
    liste = []
    for nummer, ref in enumerate(wurzel.findall(".//ref-list/ref"), start=1):
        zitat = text_von(ref)
        zitat = re.sub(r"^\d+\.\s*", "", zitat)
        ids = {}
        for link in ref.findall(".//ext-link"):
            art = link.get("ext-link-type") or ""
            ziel = link.get(XLINK) or ""
            if art in ("doi", "pmid", "pmcid") and art not in ids:
                ids[art] = ziel
        jahr = ""
        treffer = re.findall(r"\b(19[5-9]\d|20[0-4]\d)\b", zitat)
        if treffer:
            jahr = treffer[-1]
        erstautor = zitat.split(",")[0].strip()
        liste.append({
            "nr": nummer,
            "ref_id": ref.get("id") or "",
            "zitat": zitat,
            "doi": ids.get("doi", ""),
            "pmid": ids.get("pmid", ""),
            "pmcid": ids.get("pmcid", ""),
            "jahr_abgeleitet": jahr,
            "erstautor_abgeleitet": erstautor,
            "herkunft_der_kennung": "ext-link im JATS-XML" if ids else "keine Kennung im XML",
        })
    return liste


def schreibe_markdown(meta: dict, refs: list, ziel: Path) -> None:
    zeilen = [
        "# Literaturverzeichnis Wu 2019 (aus PMC6400156)",
        "",
        "Erzeugt aus `quellen/PMC6400156.xml` durch",
        "`scripts/extrahiere_wu2019_referenzen.py`. Kein Netzabruf.",
        "",
        "**Artikel:** " + meta["titel"],
        "",
        " | ".join(filter(None, [
            meta["zeitschrift"], meta["jahr"],
            ("Bd. " + meta["band"]) if meta["band"] else "",
            ("S. " + meta["seiten"]) if meta["seiten"] else "",
            ("DOI " + meta["doi"]) if meta["doi"] else "",
        ])),
        "",
        "Autoren: " + ", ".join(meta["autoren"]),
        "",
        "## Referenzen (" + str(len(refs)) + ")",
        "",
        "| # | Zitat | DOI | PMID | PMCID |",
        "|---:|---|---|---|---|",
    ]
    for r in refs:
        zitat = r["zitat"].replace("|", "\\|")
        if len(zitat) > 400:
            zitat = zitat[:400] + " [...]"
        zeilen.append("| " + str(r["nr"]) + " | " + zitat + " | " + r["doi"]
                      + " | " + r["pmid"] + " | " + r["pmcid"] + " |")
    ziel.write_text("\n".join(zeilen) + "\n", encoding="utf-8")


def main() -> int:
    if not XML.exists():
        print("XML fehlt: " + str(XML), file=sys.stderr)
        return 2
    wurzel = ET.parse(XML).getroot()
    if wurzel.tag != "article":
        print("Unerwartete Wurzel: " + wurzel.tag, file=sys.stderr)
        return 2
    meta = artikel_meta(wurzel)
    refs = referenzen(wurzel)

    (FALL / "schritt_a_artikel.json").write_text(
        json.dumps(meta, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (FALL / "schritt_a_referenzen.json").write_text(
        json.dumps({"quelle": "quellen/PMC6400156.xml", "anzahl": len(refs),
                    "referenzen": refs}, indent=1, ensure_ascii=False) + "\n",
        encoding="utf-8")
    schreibe_markdown(meta, refs, FALL / "schritt_a_referenzen.md")

    print("Artikel:    " + meta["titel"][:90])
    print("Zeitschrift: " + meta["zeitschrift"] + " " + meta["jahr"]
          + "; " + meta["band"] + ": " + meta["seiten"])
    print("DOI/PMID/PMCID: " + meta["doi"] + " / " + meta["pmid"] + " / " + meta["pmcid"])
    print("Referenzen: " + str(len(refs)) + " (" +
          str(sum(1 for r in refs if r["doi"])) + " mit DOI, " +
          str(sum(1 for r in refs if r["pmcid"])) + " mit PMCID)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
