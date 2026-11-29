#!/usr/bin/env python3
"""Prueft je Primaerstudie, ob eine offene Kopie existiert.

Zwei Wege:
  * kind=arxiv  -> arXiv-API (id_list), Eintrag muss existieren
  * kind=titel  -> OpenAlex title.search, is_oa + best_oa_location

Ergebnis: JSON + Markdown-Tabelle. Reine Leseabfragen, keine Downloads.
"""

from __future__ import annotations

import argparse
import json
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

MAIL = "research@freebuff.ai"
UA = {"User-Agent": "meta-screening/1.0 (mailto:%s)" % MAIL}
NS = {"a": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}


def hole(url: str) -> bytes:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def arxiv_ids(ids: list[str]) -> dict:
    if not ids:
        return {}
    url = "https://export.arxiv.org/api/query?id_list=%s&max_results=%d" % (
        ",".join(ids), len(ids))
    root = ET.fromstring(hole(url).decode("utf-8", "replace"))
    out = {}
    for e in root.findall("a:entry", NS):
        aid = (e.findtext("a:id", default="", namespaces=NS) or "").rsplit("/abs/", 1)[-1]
        titel = " ".join((e.findtext("a:title", default="", namespaces=NS) or "").split())
        out[aid.split("v")[0]] = {"titel": titel, "id": aid}
    return out


def openalex_titel(titel: str) -> dict:
    q = urllib.parse.quote(titel)
    url = ("https://api.openalex.org/works?filter=title.search:%s&per-page=3&mailto=%s"
           % (q, MAIL))
    daten = json.loads(hole(url).decode("utf-8", "replace"))
    treffer = daten.get("results", [])
    if not treffer:
        return {"gefunden": False}
    # bester Treffer: hoechste Titelaehnlichkeit (einfacher Token-Overlap)
    def score(w):
        wt = set((w.get("display_name") or "").lower().split())
        st = set(titel.lower().split())
        return len(wt & st) / max(1, len(st))
    treffer.sort(key=score, reverse=True)
    w = treffer[0]
    oa = w.get("open_access", {}) or {}
    best = w.get("best_oa_location") or {}
    return {
        "gefunden": True,
        "titel_openalex": w.get("display_name"),
        "ueberlappung": round(score(w), 2),
        "jahr": w.get("publication_year"),
        "doi": w.get("doi"),
        "is_oa": oa.get("is_oa"),
        "oa_status": oa.get("oa_status"),
        "venue": ((w.get("primary_location") or {}).get("source") or {}).get("display_name"),
        "best_oa_url": best.get("pdf_url") or best.get("landing_page_url"),
        "best_oa_host": ((best.get("source") or {}) or {}).get("display_name") or best.get("host_type"),
        "n_locations": len(w.get("locations") or []),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--studien", required=True, help="JSON mit Studienliste")
    ap.add_argument("--aus", required=True, help="Zielpfad JSON")
    args = ap.parse_args()

    studien = json.loads(Path(args.studien).read_text(encoding="utf-8"))
    ids = [s["wert"] for s in studien if s["kind"] == "arxiv"]
    arx = arxiv_ids(ids)
    time.sleep(1)

    ergebnis = []
    for s in studien:
        eintrag = {"label": s["label"], "kind": s["kind"], "wert": s["wert"]}
        if s["kind"] == "arxiv":
            key = s["wert"].split("v")[0]
            treffer = arx.get(key)
            eintrag["arxiv_gefunden"] = bool(treffer)
            eintrag["titel_arxiv"] = (treffer or {}).get("titel")
            eintrag["is_oa"] = True if treffer else None
            eintrag["best_oa_url"] = "https://arxiv.org/abs/" + s["wert"] if treffer else None
            eintrag["best_oa_host"] = "arXiv" if treffer else None
        else:
            try:
                eintrag.update(openalex_titel(s["wert"]))
            except Exception as exc:
                eintrag["fehler"] = repr(exc)
            time.sleep(0.7)
        ergebnis.append(eintrag)
        print("%-52s OA=%s %s" % (s["label"][:52], eintrag.get("is_oa"),
                                  (eintrag.get("best_oa_host") or eintrag.get("venue") or "")[:40]))

    Path(args.aus).parent.mkdir(parents=True, exist_ok=True)
    Path(args.aus).write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2),
                              encoding="utf-8")
    n = len(ergebnis)
    oa = sum(1 for e in ergebnis if e.get("is_oa") is True)
    print("\nOA belegt: %d/%d" % (oa, n))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
