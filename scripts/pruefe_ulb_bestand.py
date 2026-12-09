"""ULB TU Darmstadt: Bestand fuer die fehlenden Primaerstudien (09.12.2026).

Read-only, keine Modellaufrufe. Ablauf je Eintrag:

1. **Crossref** loest Titel -> DOI, Verlag und Zeitschrift auf.
2. **OpenAlex** sagt, ob es eine offene Fassung gibt (`open_access.is_oa`).
3. **TUfind** (VuFind 3.1, RSS-Ansicht) wird mit dem Titel und, falls kein
   Titeltreffer, mit der Zeitschrift befragt. Ein Treffer zaehlt nur bei
   Titel-Aehnlichkeit >= 0.80; sonst steht dort "kein Titeltreffer".
4. Ist ein Datensatz gefunden, wird seine Seite gelesen und nach Merkmalen
   fuer Online-Zugriff gesucht (`Online-Ressource`, `Volltext`, `E-Journal`,
   `lizenzpflichtig`). Das ist ein **Hinweis**, kein Lizenznachweis.

Klassen: `oa`, `ulb-online`, `nur-print`, `kein-treffer`, `unklar`. Jede Zeile
traegt den TUfind-Link, damit die Pruefung von Hand wiederholbar ist.

Ergebnis: `ulb_bestand.json`, `ulb_download_liste.md` (Zielordner
`data/meta_nachbau/kandidaten_20261209/`).
"""

from __future__ import annotations

import difflib
import json
import os
import re
import sys
import time
import urllib.parse
import xml.etree.ElementTree as ET

import requests

ZIEL = os.path.join("data", "meta_nachbau", "kandidaten_20261209")
ROH = os.path.join(ZIEL, "rohdaten")
TUFIND = "https://tufind.hds.hebis.de"
INBOX = os.path.join("data", "fulltext_inbox")
UA = {"User-Agent": "meta-nachbau-ulb/1.0 (research; TU Darmstadt local)"}

# Fehlende Primaerstudien der drei Faelle. Titel woertlich aus der jeweiligen
# Metaanalyse, damit Crossref den richtigen Datensatz findet.
FEHLEND = [
    # Fall A: 2512.01431, die eine fehlende Studie.
    ("S006", "2512.01431",
     "Working With AI to Persuade: Examining a Large Language Model's "
     "Ability to Generate Pro-Vaccination Messages", ""),
    # Fall B: 2605.04779 Produktivitaet, acht fehlende Studien.
    ("P004", "2605.04779", "Significant productivity gains through programming "
     "with large language models", "10.1145/3661145"),
    ("P012", "2605.04779", "The effects of GitHub copilot on computing "
     "students' programming effectiveness, efficiency, and processes in "
     "brownfield coding tasks", ""),
    ("P014", "2605.04779", "Influence of large language models on programming "
     "assignments - A user study", ""),
    ("P?-Cui", "2605.04779", "The effects of generative AI on high skilled "
     "work: Evidence from three field experiments with software developers",
     "10.2139/ssrn.4945566"),
    ("L001", "2605.04779", "Computer science education in ChatGPT era: an "
     "experimental study", ""),
    ("L002", "2605.04779", "The impact of a large language model-based "
     "programming learning", ""),
    ("L003", "2605.04779", "Would ChatGPT-facilitated programming mode improve "
     "programming learning", ""),
    ("L004", "2605.04779", "Using ChatGPT in teaching computer programming",
     ""),
]


def cache(name: str) -> str:
    return os.path.join(ROH, re.sub(r"[^A-Za-z0-9_.-]", "_", name))


def hole(url: str, name: str, params: dict | None = None,
         pause: float = 0.4) -> str:
    pfad = cache(name)
    if os.path.exists(pfad):
        return open(pfad, encoding="utf-8", errors="replace").read()
    try:
        antwort = requests.get(url, params=params, headers=UA, timeout=45)
    except requests.RequestException:
        return ""
    time.sleep(pause)
    if antwort.status_code != 200:
        return ""
    with open(pfad, "w", encoding="utf-8") as datei:
        datei.write(antwort.text)
    return antwort.text


def crossref(titel: str, doi: str = "") -> dict:
    if doi:
        text = hole("https://api.crossref.org/works/%s" % doi,
                    "cr_%s.json" % doi.replace("/", "_"))
        try:
            satz = json.loads(text)["message"]
            return {"doi": satz.get("DOI", ""),
                    "titel": (satz.get("title") or [""])[0],
                    "verlag": satz.get("publisher", ""),
                    "zeitschrift": (satz.get("container-title") or [""])[0]}
        except (json.JSONDecodeError, KeyError):
            return {}
    text = hole("https://api.crossref.org/works",
                "cr_suche_%s.json" % titel[:50],
                {"query.bibliographic": titel, "rows": 1,
                 "select": "DOI,title,publisher,container-title"})
    try:
        satz = json.loads(text)["message"]["items"][0]
        return {"doi": satz.get("DOI", ""),
                "titel": (satz.get("title") or [""])[0],
                "verlag": satz.get("publisher", ""),
                "zeitschrift": (satz.get("container-title") or [""])[0]}
    except (json.JSONDecodeError, KeyError, IndexError):
        return {}


def openalex(doi: str) -> dict:
    """`is_oa` und die PDF-Adresse der offenen Fassung, wenn es eine gibt."""
    if not doi:
        return {"is_oa": False, "pdf": ""}
    text = hole("https://api.openalex.org/works/https://doi.org/%s" % doi,
                "oa_%s.json" % doi.replace("/", "_"))
    try:
        daten = json.loads(text)
    except json.JSONDecodeError:
        return {"is_oa": False, "pdf": ""}
    ort = daten.get("best_oa_location") or {}
    return {"is_oa": bool(daten.get("open_access", {}).get("is_oa")),
            "pdf": ort.get("pdf_url") or ""}


def tufind_suche(begriff: str, marke: str) -> list:
    text = hole(TUFIND + "/Search/Results",
                "tufind_%s.rss" % re.sub(r"[^A-Za-z0-9]", "_", marke)[:40],
                {"lookfor": begriff, "type": "AllFields", "view": "rss"})
    aus = []
    try:
        baum = ET.fromstring(text)
    except ET.ParseError:
        return aus
    for eintrag in baum.findall(".//item"):
        aus.append({"titel": (eintrag.findtext("title") or "").strip(),
                    "link": (eintrag.findtext("link") or "").strip()})
    return aus


def online_hinweis(link: str) -> dict:
    """Merkmale fuer Online-Zugriff auf der Datensatzseite (Hinweis)."""
    if not link:
        return {"merkmale": [], "seite": ""}
    text = hole(link, "tufind_rec_%s.html" % link.rsplit("/", 1)[-1])
    merkmale = [m for m in ("Online-Ressource", "Volltext", "E-Journal",
                            "lizenzpflichtig", "Volltextzugang")
                if m.lower() in text.lower()]
    return {"merkmale": merkmale, "seite": link}


def passend(titel: str, treffer: list) -> dict:
    """Bester Titeltreffer mit Aehnlichkeit >= 0.80, sonst keiner."""
    best, wert = {}, 0.0
    for satz in treffer:
        quote = difflib.SequenceMatcher(
            None, titel.lower(), satz["titel"].lower()).ratio()
        if quote > wert:
            best, wert = satz, quote
    if wert >= 0.80:
        return {"treffer": best, "aehnlichkeit": round(wert, 3)}
    return {"treffer": {}, "aehnlichkeit": round(wert, 3)}


def zielname(kennung: str, doi: str, titel: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9]+", "_", (doi or titel).lower()).strip("_")
    return "%s_%s.pdf" % (reihe(kennung), slug[:60])


def reihe(kennung: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "", kennung) or "X"


def main() -> int:
    os.makedirs(ROH, exist_ok=True)
    aus = []
    for kennung, fall, titel, doi_vorgabe in FEHLEND:
        cr = crossref(titel, doi_vorgabe)
        doi = cr.get("doi", "")
        aehn_titel = difflib.SequenceMatcher(
            None, titel.lower(), (cr.get("titel") or "").lower()).ratio()
        doi_sicher = bool(doi) and (aehn_titel >= 0.90 or bool(doi_vorgabe))
        oa = openalex(doi)
        treffer = tufind_suche(titel, "t_" + kennung)
        geprueft = passend(titel, treffer)
        if not geprueft["treffer"] and cr.get("zeitschrift"):
            treffer = tufind_suche(cr["zeitschrift"], "z_" + kennung)
            geprueft = passend(cr["zeitschrift"], treffer)
            geprueft["ueber"] = "Zeitschrift"
        hinweis = online_hinweis((geprueft["treffer"] or {}).get("link", ""))
        if not doi_sicher:
            klasse = "doi-unsicher"
        elif oa["is_oa"]:
            klasse = "oa"
        elif hinweis["merkmale"]:
            klasse = "ulb-online"
        elif geprueft["treffer"]:
            klasse = "nur-print"
        elif treffer:
            klasse = "unklar"
        else:
            klasse = "kein-treffer"
        satz = {
            "kennung": kennung, "fall": fall, "titel": titel,
            "doi": doi, "verlag": cr.get("verlag", ""),
            "zeitschrift": cr.get("zeitschrift", ""),
            "openalex_oa": oa["is_oa"], "oa_pdf": oa["pdf"],
            "doi_sicher": doi_sicher,
            "crossref_titel": cr.get("titel", ""),
            "aehnlichkeit_doi": round(aehn_titel, 3),
            "tufind_treffer": geprueft["treffer"],
            "aehnlichkeit": geprueft.get("aehnlichkeit"),
            "ueber": geprueft.get("ueber", "Titel"),
            "merkmale": hinweis["merkmale"], "klasse": klasse,
            "doi_link": ("https://doi.org/%s" % doi) if doi else "",
            "tufind_link": (TUFIND + "/Search/Results?"
                            + urllib.parse.urlencode({"lookfor": titel,
                                                      "type": "AllFields"})),
            "ziel": os.path.join(INBOX, zielname(kennung, doi, titel)),
        }
        aus.append(satz)
        print("%-8s %-10s %-12s %.2f %s | %s"
              % (kennung, fall, klasse, aehn_titel, doi or "-",
                 (cr.get("verlag", "") or "")[:28]))

    with open(os.path.join(ZIEL, "ulb_bestand.json"), "w",
              encoding="utf-8") as datei:
        json.dump(aus, datei, ensure_ascii=False, indent=1)
    schreibe_liste(aus)
    print("geschrieben: ulb_bestand.json / ulb_download_liste.md")
    return 0


def schreibe_liste(aus: list) -> None:
    z = [
        "# Manuelle Download-Liste (ULB TU Darmstadt)",
        "",
        "Diese Datei ist zum Abarbeiten gedacht: herunterladen, mit dem",
        "angegebenen Namen in `data/fulltext_inbox/` ablegen. Der Ordner ist",
        "gitignored, die PDFs kommen also nicht ins Repo.",
        "",
        "Klasse heisst: `oa` = offene Fassung laut OpenAlex (kein TU-Login",
        "noetig); `ulb-online` = Datensatz mit Online-Merkmal, Zugang ueber",
        "das TU-Netz bzw. Shibboleth; `nur-print` = Datensatz ohne",
        "Online-Merkmal (Fernleihe); `doi-unsicher` = Crossref-Titel passt nicht",
        "zum gesuchten Titel, DOI also nicht verwenden; `unklar`/`kein-treffer`",
        "= TUfind hat nichts Passendes.",
        "",
        "ACM blockt automatisierte Abrufe (`dl.acm.org` antwortet mit HTTP 403",
        "und einer Cloudflare-Seite). Ein PDF von dort geht nur von Hand im",
        "TU-Netz.",
        "",
        "| Kennung | Klasse | Titel | DOI | Verlag | OA-PDF | TUfind | Zieldatei |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for satz in aus:
        doi_zelle = ("[%s](%s)" % (satz["doi"], satz["doi_link"])
                     if satz["doi"] else "-")
        z.append("| %s | %s | %s | %s | %s | %s | [TUfind](%s) | `%s` |"
                 % (satz["kennung"], satz["klasse"], satz["titel"][:60],
                    doi_zelle, (satz["verlag"] or "-")[:24],
                    ("[PDF](%s)" % satz["oa_pdf"]) if satz.get("oa_pdf") else "-",
                    satz["tufind_link"],
                    satz["ziel"].replace("\\", "/")))
    z += ["", "## Was die Pruefung nicht zeigt", "",
          "TUfind ist eine Discovery-Oberflaeche. Ein Treffer belegt, dass ein",
          "Datensatz existiert; die Merkmale auf der Seite sind ein **Hinweis**",
          "auf Online-Zugriff, kein Lizenznachweis. Der Nachweis entsteht erst",
          "beim Download im TU-Netz.", ""]
    with open(os.path.join(ZIEL, "ulb_download_liste.md"), "w",
              encoding="utf-8") as datei:
        datei.write("\n".join(z))


if __name__ == "__main__":
    sys.exit(main())
