"""Phase 1d: Zugang der Primaerstudien von 2605.04779 (09.12.2026).

Read-only, keine Modellaufrufe. Aus Tabelle 1 (Produktivitaet) und Tabelle 2
(Lernen) des Kandidaten wird je Studie gesucht, ob eine arXiv-Fassung
existiert. Die Verlagswege (ACM, SSRN) werden nicht als offen gezaehlt, weil
unser Fetcher sie nicht abdeckt.

Ergebnis: `zugang_2605.json` und `zugang_2605.md`.
"""

from __future__ import annotations

import json
import os
import sys
import time
import xml.etree.ElementTree as ET

import requests

ZIEL = os.path.join("data", "meta_nachbau", "kandidaten_20261209")
ROH = os.path.join(ZIEL, "rohdaten")
NS = {"a": "http://www.w3.org/2005/Atom"}
UA = {"User-Agent": "meta-nachbau-kandidaten/1.0 (research; local)"}

# Tabelle 1 (Produktivitaet): gedruckte Autoren + Vermerk "Peer-Reviewed".
PRODUKTIV = [
    ("Yeverechyahu 2024", "The impact of large language models on open-source "
                          "innovation evidence from GitHub Copilot", "preprint"),
    ("Weber 2024", "Significant productivity gains through programming with "
                   "large language models", "peer-reviewed"),
    ("Paradis 2024", "How much does AI impact development speed an "
                     "enterprise-based randomized controlled trial", "preprint"),
    ("Kazemitabaar 2023", "Studying the effect of AI code generators on "
                          "supporting novice learners in introductory "
                          "programming", "peer-reviewed"),
    ("Nam 2024", "Using an LLM to help with code understanding", "peer-reviewed"),
    ("Xu 2025", "AI-assisted programming may decrease the productivity of "
                "experienced developers by increasing maintenance burden",
     "preprint"),
    ("Becker 2025", "Measuring the impact of early-2025 AI on experienced "
                    "open-source developer productivity", "preprint"),
    ("Shihab 2025", "The effects of GitHub copilot on computing students "
                    "programming effectiveness efficiency and processes in "
                    "brownfield coding tasks", "peer-reviewed"),
    ("Piscitelli 2024", "Influence of large language models on programming "
                        "assignments a user study", "peer-reviewed"),
    ("Cui 2024", "The effects of generative AI on high skilled work evidence "
                 "from three field experiments with software developers",
     "preprint"),
]

# Tabelle 2 (Lernen).
LERNEN = [
    ("Kosar 2024", "Computer science education in ChatGPT era an experimental "
                   "study", "peer-reviewed"),
    ("Choi & Kim", "The impact of a large language model-based programming "
                   "learning approach", "peer-reviewed"),
    ("Sun 2024", "Would ChatGPT-facilitated programming mode improve "
                 "programming learning", "peer-reviewed"),
    ("Abdulla 2024", "Using ChatGPT in teaching computer programming", "?"),
    ("Johnson 2024", "Using ChatGPT with novice Arduino programmers", "?"),
    ("Yang 2024", "The effectiveness of ChatGPT in assisting high school "
                  "students", "peer-reviewed"),
    ("Suh 2025", "Programming education with ChatGPT outcomes for beginners "
                 "and advanced learners", "peer-reviewed"),
    ("Kazemitabaar 2023L", "Studying the effect of AI code generators on "
                           "supporting novice learners in introductory "
                           "programming", "peer-reviewed"),
    ("Fan 2024", "The impact of AI-assisted pair programming on student "
                 "learning", "?"),
    ("Tang 2024", "Enhancing programming performance learning", "?"),
]


def arxiv_titel(titel: str) -> list:
    pfad = os.path.join(ROH, "arxiv_titel_%s.json"
                        % "".join(c if c.isalnum() else "_" for c in titel)[:40])
    if os.path.exists(pfad):
        return json.load(open(pfad, encoding="utf-8"))
    text = requests.get("https://export.arxiv.org/api/query", params={
        "search_query": 'ti:"%s"' % titel[:180],
        "max_results": 3,
    }, headers=UA, timeout=60).text
    time.sleep(3.0)
    treffer = []
    try:
        for eintrag in ET.fromstring(text).findall("a:entry", NS):
            treffer.append({
                "id": (eintrag.findtext("a:id", default="", namespaces=NS)
                       or "").rsplit("/", 1)[-1],
                "titel": " ".join((eintrag.findtext("a:title", default="",
                                                    namespaces=NS) or "").split()),
            })
    except ET.ParseError:
        pass
    with open(pfad, "w", encoding="utf-8") as datei:
        json.dump(treffer, datei, ensure_ascii=False, indent=1)
    return treffer


def main() -> int:
    os.makedirs(ROH, exist_ok=True)
    aus = {"produktivitaet": [], "lernen": []}
    for gruppe, liste in aus.items():
        quelle = PRODUKTIV if gruppe == "produktivitaet" else LERNEN
        for name, titel, peer in quelle:
            treffer = arxiv_titel(titel)
            aus[gruppe].append({"studie": name, "peer": peer,
                                "arxiv": [t["id"] for t in treffer[:1]],
                                "titel": treffer[0]["titel"][:80] if treffer else ""})
            print("%-22s arXiv: %s" % (name, aus[gruppe][-1]["arxiv"] or "-"))
    with open(os.path.join(ZIEL, "zugang_2605.json"), "w", encoding="utf-8") as datei:
        json.dump(aus, datei, ensure_ascii=False, indent=1)
    zeilen = ["# Primaerzugang von 2605.04779 (Phase 1d)", "",
              "| Gruppe | Studie | Peer-Review | arXiv-Fassung |",
              "|---|---|---|---|"]
    for gruppe, liste in aus.items():
        for satz in liste:
            zeilen.append("| %s | %s | %s | %s |"
                          % (gruppe, satz["studie"], satz["peer"],
                             ", ".join(satz["arxiv"]) or "-"))
    with open(os.path.join(ZIEL, "zugang_2605.md"), "w", encoding="utf-8") as datei:
        datei.write("\n".join(zeilen))
    print("geschrieben: zugang_2605.json / .md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
