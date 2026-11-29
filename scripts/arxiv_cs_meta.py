#!/usr/bin/env python3
"""Kandidatensuche: Meta-Analysen der Informatik auf arXiv.

Stufe A (dieses Skript, Modus --entdecken): arXiv-API abfragen, Dubletten
zusammenfuehren, Treffer mit Bezug zu Informatik behalten und die
Rohmetadaten ablegen. Es werden in dieser Stufe KEINE Volltexte geladen.

Stufe B (Modus --pruefen): wird separat ergaenzt, sobald die Kandidatenliste
steht.

Aufruf:
    PYTHONIOENCODING=utf-8 python scripts/arxiv_cs_meta.py --entdecken
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

NS = {
    "a": "http://www.w3.org/2005/Atom",
    "arxiv": "http://arxiv.org/schemas/atom",
}
API = "https://export.arxiv.org/api/query"
OUTDIR = Path("data/meta_nachbau/arxiv_cs_meta")

# Informatik-Kategorien, in denen systematische Uebersichten realistisch sind.
CS_CATS = [
    "cs.AI", "cs.CL", "cs.CV", "cs.CY", "cs.DB", "cs.DL", "cs.GL", "cs.HC",
    "cs.IR", "cs.LG", "cs.NE", "cs.RO", "cs.SE", "cs.SI",
]

CAT_OR = " OR ".join("cat:" + c for c in CS_CATS)

QUERIES = [
    # 1) Meta-Analyse im Abstract, eingeschraenkt auf Informatik-Kategorien.
    ("cs_abs_meta", 'abs:"meta-analysis" AND (%s)' % CAT_OR),
    # 2) Meta-Analyse im Titel (haeufig bei Uebersichtsarbeiten).
    ("cs_ti_meta", 'ti:"meta-analysis" AND (%s)' % CAT_OR),
    # 3) systematische Uebersicht mit Meta-Analyse, breiter formuliert.
    ("cs_abs_sysrev", 'abs:"systematic review" AND abs:"meta-analysis" AND (%s)' % CAT_OR),
    # 4) statistisches Lernen: Meta-Analysen von Modellvergleichen.
    ("statml_abs_meta", 'abs:"meta-analysis" AND cat:stat.ML'),
    # 5) offene Volltextsuche ohne Kategoriefilter; clientseitig auf cs filtern.
    ("all_meta_broad", 'all:"meta-analysis" AND all:"included studies"'),
]

# Treffer, die zwar "meta-analysis" nennen, aber keine Uebersicht sind.
AUS_MUSTER = [
    r"meta-?learn", r"meta-?reinforcement", r"meta-?analytic",
]


def hole(query: str, max_results: int, start: int = 0) -> str:
    params = {
        "search_query": query,
        "start": str(start),
        "max_results": str(max_results),
        "sortBy": "relevance",
    }
    url = API + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "meta-screening/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read().decode("utf-8", "replace")


def parse(xml: str) -> list[dict]:
    root = ET.fromstring(xml)
    treffer = []
    for entry in root.findall("a:entry", NS):
        def text(tag: str) -> str:
            el = entry.find(tag, NS)
            return " ".join(el.text.split()) if el is not None and el.text else ""

        raw_id = text("a:id")
        m = re.search(r"arxiv\.org/abs/(.+)$", raw_id)
        aid = m.group(1) if m else raw_id
        prim = entry.find("arxiv:primary_category", NS)
        cats = [c.get("term", "") for c in entry.findall("a:category", NS)]
        treffer.append({
            "arxiv_id": aid,
            "titel": text("a:title"),
            "abstract": text("a:summary"),
            "veroeffentlicht": text("a:published")[:10],
            "aktualisiert": text("a:updated")[:10],
            "primary_category": prim.get("term", "") if prim is not None else "",
            "kategorien": cats,
            "kommentar": text("arxiv:comment"),
            "journal_ref": text("arxiv:journal_ref"),
            "doi": text("arxiv:doi"),
            "autoren": [a.findtext("a:name", default="", namespaces=NS)
                        for a in entry.findall("a:author", NS)],
        })
    return treffer


def cs_bezug(t: dict) -> bool:
    if (t["primary_category"] or "").startswith("cs."):
        return True
    return any(c.startswith("cs.") for c in t["kategorien"])


def ist_uebersicht(t: dict) -> bool:
    blob = (t["titel"] + " " + t["abstract"]).lower()
    if "meta-analysis" not in blob and "meta analysis" not in blob:
        return False
    # reine Meta-Learning-Papiere ausschliessen, solange sie keine Uebersicht sind
    if re.search(AUS_MUSTER[0], blob) and "included studies" not in blob:
        return False
    return True


ZAHLWORT = {
    "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
    "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
    "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16,
    "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20,
    "thirty": 30, "forty": 40, "fifty": 50, "hundred": 100,
}

# Arbeiten ueber Meta-Analysen (Werkzeuge/Benchmarks), nicht Meta-Analysen
# mit eigenem Studienpool.
WERKZEUG_MUSTER = [
    r"agentic", r"automated meta-analysis", r"automate", r"llm agent",
    r"benchmark for llms", r"pipeline for", r"tool for", r"framework for automated",
]

ZAHL_RE = [
    re.compile(r"\b(?:k|K)\s*=\s*(\d{1,3})\b"),
    re.compile(r"\b(\d{1,3})\s+(?:primary\s+)?(?:studies|papers|articles|publications|effect sizes|experiments)\b", re.I),
    re.compile(r"\b(two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty)\s+(?:primary\s+)?(?:studies|papers|articles|publications)\b", re.I),
]


def k_schaetzung(text: str) -> list[int]:
    """Alle im Text genannten Studienzahlen (nur zur Vorauswahl, nicht Beweis)."""
    werte = []
    for rx in ZAHL_RE[:2]:
        for m in rx.finditer(text):
            werte.append(int(m.group(1)))
    for m in ZAHL_RE[2].finditer(text):
        werte.append(ZAHLWORT.get(m.group(1).lower(), 0))
    return [w for w in werte if w > 0]


def shortlist() -> int:
    pfad = OUTDIR / "kandidaten.json"
    daten = json.loads(pfad.read_text(encoding="utf-8"))
    zeilen = []
    for t in daten:
        blob = t["titel"] + " " + t["abstract"]
        ks = k_schaetzung(blob)
        if not ks:
            continue
        werkzeug = any(re.search(p, blob, re.I) for p in WERKZEUG_MUSTER)
        # Thema Informatik? (Kategorien sind es ohnehin)
        zeilen.append({
            "arxiv_id": t["arxiv_id"],
            "titel": t["titel"],
            "jahr": t["veroeffentlicht"],
            "primary_category": t["primary_category"],
            "k_abstract": sorted(set(ks)),
            "verdacht_werkzeug": werkzeug,
            "doi": t["doi"],
            "journal_ref": t["journal_ref"],
        })
    zeilen.sort(key=lambda z: (z["verdacht_werkzeug"], z["jahr"]), reverse=False)
    (OUTDIR / "shortlist.json").write_text(
        json.dumps(zeilen, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Shortlist (k im Abstract genannt): %d von %d" % (len(zeilen), len(daten)))
    for z in zeilen:
        print("%s %s k=%s%s  %s" % (
            z["arxiv_id"], z["jahr"], z["k_abstract"],
            "  [WERKZEUG]" if z["verdacht_werkzeug"] else "",
            z["titel"][:95]))
    return 0


VOLL = OUTDIR / "volltexte"


def laden(ids: list[str]) -> int:
    """PDF von arxiv.org holen (Policy: arXiv-PDF ausdruecklich offen) und
    mit pdftotext in Klartext wandeln. Bestehende Dateien bleiben unberuehrt."""
    import hashlib
    import subprocess

    VOLL.mkdir(parents=True, exist_ok=True)
    protokoll = []
    for aid in ids:
        pdf = VOLL / (aid + ".pdf")
        txt = VOLL / (aid + ".txt")
        eintrag = {"arxiv_id": aid}
        if not pdf.exists():
            url = "https://arxiv.org/pdf/" + aid
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "meta-screening/1.0"})
                with urllib.request.urlopen(req, timeout=120) as resp:
                    daten = resp.read()
            except Exception as exc:
                eintrag["fehler"] = repr(exc)
                protokoll.append(eintrag)
                print("%-16s FEHLER %r" % (aid, exc))
                time.sleep(3)
                continue
            if not daten.startswith(b"%PDF"):
                eintrag["fehler"] = "kein PDF (%d B)" % len(daten)
                protokoll.append(eintrag)
                print("%-16s kein PDF (%d B)" % (aid, len(daten)))
                time.sleep(3)
                continue
            pdf.write_bytes(daten)
            eintrag["geladen"] = True
            time.sleep(2)
        eintrag["bytes"] = pdf.stat().st_size
        eintrag["sha256"] = hashlib.sha256(pdf.read_bytes()).hexdigest()
        if not txt.exists():
            r = subprocess.run(["pdftotext", "-layout", str(pdf), str(txt)],
                               capture_output=True, text=True)
            if r.returncode != 0:
                eintrag["pdftotext_fehler"] = (r.stderr or "")[:200]
        eintrag["text_bytes"] = txt.stat().st_size if txt.exists() else 0
        protokoll.append(eintrag)
        print("%-16s %8d B  text=%7d B" % (aid, eintrag["bytes"], eintrag["text_bytes"]))

    (OUTDIR / "downloads.json").write_text(
        json.dumps(protokoll, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


ARXIV_ID_RE = re.compile(r"\b(\d{4}\.\d{4,5})(?:v\d+)?\b")
DOI_RE = re.compile(r"\b10\.\d{4,9}/[^\s,;\]\)\}\"<>]+")


def pruefen(ids: list[str]) -> int:
    """Studienkandidaten aus dem Volltext ziehen und Kennzahlen berichten.

    Es wird bewusst nur gezaehlt und gelistet; die OA-Bewertung erfolgt im
    naechsten Schritt gegen arXiv/OpenAlex.
    """
    bericht = {}
    for aid in ids:
        txt = VOLL / (aid + ".txt")
        if not txt.exists():
            bericht[aid] = {"fehler": "kein Text"}
            continue
        text = txt.read_text(encoding="utf-8", errors="replace")
        flach = " ".join(text.split())
        arxiv_ids = sorted(set(ARXIV_ID_RE.findall(text)))
        dois = sorted(set(d.rstrip(".,") for d in DOI_RE.findall(text)))
        # Abschnitt mit den eingeschlossenen Studien suchen
        schnipsel = []
        for muster in [r"included stud", r"studies included", r"Table 1", r"characteristics of"]:
            for m in re.finditer(muster, flach, re.I):
                schnipsel.append(flach[max(0, m.start() - 120): m.start() + 400])
                if len(schnipsel) >= 3:
                    break
            if len(schnipsel) >= 3:
                break
        bericht[aid] = {
            "text_bytes": len(text),
            "n_arxiv_ids": len(arxiv_ids),
            "arxiv_ids": arxiv_ids[:60],
            "n_dois": len(dois),
            "dois": dois[:60],
            "ausschnitte": schnipsel[:2],
        }
        print("%-16s arxiv_ids=%3d dois=%3d" % (aid, len(arxiv_ids), len(dois)))

    (OUTDIR / "pruefung.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--entdecken", action="store_true")
    ap.add_argument("--shortlist", action="store_true")
    ap.add_argument("--laden", nargs="+")
    ap.add_argument("--pruefen", nargs="+")
    ap.add_argument("--max", type=int, default=250, help="Treffer je Abfrage")
    args = ap.parse_args()
    if args.laden:
        return laden(args.laden)
    if args.pruefen:
        return pruefen(args.pruefen)
    if args.shortlist:
        return shortlist()
    if not args.entdecken:
        ap.print_help()
        return 2

    OUTDIR.mkdir(parents=True, exist_ok=True)
    gesamt: dict[str, dict] = {}
    protokoll = []

    for name, query in QUERIES:
        try:
            xml = hole(query, args.max)
        except Exception as exc:  # Netzfehler sichtbar machen, nicht verschweigen
            protokoll.append({"abfrage": name, "query": query, "fehler": repr(exc)})
            time.sleep(4)
            continue
        treffer = parse(xml)
        neu = 0
        for t in treffer:
            if not cs_bezug(t):
                continue
            if t["arxiv_id"] in gesamt:
                gesamt[t["arxiv_id"]]["abfragen"].append(name)
                continue
            if not ist_uebersicht(t):
                continue
            t["abfragen"] = [name]
            gesamt[t["arxiv_id"]] = t
            neu += 1
        protokoll.append({
            "abfrage": name,
            "query": query,
            "rohtreffer": len(treffer),
            "neu_cs_uebersicht": neu,
        })
        print("%-16s roh=%3d neu=%3d gesamt=%3d" % (name, len(treffer), neu, len(gesamt)))
        time.sleep(4)

    kandidaten = sorted(gesamt.values(), key=lambda t: t["veroeffentlicht"], reverse=True)
    (OUTDIR / "kandidaten.json").write_text(
        json.dumps(kandidaten, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUTDIR / "discovery.json").write_text(
        json.dumps({"abfragen": protokoll, "n_kandidaten": len(kandidaten)},
                   ensure_ascii=False, indent=2), encoding="utf-8")

    print("\nKandidaten: %d -> %s" % (len(kandidaten), OUTDIR / "kandidaten.json"))
    for t in kandidaten[:60]:
        print("  %-18s %s  %s" % (t["arxiv_id"], t["veroeffentlicht"],
                                  t["titel"][:88]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
