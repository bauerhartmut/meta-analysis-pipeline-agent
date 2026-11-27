#!/usr/bin/env python3
"""Offline-Identitaetspruefung IOLITE: NI 2016 (PMC4912792) gegen HI 2016 (PMC5484364).

Hintergrund
-----------
Schritt A hat fuer META-REBUILD-01 (Wu et al. 2019) zwei Publikationen mit dem
Trial-Namen IOLITE gefunden: Inagaki 2016 (Cardiovascular Diabetology, ref 18)
und Ishihara 2016 (Diabetes Obesity and Metabolism, ref 20). Beide Volltexte
liegen seit Phase B lokal. Die Frage "dieselbe Kohorte oder zwei Kohorten?"
ist damit ohne Netzzugriff entscheidbar.

Was hier geprueft wird
----------------------
1. Registrierungsnummern (NCT, UMIN, jRCT, JapicCTI) je Artikel.
2. Zahl der Studienzentren und der eingeschlossenen Patienten.
3. Interventions- und Kontrollarme, Dauer, Dosis.
4. Autoren, Finanzierung, Publikationsdaten.
5. Textueberlappung des Fliesstexts (8-Wort-Shingles, Jaccard).

Was hier ausdruecklich nicht passiert
-------------------------------------
Keine Extraktion von Ergebniswerten, keine Statistik, keine Modellaufrufe,
kein Netzzugriff. Gelesen werden ausschliesslich die beiden bereits in Phase B
gespeicherten JATS-Dateien. An Phase-0-/A-/B-Artefakten wird nichts geaendert.

Aufruf::

    python scripts/pruefe_iolite_identitaet.py
"""

from __future__ import annotations

import hashlib
import json
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ALT = ROOT / "data" / "meta_nachbau" / "rebuild01_wu2019"
ZIEL = ROOT / "data" / "meta_nachbau" / "phase_c_kandidaten"

DATEIEN = {
    "NI 2016": ALT / "quellen" / "PMC4912792.xml",
    "HI 2016": ALT / "quellen" / "PMC5484364.xml",
}

REGISTER = re.compile(
    r"\b(NCT\d{8}|UMIN\d{9}|JRCT[0-9A-Za-z-]+|JAPICCTI-?\d+|JPRN-[A-Za-z0-9-]+)\b")
WIRKSTOFFE = ("canagliflozin", "ipragliflozin", "dapagliflozin", "empagliflozin",
              "tofogliflozin", "ertugliflozin")
PATIENTEN = re.compile(
    r"\b(\d{2,4})\s*(?:patients|subjects|participants)\b", re.IGNORECASE)
DAUER = re.compile(r"\b(\d{1,3})\s*[- ]?week", re.IGNORECASE)


def tag(element) -> str:
    return element.tag.split("}")[-1]


def text_von(element) -> str:
    return " ".join("".join(element.itertext()).split())


def jats_lesen(pfad: Path) -> dict:
    roh = pfad.read_bytes()
    text = roh.decode("utf-8", "replace")
    text = re.sub(r"<\?xml[^>]*\?>", "", text, count=1)
    text = re.sub(r"<!DOCTYPE[^>]*>", "", text, count=1)
    wurzel = ET.fromstring(text)

    kennungen = {}
    for element in wurzel.iter():
        if tag(element) == "article-id":
            art = (element.get("pub-id-type") or "").lower()
            if art == "pmcid":      # Europe PMC schreibt pmcid, nicht pmc
                art = "pmc"
            if art:
                kennungen[art] = text_von(element)

    titel = ""
    journal = ""
    jahr = ""
    band = ""
    seiten = ""
    for element in wurzel.iter():
        name = tag(element)
        if name == "article-title" and not titel:
            titel = text_von(element)
        elif name == "journal-title" and not journal:
            journal = text_von(element)
        elif name == "year" and not jahr:
            jahr = text_von(element)
        elif name == "volume" and not band:
            band = text_von(element)
        elif name == "fpage" and not seiten:
            seiten = text_von(element)

    autoren = []
    for element in wurzel.iter():
        if tag(element) != "contrib":
            continue
        if (element.get("contrib-type") or "author") != "author":
            continue
        nachname = ""
        vorname = ""
        for kind in element.iter():
            if tag(kind) == "surname":
                nachname = text_von(kind)
            elif tag(kind) == "given-names":
                vorname = text_von(kind)
        if nachname:
            autoren.append((nachname + " " + vorname).strip())

    zentren = 0
    for element in wurzel.iter():
        if tag(element) == "aff":
            zentren += 1

    finanzierung = []
    for element in wurzel.iter():
        if tag(element) in ("fund-source", "funding-source", "award-title"):
            wert = text_von(element)
            if wert and wert not in finanzierung:
                finanzierung.append(wert[:160])

    volltext = text_von(wurzel)
    klein = volltext
    zaehlung = {w: len(re.findall(r"\b" + w + r"\b", klein, re.IGNORECASE))
                for w in WIRKSTOFFE}
    wirkstoffe = {w: n for w, n in zaehlung.items() if n > 0}
    register = sorted({m.upper() for m in REGISTER.findall(klein)})
    patienten = sorted({int(m) for m in PATIENTEN.findall(klein)}, reverse=True)
    wochen = sorted({int(m) for m in DAUER.findall(klein)})

    return {
        "datei": str(pfad.relative_to(ROOT)).replace("\\", "/"),
        "sha256": hashlib.sha256(roh).hexdigest(),
        "doi": kennungen.get("doi", ""),
        "pmcid": kennungen.get("pmc", ""),
        "pmid": kennungen.get("pmid", ""),
        "titel": titel,
        "journal": journal,
        "jahr": jahr,
        "band": band,
        "seiten": seiten,
        "autoren": autoren,
        "autorenzahl": len(autoren),
        "affiliationen": zentren,
        "finanzierung": finanzierung[:6],
        "register": register,
        "wirkstoffe": wirkstoffe,
        "akronym_treffer": len(re.findall(r"\bIOLITE\b", volltext)),
        "patientenzahlen_im_text": patienten[:8],
        "wochenangaben": wochen[:8],
        "zeichen": len(volltext),
        "_volltext": volltext,
    }


def shingles(text: str, n: int = 8) -> set:
    woerter = re.findall(r"[a-z0-9]+", text.lower())
    return {" ".join(woerter[i:i + n]) for i in range(len(woerter) - n + 1)}


def main() -> int:
    fehlend = [k for k, p in DATEIEN.items() if not p.exists()]
    if fehlend:
        print("Volltext fehlt lokal: " + ", ".join(fehlend))
        return 2

    daten = {name: jats_lesen(pfad) for name, pfad in DATEIEN.items()}
    namen = list(daten)
    a, b = daten[namen[0]], daten[namen[1]]

    sa = shingles(a["_volltext"])
    sb = shingles(b["_volltext"])
    gemeinsam = sa & sb
    jaccard = (len(gemeinsam) / len(sa | sb)) if (sa | sb) else 0.0

    register_gleich = sorted(set(a["register"]) & set(b["register"]))
    autoren_gleich = sorted(set(a["autoren"]) & set(b["autoren"]))
    titel_gleich = a["titel"].strip().lower() == b["titel"].strip().lower()

    # Entscheidungslogik: Register ist das staerkste Merkmal, danach der Wirkstoff.
    # Nur der jeweils dominierende Wirkstoff zaehlt: andere SGLT2-Hemmer werden
    # in Einleitung und Diskussion vergleichend genannt und sind kein Befund.
    a_top = max(a["wirkstoffe"], key=a["wirkstoffe"].get) if a["wirkstoffe"] else ""
    b_top = max(b["wirkstoffe"], key=b["wirkstoffe"].get) if b["wirkstoffe"] else ""
    wirkstoff_getrennt = bool(
        a_top and b_top and a_top != b_top
        and a["wirkstoffe"][a_top] >= 20 and b["wirkstoffe"][b_top] >= 20)
    a_wirk, b_wirk = {a_top} if a_top else set(), {b_top} if b_top else set()
    if register_gleich:
        befund = "gleiches Register, damit dieselbe Studie"
        sicherheit = "hoch"
    elif a["register"] and b["register"]:
        befund = "verschiedene Register-Nummern, damit verschiedene Studien"
        sicherheit = "hoch"
    elif wirkstoff_getrennt:
        befund = ("verschiedener dominierender Wirkstoff (" + a_top + " "
                  + str(a["wirkstoffe"][a_top]) + " Nennungen gegen " + b_top + " "
                  + str(b["wirkstoffe"][b_top]) + "), damit verschiedene Studien")
        sicherheit = "hoch"
    elif jaccard >= 0.30 or titel_gleich:
        befund = "kein Register, aber hohe Text-/Titelgleichheit: Doppelzaehlung wahrscheinlich"
        sicherheit = "mittel"
    elif jaccard >= 0.10:
        befund = "kein Register, mittlere Textgleichheit: gemeinsame Vorlage, Kohorte unklar"
        sicherheit = "niedrig"
    else:
        befund = "kein Register, geringe Textgleichheit: zwei Publikationen, Kohorte unklar"
        sicherheit = "niedrig"

    for eintrag in daten.values():
        eintrag.pop("_volltext", None)

    ergebnis = {
        "stand": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "frage": "Sind NI 2016 und HI 2016 dieselbe IOLITE-Kohorte?",
        "artefakte": [e["datei"] for e in daten.values()],
        "pruefungen": {
            "register_gleich": register_gleich,
            "wirkstoffe_getrennt": wirkstoff_getrennt,
            "wirkstoffe_a": sorted(a_wirk),
            "wirkstoffe_b": sorted(b_wirk),
            "autoren_gleich": autoren_gleich,
            "titel_identisch": titel_gleich,
            "shingles_8_wort": {"a": len(sa), "b": len(sb),
                               "gemeinsam": len(gemeinsam),
                               "jaccard": round(jaccard, 4)},
        },
        "befund": befund,
        "sicherheit": sicherheit,
        "studien": daten,
        "methode": ("Offline-Vergleich der beiden in Phase B gespeicherten JATS-Dateien. "
                    "Keine Netzanfrage, keine Ergebnisextraktion, keine Statistik."),
    }

    ZIEL.mkdir(parents=True, exist_ok=True)
    (ZIEL / "rebuild01_iolite_pruefung.json").write_text(
        json.dumps(ergebnis, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    zeilen = [
        "# IOLITE-Identitaetspruefung (offline)",
        "",
        "Frage: Sind **NI 2016** und **HI 2016** dieselbe Kohorte? Geprueft wurden "
        "ausschliesslich die beiden in Phase B gespeicherten JATS-Volltexte. "
        "Kein Netzzugriff, keine Ergebnisextraktion, keine Statistik.",
        "",
        "| Merkmal | NI 2016 | HI 2016 |",
        "|---|---|---|",
        "| DOI | `" + a["doi"] + "` | `" + b["doi"] + "` |",
        "| PMCID | " + a["pmcid"] + " | " + b["pmcid"] + " |",
        "| Zeitschrift | " + a["journal"] + " " + a["band"] + ":" + a["seiten"]
        + " (" + a["jahr"] + ") | " + b["journal"] + " " + b["band"] + ":" + b["seiten"]
        + " (" + b["jahr"] + ") |",
        "| Erstautor | " + (a["autoren"][0] if a["autoren"] else "") + " | "
        + (b["autoren"][0] if b["autoren"] else "") + " |",
        "| Autorenzahl | " + str(a["autorenzahl"]) + " | " + str(b["autorenzahl"]) + " |",
        "| Affiliationen im XML | " + str(a["affiliationen"]) + " | "
        + str(b["affiliationen"]) + " |",
        "| Register-Nummern | " + (", ".join(a["register"]) or "keine") + " | "
        + (", ".join(b["register"]) or "keine") + " |",
        "| Wirkstoff (Nennungen) | "
        + (", ".join(w + " " + str(n) for w, n in sorted(a["wirkstoffe"].items()))
           or "-") + " | "
        + (", ".join(w + " " + str(n) for w, n in sorted(b["wirkstoffe"].items()))
           or "-") + " |",
        "| Nennungen \"IOLITE\" | " + str(a["akronym_treffer"]) + " | "
        + str(b["akronym_treffer"]) + " |",
        "| Patienten-Zahlen im Text | "
        + (", ".join(str(x) for x in a["patientenzahlen_im_text"]) or "-") + " | "
        + (", ".join(str(x) for x in b["patientenzahlen_im_text"]) or "-") + " |",
        "| Wochenangaben | " + (", ".join(str(x) for x in a["wochenangaben"]) or "-")
        + " | " + (", ".join(str(x) for x in b["wochenangaben"]) or "-") + " |",
        "| Fliesstext | " + str(a["zeichen"]) + " Zeichen | " + str(b["zeichen"])
        + " Zeichen |",
        "",
        "## Textueberlappung",
        "",
        "8-Wort-Shingles im Fliesstext: " + str(len(sa)) + " gegen " + str(len(sb))
        + ", gemeinsam " + str(len(gemeinsam)) + ", Jaccard "
        + ("%.3f" % jaccard) + ".",
        "",
        "## Befund",
        "",
        "**" + befund + ".** Sicherheit: " + sicherheit + ".",
        "",
    ]
    if autoren_gleich:
        zeilen.append("Gemeinsame Autoren: " + ", ".join(autoren_gleich[:10]) + ".")
        zeilen.append("")
    (ZIEL / "rebuild01_iolite_pruefung.md").write_text(
        "\n".join(zeilen) + "\n", encoding="utf-8")

    print("Register " + namen[0] + ": " + (", ".join(a["register"]) or "keine"))
    print("Register " + namen[1] + ": " + (", ".join(b["register"]) or "keine"))
    print("Jaccard 8-Wort: " + ("%.3f" % jaccard)
          + " (gemeinsam " + str(len(gemeinsam)) + " Shingles)")
    print("Befund: " + befund + " (Sicherheit " + sicherheit + ")")
    print("Datei: data/meta_nachbau/phase_c_kandidaten/rebuild01_iolite_pruefung.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
