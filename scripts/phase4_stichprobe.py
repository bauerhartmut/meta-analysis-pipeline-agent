#!/usr/bin/env python3
"""Phase E4: stratifizierte Stichprobe fuer die Arm-Level-Validierung.

Legt 20 Arme aus den 88 distinkten Armen (22 Zeilen) der Table 2 fest -
**vor** jeder Wertlesung. Table 3 ist eine wertegleiche Dublette und zaehlt
nicht als unabhaengige Beobachtung.

Auswahlregel (reproduzierbar):

1. Rahmen: alle Arme mit ``tabelle == "Table 2"`` (88 Arme, 22 Zeilen).
2. Schicht: ``(study, layout, faktor, level)`` mit ``layout`` in
   {``inline``, ``zweiszeilig``}. 24 Schichten.
3. Zuteilung nach groesstem Rest (Proportionalitaet, Summe 20).
4. Innerhalb einer Schicht: Reihenfolge aus ``random.Random(20261129)``;
   bevorzugt wird ein Arm, dessen Outcome noch nicht in der Stichprobe ist.
5. Hoechstens zwei Arme je Zeile.

Das Skript liest **keine** Messwerte: ``mittelwert``/``streuung`` werden weder
ausgegeben noch zum Sortieren verwendet. Sortiert wird nach Struktur
(Tabelle, Study, Layout, Faktor, Stufe, y, x).

Aufruf:
    .venv/bin/python.exe scripts/phase4_stichprobe.py
"""

from __future__ import annotations

import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research_agent.meta.pdf_text import normalize as pdf_normalize  # noqa: E402
from research_agent.research.pdf_content import (  # noqa: E402
    content_operationen, msd_zellen_contentstream, paare_der_zeile, zeilen_bilden,
)

BASE = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431"
STUDIEN = BASE / "primaerstudien"
ZIEL = BASE / "daten" / "phase4_stichprobe.json"
BERICHT = BASE / "phase4_stichprobe.md"

SEED = 20261129
N = 20
TABELLE = "Table 2"
SEITE = 7


def layout_der_zelle(zelle) -> str:
    return "zweiszeilig" if zelle.label_unterzeile_tiefe > 0 else "inline"


def main() -> int:
    from pypdf import PdfReader

    pdf = STUDIEN / "S004.pdf"
    txt = pdf.with_suffix(".txt")
    text = (pdf_normalize(txt.read_text(encoding="utf-8", errors="replace"))
            if txt.exists() else "")
    reader = PdfReader(str(pdf))
    seite = reader.pages[SEITE - 1]
    ops, do_anzahl = content_operationen(reader, seite)
    zeilen = zeilen_bilden(ops)

    arme = [z for z in msd_zellen_contentstream(str(pdf), text)
            if z.tabelle == TABELLE]
    if len(arme) != 88:
        print("WARNUNG: erwartet 88 Arme, gefunden", len(arme))

    # Layoutmerkmale je Grundlinie (nur Struktur, keine Werte).
    merkmale = {}
    for zeile in zeilen:
        paare = paare_der_zeile(zeile["stuecke"])
        if not paare:
            continue
        erste_x = min(p["x"] for p in paare)
        merkmale[round(zeile["y"], 2)] = {
            "getrennte_stuecke": sum(1 for p in paare if len(p["stuecke"]) > 1),
            "hochgestellt": sum(
                1 for o in ops
                if 0 < o["y"] - zeile["y"] <= 9 and o["effektiv"] <= 7.5
                and o["x"] >= erste_x and o["text"].strip()),
        }

    eintraege = []
    for zelle in arme:
        key = round(zelle.paar_y, 2)
        merkmal = merkmale.get(key, {})
        eintraege.append({
            "id": "",
            "tabelle": zelle.tabelle,
            "seite": SEITE,
            "study": zelle.study,
            "zeile": zelle.zeile,
            "layout": layout_der_zelle(zelle),
            "faktor": zelle.faktor,
            "level": zelle.level,
            "paar_y": key,
            "paar_x": zelle.paar_x,
            "getrennte_stuecke": merkmal.get("getrennte_stuecke", 0),
            "hochgestellt": merkmal.get("hochgestellt", 0),
        })

    schichten = defaultdict(list)
    for eintrag in eintraege:
        schichten[(eintrag["study"], eintrag["layout"], eintrag["faktor"],
                   eintrag["level"])].append(eintrag)

    rng = random.Random(SEED)
    reihenfolge = sorted(schichten)
    rng_order = {s: rng.random() for s in reihenfolge}
    for s in reihenfolge:
        schichten[s].sort(key=lambda e: (e["zeile"], e["paar_y"], e["paar_x"]))
        rng.shuffle(schichten[s])

    # Zwei-Stufen-Quote: erst nach Layout (die schwierigen zweizeiligen Faelle
    # proportional halten), dann innerhalb des Layouts nach Schicht.
    layout_groesse = Counter()
    for s in reihenfolge:
        layout_groesse[s[1]] += len(schichten[s])
    roh = {l: layout_groesse[l] * N / len(eintraege) for l in layout_groesse}
    layout_quote = {l: int(roh[l]) for l in layout_groesse}
    rest = N - sum(layout_quote.values())
    for l in sorted(layout_groesse, key=lambda x: -(roh[x] - int(roh[x]))):
        if rest <= 0:
            break
        layout_quote[l] += 1
        rest -= 1
    # Ganzzahlige Quote je Schicht (groesster Rest innerhalb des Layouts).
    quote = {}
    for layout in layout_groesse:
        gruppe = [s for s in reihenfolge if s[1] == layout]
        roh_s = {s: layout_quote[layout] * len(schichten[s])
                 / layout_groesse[layout] for s in gruppe}
        basis = {s: int(roh_s[s]) for s in gruppe}
        uebrig = layout_quote[layout] - sum(basis.values())
        for s in sorted(gruppe, key=lambda x: (-(roh_s[x] - int(roh_s[x])),
                                               rng_order[x])):
            if uebrig <= 0:
                break
            basis[s] += 1
            uebrig -= 1
        quote.update(basis)

    pro_zeile = Counter()
    pro_outcome = Counter()
    auswahl = []

    def nimm(s):
        """Ersten zulaessigen Arm der Schicht nehmen (cap 2 je Zeile)."""
        gewaehlt = None
        for e in schichten[s]:
            if pro_zeile[(e["study"], e["zeile"])] >= 2:
                continue
            if pro_outcome[e["zeile"]] == 0:
                gewaehlt = e
                break
        if gewaehlt is None:
            for e in schichten[s]:
                if pro_zeile[(e["study"], e["zeile"])] < 2:
                    gewaehlt = e
                    break
        if gewaehlt is None:
            return False
        schichten[s].remove(gewaehlt)
        pro_zeile[(gewaehlt["study"], gewaehlt["zeile"])] += 1
        pro_outcome[gewaehlt["zeile"]] += 1
        auswahl.append(gewaehlt)
        return True

    for s in reihenfolge:
        for _ in range(quote.get(s, 0)):
            if not nimm(s):
                break
    # Rest auffuellen, falls eine Schicht durch das Zeilenlimit nicht liefert.
    while len(auswahl) < N:
        offen = [s for s in reihenfolge if schichten[s]]
        if not offen:
            break
        if not any(nimm(s) for s in offen):
            break

    auswahl.sort(key=lambda e: (e["study"], e["paar_y"], e["paar_x"]))
    for nummer, eintrag in enumerate(auswahl, start=1):
        eintrag["id"] = "E4-%02d" % nummer

    deckung = {
        "studies": dict(Counter(e["study"] for e in auswahl)),
        "faktoren": dict(Counter(e["faktor"] for e in auswahl)),
        "level": dict(Counter(e["level"] for e in auswahl)),
        "layouts": dict(Counter(e["layout"] for e in auswahl)),
        "outcomes": len({e["zeile"] for e in auswahl}),
        "zeilen": len({(e["study"], e["zeile"]) for e in auswahl}),
        "mit_getrennten_stuecken": sum(
            1 for e in auswahl if e["getrennte_stuecke"]),
        "mit_hochgestellt": sum(1 for e in auswahl if e["hochgestellt"]),
    }

    daten = {
        "rahmen": {
            "tabelle": TABELLE,
            "seite": SEITE,
            "distinkte_arme": len(eintraege),
            "distinkte_zeilen": len({(e["study"], e["zeile"]) for e in eintraege}),
            "table3_ausgeschlossen": "wertegleiche Dublette von Table 2",
            "auswahl_getroffen": len(auswahl),
            "seed": SEED,
            "layout_quote": dict(layout_quote),
            "schicht_quote": {"%s|%s|%s|%s" % s: v for s, v in quote.items()},
            "regel": ("zwei-stufig: Layout proportional, dann Schicht "
                      "(study, faktor, level) nach groesstem Rest; hoechstens "
                      "2 Arme je Zeile; bevorzugt neues Outcome"),
        },
        "deckung": deckung,
        "arme": auswahl,
        "nicht_gelesen": ("Mittelwert und Streuung wurden bei der Auswahl nicht "
                          "gelesen, ausgegeben oder sortiert."),
        "do_operationen_seite": do_anzahl,
    }
    ZIEL.write_text(json.dumps(daten, ensure_ascii=False, indent=2),
                    encoding="utf-8")

    md = ["# Phase E4: Stichprobe (vor der Pruefung festgelegt)", "",
          "Rahmen: %d distinkte Arme in %d Zeilen der %s (S. %d). Table 3 ist"
          % (daten["rahmen"]["distinkte_arme"], daten["rahmen"]["distinkte_zeilen"],
             TABELLE, SEITE),
          "eine wertegleiche Dublette und wird nicht als unabhaengige",
          "Beobachtung gezaehlt.", "",
          "Auswahl: %d Arme, Seed %d, Schichtung `(study, layout, faktor,"
          % (len(auswahl), SEED),
          "level)`, Zuteilung nach groesstem Rest, hoechstens zwei Arme je",
          "Zeile, bevorzugt ein noch nicht vertretenes Outcome.", "",
          "Mittelwert und Streuung wurden bei der Auswahl **nicht** gelesen;",
          "sortiert wurde nach Struktur (Study, y, x).", "",
          "## Deckung", "",
          "| Merkmal | Verteilung |", "|---|---|"]
    for feld in ("studies", "faktoren", "level", "layouts"):
        md.append("| %s | %s |" % (feld, ", ".join(
            "%s: %d" % (k, v) for k, v in sorted(deckung[feld].items()))))
    md += ["| distinkte Outcomes | %d |" % deckung["outcomes"],
           "| distinkte Zeilen | %d |" % deckung["zeilen"],
           "| Arme mit getrennten M/(SD)-Stuecken | %d |"
           % deckung["mit_getrennten_stuecken"],
           "| Arme mit hochgestellten Zeichen | %d |" % deckung["mit_hochgestellt"],
           "", "## Die 20 Arme", "",
           "| ID | Study | Zeile | Layout | Faktor | Stufe | x | y |",
           "|---|---|---|---|---|---|---:|---:|"]
    for eintrag in auswahl:
        md.append("| %s | %s | %s | %s | %s | %s | %.2f | %.2f |" % (
            eintrag["id"], eintrag["study"], eintrag["zeile"],
            eintrag["layout"], eintrag["faktor"], eintrag["level"],
            eintrag["paar_x"], eintrag["paar_y"]))
    BERICHT.write_text("\n".join(md) + "\n", encoding="utf-8")

    print("Stichprobe:", len(auswahl), "von", len(eintraege), "Armen")
    print("Deckung:", deckung)
    print("geschrieben:", ZIEL.name, "und", BERICHT.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
