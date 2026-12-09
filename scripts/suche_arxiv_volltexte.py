"""Phase 1c: arXiv-Kandidaten im Volltext pruefen (09.12.2026).

Nur arXiv-Primaerstudien sind erlaubt, deshalb muss der Zugang nicht gemessen
werden - er ist von Bauart wegen 100 %. Was gemessen werden muss, ist die
Eignung: Studienzahl im Fenster, gepoolter Wert mit Intervall, Heterogenitaet,
und ob die Primaerstudien selbst arXiv-Papiere sind.

Read-only Netznutzung (arXiv-PDF), keine Modellaufrufe. PDFs und Text liegen
unter `rohdaten/` (gitignored). Ergebnis: `arxiv_volltexte.json` und `.md`.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

import requests

ZIEL = os.path.join("data", "meta_nachbau", "kandidaten_20261209")
ROH = os.path.join(ZIEL, "rohdaten")
TXT = os.path.join(ROH, "text")
UA = {"User-Agent": "meta-nachbau-kandidaten/1.0 (research; local)"}
NS = {"a": "http://www.w3.org/2005/Atom"}

_META = re.compile(r"meta-?\s?analy|systematic review", re.I)
_K_TEXT = re.compile(r"\b(\d{1,3})\s+(?:primary\s+)?(?:studies|papers|"
                     r"articles|publications|works|estimates)\b", re.I)
_I2 = re.compile(r"\bI\s?[²2]\s*[=:]", re.I)
_TAU = re.compile(r"(?:tau\s?[²2]|τ\s?[²2]|τ2)\s*[=:]", re.I)
_CI = re.compile(r"95\s?%\s*(?:CI|confidence interval)|confidence interval", re.I)


def atom_dateien() -> list:
    return [os.path.join(ROH, n) for n in sorted(os.listdir(ROH))
            if n.startswith("arxiv_") and n.endswith(".xml")]


def eintraege() -> list:
    aus, gesehen = [], set()
    for pfad in atom_dateien():
        try:
            baum = ET.parse(pfad)
        except ET.ParseError:
            continue
        for eintrag in baum.getroot().findall("a:entry", NS):
            kennung = (eintrag.findtext("a:id", default="", namespaces=NS)
                       or "").rsplit("/", 1)[-1]
            if not kennung or kennung in gesehen:
                continue
            abstract = " ".join((eintrag.findtext("a:summary", default="",
                                                  namespaces=NS) or "").split())
            if not _META.search(abstract):
                continue
            gesehen.add(kennung)
            aus.append({
                "id": kennung,
                "titel": " ".join((eintrag.findtext("a:title", default="",
                                                    namespaces=NS) or "").split()),
                "abstract": abstract,
                "datum": (eintrag.findtext("a:published", default="",
                                           namespaces=NS) or "")[:10],
            })
    return aus


def pdf_text(kennung: str) -> str:
    os.makedirs(TXT, exist_ok=True)
    ziel_txt = os.path.join(TXT, kennung.replace("/", "_") + ".txt")
    if os.path.exists(ziel_txt):
        return open(ziel_txt, encoding="utf-8", errors="replace").read()
    pdf = os.path.join(ROH, "pdf", kennung.replace("/", "_") + ".pdf")
    os.makedirs(os.path.dirname(pdf), exist_ok=True)
    if not os.path.exists(pdf):
        try:
            antwort = requests.get("https://arxiv.org/pdf/%s" % kennung,
                                   headers=UA, timeout=90)
            if antwort.status_code != 200 or not antwort.content:
                return ""
            with open(pdf, "wb") as datei:
                datei.write(antwort.content)
            time.sleep(1.5)
        except requests.RequestException:
            return ""
    try:
        roh = subprocess.run(["pdftotext", "-layout", pdf, "-"],
                             capture_output=True, timeout=120)
    except (OSError, subprocess.SubprocessError):
        return ""
    text = roh.stdout.decode("utf-8", errors="replace")
    with open(ziel_txt, "w", encoding="utf-8") as datei:
        datei.write(text)
    return text


def kandidat(text: str) -> dict:
    """Was der Volltext ueber die Eignung sagt - ohne zu raten."""
    zahlen = [int(m.group(1)) for m in _K_TEXT.finditer(text)]
    klein = sorted({z for z in zahlen if 2 <= z <= 60})
    arxiv_refs = len(re.findall(r"arXiv:\s?\d{4}\.\d{4,5}", text))
    return {
        "k_klein": klein[:6],
        "arxiv_refs": arxiv_refs,
        "hat_i2": bool(_I2.search(text)),
        "hat_tau": bool(_TAU.search(text)),
        "hat_ci": bool(_CI.search(text)),
        "hat_re": bool(re.search(r"random[- ]effects|REML|DerSimonian",
                                 text, re.I)),
        "zeichen": len(text),
    }


def main() -> int:
    nur = sys.argv[1] if len(sys.argv) > 1 else ""
    kandidaten = eintraege()
    print("arXiv-Treffer mit Meta-Charakter: %d" % len(kandidaten))
    aus = []
    for satz in kandidaten:
        if nur and satz["id"] != nur:
            continue
        text = pdf_text(satz["id"])
        if len(text) < 8000:
            aus.append({**satz, "grund": "kein lesbarer Textlayer (%d)" % len(text)})
            continue
        befund = kandidat(text)
        aus.append({**satz, **befund})
    with open(os.path.join(ZIEL, "arxiv_volltexte.json"), "w",
              encoding="utf-8") as datei:
        json.dump(aus, datei, ensure_ascii=False, indent=1)

    zeilen = ["# arXiv-Meta-Analysen im Volltext (Phase 1c)", "",
              "| ID | k-Kandidaten | arXiv-Refs | I2 | tau2 | KI | RE | Zeichen | Titel |",
              "|---|---|---:|---|---|---|---|---:|---|"]
    for satz in sorted(aus, key=lambda s: (s.get("grund", ""), s["id"])):
        if satz.get("grund"):
            zeilen.append("| `%s` | - | - | - | - | - | - | - | %s |"
                          % (satz["id"], satz["titel"][:60]))
            continue
        zeilen.append("| `%s` | %s | %d | %s | %s | %s | %s | %d | %s |"
                      % (satz["id"], ",".join(map(str, satz["k_klein"])) or "-",
                         satz["arxiv_refs"], "ja" if satz["hat_i2"] else "-",
                         "ja" if satz["hat_tau"] else "-",
                         "ja" if satz["hat_ci"] else "-",
                         "ja" if satz["hat_re"] else "-",
                         satz["zeichen"], satz["titel"][:60]))
    with open(os.path.join(ZIEL, "arxiv_volltexte.md"), "w",
              encoding="utf-8") as datei:
        datei.write("\n".join(zeilen))
    print("geschrieben: arxiv_volltexte.json / .md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
