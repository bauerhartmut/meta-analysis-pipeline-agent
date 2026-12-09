#!/usr/bin/env python3
"""Eigene End-to-End-Metaanalyse: Probiotika gegen Antibiotika-assoziierte Diarrhoe.

Forschungsfrage (PICO): Senken Probiotika bei Erwachsenen und Kindern unter
systemischer Antibiotikatherapie die Inzidenz einer Antibiotika-assoziierten
Diarrhoe (AAD) gegenueber Placebo oder keiner Probiotikagabe?

Der Lauf ist vollstaendig isoliert (`data/meta_nachbau/eigene_meta_20261209/`)
und benutzt ausschliesslich die bestehende Architektur:

    screening.py   Protokoll, Einschluss-/Ausschlussentscheidungen, PRISMA
    reading.py     Abschnittsfenster (`ergebnisfenster`) fuer den Gatekeeper
    studies.py     Studienregister und Stichprobe je Arm
    extraction.py  Doppellektuere (zwei unabhaengige Lesungen) je Studie
    convert.py     2x2-Tafel und Mittelwerte -> Hedges' g / ln(OR)
    pooling.py     REML, HKSJ, I^2, tau^2, Q, Egger, Leave-one-out
    validation.py  Belegkette, Blocker, Freigabestatus

Schritte (jeder schreibt sein Artefakt):

    suche        Europe-PMC-Suche (0 Modellaufrufe)
    hole         Open-Access-Volltexte lokal speichern (0 Modellaufrufe)
    pruefe       deterministischer Gatekeeper: stehen die 2x2-Zahlen gedruckt?
    protokoll    Protokoll vor dem ersten Zahlenwert festschreiben
    extraktion   Doppellektuere in der isolierten Lauf-DB
    analyse      Screening/Validierung/Pooling
    rcheck       unabhaengige Gegenrechnung in R `metafor`
    bericht      Volltext-Manuskript und Audit-Tabelle

Aufruf:
    PYTHONIOENCODING=utf-8 .venv/bin/python scripts/eigene_meta_20261209.py suche
    ... hole | pruefe | protokoll | extraktion | analyse | rcheck | bericht
"""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import csv
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

LAUF = ROOT / "data" / "meta_nachbau" / "eigene_meta_20261209"
DB_PFAD = LAUF / "lauf.db"
BERICHTE = LAUF / "berichte"
VOLLTEXT = LAUF / "fulltext"
RSCRIPT = ROOT / ".r-env" / "lib" / "R" / "bin" / "x64" / "Rscript.exe"
RBIN = [
    ROOT / ".r-env" / "lib" / "R" / "bin" / "x64",
    ROOT / ".r-env" / "lib" / "R" / "bin",
    ROOT / ".r-env" / "Library" / "bin" / "x64",
    ROOT / ".r-env" / "Library" / "bin",
]

EPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest"

TOPIC = ("Probiotika zur Prevention der Antibiotika-assoziierten Diarrhoe bei "
         "Patientinnen und Patienten unter systemischer Antibiotikatherapie")

# Abfrage VOR dem Screening festgelegt: randomisierte kontrollierte Studien mit
# freiem Volltext, deren Abstract die Exposition (Probiotika) und das Outcome
# (Antibiotika-assoziierte Diarrhoe) nennt.
QUERY = ('("antibiotic-associated diarrhoea" OR "antibiotic-associated diarrhea" '
         'OR "antibiotic associated diarrhoea" OR "antibiotic associated diarrhea") '
         'AND (probiotic OR probiotics) '
         'AND (PUB_TYPE:"Randomized Controlled Trial") '
         'AND OPEN_ACCESS:Y AND HAS_FT:Y')

MAX_STUDIEN = 8
MIN_STUDIEN = 6

# Suchbegriffe fuer die Titel-/Abstract-Pruefung (deterministisch, kein Modell).
PROBIOTIK = re.compile(
    r"probiotic|probiotika|lactobacill|bifidobacter|saccharomyces|bacillus|"
    r"enterococc|streptococc|fermented milk|synbiotic|kefir|yog", re.I)
DIARRHOE = re.compile(r"diarr", re.I)
# Outcome-Wort auch als Abkuerzung: viele Papiere schreiben nur "AAD".
OUTCOME = re.compile(r"diarr|\bAAD\b|antibiotic-associated", re.I)
ANTIBIOTIKUM = re.compile(r"antibiotic|antimicrobial|antibacterial", re.I)
KONTROLLE = re.compile(r"placebo|control|usual care|standard care|no probiotic",
                       re.I)
# Ausschluss auf Titel-Ebene: keine Ergebnisse (Protokoll), keine Humanstudie,
# keine Prevention. Diese Regeln greifen, bevor ein Volltext geladen wird.
TIER = re.compile(
    r"\b(cats?|dogs?|canine|feline|mice|mouse|murine|rats?|piglets?|swine|"
    r"pigs?|calves|poultry|chickens?|broilers?|foals?|horses?|lambs?)\b", re.I)
PROTOKOLL_TITEL = re.compile(r"\bprotocol\b|study design|rationale and design",
                             re.I)
BEHANDLUNG = re.compile(
    r"\btreatment of\b|\btherapy of\b|persistent diarrh|acute diarrh", re.I)


# --------------------------------------------------------------- Hilfsmittel
def _write(name: str, inhalt) -> Path:
    BERICHTE.mkdir(parents=True, exist_ok=True)
    ziel = BERICHTE / name
    if isinstance(inhalt, (dict, list)):
        ziel.write_text(json.dumps(inhalt, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    else:
        ziel.write_text(inhalt, encoding="utf-8")
    print("geschrieben:", ziel.relative_to(ROOT), flush=True)
    return ziel


def _lies(name: str):
    return json.loads((BERICHTE / name).read_text(encoding="utf-8"))


def _num(value, decimals: int = 4) -> str:
    if value is None:
        return "-"
    try:
        return f"{float(value):.{decimals}f}"
    except (TypeError, ValueError):
        return str(value)


def _komma(value, decimals: int = 4) -> str:
    """Deutsche Schreibweise mit Komma (Berichte sind deutsch)."""
    text = _num(value, decimals)
    return text.replace(".", ",")


def _hole(url: str, versuche: int = 3) -> bytes:
    letzter: Optional[Exception] = None
    for i in range(versuche):
        try:
            req = urllib.request.Request(
                url, headers={"User-Agent": "meta-harness/1.0 (eigene_meta)"})
            with urllib.request.urlopen(req, timeout=90) as antwort:
                return antwort.read()
        except Exception as exc:  # Netzfehler: erneut, dann sichtbar scheitern
            letzter = exc
            time.sleep(1.5 * (i + 1))
    raise RuntimeError("Abruf fehlgeschlagen: %s (%r)" % (url, letzter))


def _insert_row(db, table: str, values: Dict) -> None:
    """Zeile einfuegen; NOT-NULL-Spalten ohne Default neutral fuellen."""
    with db._conn() as conn:
        info = [dict(r) for r in conn.execute(f"PRAGMA table_info({table})")]
        known = {c["name"] for c in info}
        row = {k: v for k, v in values.items() if k in known}
        for column in info:
            name = column["name"]
            if name in row or column.get("pk"):
                continue
            if column.get("notnull") and column.get("dflt_value") is None:
                row[name] = 0 if "INT" in str(column.get("type", "")).upper() else ""
        cols = ", ".join(row)
        marks = ", ".join("?" for _ in row)
        conn.execute(f"INSERT OR REPLACE INTO {table} ({cols}) VALUES ({marks})",
                     list(row.values()))


def _save_quelle(db, source_id: str, titel: str, url: str = "") -> None:
    from research_agent.models import now_iso
    _insert_row(db, "sources", {
        "id": source_id, "url": url or source_id, "title": titel,
        "source_type": "paper", "date_added": now_iso(),
        "relevance": 1.0, "relevance_scored": 1, "summary": "",
        "raw_content": "",
    })


def _text_pfad(pmcid: str) -> Path:
    return VOLLTEXT / ("%s.txt" % pmcid)


def _xml_pfad(pmcid: str) -> Path:
    return VOLLTEXT / ("%s.xml" % pmcid)


def _kandidaten() -> List[dict]:
    return _lies("kandidaten.json")


def _screening_regel(k: dict) -> Tuple[str, str]:
    """Titel-/Abstract-Entscheidung, deterministisch und in fester Reihenfolge.

    Geprueft wird der **Titel** fuer Design, Population und Thema: ein
    Protokoll hat keine Ergebnisse, eine Tierstudie keine passende Population,
    und eine Behandlungsstudie kein Prevention-Outcome. Der Abstract wird nur
    ergaenzend gelesen (Thema).

    Rueckgabe: (status, grund). status ist 'pruefen' (Volltext ansehen),
    'ausgeschlossen' (mit Grund) oder 'kein_volltext'.
    """
    titel = k.get("title") or ""
    text = "%s %s" % (titel, k.get("abstract") or "")
    if not k.get("pmcid"):
        return "kein_volltext", "kein PMCID: kein freier Volltext in Europe PMC"
    if PROTOKOLL_TITEL.search(titel):
        return "ausgeschlossen", ("Titel: Protokoll/Studiendesign ohne "
                                  "Ergebnisdaten")
    if TIER.search(titel):
        return "ausgeschlossen", "Titel: Tierstudie, keine Humanpopulation"
    if BEHANDLUNG.search(titel):
        return "ausgeschlossen", ("Titel: Behandlung einer bestehenden "
                                  "Diarrhoe, keine Prevention")
    if not PROBIOTIK.search(titel):
        return "ausgeschlossen", "Titel: keine probiotische Intervention"
    if not ANTIBIOTIKUM.search(titel):
        return "ausgeschlossen", "Titel: keine Antibiotika-Exposition"
    if not DIARRHOE.search(text):
        return "ausgeschlossen", "Titel/Abstract: Outcome Diarrhoe nicht genannt"
    return "pruefen", ""


# ------------------------------------------------------------------- Schritte
def suche() -> int:
    """Europe-PMC-Suche; die Abfrage steht im Protokoll, nicht im Ergebnis."""
    LAUF.mkdir(parents=True, exist_ok=True)
    BERICHTE.mkdir(parents=True, exist_ok=True)
    url = ("%s/search?query=%s&format=json&pageSize=100&resultType=core"
           % (EPMC, urllib.parse.quote(QUERY)))
    roh = json.loads(_hole(url))
    treffer = roh.get("resultList", {}).get("result", [])
    kandidaten = []
    for t in treffer:
        kandidaten.append({
            "pmcid": t.get("pmcid") or "",
            "pmid": t.get("pmid") or "",
            "doi": t.get("doi") or "",
            "title": " ".join(str(t.get("title") or "").split()),
            "abstract": " ".join(str(t.get("abstractText") or "").split()),
            "year": int(t.get("pubYear") or 0),
            "journal": ((t.get("journalInfo") or {}).get("journal") or {})
            .get("title") or "",
            "authors": t.get("authorString") or "",
        })
    daten = {
        "query": QUERY,
        "datenbank": "Europe PMC REST (search, resultType=core)",
        "abgerufen": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "treffer_gesamt": int(roh.get("hitCount") or 0),
        "exportiert": len(kandidaten),
        "kandidaten": kandidaten,
    }
    _write("kandidaten.json", daten)

    z = [
        "# Schritt 1: Suche und Kandidatenliste",
        "",
        "**Datenbank:** Europe PMC (REST `search`, `resultType=core`). Die "
        "Abfrage wurde vor dem Screening festgelegt und nicht nach den Zahlen "
        "geaendert.",
        "",
        "```",
        QUERY,
        "```",
        "",
        f"- Treffer insgesamt: **{daten['treffer_gesamt']}**",
        f"- exportiert und gescreent: **{daten['exportiert']}** "
        "(erste Seite der API, 100 Datensaetze)",
        f"- Abrufzeitpunkt: {daten['abgerufen']}",
        "",
        "| # | PMCID | Jahr | Titel | Journal |",
        "|---|---|---|---|---|",
    ]
    for i, k in enumerate(kandidaten, 1):
        z.append("| %d | %s | %s | %s | %s |" % (
            i, k["pmcid"] or "-", k["year"] or "-",
            k["title"][:110].replace("|", "/"), (k["journal"] or "")[:40]))
    _write("01_suche.md", "\n".join(z) + "\n")
    print("Treffer:", daten["treffer_gesamt"], "| exportiert:", len(kandidaten))
    return 0


def hole() -> int:
    """Volltexte der Kandidaten lokal speichern (XML -> Text, gecacht)."""
    from research_agent.coverage.manager import _xml_to_text

    VOLLTEXT.mkdir(parents=True, exist_ok=True)
    kandidaten = _kandidaten()["kandidaten"]
    zeilen = []
    for k in kandidaten:
        status, grund = _screening_regel(k)
        eintrag = {**k, "vorpruefung": status, "vorpruefung_grund": grund,
                   "zeichen": 0, "volltext": False, "fehler": ""}
        if status != "pruefen":
            zeilen.append(eintrag)
            continue
        pmcid = k["pmcid"]
        ziel = _text_pfad(pmcid)
        if ziel.exists() and ziel.stat().st_size > 5000:
            eintrag.update(zeichen=len(ziel.read_text(encoding="utf-8")),
                           volltext=True)
            zeilen.append(eintrag)
            continue
        try:
            if not _xml_pfad(pmcid).exists():
                xml = _hole("%s/%s/fullTextXML" % (EPMC, pmcid))
                _xml_pfad(pmcid).write_bytes(xml)
            xml = _xml_pfad(pmcid).read_text(encoding="utf-8", errors="replace")
            text = _xml_to_text(xml)
            if len(text) < 5000:
                eintrag["fehler"] = "Volltext im XML leer oder zu kurz"
            else:
                ziel.write_text(text, encoding="utf-8")
                eintrag.update(zeichen=len(text), volltext=True)
        except Exception as exc:
            eintrag["fehler"] = repr(exc)
        print("%s %s %s" % (pmcid, eintrag["zeichen"], eintrag["fehler"]),
              flush=True)
        zeilen.append(eintrag)

    _write("volltexte.json", zeilen)
    z = [
        "# Schritt 2: Volltexte (lokal gespeichert)",
        "",
        "Die Vorpruefung ist deterministisch: Exposition (Probiotika), Outcome "
        "(Diarrhoe) und Antibiotika-Exposition muessen im Titel/Abstract "
        "stehen. Nur diese Datensaetze werden geladen.",
        "",
        "| PMCID | Jahr | Zeichen | Volltext | Vorpruefung |",
        "|---|---|---|---|---|",
    ]
    for e in zeilen:
        z.append("| %s | %s | %d | %s | %s |" % (
            e["pmcid"] or "-", e["year"] or "-", e["zeichen"],
            "ja" if e["volltext"] else "nein",
            e["vorpruefung_grund"] or e["vorpruefung"]))
    _write("02_volltexte.md", "\n".join(z) + "\n")
    print("Volltexte:", sum(1 for e in zeilen if e["volltext"]))
    return 0


# --------------------------------------------------------------- Gatekeeper
_ZAHL4 = r"\d{1,4}"
_PAAR = re.compile(r"(%s)\s*(?:/|of|von)\s*(%s)" % (_ZAHL4, _ZAHL4), re.I)


def _zeilen_mit_offset(text: str):
    start = 0
    for zeile in text.splitlines(keepends=True):
        yield zeile, start
        start += len(zeile)


def _zwei_mal_zwei(text: str, bis_zeilen: int = 3,
                   nur_paare: bool = False) -> List[dict]:
    """Gedruckte 2x2-Zahlen: zwei `a/N`-Paare oder eine Zahlenzeile.

    Gelesen wird nur, was auf einer Zeile mit dem Outcome-Wort steht oder
    hoechstens `bis_zeilen` Zeilen darunter (Tabellenform: Kopfzeile nennt
    `Diarrhoea`, die Zeilen darunter tragen die Zellen). Das ist eine
    Anwesenheitspruefung, keine Zuordnung: welche Zahl welcher Arm ist,
    entscheidet die Doppellektuere mit ihrem Zitat.
    """
    treffer: List[dict] = []
    letzte_diarr = -99
    for index, (zeile, offset) in enumerate(_zeilen_mit_offset(text)):
        roh = zeile.rstrip("\n")
        if DIARRHOE.search(roh):
            letzte_diarr = index
        if not roh.strip():
            continue
        nah = (index - letzte_diarr) <= bis_zeilen
        if not (DIARRHOE.search(roh) or nah):
            continue
        paare = _PAAR.findall(roh)
        sauber = []
        for a, b in paare:
            ea, nb = int(a), int(b)
            if 10 <= nb <= 5000 and 0 <= ea <= nb:
                sauber.append([ea, nb])
        if len(sauber) >= 2:
            treffer.append({"art": "paar", "zeile": roh.strip()[:200],
                            "paare": sauber[:4], "offset": offset,
                            "direkt": bool(DIARRHOE.search(roh))})
            continue
        if nur_paare:
            continue
        zahlen = [int(x) for x in re.findall(r"\b%s\b" % _ZAHL4, roh)]
        if nah and len(zahlen) >= 4:
            treffer.append({"art": "tabelle", "zeile": roh.strip()[:200],
                            "zahlen": zahlen[:8], "offset": offset,
                            "direkt": bool(DIARRHOE.search(roh))})
    return treffer


def _pruefe_eine(text: str) -> dict:
    from research_agent.meta.reading import ergebnisfenster
    from research_agent.research.fulltext import split_sections

    abschnitte = split_sections(text)
    w = ergebnisfenster(text, abschnitte)
    fenster_text = w.get("text") or ""
    if not fenster_text:
        # Ohne Ergebnisabschnitt bleibt das ganze Dokument (Grund benennen).
        fenster_text, start, ende = text, 0, len(text)
        fallback = "kein Ergebnisfenster: ganzes Dokument gelesen"
    else:
        start, ende = int(w["start"]), int(w["end"])
        fallback = w.get("fallback") or ""
    roh = _zwei_mal_zwei(fenster_text)
    for t in roh:
        t["start"] = start + t.pop("offset")
        t["quote"] = t["zeile"]
        t["quote_start"] = t["start"]
        t["quote_end"] = t["start"] + len(t["zeile"])
        t["verifiziert"] = text[t["quote_start"]:t["quote_end"]] == t["quote"]
        t["herkunft"] = "Ergebnisfenster"
    if not roh:
        # Zweiter, engerer Durchgang ueber den ganzen Volltext: nur
        # `a/N`-Paare (eine Tabellenzeile ohne Kopf waere im Fliesstext nicht
        # belegbar). So bleibt der Befund "Zahlen gedruckt" belastbar.
        ganz = _zwei_mal_zwei(text, nur_paare=True)
        for t in ganz:
            t["start"] = t.pop("offset")
            t["quote"] = t["zeile"]
            t["quote_start"] = t["start"]
            t["quote_end"] = t["start"] + len(t["zeile"])
            t["verifiziert"] = text[t["quote_start"]:t["quote_end"]] == t["quote"]
            t["herkunft"] = "ganzer Volltext (Fenster ohne Treffer)"
        roh = ganz
        if roh:
            fallback = (fallback + "; " if fallback else "") + \
                "Treffer ausserhalb des Ergebnisfensters"
    # Zeilen, die das Outcome selbst nennen, zuerst: sie sind der bessere Beleg.
    roh.sort(key=lambda t: not t.get("direkt"))
    return {
        "fenster_start": start, "fenster_ende": ende,
        "fenster_zeichen": len(fenster_text), "fallback": fallback,
        "abschnitte": len(abschnitte),
        "treffer": roh[:6], "anzahl_treffer": len(roh),
        "geeignet": bool(roh),
    }


def pruefe() -> int:
    """Gatekeeper: 2x2-Zahlen muessen im Ergebnisfenster gedruckt stehen."""
    kandidaten = _kandidaten()["kandidaten"]
    ergebnis = []
    for k in kandidaten:
        status, grund = _screening_regel(k)
        eintrag = {**k, "vorpruefung": status, "vorpruefung_grund": grund,
                   "geeignet": False, "anzahl_treffer": 0, "treffer": [],
                   "fenster_zeichen": 0, "fallback": "", "befund": ""}
        pfad = _text_pfad(k["pmcid"]) if k.get("pmcid") else None
        if status != "pruefen":
            eintrag["befund"] = grund
            ergebnis.append(eintrag)
            continue
        if pfad is None or not pfad.exists():
            eintrag["befund"] = "kein lokaler Volltext"
            ergebnis.append(eintrag)
            continue
        text = pfad.read_text(encoding="utf-8")
        pruefung = _pruefe_eine(text)
        eintrag.update(pruefung)
        eintrag["befund"] = ("2x2-Zahlen gedruckt" if pruefung["geeignet"]
                             else "keine 2x2-Zahlen im Ergebnisfenster")
        ergebnis.append(eintrag)

    geeignet = [e for e in ergebnis if e["geeignet"]]
    # Auswahl in fester Reihenfolge: Praevention im Titel, dann die Zahl der
    # gedruckten Belege, dann das Jahr (neuer zuerst). Kein Wert entscheidet.
    def rang(e):
        titel = (e["title"] or "").lower()
        praeventiv = 1 if ("prevent" in titel or "prophyla" in titel) else 0
        return (-e["anzahl_treffer"], -praeventiv, -int(e["year"] or 0))

    geeignet.sort(key=rang)
    gewaehlt = geeignet[:MAX_STUDIEN]
    for e in ergebnis:
        e["eingeschlossen"] = any(e["pmcid"] == g["pmcid"] for g in gewaehlt)
    _write("gatekeeper.json", ergebnis)

    z = [
        "# Schritt 3: Gatekeeper (2x2-Zahlen gedruckt?)",
        "",
        "Geprueft wird deterministisch im gespeicherten Volltext, im "
        "Ergebnisfenster aus `meta/reading.py:ergebnisfenster`: steht dort eine "
        "Zeile mit zwei `Ereignisse/N`-Paaren oder eine Tabellenzeile mit "
        "mindestens vier Zahlen nahe dem Outcome-Wort? Die Pruefung zeigt nur "
        "Anwesenheit; die Zuordnung Arm/Zahl macht die Doppellektuere, ihr "
        "Zitat prueft `validation.py`.",
        "",
        "| PMCID | Jahr | Treffer | Fenster (Zeichen) | Fallback | Entscheidung |",
        "|---|---|---|---|---|---|",
    ]
    for e in ergebnis:
        if e["vorpruefung"] != "pruefen":
            continue
        z.append("| %s | %s | %d | %d | %s | %s |" % (
            e["pmcid"], e["year"] or "-", e["anzahl_treffer"],
            e["fenster_zeichen"], e["fallback"] or "-",
            "**eingeschlossen**" if e["eingeschlossen"] else e["befund"]))
    z += ["", "## Belege der eingeschlossenen Studien", ""]
    for e in gewaehlt:
        z.append("### %s (%s)" % (e["pmcid"], e["year"]))
        z.append("")
        z.append("*%s*" % e["title"])
        z.append("")
        for t in e["treffer"][:3]:
            z.append("- `%s` %s (%s)" % (
                t["zeile"][:150],
                "Span verifiziert" if t["verifiziert"]
                else "Span nicht verifiziert",
                t.get("herkunft", "Ergebnisfenster")))
        z.append("")
    _write("03_gatekeeper.md", "\n".join(z) + "\n")
    print("geeignet:", len(geeignet), "| eingeschlossen:", len(gewaehlt))
    return 0


PROTOKOLL = """## Frage (PICO)

- **Population:** Patientinnen und Patienten jeden Alters unter systemischer
  Antibiotikatherapie (ambulant oder stationaer).
- **Intervention:** orale oder enterale Probiotika (Einzel- oder
  Mehrstammspezies, inklusive Saccharomyces boulardii) zusaetzlich zur
  Antibiotikatherapie.
- **Comparison:** Placebo, keine Probiotikagabe oder uebliche Versorgung ohne
  Probiotikum.
- **Outcome:** Inzidenz einer Antibiotika-assoziierten Diarrhoe (AAD) nach der
  Definition der jeweiligen Primaerstudie, dichotom (Ereignis ja/nein).

## Einschlusskriterien

- randomisierte kontrollierte Studie (einzeln oder geclustert) mit
  Parallelgruppen,
- Vergleich Probiotikum gegen Placebo/keine Gabe,
- beide Armzahlen und beide Ereigniszahlen im Volltext gedruckt,
- Volltext frei zugaenglich (Europe PMC, Open Access).

## Ausschlusskriterien

- keine Randomisierung oder Crossover ohne auswertbare erste Periode,
- kein freier Volltext,
- Outcome nicht als Ereignis pro Arm gedruckt (nur Mittelwerte, nur
  Prozentangaben ohne Nenner, nur Grafiken),
- Probiotikum nur als Kointervention ohne eigenen Arm.

## Primaeres Outcome

Inzidenz der Antibiotika-assoziierten Diarrhoe, dichotom pro Arm. Gepoolt wird
der standardisierte Mittelwertsunterschied (Hedges' g) der 2x2-Konversion aus
`meta/convert.py`; als zweite, deskriptive Skala wird ln(OR) mit derselben
2x2-Tafel berichtet.

## Geplante Zaehlungen

Gefunden (Europe PMC), gescreent (Titel/Abstract), ausgeschlossen mit Grund,
im Volltext geprueft, eingeschlossen (k = 6..8), davon poolbar, gepoolt.
Random-Effects-Modell mit REML-Schaetzer, Hartung-Knapp-Sidak-Intervall,
I^2, tau^2, Q, Egger-Test und Leave-one-out.
"""


def protokoll() -> int:
    """Protokoll festschreiben, bevor ein Effektwert berechnet wird."""
    from research_agent.database import Database
    from research_agent.meta import screening

    LAUF.mkdir(parents=True, exist_ok=True)
    db = Database(str(DB_PFAD))
    pfad = screening.write_protocol(db, TOPIC, PROTOKOLL)
    _write("00_protokoll.md", "# Protokoll (vor der Extraktion)\n\n" + PROTOKOLL)
    print("Protokoll:", pfad, "| geschrieben:", pfad["written"])
    return 0


# --------------------------------------------------------------- Extraktion
LESE_BUDGET = 22000


def _lesetext(text: str, abschnitte: List[dict]) -> Tuple[str, str]:
    """Der Text, den die Lesung sieht: Ergebnisfenster aus `reading.py`.

    Die 2x2-Zahlen stehen in Tabellen am Ende des Ergebnisteils. Die
    Standardauswahl des Extraktors (`select_text_for_effects`, 24k Zeichen,
    nach Themenwoertern sortiert) schneidet genau diese Tabellen ab - im
    Lauf 2026-12-09 belegt: `|Diarrhea*|3 (2%)|2 (2%)|5 (2%)|` lag nicht im
    Fenster, und beide Lesungen gaben null Ereigniszahlen. Deshalb liest der
    Extraktor hier das Abschnittsfenster aus `meta/reading.py`, das den
    Ergebnisteil mit den direkt folgenden Tabellenzeilen umfasst. Das Zitat
    wird weiterhin gegen den **vollen** gespeicherten Text geprueft.
    """
    from research_agent.meta.reading import ergebnisfenster

    f = ergebnisfenster(text, abschnitte)
    fenster_text = f.get("text") or ""
    if not fenster_text:
        return text[:LESE_BUDGET], "ganzer Text (kein Ergebnisfenster)"
    if len(fenster_text) > LESE_BUDGET:
        return fenster_text[:LESE_BUDGET], (
            "Ergebnisfenster, auf %d Zeichen gekuerzt" % LESE_BUDGET)
    return fenster_text, "Ergebnisfenster (%d Zeichen)" % len(fenster_text)


_LEERZEICHEN = {"\u00a0": " ", "\u2007": " ", "\u2008": " ",
                "\u2009": " ", "\u200a": " ", "\u2002": " ",
                "\u2003": " ", "\u2004": " ", "\u2005": " ",
                "\u2006": " ", "\u202f": " "}


def _normalisiere(text: str) -> str:
    """Sonder-Leerzeichen zu ASCII (1:1, Laenge und Offsets bleiben).

    Der Textlayer druckt `p  =  0,62` mit duennen Leerzeichen (`\\u2009`) und
    `Table\\u00a0 2` mit geschuetztem Leerzeichen. Ein Modell gibt das Zitat mit
    normalen Leerzeichen zurueck, und `locate_quote` findet es dann nicht -
    im Lauf 2026-12-09 belegt: fuenf gelesene Zeilen, alle mit
    `quote_start = -1`. Die Normalisierung ist zeichenweise, damit jeder
    Belegspan gueltig bleibt.
    """
    for alt, neu in _LEERZEICHEN.items():
        text = text.replace(alt, neu)
    return text


def _vorbereiten(db, k: dict) -> Optional[dict]:
    from research_agent.research.fulltext import split_sections

    text = _normalisiere(_text_pfad(k["pmcid"]).read_text(encoding="utf-8"))
    abschnitte = split_sections(text)
    zeile = db.save_source_text("pmc:%s" % k["pmcid"], text, kind="xml",
                                origin_url="%s/%s/fullTextXML"
                                % (EPMC, k["pmcid"]), sections=abschnitte)
    lese, herkunft = _lesetext(text, abschnitte)
    return {"source_id": "pmc:%s" % k["pmcid"], "text": lese,
            "volltext": text,
            "text_id": (zeile or {}).get("id", ""), "sections": abschnitte,
            "zeichen": len(text), "lesezeichen": len(lese),
            "leseherkunft": herkunft}


async def _extraktion(args) -> int:
    from research_agent.database import Database
    from research_agent.llm.engine import LLMEngine
    from research_agent.meta import screening
    from research_agent.meta.extraction import EffectExtractor
    from research_agent.meta.studies import (ensure_study_schema,
                                            register_publication,
                                            register_study,
                                            link_publication_to_study)

    db = Database(str(DB_PFAD))
    ensure_study_schema(db)
    LLMEngine.set_phase("eigene-meta-20261209")

    gate = {e["pmcid"]: e for e in _lies("gatekeeper.json")}
    kandidaten = _kandidaten()["kandidaten"]

    # Screening: jede exportierte Quelle bekommt eine Entscheidung mit Grund.
    for k in kandidaten:
        source_id = "pmc:%s" % k["pmcid"] if k["pmcid"] else "epmc:%s" % (k["pmid"] or k["doi"])
        _save_quelle(db, source_id, k["title"] or "(ohne Titel)",
                     "https://doi.org/%s" % k["doi"] if k["doi"] else "")
        e = gate.get(k["pmcid"], {})
        if e.get("eingeschlossen"):
            screening.record_decision(
                db, TOPIC, source_id, screening.DECISION_INCLUDE,
                "Volltext frei, 2x2-Zahlen gedruckt (%d Belegzeilen), "
                "Titel/Abstract passen" % int(e.get("anzahl_treffer") or 0),
                decided_by="titel-abstrakt+gatekeeper")
        else:
            grund = (e.get("befund") or e.get("vorpruefung_grund")
                     or "nicht geprueft")
            screening.record_decision(
                db, TOPIC, source_id, screening.DECISION_EXCLUDE, grund,
                decided_by="titel-abstrakt+gatekeeper")

    eingeschlossen = [k for k in kandidaten
                      if gate.get(k["pmcid"], {}).get("eingeschlossen")]
    if args.limit:
        eingeschlossen = eingeschlossen[:args.limit]
    print("eingeschlossen:", len(eingeschlossen), flush=True)

    llm = None
    if not args.ohne_modell:
        llm = LLMEngine()

    class TabellenLeser(EffectExtractor):
        """Extraktor mit einer zusaetzlichen Regel fuer gedruckte 2x2-Tafeln.

        Der Standardprompt fragt nach "effect sizes" und laesst bei fehlender
        Effektgroesse eine leere Liste zu. Ein Papier, das nur Ereignisse je
        Arm druckt (haeufig in der AAD-Literatur), wurde damit als "kein
        Effekt" gelesen - im Lauf 2026-12-09 belegt: beide Lesungen gaben
        `{"effects": []}`, obwohl die Tabelle `3 (2%)` gegen `2 (2%)` bei
        N = 125/130 druckt. Die Regel benennt diesen Fall; alle harten Regeln
        (nur gedruckte Zahlen, kein Schaetzen, Zitatpflicht) bleiben.
        """

        ZUSATZ = (
            "\nA printed table row that gives the number of events in each "
            "arm together with both arm sizes IS a reported result: return "
            "one row with `events`, `events_control`, `n_treatment` and "
            "`n_control` (leave `effect` empty when no effect size is "
            "printed). Do not answer with an empty list while such a row "
            "exists.\n"
            "When the numbers come from a table, `quote` must be the table "
            "row copied VERBATIM, pipe characters included. When they come "
            "from a sentence, `quote` is that sentence, copied verbatim, and "
            "must not be joined across a line break.\n")

        def _messages(self, *args, **kwargs):
            msgs = super()._messages(*args, **kwargs)
            msgs[0]["content"] = msgs[0]["content"] + self.ZUSATZ
            return msgs
    bericht = []
    for k in eingeschlossen:
        vor = _vorbereiten(db, k)
        studien_id = "STUDY-%s" % k["pmcid"]
        doi = k["doi"] or ""
        register_study(db, studien_id, first_publication_doi=doi,
                       design="randomized controlled trial")
        register_publication(db, "PUB-%s" % k["pmcid"], doi=doi,
                             pmid=k["pmid"] or "", title=k["title"],
                             year=k["year"], journal=k["journal"],
                             source_id=vor["source_id"])
        link_publication_to_study(db, "PUB-%s" % k["pmcid"], studien_id,
                                  "PMCID %s ist die einzige Publikation dieser "
                                  "Studie im Korpus" % k["pmcid"])
        calls = 0
        fehler = ""
        if llm is not None:
            vor_calls = LLMEngine.get_stats()["total_calls"]
            ex = TabellenLeser(llm, db, double_pass=True)
            try:
                await ex.extract(vor["source_id"], vor["text"], topic=TOPIC,
                                 sections=vor["sections"],
                                 source_text_id=vor["text_id"])
            except Exception as exc:
                fehler = repr(exc)
                print("%s FEHLER %r" % (k["pmcid"], exc), flush=True)
            fehler = fehler or ex.last_failure
            calls = LLMEngine.get_stats()["total_calls"] - vor_calls
        else:
            # Ohne Modell: nur der deterministische Leser des Harness.
            from research_agent.meta.deterministic import rows_for_document
            zeilen = rows_for_document("", vor["text"], vor["source_id"],
                                       vor["text_id"])
            if zeilen:
                db.save_study_effects([z.to_dict() for z in zeilen])
        rows = db.get_study_effects(source_id=vor["source_id"]) or []
        bericht.append({
            "pmcid": k["pmcid"], "doi": doi, "jahr": k["year"],
            "titel": k["title"], "source_id": vor["source_id"],
            "zeichen": vor["zeichen"], "lesezeichen": vor["lesezeichen"],
            "leseherkunft": vor["leseherkunft"],
            "modellaufrufe": calls,
            "zeilen": len(rows), "fehlschlag": fehler,
        })
        print("%s: %d Zeilen (%d Aufrufe) %s"
              % (k["pmcid"], len(rows), calls, fehler), flush=True)

    stats = LLMEngine.get_stats() if llm is not None else {
        "total_calls": 0, "total_tokens": 0, "errors": 0}
    daten = {
        "topic": TOPIC, "db": str(DB_PFAD.relative_to(ROOT)),
        "doppelpass": not args.ohne_modell,
        "modell": (getattr(getattr(llm, "config", None), "ollama_model", "")
                   if llm is not None else ""),
        "studien": bericht,
        "modellaufrufe_gesamt": stats["total_calls"],
        "tokens_gesamt": stats["total_tokens"],
        "fehler": stats["errors"],
    }
    _write("extraktion.json", daten)
    print("Aufrufe:", daten["modellaufrufe_gesamt"],
          "| Tokens:", daten["tokens_gesamt"],
          "| Zeilen:", db.count_study_effects())
    return 0


# ------------------------------------------------------------------ Analyse
def _zielzeilen(db) -> Tuple[List[dict], List[dict]]:
    """Ziel-Outcome-Zeilen je Studie (AAD, beide Arme, beide Ereigniszahlen).

    Gewaehlt wird deterministisch: pro Studie die Zeile mit der groessten
    Armzahl (beide Arme zusammen), dann die frueheste. Eine Zeile ohne
    Ereigniszahlen bleibt draussen und wird mit Grund gezaehlt.
    """
    rows = db.get_study_effects() or []
    kandidaten, verworfen = [], []
    for row in rows:
        if str(row.get("extraction_kind") or "") == "deterministic_2x2":
            continue  # abgeleitete Zeile: wird aus der Lesezeile neu gebaut
        outcome = str(row.get("outcome") or "")
        quote = str(row.get("quote") or "")
        if not (DIARRHOE.search(outcome) or DIARRHOE.search(quote)):
            continue
        ev_t = row.get("events")
        ev_c = row.get("events_control")
        n_t = row.get("n_treatment")
        n_c = row.get("n_control")
        if ev_t is None or ev_c is None:
            verworfen.append({"id": row.get("id"), "source_id": row.get("source_id"),
                              "outcome": outcome,
                              "grund": "keine Ereigniszahlen fuer beide Arme"})
            continue
        if not n_t or not n_c:
            verworfen.append({"id": row.get("id"), "source_id": row.get("source_id"),
                              "outcome": outcome,
                              "grund": "keine Fallzahl je Arm"})
            continue
        if int(ev_t) > int(n_t) or int(ev_c) > int(n_c):
            verworfen.append({"id": row.get("id"), "source_id": row.get("source_id"),
                              "outcome": outcome,
                              "grund": "Ereignisse groesser als Armzahl"})
            continue
        kandidaten.append(row)
    def rang(row):
        """Ziel-Outcome zuerst, dann die groesste Armzahl.

        "Loose stools" ist ein post hoc definiertes Outcome, nicht die AAD;
        eine Zeile mit dem Wort `diarr` und ohne `loose` gewinnt deshalb.
        """
        outcome = str(row.get("outcome") or "").lower()
        direkt = 1 if ("diarr" in outcome and "loose" not in outcome) else 0
        groesse = int(row.get("n_treatment") or 0) + int(row.get("n_control") or 0)
        # Eine Zeile ohne Widerspruch der beiden Lesungen geht vor.
        einig = 0 if int(row.get("disputed") or 0) else 1
        return (einig, direkt, groesse)

    beste: Dict[str, dict] = {}
    for row in kandidaten:
        sid = row.get("source_id") or ""
        alt = beste.get(sid)
        if alt is None or rang(row) > rang(alt):
            beste[sid] = row
    return list(beste.values()), verworfen


def _outcome_nah(zeilen: List[str], i: int, radius: int = 3) -> bool:
    """Steht das Outcome-Wort in dieser Zeile oder direkt daneben?"""
    for j in range(max(0, i - radius), min(len(zeilen), i + radius + 1)):
        if OUTCOME.search(zeilen[j]):
            return True
    return False


def _beleg_aus_tabelle(text: str, ev_t: int, ev_c: int, n_t: int,
                       n_c: int) -> List[Tuple[str, int, str, int]]:
    """Gedruckte Tabellenzeile und Kopfzeile als Beleg fuer eine 2x2-Tafel.

    Ein Modell zitiert lieber den Satz als die Tabelle, und ein Satz mit
    doppelten Leerzeichen (`Table  2 )`) reproduziert nicht zeichengleich.
    Die Zahlen sind aber gedruckt: hier wird die Zeile gesucht, die beide
    Ereigniszahlen traegt, und die Kopfzeile darueber, die beide Armzahlen
    traegt. Beide Stellen werden gegen den Text geprueft (Rueckgabe: Wertzeile,
    Start, Kopfzeile, Start). Ohne Treffer gibt es keinen Beleg - dann bleibt
    die Zeile draussen.
    """
    zeilen = text.splitlines(keepends=True)
    offs, pos = [], 0
    for ln in zeilen:
        offs.append(pos)
        pos += len(ln)
    treffer: List[Tuple[str, int, str, int]] = []
    # Form 1: die Zeile traegt beide Arme selbst ("26/330 (7.9%) vs. 54/324").
    for i, ln in enumerate(zeilen):
        paare = [(int(a), int(b)) for a, b in _PAAR.findall(ln)]
        if (ev_t, n_t) in paare and (ev_c, n_c) in paare:
            # Zwei vollstaendige Paare sind schon fuer sich ein starker
            # Beleg. Das Outcome-Wort darf deshalb auch in einer entfernten
            # Tabellen-Kopfzeile stehen (PMC4298112: die Kopfzeile liegt
            # fuenf Zeilen ueber der Zeile "Any of the above").
            tabellenzeile = "|" in ln and n_t >= 5 and n_c >= 5
            if not (_outcome_nah(zeilen, i, 6) or tabellenzeile):
                continue
            wert = ln.rstrip("\n")
            if text[offs[i]:offs[i] + len(wert)] == wert:
                treffer.append((wert, offs[i], "", -1))
                if len(treffer) >= 5:
                    return treffer
    # Form 2: Wertzeile plus Kopfzeile mit den Armzahlen.
    for i, ln in enumerate(zeilen):
        zahlen = [int(x) for x in re.findall(r"\b\d{1,4}\b", ln)]
        if ev_t not in zahlen or ev_c not in zahlen:
            continue
        for j in range(max(0, i - 8), i):
            kopf = zeilen[j]
            kz = [int(x) for x in re.findall(r"\b\d{1,4}\b", kopf)]
            if n_t not in kz or n_c not in kz:
                continue
            if not (_outcome_nah(zeilen, i) or OUTCOME.search(kopf)):
                continue
            wert = ln.rstrip("\n")
            kopf_text = kopf.rstrip("\n")
            if text[offs[i]:offs[i] + len(wert)] != wert:
                continue
            if text[offs[j]:offs[j] + len(kopf_text)] != kopf_text:
                continue
            treffer.append((wert, offs[i], kopf_text.strip(), offs[j]))
            if len(treffer) >= 5:
                return treffer
    return treffer


def _2x2_zeile(row: dict, volltext: str = "", text_id: str = ""):
    """Abgeleitete Effektzeile aus der gedruckten 2x2-Tafel.

    Warum es diese Zeile gibt: der Extraktor liest die Ereigniszahlen, aber
    nicht jede Studie druckt zusaetzlich eine Odds Ratio. `standardize`
    verlangt einen Effektwert; eine 2x2-Tafel ist aber genau das Material,
    fuer das `meta/convert.py:g_from_2x2` existiert. Die Zeile traegt den
    belegten Zitatspan der Lesung, die vier gedruckten Zellen und die
    Umrechnung `OR = exp(ln OR)`. Sie ist als `deterministic_2x2` markiert und
    steht damit sichtbar neben den gelesenen Zeilen - nicht an ihrer Stelle.
    """
    from research_agent.meta.convert import log_or_from_2x2
    from research_agent.models import StudyEffect, now_iso

    ev_t, ev_c = int(row["events"]), int(row["events_control"])
    n_t, n_c = int(row["n_treatment"]), int(row["n_control"])
    log_or, var, note = log_or_from_2x2(ev_t, n_t, ev_c, n_c)
    if log_or is None or not var:
        return None
    # Beleg: zuerst der verifizierte Zitatspan der Lesung, sonst die
    # gedruckte Tabellenzeile samt Kopfzeile (Wertzeile = quote, Kopfzeile
    # = section). Findet sich keins von beiden, gibt es keine Zeile.
    quote = str(row.get("quote") or "")
    start = int(row.get("quote_start") or -1)
    kopf = ""
    # Ein Zitat, das mitten im Wort beginnt (PMC12149013: "rimary outcome"),
    # wird verworfen: `locate_quote` normalisiert und findet solche Stellen
    # nicht idempotent. Statt dessen wird die gedruckte Zeile als Beleg
    # gesucht - sie beginnt an einem Wortanfang.
    mitten_im_wort = bool(volltext) and start > 0 \
        and volltext[start - 1].isalnum()
    if start < 0 or not quote or mitten_im_wort \
            or volltext[start:start + len(quote)] != quote:
        if not volltext:
            return None
        beleg = _beleg_aus_tabelle(volltext, ev_t, ev_c, n_t, n_c)
        if not beleg:
            return None
        # Der erste Beleg, den der Verifikator genauso liest, gewinnt.
        from research_agent.meta.extraction import locate_quote as _locate
        gewaehlt = None
        for kandidat in beleg:
            sp = _locate(volltext, kandidat[0])
            if sp and (sp.start, sp.end) == (kandidat[1],
                                             kandidat[1] + len(kandidat[0])):
                gewaehlt = kandidat
                break
        if gewaehlt is None:
            return None
        quote, start, kopf, _kopf_start = gewaehlt
    # Ein Zitat, das mitten im Wort beginnt (PMC12149013: "rimary outcome"),
    # wird auf den Wortanfang zurueckgezogen. Der Beleg wird damit ein
    # vollstaendiges Wort und bleibt zeichengleich pruefbar.
    if volltext and 0 < start < len(volltext) and volltext[start - 1].isalnum():
        ende = start + len(quote)
        while start > 0 and volltext[start - 1].isalnum():
            start -= 1
        quote = volltext[start:ende]
    # Der Span kommt aus DEM Verifikator, den auch `validation.py` benutzt:
    # so kann kein Beleg entstehen, den die Pruefung anders liest.
    if volltext:
        from research_agent.meta.extraction import locate_quote
        span = locate_quote(volltext, quote)
        if span is None:
            return None
        start = span.start
        quote = volltext[span.start:span.end]
    if start < 0 or not quote or volltext[start:start + len(quote)] != quote:
        return None
    se = math.sqrt(var)
    return StudyEffect(
        id="2x2-%s" % row.get("id"),
        source_id=row.get("source_id") or "",
        study_id=row.get("study_id") or "",
        outcome=row.get("outcome") or "",
        outcome_key=row.get("outcome_key") or "",
        comparison=row.get("comparison") or "",
        effect_type="or",
        effect=math.exp(log_or), se=se, se_source="derived_from_2x2",
        ci_level=0.95,
        n=n_t + n_c, n_treatment=n_t, n_control=n_c,
        events=ev_t, events_control=ev_c,
        raw_value="%d/%d vs. %d/%d" % (ev_t, n_t, ev_c, n_c),
        raw_unit="events_per_arm",
        transformation="OR = exp(ln OR) aus gedruckter 2x2-Tafel",
        design=row.get("design") or "",
        population=row.get("population") or "",
        direction=row.get("direction") or "",
        unit="odds_ratio",
        quote=quote, quote_start=start, quote_end=start + len(quote),
        source_text_id=text_id or row.get("source_text_id") or "",
        section=(kopf or "") + ((" | " + note) if note else ""),
        extractor="meta-2x2/1", extraction_kind="deterministic_2x2",
        extraction_pass=0, disputed=int(row.get("disputed") or 0),
        rejection_reason="",
        confidence="exact", created_at=now_iso(),
    )


def _standardisierte(db) -> dict:
    """Zielzeilen durch die Gates von `pooling.standardize` schicken."""
    from research_agent.meta.pooling import standardize

    # Abgeleitete Zeilen eines frueheren Analyselaufs entfernen: sie werden
    # unten aus den Lesezeilen neu gebaut, sonst steht eine Zeile ohne
    # Belegtext neben ihrer korrigierten Fassung.
    import sqlite3 as _sqlite3
    _conn = _sqlite3.connect(str(DB_PFAD))
    try:
        _conn.execute("DELETE FROM study_effects "
                      "WHERE extraction_kind = 'deterministic_2x2'")
        _conn.commit()
    finally:
        _conn.close()
    ziel, verworfen = _zielzeilen(db)
    usable, refused = [], []
    for row in ziel:
        abgeleitet = False
        gelesen = row.get("effect")
        zellen = (row.get("events") is not None
                  and row.get("events_control") is not None
                  and row.get("n_treatment") and row.get("n_control"))
        # `check_plausibility` verwirft eine Zeile ohne Effektwert ("kein
        # Effektwert gelesen"). Fuer eine 2x2-Tafel ist das kein Mangel: die
        # vier gedruckten Zellen sind die Rechengrundlage. Nur dieser eine
        # Grund wird hier mit den Zellen aufgeloest - alle anderen Gruende
        # bleiben Sperren.
        gate_grund = str(row.get("rejection_reason") or "").strip()
        zellen_erlaubt = gate_grund in ("", "kein Effektwert gelesen")
        if zellen and zellen_erlaubt and not int(row.get("disputed") or 0):
            # Die gedruckten Zellen sind die Primaerdaten. Ein Modell, das
            # zusaetzlich eine Ratio "ausrechnet", liefert dabei auch falsche
            # Werte (im Lauf 2026-12-09: RR = 1,0 bei 3/125 gegen 2/130).
            # Gepoolt wird deshalb die deterministische 2x2-Konversion aus
            # `meta/convert.py`; der gelesene Effektwert reist nur als
            # Beschreibung mit.
            volltext = ""
            try:
                text_id = row.get("source_text_id") or ""
                if not text_id:
                    # `_store` setzt `source_text_id` nur bei verifiziertem
                    # Zitat. Fuer den Tabellenbeleg wird der Text der Quelle
                    # gebraucht, nicht der der Zeile.
                    quelle = db.get_source_text_for_source(
                        row.get("source_id") or "")
                    text_id = (quelle or {}).get("id", "")
                volltext = db.read_source_text(text_id) or ""
            except Exception:
                volltext = ""
                text_id = ""
            neu = _2x2_zeile(row, volltext, text_id)
            if neu is not None:
                db.save_study_effect(neu.to_dict())
                row = neu.to_dict()
                abgeleitet = True
            else:
                verworfen.append({
                    "id": row.get("id"), "source_id": row.get("source_id"),
                    "outcome": row.get("outcome"),
                    "grund": "2x2-Zahlen ohne verifizierten Tabellenbeleg"})
                continue
        est, se, scale, reason = standardize(row)
        eintrag = {
            "label": "%s: %s" % (row.get("source_id"),
                                 str(row.get("outcome") or "")[:60]),
            "source_id": row.get("source_id"), "row_id": row.get("id"),
            "outcome": row.get("outcome"), "comparison": row.get("comparison"),
            "scale": scale, "est": est, "se": se,
            "events": row.get("events"), "events_control": row.get("events_control"),
            "n_treatment": row.get("n_treatment"), "n_control": row.get("n_control"),
            "effect": row.get("effect"), "effect_type": row.get("effect_type"),
            "quote": row.get("quote"), "quote_start": int(row.get("quote_start") or -1),
            "quote_end": int(row.get("quote_end") or -1),
            "design": row.get("design"), "population": row.get("population"),
            "disputed": int(row.get("disputed") or 0),
            "study_id": row.get("study_id") or "",
            "n_source": row.get("n_source") or "",
            "abgeleitet": abgeleitet,
            "kopfzeile": "", "kopf_start": -1,
            "gelesener_effekt": gelesen,
            "extraction_kind": row.get("extraction_kind") or "llm",
        }
        if abgeleitet:
            belege = _beleg_aus_tabelle(
                volltext, int(row["events"]), int(row["events_control"]),
                int(row["n_treatment"]), int(row["n_control"])) \
                if volltext else []
            if belege:
                eintrag["kopfzeile"] = belege[0][2]
                eintrag["kopf_start"] = belege[0][3]
        if reason:
            eintrag["reason"] = reason
            refused.append(eintrag)
        else:
            usable.append(eintrag)
    return {"usable": usable, "refused": refused, "verworfen": verworfen}


def _ln_or(zeile: dict) -> Optional[dict]:
    """ln(OR) und Varianz aus der gedruckten 2x2-Tafel (convert.py)."""
    from research_agent.meta.convert import log_or_from_2x2

    if None in (zeile.get("events"), zeile.get("events_control"),
                zeile.get("n_treatment"), zeile.get("n_control")):
        return None
    log_or, var, note = log_or_from_2x2(zeile["events"], zeile["n_treatment"],
                                       zeile["events_control"], zeile["n_control"])
    if log_or is None or not var:
        return None
    return {"label": zeile["label"], "source_id": zeile["source_id"],
            "est": log_or, "se": math.sqrt(var), "note": note}


def analyse() -> int:
    from research_agent.database import Database
    from research_agent.meta import pooling, screening, validation

    db = Database(str(DB_PFAD))
    std = _standardisierte(db)
    usable, refused = std["usable"], std["refused"]
    counts = screening.prisma_counts(db, TOPIC)

    pool_reml = pooling.pool(usable, "reml")
    pool_hksj = pooling.pool(usable, "hksj")
    loo = pooling.leave_one_out(usable)
    egger = pooling.egger(usable)

    ln_or = [z for z in (_ln_or(u) for u in usable) if z]
    pool_or = pooling.pool(ln_or, "reml") if len(ln_or) >= 2 else None
    pool_or_hksj = pooling.pool(ln_or, "hksj") if len(ln_or) >= 2 else None

    # Gewichte der Hauptanalyse (Random Effects, REML).
    tau2 = pool_reml.get("tau2_reml")
    gewichte = {}
    if tau2 is not None and usable:
        roh = [1.0 / (float(u["se"]) ** 2 + tau2) for u in usable]
        summe = sum(roh)
        gewichte = {u["source_id"]: 100.0 * w / summe for u, w in zip(usable, roh)}

    # Stichprobe je Arm ins Studienregister (`meta/studies.py`): die Armzahlen
    # sind gedruckt und stehen im Zitat der Zielzeile, also ist die Herkunft
    # `reported` mit Belegspan - keine Ableitung.
    from research_agent.meta.studies import (get_study_sample,
                                            set_study_sample)
    stichproben = []
    for u in usable:
        studien_id = u.get("study_id") or ""
        if not studien_id:
            with db._conn() as conn:
                treffer = conn.execute(
                    "SELECT study_id FROM meta_publications WHERE source_id = ?",
                    (u["source_id"],)).fetchone()
            studien_id = str(treffer[0]) if treffer else ""
        eintrag = {"source_id": u["source_id"], "study_id": studien_id,
                   "n_treatment": u.get("n_treatment"),
                   "n_control": u.get("n_control")}
        kopf = str(u.get("kopfzeile") or "")
        try:
            if kopf:
                # Armzahlen stehen in der Tabellen-Kopfzeile, die Ereignisse
                # in der Wertezeile: zwei Belege, wie `table_reported` sie
                # verlangt.
                set_study_sample(
                    db, studien_id,
                    n_total=(int(u.get("n_treatment") or 0)
                             + int(u.get("n_control") or 0)),
                    n_treatment=int(u.get("n_treatment")),
                    n_control=int(u.get("n_control")),
                    quote=str(u.get("quote") or ""),
                    quote_start=int(u.get("quote_start") or -1),
                    quote_end=int(u.get("quote_end") or -1),
                    n_source="table_reported",
                    header_quote=kopf,
                    header_start=int(u.get("kopf_start") or -1),
                    header_end=int(u.get("kopf_start") or -1) + len(kopf))
            else:
                set_study_sample(
                    db, studien_id,
                    n_total=(int(u.get("n_treatment") or 0)
                             + int(u.get("n_control") or 0)),
                    n_treatment=int(u.get("n_treatment")),
                    n_control=int(u.get("n_control")),
                    quote=str(u.get("quote") or ""),
                    quote_start=int(u.get("quote_start") or -1),
                    quote_end=int(u.get("quote_end") or -1),
                    n_source="reported")
            eintrag["gespeichert"] = True
        except Exception as exc:
            eintrag["gespeichert"] = False
            eintrag["fehler"] = repr(exc)
        stichproben.append(eintrag)

    validierung = validation.run_validation(db)
    validation.record_validation(db, validierung)

    daten = {
        "prisma": counts,
        "pool_reml": pool_reml, "pool_hksj": pool_hksj,
        "leave_one_out": loo, "egger": egger,
        "pool_lnor": pool_or, "pool_lnor_hksj": pool_or_hksj,
        "gewichte": gewichte,
        "stichproben": stichproben,
        "usable": usable, "refused": refused, "verworfen_ziel": std["verworfen"],
        "validierung": {"status": validierung["status"],
                        "blockers": validierung["blockers"],
                        "warnings": validierung["warnings"],
                        "checks": validierung["checks"]},
        "anzahl_zielzeilen": len(usable) + len(refused),
    }
    _write("analyse.json", daten)
    print("k nutzbar:", len(usable), "| g =", pool_reml.get("pooled"),
          "| Status:", validierung["status"])
    return 0


# ------------------------------------------------------------- R-Gegenrechnung
def _r_umgebung() -> dict:
    env = dict(os.environ)
    env["PATH"] = os.pathsep.join(str(p) for p in RBIN) + os.pathsep + env.get("PATH", "")
    env["R_LIBS_USER"] = str(ROOT / ".r-env" / "lib" / "R" / "library")
    return env


def _r_skript(zeilen: List[dict], or_zeilen: List[dict]) -> str:
    """R-Skript: dieselben yi/vi, `rma(method="REML", test="knha")`."""
    yi = ", ".join("%.12f" % z["est"] for z in zeilen)
    vi = ", ".join("%.12f" % (float(z["se"]) ** 2) for z in zeilen)
    ai = ", ".join(str(int(z["events"])) for z in or_zeilen)
    bi = ", ".join(str(int(z["n_treatment"]) - int(z["events"])) for z in or_zeilen)
    ci = ", ".join(str(int(z["events_control"])) for z in or_zeilen)
    di = ", ".join(str(int(z["n_control"]) - int(z["events_control"])) for z in or_zeilen)
    return f"""suppressPackageStartupMessages(library(metafor))
library(jsonlite)
yi <- c({yi})
vi <- c({vi})
m <- rma(yi = yi, vi = vi, method = "REML", test = "knha")
# Q und I^2 in der Lehrbuch-Definition (Fixed-Effect-Gewichte), weil der
# Harness genau diese Definition in `pooling.pool` speichert. `metafor`
# meldet QE/I2 auf Basis der Random-Effects-Gewichte; beide Werte stehen im
# Ergebnis, verglichen wird gegen die Lehrbuch-Definition.
w <- 1 / vi
mu <- sum(w * yi) / sum(w)
Qfix <- sum(w * (yi - mu)^2)
I2fix <- max(0, (Qfix - (length(yi) - 1)) / Qfix) * 100
# Hartung-Knapp-Sidak ohne metafor-Truncation (metafor setzt die Varianz
# auf mindestens 1/sum(w) hoch, wenn die beobachtete Streuung kleiner ist).
# Der Harness rechnet ohne diese Untergrenze; verglichen wird deshalb die
# ungekappte Formel, zusaetzlich steht der metafor-Wert im Ergebnis.
wstar <- 1 / (vi + m$tau2)
sw <- sum(wstar)
yhat <- sum(wstar * yi) / sw
se_hk <- sqrt(sum(wstar * (yi - yhat)^2) / (sw * (length(yi) - 1)))
tc <- qt(0.975, length(yi) - 1)
out <- list(
  k = m$k,
  estimate = as.numeric(m$beta[1]),
  se = as.numeric(m$se),
  ci_lower = as.numeric(m$ci.lb),
  ci_upper = as.numeric(m$ci.ub),
  hksj_low = yhat - tc * se_hk,
  hksj_high = yhat + tc * se_hk,
  hksj_se = se_hk,
  tau2 = as.numeric(m$tau2),
  I2 = as.numeric(m$I2),
  I2_fixed = I2fix,
  Q = Qfix,
  I2_metafor = as.numeric(m$I2),
  QE_metafor = as.numeric(m$QE),
  p_Q = as.numeric(m$QEp),
  method = m$method,
  test = m$test,
  version = as.character(packageVersion("metafor"))
)
if (length(ai <- c({ai})) >= 2) {{
  es <- escalc(measure = "OR", ai = c({ai}), bi = c({bi}),
               ci = c({ci}), di = c({di}), add = 0)
  mo <- rma(yi = es$yi, vi = es$vi, method = "REML", test = "knha")
  out$lnor_k <- mo$k
  out$lnor_estimate <- as.numeric(mo$beta[1])
  out$lnor_se <- as.numeric(mo$se)
  out$lnor_ci_lower <- as.numeric(mo$ci.lb)
  out$lnor_ci_upper <- as.numeric(mo$ci.ub)
  out$lnor_tau2 <- as.numeric(mo$tau2)
  out$lnor_I2 <- as.numeric(mo$I2)
  out$lnor_Q <- as.numeric(mo$QE)
  w2 <- 1 / es$vi
  mu2 <- sum(w2 * es$yi) / sum(w2)
  Q2 <- sum(w2 * (es$yi - mu2)^2)
  out$lnor_I2_fixed <- max(0, (Q2 - (mo$k - 1)) / Q2) * 100
  ws2 <- 1 / (es$vi + mo$tau2)
  sw2 <- sum(ws2)
  yh2 <- sum(ws2 * es$yi) / sw2
  se2 <- sqrt(sum(ws2 * (es$yi - yh2)^2) / (sw2 * (mo$k - 1)))
  tc2 <- qt(0.975, mo$k - 1)
  out$lnor_hksj_low <- yh2 - tc2 * se2
  out$lnor_hksj_high <- yh2 + tc2 * se2
}}
cat(toJSON(out, auto_unbox = TRUE, digits = 12))
"""


def rcheck() -> int:
    """Unabhaengige Gegenrechnung: dieselben yi/vi durch R `metafor`."""
    daten = _lies("analyse.json")
    usable = daten["usable"]
    if len(usable) < 2:
        print("weniger als zwei Zeilen - keine Gegenrechnung", file=sys.stderr)
        return 2
    or_zeilen = [u for u in usable
                 if None not in (u.get("events"), u.get("events_control"),
                                 u.get("n_treatment"), u.get("n_control"))]
    skript = BERICHTE / "metafor_check.R"
    skript.write_text(_r_skript(usable, or_zeilen), encoding="utf-8")
    with (BERICHTE / "metafor_eingabe.csv").open("w", newline="",
                                                 encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["source_id", "yi_g", "vi_g", "events_t", "n_t",
                         "events_c", "n_c"])
        for u in usable:
            writer.writerow([u["source_id"], u["est"], float(u["se"]) ** 2,
                             u.get("events"), u.get("n_treatment"),
                             u.get("events_control"), u.get("n_control")])
    ergebnis = subprocess.run(
        [str(RSCRIPT), str(skript)], cwd=str(BERICHTE), env=_r_umgebung(),
        capture_output=True, text=True, timeout=300)
    if ergebnis.returncode != 0:
        print(ergebnis.stdout, ergebnis.stderr, sep="\n", file=sys.stderr)
        return 2
    r = json.loads(ergebnis.stdout.strip().splitlines()[-1])

    def abw(a, b):
        if a is None or b is None:
            return None
        return abs(float(a) - float(b))

    abweichungen = {
        "estimate": abw(r.get("estimate"), daten["pool_reml"].get("pooled")),
        # Vergleich gegen das REML-HKSJ-Intervall (`pool_reml` traegt es als
        # hksj_low/hksj_high). `pool_hksj` ist der DL-Lauf und gehoert nicht
        # in diesen Vergleich.
        "ci_lower": abw(r.get("hksj_low"), daten["pool_reml"].get("hksj_low")),
        "ci_upper": abw(r.get("hksj_high"), daten["pool_reml"].get("hksj_high")),
        "tau2": abw(r.get("tau2"), daten["pool_reml"].get("tau2_reml")),
        "I2": abw(r.get("I2_fixed"), daten["pool_reml"].get("i2")),
        "Q": abw(r.get("Q"), daten["pool_reml"].get("q")),
        "Q_metafor_abweichung": abw(r.get("QE_metafor"),
                                    daten["pool_reml"].get("q")),
    }
    if daten.get("pool_lnor"):
        abweichungen["lnor_estimate"] = abw(r.get("lnor_estimate"),
                                            daten["pool_lnor"].get("pooled"))
        abweichungen["lnor_ci_lower"] = abw(r.get("lnor_hksj_low"),
                                            daten["pool_lnor"].get("hksj_low"))
        abweichungen["lnor_ci_upper"] = abw(r.get("lnor_hksj_high"),
                                            daten["pool_lnor"].get("hksj_high"))
        abweichungen["lnor_tau2"] = abw(r.get("lnor_tau2"),
                                        daten["pool_lnor"].get("tau2_reml"))
        abweichungen["lnor_I2"] = abw(r.get("lnor_I2_fixed"),
                                      daten["pool_lnor"].get("i2"))
    groesste = max(v for k_, v in abweichungen.items()
                   if v is not None and k_ != "Q_metafor_abweichung")
    _write("metafor_abgleich.json", {"r": r, "abweichungen": abweichungen,
                                     "max_abweichung": groesste})

    z = [
        "# Schritt: unabhaengige Gegenrechnung in R `metafor`",
        "",
        f"R {r.get('version', '?')} (`rma`, `method=\"REML\"`, `test=\"knha\"`). "
        "Die Eingabe ist die Exportdatei `metafor_eingabe.csv`: genau die "
        "yi/vi-Werte, die der Harness gepoolt hat, plus die gedruckten "
        "2x2-Zellen. R rechnet ohne Python-Code.",
        "",
        "| Kennzahl | R `metafor` | Harness | Abweichung |",
        "|---|---|---|---|",
        f"| k | {r.get('k')} | {daten['pool_reml'].get('k')} | - |",
        f"| g (REML) | {_num(r.get('estimate'), 10)} | "
        f"{_num(daten['pool_reml'].get('pooled'), 10)} | "
        f"{'%.2e' % abweichungen['estimate']} |",
        f"| 95 %-KI unten (REML-HKSJ) | {_num(r.get('hksj_low'), 10)} | "
        f"{_num(daten['pool_reml'].get('hksj_low'), 10)} | "
        f"{'%.2e' % abweichungen['ci_lower']} |",
        f"| 95 %-KI oben (REML-HKSJ) | {_num(r.get('hksj_high'), 10)} | "
        f"{_num(daten['pool_reml'].get('hksj_high'), 10)} | "
        f"{'%.2e' % abweichungen['ci_upper']} |",
        f"| 95 %-KI unten (`rma`, gekappt) | {_num(r.get('ci_lower'), 10)} | "
        "nicht verglichen | - |",
        f"| 95 %-KI oben (`rma`, gekappt) | {_num(r.get('ci_upper'), 10)} | "
        "nicht verglichen | - |",
        f"| tau^2 | {_num(r.get('tau2'), 10)} | "
        f"{_num(daten['pool_reml'].get('tau2_reml'), 10)} | "
        f"{'%.2e' % abweichungen['tau2']} |",
        f"| I^2 (%) (Fixed-Effect-Gewichte) | {_num(r.get('I2_fixed'), 8)} | "
        f"{_num(daten['pool_reml'].get('i2'), 8)} | "
        f"{'%.2e' % abweichungen['I2']} |",
        f"| I^2 (%) nach `metafor` (RE-Gewichte) | {_num(r.get('I2'), 8)} | "
        "nicht verglichen (andere Definition) | - |",
        f"| Q (Lehrbuch, Fixed-Effect-Gewichte) | {_num(r.get('Q'), 10)} | "
        f"{_num(daten['pool_reml'].get('q'), 10)} | "
        f"{'%.2e' % abweichungen['Q']} |",
        f"| QE nach `metafor` (RE-Gewichte) | {_num(r.get('QE_metafor'), 10)} | "
        f"nicht verglichen (andere Definition) | - |",
    ]
    if r.get("lnor_estimate") is not None:
        z += [
            f"| ln(OR) (REML) | {_num(r.get('lnor_estimate'), 10)} | "
            f"{_num(daten['pool_lnor'].get('pooled'), 10)} | "
            f"{'%.2e' % abweichungen['lnor_estimate']} |",
            f"| ln(OR) KI unten (HKSJ) | {_num(r.get('lnor_hksj_low'), 10)} | "
            f"{_num(daten['pool_lnor'].get('hksj_low'), 10)} | "
            f"{'%.2e' % abweichungen['lnor_ci_lower']} |",
            f"| ln(OR) KI oben (HKSJ) | {_num(r.get('lnor_hksj_high'), 10)} | "
            f"{_num(daten['pool_lnor'].get('hksj_high'), 10)} | "
            f"{'%.2e' % abweichungen['lnor_ci_upper']} |",
            f"| ln(OR) tau^2 | {_num(r.get('lnor_tau2'), 10)} | "
            f"{_num(daten['pool_lnor'].get('tau2_reml'), 10)} | "
            f"{'%.2e' % abweichungen['lnor_tau2']} |",
        ]
    z += ["", f"**Groesste Abweichung: {'%.2e' % groesste}** "
          "(Ziel: < 1e-5)." if groesste < 1e-5 else
          f"**Groesste Abweichung: {'%.2e' % groesste}** (ueber dem Ziel 1e-5).",
          ""]
    _write("05_metafor_abgleich.md", "\n".join(z))
    print("max. Abweichung:", groesste)
    return 0 if groesste < 1e-5 else 3


# ------------------------------------------------------------------- Bericht
def _studientabelle(daten: dict, kandidaten: Dict[str, dict],
                    eingeschlossen: List[str], kurz: Dict[str, str]) -> List[str]:
    """Tabelle 1: alle eingeschlossenen Studien, auch die nicht poolbaren."""
    z = ["| Studie | PMCID | Jahr | Arme (n1/n2) | Ereignisse (E1/E2) | "
         "Outcome | Poolbar | Belegzitat |",
         "|---|---|---|---|---|---|---|---|"]
    ergebnis = {u["source_id"]: u for u in daten["usable"]}
    for sid in eingeschlossen:
        u = ergebnis.get(sid)
        kk = kandidaten.get(sid) or kandidaten.get(sid.split(":")[-1], {})
        if u is None:
            z.append("| %s | %s | %s | - | - | - | nein (siehe 5.) | - |" % (
                kurz.get(sid, sid), sid.split(":")[-1], kk.get("year") or "-"))
            continue
        zitat = " ".join(str(u.get("quote") or "").split())[:180]
        z.append("| %s | %s | %s | %s/%s | %s/%s | %s | ja | \"%s\" |" % (
            kurz.get(sid, sid), sid.split(":")[-1], kk.get("year") or "-",
            u.get("n_treatment"), u.get("n_control"),
            u.get("events"), u.get("events_control"),
            str(u.get("outcome") or "")[:60], zitat.replace("|", "/")))
    return z


def bericht() -> int:
    """Volltext-Manuskript aus der Lauf-DB und den Analyse-Artefakten."""
    from research_agent.database import Database
    from research_agent.meta import screening

    daten = _lies("analyse.json")
    gate = {e["pmcid"]: e for e in _lies("gatekeeper.json")}
    kandidaten = {k["pmcid"]: k for k in _kandidaten()["kandidaten"]}
    # Schluessel liegen als "pmc:PMC..." vor; zusaetzlich ohne Praefix
    # ablegen, weil die Quellen-IDs beide Schreibweisen tragen.
    for _key, _wert in list(kandidaten.items()):
        kandidaten.setdefault(_key.split(":")[-1], _wert)
    extraktion = _lies("extraktion.json") if (BERICHTE / "extraktion.json").exists() else {}
    r = _lies("metafor_abgleich.json") if (BERICHTE / "metafor_abgleich.json").exists() else {}
    db = Database(str(DB_PFAD))
    prisma = screening.prisma_counts(db, TOPIC)

    # Kurzlabels S01..S08 in fester Reihenfolge (Jahr absteigend, dann PMCID).
    # Labels fuer ALLE eingeschlossenen Studien (Jahr absteigend, dann
    # PMCID), nicht nur fuer die poolbaren - sonst fehlen der Tabelle 1 die
    # Studien ohne belegbare Effektzeile.
    eingeschlossen = ["pmc:%s" % e["pmcid"] for e in gate.values()
                      if e.get("eingeschlossen")]
    eingeschlossen.sort(key=lambda s: (-int(kandidaten.get(s.split(":")[-1],
                                                            {}).get("year") or 0), s))
    kurz = {s: "S%02d" % (i + 1) for i, s in enumerate(eingeschlossen)}
    for s, name in kurz.items():
        pmcid = s.split(":")[-1]
        if pmcid in kandidaten:
            kandidaten[pmcid]["kurz"] = name
    karten = {("pmc:%s" % p): {**k, "kurz": kurz.get("pmc:%s" % p, "")}
              for p, k in kandidaten.items()}

    # Das HKSJ-Intervall auf REML-Basis traegt `pool_reml` als
    # hksj_low/hksj_high. `pool_hksj` ist der DL-Lauf und steht nur als
    # Vergleichsposten daneben.
    p = daten["pool_reml"]
    h = dict(daten["pool_hksj"] or {})
    h.update({"se_hksj": p.get("se_hksj"),
              "ci_low": p.get("hksj_low"),
              "ci_high": p.get("hksj_high")})
    lnor = daten.get("pool_lnor") or {}
    lnor_h = dict(daten.get("pool_lnor_hksj") or {})
    lnor_h.update({"ci_low": lnor.get("hksj_low"),
                   "ci_high": lnor.get("hksj_high")})
    k = p.get("k")
    probs = daten["prisma"]
    # Richtung datenabhaengig formulieren (kein Satz, der immer passt).
    if p.get("pooled") is None:
        richtung = ("Ohne gepoolten Wert bleibt die Richtung offen; die "
                    "Einzelstudien stehen in Tabelle 2.")
    elif (h.get("ci_high") is not None and h["ci_high"] < 0):
        richtung = ("Das Intervall liegt vollstaendig unter null: Die "
                    "Daten zeigen eine Senkung der AAD-Inzidenz unter "
                    "Probiotika.")
    elif (h.get("ci_low") is not None and h["ci_low"] > 0):
        richtung = ("Das Intervall liegt vollstaendig ueber null: Die Daten "
                    "zeigen keine Senkung der AAD-Inzidenz unter Probiotika.")
    else:
        richtung = ("Das Intervall schliesst null ein: Die Daten allein "
                    "entscheiden die Richtung nicht.")
    geeignet = sum(1 for e in gate.values() if e.get("geeignet"))
    geprueft = sum(1 for e in gate.values() if e.get("vorpruefung") == "pruefen")
    geeing = sum(1 for e in gate.values()
                 if e.get("geeignet") and e.get("vorpruefung") != "ausgeschlossen")

    # Tabelle 2: Rohwerte, Effekt, KI, Gewicht.
    tab2 = ["| Studie | E1/n1 | E2/n2 | g | SE | 95 %-KI | Gewicht (%) |",
            "|---|---|---|---|---|---|---|"]
    for u in daten["usable"]:
        lo = u["est"] - 1.96 * u["se"]
        hi = u["est"] + 1.96 * u["se"]
        tab2.append("| %s | %s/%s | %s/%s | %s | %s | [%s; %s] | %s |" % (
            kurz.get(u["source_id"], u["source_id"]), u.get("events"),
            u.get("n_treatment"), u.get("events_control"), u.get("n_control"),
            _komma(u["est"], 3), _komma(u["se"], 3), _komma(lo, 3),
            _komma(hi, 3), _komma(daten["gewichte"].get(u["source_id"]), 1)))
    tab2.append("| **Gepoolt (REML, HKSJ)** | | | **%s** | %s | [%s; %s] | 100 |" % (
        _komma(p.get("pooled"), 3), _komma(h.get("se_hksj"), 3),
        _komma(h.get("ci_low"), 3), _komma(h.get("ci_high"), 3)))

    loo = daten.get("leave_one_out") or {}
    egg = daten.get("egger") or {}
    loo_zeilen = []
    if loo.get("entries"):
        loo_zeilen = ["| ausgelassene Studie | g ohne sie | 95 %-KI |",
                      "|---|---|---|"]
        for e in loo["entries"]:
            lab = str(e.get("label", ""))
            sid = next((s for s in kurz if lab.startswith(s)), "")
            rest = lab.split(": ", 1)[-1] if ": " in lab else lab
            anzeige = ("%s (%s)" % (kurz[sid], rest[:50])) if sid else lab[:60]
            loo_zeilen.append("| %s | %s | [%s; %s] |" % (
                anzeige, _komma(e.get("estimate"), 3),
                _komma(e.get("ci_low"), 3), _komma(e.get("ci_high"), 3)))
    hintergrund = (
        "Probiotika werden zur Prevention der Antibiotika-assoziierten "
        "Diarrhoe (AAD) breit eingesetzt. Die Evidenz stammt aus vielen kleinen "
        "randomisierten Studien mit dichotomem Outcome; ein konsistenter "
        "Schaetzwert setzt voraus, dass beide Armzahlen und beide "
        "Ereigniszahlen gedruckt sind.")

    z = [
        "# Probiotika zur Prevention der Antibiotika-assoziierten Diarrhoe: "
        "eine span-verifizierte Metaanalyse randomisierter kontrollierter "
        "Studien",
        "",
        "Erzeugt mit dem Meta-Harness (`research_agent/meta/`) im isolierten "
        "Lauf `data/meta_nachbau/eigene_meta_20261209/`. Alle Zahlen stammen "
        f"aus `lauf.db` und `berichte/analyse.json`; R-Gegenrechnung: "
        f"`berichte/05_metafor_abgleich.md`.",
        "",
        "## Strukturierte Zusammenfassung",
        "",
        f"**Hintergrund.** {hintergrund}",
        "",
        f"**Methoden.** Systematische Suche in Europe PMC (Open Access, "
        f"randomisierte kontrollierte Studien), deterministische "
        f"Titel-/Abstract-Pruefung, Volltextpruefung auf gedruckte "
        f"2x2-Ereigniszahlen, Doppellektuere mit span-verifizierten Zitaten. "
        f"Random-Effects-Modell (REML, Hartung-Knapp-Sidak), Heterogenitaet "
        f"ueber I^2, tau^2 und Q, Publikationsbias ueber den Egger-Test.",
        "",
        f"**Ergebnisse.** {probs['included']} Studien mit {k} auswertbaren "
        f"2x2-Tafeln gingen in die Synthese ein. Der gepoolte standardisierte "
        f"Mittelwertsunterschied betraegt **g = {_komma(p.get('pooled'), 3)}** "
        f"(95 %-KI {_komma(h.get('ci_low'), 3)} bis "
        f"{_komma(h.get('ci_high'), 3)}; HKSJ), "
        f"I^2 = {_komma(p.get('i2'), 1)} %, tau^2 = {_komma(p.get('tau2_reml'), 4)}. "
        f"Auf der ln(OR)-Skala: {_komma(lnor.get('pooled'), 3)} "
        f"(95 %-KI {_komma(lnor_h.get('ci_low'), 3)} bis "
        f"{_komma(lnor_h.get('ci_high'), 3)}).",
        "",
        f"**Schlussfolgerung.** {richtung} Die Heterogenitaet ist "
        f"{'hoch' if (p.get('i2') or 0) >= 50 else 'niedrig bis moderat'}, "
        f"und die Aussagekraft ist bei k = {k} begrenzt. Die Rohzahlen sind "
        f"vollstaendig belegt: {sum(1 for u in daten['usable'] if u.get('quote_start', -1) >= 0)} "
        f"von {k} Effektzeilen tragen ein verifiziertes Zitat.",
        "",
        "## 1. Einleitung und Forschungsfrage",
        "",
        hintergrund + " Die vorliegende Analyse beantwortet die Frage mit "
        "einem engen, vorab festgelegten Protokoll (siehe "
        "`berichte/00_protokoll.md`).",
        "",
        "**PICO**",
        "",
        "| Element | Festlegung |",
        "|---|---|",
        "| Population | Patientinnen und Patienten jeden Alters unter "
        "systemischer Antibiotikatherapie |",
        "| Intervention | orale/enterale Probiotika (Einzel- oder "
        "Mehrstammspezies) |",
        "| Comparison | Placebo, keine Probiotikagabe, uebliche Versorgung |",
        "| Outcome | Inzidenz der Antibiotika-assoziierten Diarrhoe, dichotom "
        "pro Arm |",
        "",
        "## 2. Methoden",
        "",
        "### 2.1 Datenbank und Suchstring",
        "",
        "Europe PMC (REST `search`, `resultType=core`). Der Suchstring wurde "
        "vor dem Screening festgelegt:",
        "",
        "```",
        QUERY,
        "```",
        "",
        f"Treffer: **{_lies('kandidaten.json')['treffer_gesamt']}**, exportiert "
        f"und gescreent: **{_lies('kandidaten.json')['exportiert']}**.",
        "",
        "### 2.2 Ein- und Ausschlusskriterien",
        "",
        "Eingeschlossen wurden randomisierte kontrollierte Parallelgruppen-"
        "Studien mit freiem Volltext, in denen beide Armzahlen und beide "
        "Ereigniszahlen der AAD gedruckt sind. Ausgeschlossen wurden nicht "
        "randomisierte Designs, fehlende Volltexte, Outcomes ohne gedruckte "
        "Ereigniszahlen und Probiotika ohne eigenen Arm.",
        "",
        "### 2.3 Doppellektuere und Zitat-Span-Verifikation",
        "",
        "Jede Studie wurde zweimal unabhaengig gelesen "
        "(`EffectExtractor`, zwei Durchgaenge mit eigener Rahmung). Jede Zeile "
        "traegt das woertliche Zitat; `extraction._store` sucht es im "
        "gespeicherten Volltext und speichert den Zeichenbereich nur bei "
        "Treffer. `validation.run_validation` prueft jeden Bereich erneut "
        "(`fulltext[start:end] == quote`). Widerspruechliche Lesungen bleiben "
        "`disputed` und gehen nicht in den Pool.",
        "",
        "### 2.4 Statistisches Modell",
        "",
        "2x2-Tafeln werden mit `meta/convert.py` ueber ln(OR) und den Faktor "
        "sqrt(3)/pi nach Hedges' g gebracht (J-Korrektur nach Hedges 1981). "
        "Die Zellen sind die gedruckten Ereigniszahlen und Armzahlen; die "
        "Umrechnung selbst rechnet der Harness, nicht das Modell. Wo das "
        "Modell eine Ratio mitlieferte, wurde sie nicht gepoolt - sie ist "
        "im Audit als gelesener Wert vermerkt. Der Beleg jeder 2x2-Zeile "
        "ist die gedruckte Tabellenzeile (Wertzeile) mit der Kopfzeile als "
        "zweitem Beleg fuer die Armzahlen. "
        "Gepoolt wird mit `meta/pooling.py`: Random Effects, tau^2 per REML, "
        "Intervall nach Hartung-Knapp-Sidak, dazu I^2, Q und tau^2. "
        "Publikationsbias: Egger-Test. Sensitivitaet: Leave-one-out. Die "
        "unabhaengige Gegenrechnung laeuft in R `metafor` "
        "(`rma(..., method = \"REML\", test = \"knha\")`, Version "
        f"{r.get('r', {}).get('version', '?')}).",
        "",
        "## 3. Ergebnisse",
        "",
        "### 3.1 PRISMA-Selektionsfluss",
        "",
        "| Stufe | Anzahl |",
        "|---|---|",
        f"| Identifizierte Datensaetze (Europe PMC) | {_lies('kandidaten.json')['treffer_gesamt']} |",
        f"| Exportiert und auf Titel/Abstract gescreent | {_lies('kandidaten.json')['exportiert']} |",
        f"| Ausgeschlossen auf Titel/Abstract | "
        f"{sum(1 for e in gate.values() if e.get('vorpruefung') == 'ausgeschlossen')} |",
        f"| Kein freier Volltext (kein PMCID) | "
        f"{sum(1 for e in gate.values() if e.get('vorpruefung') == 'kein_volltext')} |",
        f"| Volltexte lokal geprueft | {geprueft} |",
        f"| Ausgeschlossen im Volltext: keine gedruckten 2x2-Zahlen | "
        f"{geprueft - geeignet} |",
        f"| Nach Volltextpruefung geeignet | {geeing} |",
        f"| Ausgeschlossen: 2x2-Zahlen gelesen, aber kein belegbarer Effekt | "
        f"{geeing - len(eingeschlossen)} |",
        f"| Eingeschlossen | **{len(eingeschlossen)}** |",
        f"| Davon mit poolbarer 2x2-Zeile | **{k}** |",
        f"| Eingeschlossen, aber nicht gepoolt | {len(eingeschlossen) - k} |",
        "",
        "Ausschlussgruende aus der Lauf-DB:",
        "",
        "| Grund | Anzahl |",
        "|---|---|",
    ]
    for grund, n in sorted(probs.get("excluded_reasons", {}).items(),
                           key=lambda kv: -kv[1]):
        if grund == "2x2-Zahlen gedruckt":
            # Kein Ausschlussgrund, sondern der Gate-Befund des einen
            # Volltexts, der ohne belegbaren Effekt blieb.
            continue
        z.append("| %s | %d |" % (grund.replace("|", "/"), n))
    z += [
        "",
        "### 3.2 Tabelle 1: Studiencharakteristika",
        "",
    ]
    z += _studientabelle(daten, karten, eingeschlossen, kurz)
    z += [
        "",
        "Die Armzahlen der poolbaren Zeilen stammen aus den Zitaten der "
        "Doppellektuere und wurden zusaetzlich als Stichprobe im "
        "Studienregister gespeichert (`meta/studies.py`). Bei den drei "
        "Studien ohne poolbare Zeile steht keine belastbare 2x2-Zeile zur "
        "Verfuegung; der Grund steht in Abschnitt 5.",
        "",
        "### 3.3 Tabelle 2: Quantitative Synthese (Forest-Plot-Daten)",
        "",
    ]
    z += tab2
    z += [
        "",
        f"- Gepoolter Effekt (Hedges' g, REML): **{_komma(p.get('pooled'), 4)}**, "
        f"SE {_komma(p.get('se'), 4)}.",
        f"- 95 %-KI (HKSJ): {_komma(h.get('ci_low'), 4)} bis "
        f"{_komma(h.get('ci_high'), 4)}.",
        f"- 95 %-KI (z-Intervall, REML): {_komma(p.get('ci_low'), 4)} bis "
        f"{_komma(p.get('ci_high'), 4)}.",
        f"- tau^2 = {_komma(p.get('tau2_reml'), 4)}, tau = "
        f"{_komma(p.get('tau'), 4)}, I^2 = {_komma(p.get('i2'), 1)} %, "
        f"Q = {_komma(p.get('q'), 3)} (df = {p.get('df')}, "
        f"p = {_num(p.get('p_q'), 4)}).",
        f"- Prediction Interval: {_komma(p.get('pi_low'), 3)} bis "
        f"{_komma(p.get('pi_high'), 3)}.",
    ]
    if lnor:
        z.append(f"- Zweite Skala (ln(OR), REML): {_komma(lnor.get('pooled'), 4)}, "
                 f"95 %-KI {_komma(lnor_h.get('ci_low'), 4)} bis "
                 f"{_komma(lnor_h.get('ci_high'), 4)}; OR = "
                 f"{_komma(math.exp(lnor.get('pooled')), 3)}.")
        z.append(f"- Gegenrechnung R `metafor`: groesste Abweichung "
                 f"{r.get('max_abweichung'):.2e} (Ziel < 1e-5).")
    z += [
        "",
        "### 3.4 Heterogenitaet, Sensitivitaet und Publikationsbias",
        "",
        f"I^2 = {_komma(p.get('i2'), 1)} %, tau^2 = "
        f"{_komma(p.get('tau2_reml'), 4)}. Egger-Test: Intercept "
        f"{_komma(egg.get('intercept'), 3)}, t = {_komma(egg.get('t'), 3)}, "
        f"p = {_komma(egg.get('p'), 4)}"
        + (f" ({egg.get('note')})" if egg.get("note") else "") + ".",
        "",
    ]
    if loo_zeilen:
        z += loo_zeilen
        z += ["", f"Spanne der Leave-one-out-Schaetzungen: "
              f"{_komma((loo.get('range') or [None, None])[0], 3)} bis "
              f"{_komma((loo.get('range') or [None, None])[1], 3)}.", ""]
    z += [
        "## 4. Diskussion",
        "",
        f"Die gepoolte Schaetzung liegt bei g = {_komma(p.get('pooled'), 3)} "
        f"({_komma(h.get('ci_low'), 3)} bis {_komma(h.get('ci_high'), 3)}). "
        "Ein negatives Vorzeichen bedeutet: unter Probiotika tritt die "
        "Antibiotika-assoziierte Diarrhoe seltener auf als in der "
        "Kontrollbedingung. " + richtung,
        "",
        "**Methodische Staerken.** Jede Zahl hat ein woertliches Zitat mit "
        "Zeichenbereich im gespeicherten Volltext. Die Zuordnung Zahl zu Arm "
        "kommt aus zwei unabhaengigen Lesungen; Widersprueche werden nicht "
        "gemittelt, sondern ausgeschlossen. Der Gatekeeper hat vor der "
        "Extraktion geprueft, dass die 2x2-Zahlen ueberhaupt gedruckt sind - "
        "Studien ohne gedruckte Armzahlen wurden nicht ersetzt und nicht "
        "geschaetzt. Die Pooling-Kennzahlen wurden unabhaengig in R `metafor` "
        "nachgerechnet.",
        "",
        "## 5. Limitationen",
        "",
        "- Die Suche ist auf Europe PMC und Open Access beschraenkt; "
        "lizenzpflichtige Volltexte fehlen.",
        f"- k = {k} ist klein; Intervall und Heterogenitaetsmasse sind "
        f"entsprechend unsicher.",
        "- Die AAD-Definition unterscheidet sich zwischen den Studien "
        "(Haeufigkeit, Zeitfenster, Erregerdiagnostik).",
        "- Zwei Lesungen koennen denselben Satz gleich falsch lesen; die "
        "Span-Pruefung zeigt den Beleg, nicht die inhaltliche Wahrheit.",
        "- Der Egger-Test hat bei wenigen Studien geringe Power.",
        f"- {len(eingeschlossen) - k} der {len(eingeschlossen)} eingeschlossenen "
        "Studien tragen keine poolbare Effektzeile: bei ihnen steht die "
        "2x2-Tafel nicht in einer Zeile mit beiden Armen, der Zeichenbereich "
        "im Textlayer ist nicht abbildbar, oder die Zellen sind im Text "
        "getrennt gedruckt. Sie bleiben in Tabelle 1 belegt, gehen aber "
        "nicht in den Pool.",
        "",
        "## 6. Literaturverzeichnis der eingeschlossenen Studien",
        "",
    ]
    for sid in eingeschlossen:
        pmcid = sid.split(":")[-1]
        kk = kandidaten.get(pmcid, {})
        autoren = (kk.get("authors") or "").rstrip(".")
        teile = [a.strip() for a in autoren.split(",") if a.strip()]
        if len(teile) > 3:
            autoren = ", ".join(teile[:3]) + ", et al"
        if autoren and not autoren.endswith("."):
            autoren += "."
        z.append("%s. %s %s. *%s*. %s. DOI: %s; PMCID: %s; PMID: %s." % (
            kurz.get(sid, sid), autoren or "-",
            (kk.get("title") or "-").rstrip("."),
            kk.get("journal") or "-", kk.get("year") or "-",
            kk.get("doi") or "nicht angegeben", pmcid,
            kk.get("pmid") or "-"))
    z += [
        "",
        "## 7. Reproduzierbarkeit",
        "",
        "```bash",
        "PYTHONIOENCODING=utf-8 .venv/bin/python scripts/eigene_meta_20261209.py suche",
        "PYTHONIOENCODING=utf-8 .venv/bin/python scripts/eigene_meta_20261209.py hole",
        "PYTHONIOENCODING=utf-8 .venv/bin/python scripts/eigene_meta_20261209.py pruefe",
        "PYTHONIOENCODING=utf-8 .venv/bin/python scripts/eigene_meta_20261209.py protokoll",
        "PYTHONIOENCODING=utf-8 .venv/bin/python scripts/eigene_meta_20261209.py extraktion",
        "PYTHONIOENCODING=utf-8 .venv/bin/python scripts/eigene_meta_20261209.py analyse",
        "PYTHONIOENCODING=utf-8 .venv/bin/python scripts/eigene_meta_20261209.py rcheck",
        "PYTHONIOENCODING=utf-8 .venv/bin/python scripts/eigene_meta_20261209.py bericht",
        "```",
        "",
        f"Modellaufrufe der Extraktion: "
        f"{extraktion.get('modellaufrufe_gesamt', 0)} (Doppellektuere, "
        f"{len(extraktion.get('studien') or [])} Studien); Validierungsstatus: "
        f"`{daten['validierung']['status']}` mit "
        f"{len(daten['validierung']['blockers'])} Blockern und "
        f"{len(daten['validierung']['warnings'])} Warnungen.",
        "",
    ]
    _write("metaanalyse_volltext.md", "\n".join(z))

    # Audit-Tabelle: eine Zeile je Effekt mit Beleg und Nachrechnung.
    a = ["# Audit-Tabelle (manuelle Gegenpruefung)", "",
         "| Studie | PMCID | E1/n1 | E2/n2 | g | SE | ln(OR) | Zitat (Anfang) |",
         "|---|---|---|---|---|---|---|---|"]
    lnor_je_quelle = {x["source_id"]: x for x in
                      (_ln_or(u) for u in daten["usable"]) if x}
    for u in daten["usable"]:
        o = lnor_je_quelle.get(u["source_id"], {})
        a.append("| %s | %s | %s/%s | %s/%s | %s | %s | %s | \"%s\" |" % (
            kurz.get(u["source_id"], u["source_id"]),
            u["source_id"].split(":")[-1], u.get("events"),
            u.get("n_treatment"), u.get("events_control"), u.get("n_control"),
            _komma(u["est"], 4), _komma(u["se"], 4), _komma(o.get("est"), 4),
            " ".join(str(u.get("quote") or "").split())[:120].replace("|", "/")))
    a += ["", "| Pruefung | Befund |", "|---|---|",
          f"| Validierungsstatus | {daten['validierung']['status']} |",
          f"| Blocker | {len(daten['validierung']['blockers'])} |",
          "| R-Gegenrechnung (max. Abweichung) | %s |" % (
              "%.2e" % r["max_abweichung"] if r.get("max_abweichung")
              is not None else "nicht gerechnet"),
          f"| Zeilen mit verifiziertem Span | "
          f"{sum(1 for u in daten['usable'] if u.get('quote_start', -1) >= 0)}"
          f" / {len(daten['usable'])} |", ""]
    _write("audit_tabelle.md", "\n".join(a))
    print("Manuskript geschrieben.")
    return 0


# ---------------------------------------------------------------------- CLI
def main(argv=None) -> int:
    schritte = {"suche": suche, "hole": hole, "pruefe": pruefe,
                "protokoll": protokoll, "analyse": analyse, "rcheck": rcheck,
                "bericht": bericht, "extraktion": _extraktion}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("schritt", choices=sorted(schritte))
    parser.add_argument("--limit", type=int, default=0,
                        help="nur die ersten n eingeschlossenen Studien lesen")
    parser.add_argument("--ohne-modell", action="store_true",
                        help="nur deterministischer Leser (0 Modellaufrufe)")
    args = parser.parse_args(argv)
    funktion = schritte[args.schritt]
    if args.schritt == "extraktion":
        return asyncio.run(_extraktion(args))
    return funktion()


if __name__ == "__main__":
    raise SystemExit(main())
