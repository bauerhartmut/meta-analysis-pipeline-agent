"""Phase 1a: billige Kandidatensuche fuer einen neuen Nachbau (09.12.2026).

Read-only Netzabruf, keine Modellaufrufe. Zwei Quellen:

* arXiv-API (sieben Informatik-Kategorien plus stat.ML), damit die
  Primaerstudien von vornherein als offene Preprints erreichbar sind;
* Europe PMC (nur OPEN_ACCESS:Y), als Gegenprobe fuer klinische Faelle.

Je Treffer wird die gedruckte Studienzahl aus dem Abstract gelesen. Kandidaten
mit `k` zwischen 4 und 12 bleiben stehen; alles andere faellt mit Grund raus.
Die Rohantworten liegen unter `rohdaten/`, damit die Auswahl nachpruefbar ist.

Ergebnis: `kandidaten.json` und `kandidaten.md` im Zielordner.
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
KATEGORIEN = ("cs.CL", "cs.LG", "cs.AI", "cs.HC", "cs.SE", "cs.IR", "stat.ML")
ARXIV = "https://export.arxiv.org/api/query"
EPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
UA = {"User-Agent": "meta-nachbau-kandidaten/1.0 (research; contact: local)"}

# Gedruckte Studienzahl. Nur Formen, die wirklich eine Studienzahl nennen.
_K = (
    re.compile(r"\b(\d{1,3})\s+(?:primary\s+)?(?:studies|papers|articles|"
               r"publications|works)\b", re.I),
    re.compile(r"\bk\s*=\s*(\d{1,3})\b"),
    re.compile(r"\b(\d{1,3})\s+(?:randomi[sz]ed\s+)?(?:trials|RCTs)\b", re.I),
)


def k_aus_text(text: str):
    """Kleinste genannte Studienzahl oder None - nie raten."""
    werte = []
    for muster in _K:
        for treffer in muster.finditer(text or ""):
            werte.append(int(treffer.group(1)))
    werte = [w for w in werte if 1 <= w <= 500]
    return min(werte) if werte else None


def lade(url: str, params: dict, name: str) -> str:
    pfad = os.path.join(ROH, name)
    if os.path.exists(pfad):
        return open(pfad, encoding="utf-8").read()
    antwort = requests.get(url, params=params, headers=UA, timeout=60)
    antwort.raise_for_status()
    text = antwort.text
    with open(pfad, "w", encoding="utf-8") as datei:
        datei.write(text)
    time.sleep(3.0)          # arXiv bittet um 3 s zwischen Aufrufen
    return text


def arxiv_treffer(kategorie: str, anzahl: int = 100,
                  sortierung: str = "relevance") -> list:
    xml = lade(ARXIV, {
        "search_query": 'abs:"meta-analysis" AND cat:%s' % kategorie,
        "start": 0, "max_results": anzahl, "sortBy": sortierung,
    }, "arxiv_%s_%d_%s.xml" % (kategorie.replace(".", "_"), anzahl,
                               sortierung))
    ns = {"a": "http://www.w3.org/2005/Atom"}
    aus = []
    for eintrag in ET.fromstring(xml).findall("a:entry", ns):
        aus.append({
            "quelle": "arxiv",
            "id": (eintrag.findtext("a:id", default="", namespaces=ns) or "")
            .rsplit("/", 1)[-1],
            "titel": " ".join((eintrag.findtext("a:title", default="",
                                                namespaces=ns) or "").split()),
            "abstract": " ".join((eintrag.findtext("a:summary", default="",
                                                   namespaces=ns) or "").split()),
            "datum": (eintrag.findtext("a:published", default="",
                                       namespaces=ns) or "")[:10],
            "kategorie": kategorie,
        })
    return aus


def epmc_treffer() -> list:
    daten = json.loads(lade(EPMC, {
        "query": 'TITLE:"meta-analysis" AND OPEN_ACCESS:Y AND '
                 'PUB_TYPE:"Meta-Analysis"',
        "format": "json", "pageSize": 100, "resultType": "core",
    }, "epmc_meta.json"))
    aus = []
    for satz in (daten.get("resultList") or {}).get("result") or []:
        aus.append({
            "quelle": "europepmc",
            "id": satz.get("pmcid") or satz.get("pmid") or satz.get("id", ""),
            "titel": satz.get("title", ""),
            "abstract": satz.get("abstractText", "") or "",
            "datum": str(satz.get("pubYear", "")),
            "kategorie": "europepmc",
            "doi": satz.get("doi", ""),
        })
    return aus


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--nur-epmc", action="store_true")
    parser.add_argument("--anzahl", type=int, default=100)
    parser.add_argument("--sortierung", default="relevance")
    parser.add_argument("--marke", default="")
    args = parser.parse_args()
    os.makedirs(ROH, exist_ok=True)

    roh = []
    if not args.nur_epmc:
        for kategorie in KATEGORIEN:
            try:
                roh += arxiv_treffer(kategorie, args.anzahl,
                                     args.sortierung)
                print("arXiv %-7s %d Treffer" % (kategorie, len(roh)))
            except Exception as fehler:                   # noqa: BLE001
                print("arXiv %-7s Fehler: %s" % (kategorie, fehler))
    try:
        roh += epmc_treffer()
        print("Europe PMC %d Treffer" % len(roh))
    except Exception as fehler:                           # noqa: BLE001
        print("Europe PMC Fehler: %s" % fehler)

    gesehen, kandidaten, verworfen = set(), [], []
    for satz in roh:
        schluessel = (satz["titel"].lower()[:80], satz["quelle"])
        if schluessel in gesehen:
            continue
        gesehen.add(schluessel)
        k = k_aus_text(satz["abstract"])
        satz["k_abstract"] = k
        if k is None:
            verworfen.append({"id": satz["id"], "titel": satz["titel"][:90],
                              "grund": "keine Studienzahl im Abstract"})
        elif not 4 <= k <= 12:
            verworfen.append({"id": satz["id"], "titel": satz["titel"][:90],
                              "grund": "k = %d ausserhalb 4..12" % k})
        else:
            kandidaten.append(satz)

    kandidaten.sort(key=lambda s: (s["k_abstract"], s["id"]))
    marke = ("_" + args.marke) if args.marke else ""
    with open(os.path.join(ZIEL, "kandidaten%s.json" % marke), "w",
              encoding="utf-8") as datei:
        json.dump({"rohtreffer": len(roh), "kandidaten": kandidaten,
                   "verworfen": verworfen}, datei, ensure_ascii=False, indent=1)

    zeilen = [
        "# Kandidaten mit k = 4..12 (Phase 1a)",
        "",
        "Quelle: arXiv-API (sieben Kategorien) und Europe PMC (nur",
        "OPEN_ACCESS:Y). Die Studienzahl stammt aus dem Abstract, nicht aus dem",
        "Volltext; sie ist eine Vorauswahl, kein Nachweis.",
        "",
        "| Quelle | ID | k | Titel |",
        "|---|---|---:|---|",
    ]
    for satz in kandidaten:
        zeilen.append("| %s | `%s` | %d | %s |"
                      % (satz["quelle"], satz["id"], satz["k_abstract"],
                         satz["titel"][:88].replace("|", "/")))
    zeilen += ["", "Verworfen: %d Treffer (Grund in `kandidaten.json`)."
               % len(verworfen), ""]
    with open(os.path.join(ZIEL, "kandidaten%s.md" % marke), "w",
              encoding="utf-8") as datei:
        datei.write("\n".join(zeilen))
    print("Rohtreffer %d, Kandidaten %d, verworfen %d"
          % (len(roh), len(kandidaten), len(verworfen)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
