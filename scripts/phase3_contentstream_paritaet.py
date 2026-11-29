#!/usr/bin/env python3
"""Phase E3: Paritaets- und Validierungspruefung des Content-Stream-Pfads.

Read-only. Kein Gold wird veraendert, kein Scoring, kein Netz, kein
Modellaufruf. Geprueft wird:

1. Paritaet gegen die eingefrorene Phase-D2-Ausgabe (Visitor, 120 Zellen):
   jede Zelle muss ueber einen stabilen Schluessel wiederzufinden sein und
   Faktor, Stufe und Zeilenlabel erhalten.
2. Die Differenz (erwartet 56 Zellen) wird einzeln ausgewiesen und erklaert.
3. Outcome-Validierung getrennt von Faktor und Stufe: Zeilenlabels werden
   unabhaengig rekonstruiert; offene Zellen tragen einen Grund.
4. Praezision gegen die eingefrorene Effekt-Goldtabelle (effects_raw.csv,
   S004: 2 Effekte) - nur Rohwerte, kein Goldstandard wird angepasst.

Aufruf:
    .venv/bin/python.exe scripts/phase3_contentstream_paritaet.py
"""

from __future__ import annotations

import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research_agent.meta.pdf_text import normalize as pdf_normalize  # noqa: E402
from research_agent.research.pdf_content import (  # noqa: E402
    msd_zellen_contentstream,
)
from research_agent.research.table_msd import msd_zellen_aus_pdf  # noqa: E402

BASE = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431"
STUDIEN = BASE / "primaerstudien"
FROZEN = BASE / "daten" / "phase3_geometrie.json"
GOLD = BASE / "daten" / "effects_raw.csv"
ZIEL = BASE / "daten" / "phase3_contentstream_paritaet.json"
BERICHT = BASE / "phase3_contentstream_paritaet_report.md"
TABELLEN = ("Table 2", "Table 3")


def norm(text: str) -> str:
    """Vergleichsform fuer Labels: Kleinschreibung, Bindestriche als Trenner."""
    roh = re.sub(r"[-\u2013\u2014]", " ", text or "")
    return re.sub(r"\s+", " ", roh).strip().lower()


def schluessel(zelle: dict) -> tuple:
    """Stabiler Schluessel ueber Tabelle, Block, Position und Druckwert."""
    return (zelle["tabelle"], zelle["study"], round(float(zelle["paar_x"]), 1),
            zelle["mittelwert"], zelle["streuung"])


def zaehle(zellen) -> dict:
    gruende = Counter()
    regeln = Counter()
    for zelle in zellen:
        if zelle.abstention:
            gruende[zelle.abstention.split(" (")[0].split(":")[0]] += 1
        if zelle.zeile:
            regeln[zelle.label_regel.split(" (")[0]] += 1
    return {
        "zellen": len(zellen),
        "mit_faktor_level": sum(1 for z in zellen if z.faktor and z.level),
        "mit_outcome": sum(1 for z in zellen if z.zeile),
        "vollstaendig": sum(1 for z in zellen if z.arm),
        "offen_mit_grund": sum(1 for z in zellen if not z.arm and z.abstention),
        "offen_ohne_grund": sum(1 for z in zellen if not z.arm and not z.abstention),
        "abstention_gruende": dict(gruende),
        "label_regeln": dict(regeln),
    }


def lade_frozen() -> list:
    daten = json.loads(FROZEN.read_text(encoding="utf-8"))
    for studie in daten["studien"]:
        if studie["studie"] == "S004":
            return studie["alle"]
    return []


def gold_zeilen() -> list:
    with GOLD.open(encoding="utf-8-sig", newline="") as datei:
        leser = csv.DictReader(datei, delimiter=";")
        return [r for r in leser if (r.get("Study_ID") or "").strip() == "S004"]


def gold_abgleich(zellen) -> list:
    """Rohwerte der Goldtabelle gegen die Armpaare der Extraktion halten.

    Verglichen wird nur, was gedruckt dasteht (M und SD als Text). Welcher
    Faktor das Goldpaar traegt, wird nicht angenommen, sondern gesucht: das
    Paar muss in genau einer Faktorgruppe liegen (Human = Kontrolle,
    AI = Behandlung laut Goldtabelle).
    """
    ergebnis = []
    for zeile in gold_zeilen():
        outcome = (zeile.get("Outcome variable") or "").strip()
        kontrolle = ((zeile.get("M_control") or "").strip(),
                     (zeile.get("SD_control") or "").strip())
        behandlung = ((zeile.get("M_treatment") or "").strip(),
                      (zeile.get("SD_treatment") or "").strip())
        kandidaten = [z for z in zellen if norm(z.zeile) == norm(outcome)]
        gruppen = defaultdict(list)
        for zelle in kandidaten:
            gruppen[(zelle.tabelle, zelle.study)].append(zelle)
        treffer = []
        for (tabelle, study), zellen_block in sorted(gruppen.items()):
            for faktor in sorted({z.faktor for z in zellen_block if z.faktor}):
                arme = {z.level: z for z in zellen_block if z.faktor == faktor}
                if "Human" not in arme or "AI" not in arme:
                    continue
                ist_kontrolle = (arme["Human"].mittelwert,
                                 arme["Human"].streuung) == kontrolle
                ist_behandlung = (arme["AI"].mittelwert,
                                  arme["AI"].streuung) == behandlung
                if ist_kontrolle and ist_behandlung:
                    treffer.append({"tabelle": tabelle, "study": study,
                                    "zeile": arme["Human"].zeile,
                                    "faktor": faktor,
                                    "kontrolle": list(kontrolle),
                                    "behandlung": list(behandlung)})
        je_tabelle = Counter(t["tabelle"] for t in treffer)
        ergebnis.append({
            "outcome_gold": outcome,
            "kontrolle_gold": list(kontrolle),
            "behandlung_gold": list(behandlung),
            "kandidatenzellen": len(kandidaten),
            "treffer": treffer,
            "eindeutig": bool(treffer) and all(v == 1 for v in je_tabelle.values()),
        })
    return ergebnis


def s001_vergleich() -> dict:
    """S001 getrennt: Baseline-Layouttext gegen Content-Stream."""
    pdf = STUDIEN / "S001.pdf"
    if not pdf.exists():
        return {}
    txt = pdf.with_suffix(".txt")
    text = (pdf_normalize(txt.read_text(encoding="utf-8", errors="replace"))
            if txt.exists() else "")
    basis = msd_zellen_aus_pdf(str(pdf), text)
    neu = msd_zellen_contentstream(str(pdf), text)
    return {
        "baseline_zellen": len(basis),
        "baseline_eindeutig": sum(1 for z in basis if z.arm),
        "contentstream_zellen": len(neu),
        "contentstream_faktor_level": sum(1 for z in neu if z.faktor and z.level),
        "contentstream_outcome": sum(1 for z in neu if z.zeile),
        "contentstream_eindeutig": sum(1 for z in neu if z.arm),
        "abstention_gruende": dict(Counter(
            z.abstention.split(" (")[0].split(":")[0]
            for z in neu if z.abstention)),
    }


def tabellen_dublette(zellen) -> dict:
    """Sind Table 2 und Table 3 zellgleich? (Befund der Quelle, kein Fehler)"""
    index = defaultdict(dict)
    for zelle in zellen:
        index[zelle.tabelle][(zelle.study, norm(zelle.zeile),
                              zelle.faktor, zelle.level)] = (zelle.mittelwert,
                                                             zelle.streuung)
    links, rechts = index.get("Table 2", {}), index.get("Table 3", {})
    gemeinsam = set(links) & set(rechts)
    gleich = sum(1 for k in gemeinsam if links[k] == rechts[k])
    return {"zellen_table2": len(links), "zellen_table3": len(rechts),
            "gemeinsame_schluessel": len(gemeinsam),
            "wertegleich": gleich,
            "nur_table2": len(set(links) - set(rechts)),
            "nur_table3": len(set(rechts) - set(links))}


def main() -> int:
    pdf = STUDIEN / "S004.pdf"
    if not pdf.exists():
        print("fehlt:", pdf)
        return 2
    txt = pdf.with_suffix(".txt")
    text = (pdf_normalize(txt.read_text(encoding="utf-8", errors="replace"))
            if txt.exists() else "")

    neu = msd_zellen_contentstream(str(pdf), text)
    frozen = lade_frozen()

    neu_index = {schluessel(z.to_dict()): z for z in neu}
    frozen_index = {schluessel(z): z for z in frozen}
    neu_doppelt = [k for k, v in Counter(schluessel(z.to_dict()) for z in neu).items()
                   if v > 1]
    frozen_doppelt = [k for k, v in Counter(schluessel(z) for z in frozen).items()
                      if v > 1]

    fehlend, gefunden, verloren, label_abweichung = [], [], [], []
    for key, alt in frozen_index.items():
        zelle = neu_index.get(key)
        if zelle is None:
            fehlend.append({"schluessel": list(key), "zeile": alt["zeile"]})
            continue
        eintrag = {
            "schluessel": list(key),
            "zeile_alt": alt["zeile"],
            "zeile_neu": zelle.zeile,
            "faktor": zelle.faktor,
            "level": zelle.level,
            "arm": zelle.arm,
            "slot_x_alt": alt["slot_x"],
            "slot_x_neu": zelle.slot_x,
            "label_regel": zelle.label_regel,
        }
        gefunden.append(eintrag)
        if not (zelle.faktor and zelle.level):
            verloren.append(eintrag)
        if alt.get("arm") and not zelle.arm:
            verloren.append(eintrag)
        if norm(alt["zeile"]) != norm(zelle.zeile):
            label_abweichung.append(eintrag)

    extra = [neu_index[k] for k in neu_index if k not in frozen_index]
    extra_ziel = [z for z in extra if z.tabelle in TABELLEN]
    extra_sonst = [z for z in extra if z.tabelle not in TABELLEN]

    # Die Differenz muss aus vollstaendigen Zeilen bestehen: je Zeile vier
    # Paare auf vier verschiedenen (Faktor, Stufe)-Kombinationen.
    # Alle Zellen einer Zahlenzeile teilen Tabelle, Study und Grundlinie.
    zeilen_gruppen = defaultdict(list)
    for zelle in extra:
        zeilen_gruppen[(zelle.tabelle, zelle.study,
                        round(zelle.paar_y, 2))].append(zelle)

    delta_zeilen = []
    for (tabelle, study, paar_y), gruppe in sorted(zeilen_gruppen.items()):
        kombinationen = sorted((z.faktor, z.level) for z in gruppe)
        delta_zeilen.append({
            "tabelle": tabelle, "study": study, "paar_y": paar_y,
            "zeile": gruppe[0].zeile,
            "label_regel": gruppe[0].label_regel,
            "label_unterzeile_tiefe": gruppe[0].label_unterzeile_tiefe,
            "zellen": len(gruppe),
            "kombinationen": [list(k) for k in kombinationen],
            "vier_verschiedene": len(set(kombinationen)) == 4 and len(gruppe) == 4,
            "werte": [[z.level, z.mittelwert, z.streuung] for z in gruppe],
        })

    je_tabelle = {}
    for name in TABELLEN:
        je_tabelle[name] = zaehle([z for z in neu if z.tabelle == name])
    for name in sorted({z.tabelle for z in neu} - set(TABELLEN)):
        je_tabelle[name] = zaehle([z for z in neu if z.tabelle == name])
    ziel = zaehle([z for z in neu if z.tabelle in TABELLEN])
    gesamt = zaehle(neu)
    gold = gold_abgleich(neu)
    dublette = tabellen_dublette(neu)
    s001 = s001_vergleich()

    ergebnis = {
        "pdf": pdf.name,
        "contentstream": gesamt,
        "contentstream_zieltabellen": ziel,
        "je_tabelle": je_tabelle,
        "paritaet": {
            "frozen_zellen": len(frozen),
            "neu_zellen": len(neu),
            "wiedergefunden": len(gefunden),
            "fehlend": fehlend,
            "verlorene_zuordnung": verloren,
            "label_abweichung": label_abweichung,
            "zusaetzliche_zellen": len(extra),
            "zusaetzliche_zellen_zieltabellen": len(extra_ziel),
            "zusaetzliche_zellen_andere": len(extra_sonst),
            "delta_zeilen": delta_zeilen,
            "neu_doppelte_schluessel": [list(k) for k in neu_doppelt],
            "frozen_doppelte_schluessel": [list(k) for k in frozen_doppelt],
        },
        "gold": gold,
        "dublette": dublette,
        "s001": s001,
    }
    ZIEL.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2),
                    encoding="utf-8")

    md = ["# Phase E3: Content-Stream-Paritaet und Validierung", "",
          "Read-only. Kein Goldstandard veraendert, kein Scoring, kein Netz,",
          "kein Modellaufruf. Erzeugt von",
          "`scripts/phase3_contentstream_paritaet.py`.", "",
          "## 1. Extraktion (Content-Stream)", "",
          "| Tabelle | Zellen | Faktor+Stufe | Outcome | eindeutig | offen mit Grund | offen ohne Grund |",
          "|---|---:|---:|---:|---:|---:|---:|"]
    zeile_fmt = "| %s | %d | %d | %d | %d | %d | %d |"
    for name in TABELLEN:
        e = je_tabelle[name]
        md.append(zeile_fmt % (
            name, e["zellen"], e["mit_faktor_level"], e["mit_outcome"],
            e["vollstaendig"], e["offen_mit_grund"], e["offen_ohne_grund"]))
    md.append(zeile_fmt % (
        "**Summe Zieltabellen**", ziel["zellen"], ziel["mit_faktor_level"],
        ziel["mit_outcome"], ziel["vollstaendig"], ziel["offen_mit_grund"],
        ziel["offen_ohne_grund"]))
    for name, e in je_tabelle.items():
        if name in TABELLEN:
            continue
        md.append(zeile_fmt % (
            name, e["zellen"], e["mit_faktor_level"], e["mit_outcome"],
            e["vollstaendig"], e["offen_mit_grund"], e["offen_ohne_grund"]))
    if len(je_tabelle) > len(TABELLEN):
        md.append(zeile_fmt % (
            "**Gesamt PDF**", gesamt["zellen"], gesamt["mit_faktor_level"],
            gesamt["mit_outcome"], gesamt["vollstaendig"],
            gesamt["offen_mit_grund"], gesamt["offen_ohne_grund"]))

    md += ["", "Abstentionsgruende: %s" % (
        ", ".join("%s: %d" % (k, v) for k, v in
                  sorted(gesamt["abstention_gruende"].items())) or "keine"),
        "", "Zeilenlabel-Regeln: %s" % (
            ", ".join("%s: %d" % (k, v) for k, v in
                      sorted(gesamt["label_regeln"].items())) or "keine")]

    p = ergebnis["paritaet"]
    md += ["", "## 2. Paritaet gegen die eingefrorene Phase-D2-Ausgabe", "",
           "| Groesse | Wert |", "|---|---:|",
           "| Zellen Phase D2 | %d |" % p["frozen_zellen"],
           "| Zellen Content-Stream | %d |" % p["neu_zellen"],
           "| wiedergefunden (stabiler Schluessel) | %d |" % p["wiedergefunden"],
           "| fehlend | %d |" % len(p["fehlend"]),
           "| Zuordnung verloren | %d |" % len(p["verlorene_zuordnung"]),
           "| Label-Abweichung | %d |" % len(p["label_abweichung"]),
           "| zusaetzliche Zellen | %d |" % p["zusaetzliche_zellen"],
           "| davon in Table 2/Table 3 | %d |" % p["zusaetzliche_zellen_zieltabellen"],
           "| davon ausserhalb (ohne ANOVA-Kopf, mit Grund) | %d |"
           % p["zusaetzliche_zellen_andere"],
           "| doppelte Schluessel (neu) | %d |" % len(p["neu_doppelte_schluessel"]),
           "| doppelte Schluessel (D2) | %d |" % len(p["frozen_doppelte_schluessel"]),
           ""]
    if p["fehlend"]:
        md += ["**Fehlende Zellen:**", ""]
        for e in p["fehlend"]:
            md.append("- `%s` (%s)" % (e["zeile"] or "(ohne Label)", e["schluessel"]))
    if p["label_abweichung"]:
        md += ["", "**Label-Abweichungen (Vergleich ohne Bindestrich):**", ""]
        for e in p["label_abweichung"][:20]:
            md.append("- %r -> %r" % (e["zeile_alt"], e["zeile_neu"]))

    md += ["", "## 3. Die zusaetzlichen Zellen (einzeln)", "",
           "| Tabelle | Study | Label | Regel | Tiefe | Zellen | vier Kombinationen |",
           "|---|---|---|---|---:|---:|---|"]
    delta_ziel = [e for e in delta_zeilen if e["tabelle"] in TABELLEN]
    for e in delta_ziel:
        md.append("| %s | %s | %s | %s | %.2f | %d | %s |" % (
            e["tabelle"], e["study"], e["zeile"].replace("|", "/"),
            e["label_regel"], e["label_unterzeile_tiefe"], e["zellen"],
            "ja" if e["vier_verschiedene"] else "NEIN"))
    md += ["", "Je Zeile die vier Arme:", ""]
    for e in delta_ziel:
        md.append("- **%s / %s / %s**: %s" % (
            e["tabelle"], e["study"], e["zeile"],
            ", ".join("%s %s (%s)" % (w[0], w[1], w[2]) for w in e["werte"])))
    if extra_sonst:
        md += ["", "Ausserhalb der Zieltabellen kommen %d Zellen hinzu; sie"
               " tragen keinen ANOVA-Kopf und sind deshalb offen mit Grund:" % len(extra_sonst), ""]
        for e in sorted({(z.tabelle, z.study, z.zeile) for z in extra_sonst}):
            md.append("- %s / %s / %s" % e)

    md += ["", "## 4. Outcome-Validierung (unabhaengig von Faktor und Stufe)", "",
           "Zeilenlabels entstehen ausschliesslich aus der Labelspalte:",
           "Grundlinie oder zweizeilige Zelle mit Symmetrie um die Zahlenzeile.",
           "Faktor und Stufe gehen in die Labelbildung nicht ein.", "",
           "| Kriterium | Wert |", "|---|---:|",
           "| Zellen mit Outcome (Zieltabellen) | %d von %d |" % (
               ziel["mit_outcome"], ziel["zellen"]),
           "| Zellen ohne Outcome (Zieltabellen) | %d |" % (
               ziel["zellen"] - ziel["mit_outcome"]),
           "| davon mit dokumentiertem Grund | %d |" % sum(
               1 for z in neu if z.tabelle in TABELLEN and not z.zeile
               and z.label_abstention),
           "| davon ohne Grund | %d |" % sum(
               1 for z in neu if z.tabelle in TABELLEN and not z.zeile
               and not z.label_abstention),
           "",
           "Distinkte Outcome-Labels (Zieltabellen): %d." % len(
               {norm(z.zeile) for z in neu if z.zeile and z.tabelle in TABELLEN})]

    md += ["", "## 5. Gold-Abgleich (Rohwerte, unveraendert)", "",
           "Verglichen werden nur gedruckte M/SD-Paare. Die Faktorgruppe wird",
           "gesucht, nicht angenommen (Kontrolle = Human, Behandlung = AI laut",
           "Goldtabelle).", "",
           "| Outcome (Gold) | Kontrolle | Behandlung | Kandidatenzellen | Treffer | Faktor |",
           "|---|---|---|---:|---:|---|"]
    for e in gold:
        treffer = e["treffer"][0] if e["treffer"] else None
        md.append("| %s | %s | %s | %d | %d | %s |" % (
            e["outcome_gold"], "/".join(e["kontrolle_gold"]),
            "/".join(e["behandlung_gold"]), e["kandidatenzellen"],
            len(e["treffer"]), treffer["faktor"] if treffer else "-"))
    md += ["",
           "Trefferzahl (Vorkommen, inkl. Dublettentabelle): %d; distinkte "
           "Goldzeilen mit eindeutigem Treffer: %d von %d." % (
               sum(len(e["treffer"]) for e in gold),
               sum(1 for e in gold if e["eindeutig"]), len(gold))]

    md += ["", "## 6. Befund: Table 3 ist eine Dublette von Table 2", "",
           "| Groesse | Wert |", "|---|---:|",
           "| Zellen Table 2 | %d |" % dublette["zellen_table2"],
           "| Zellen Table 3 | %d |" % dublette["zellen_table3"],
           "| gemeinsame Schluessel | %d |" % dublette["gemeinsame_schluessel"],
           "| wertegleich | %d |" % dublette["wertegleich"],
           "| nur Table 2 | %d |" % dublette["nur_table2"],
           "| nur Table 3 | %d |" % dublette["nur_table3"],
           "",
           "Beide Tabellen tragen denselben Caption-Text und dieselben",
           "Zellwerte; der Fliesstext verweist fuer Table 3 auf andere",
           "Analysen (Satzlaenge, Absaetze). Das ist ein Produktionsfehler der",
           "Quelle, kein Extraktionsfehler - und der Grund, warum 176 Zellen",
           "nur 88 distinkte Zellen in 22 Zeilen sind (je Zeile vier Arme)."]

    md += ["", "## 7. S001 getrennt: Baseline und Content-Stream", "",
           "| Groesse | Wert |", "|---|---:|"]
    if s001:
        md += ["| Zellen Baseline (Layouttext) | %d |" % s001["baseline_zellen"],
               "| davon mit Arm | %d |" % s001["baseline_eindeutig"],
               "| Zellen Content-Stream | %d |" % s001["contentstream_zellen"],
               "| davon mit Faktor+Stufe | %d |" % s001["contentstream_faktor_level"],
               "| davon mit Outcome | %d |" % s001["contentstream_outcome"],
               "| davon mit Arm | %d |" % s001["contentstream_eindeutig"],
               "",
               "Abstentionsgruende: %s" % (
                   ", ".join("%s: %d" % (k, v) for k, v in
                             sorted(s001["abstention_gruende"].items()))
                   or "keine"),
               "",
               "S001 hat keine ANOVA-Kopfstruktur; der neue Pfad gewinnt dort",
               "nichts und verliert nichts - die Baseline bleibt unveraendert."]
    else:
        md.append("| S001.pdf nicht vorhanden | - |")
    BERICHT.write_text("\n".join(md) + "\n", encoding="utf-8")

    print("Content-Stream: %d Zellen, %d mit Faktor+Stufe, %d mit Outcome, %d eindeutig"
          % (gesamt["zellen"], gesamt["mit_faktor_level"], gesamt["mit_outcome"],
             gesamt["vollstaendig"]))
    print("Paritaet: %d/%d wiedergefunden, %d fehlend, %d verloren, %d zusaetzlich"
          % (p["wiedergefunden"], p["frozen_zellen"], len(p["fehlend"]),
             len(p["verlorene_zuordnung"]), p["zusaetzliche_zellen"]))
    print("Delta-Zeilen: %d (je %s Zellen)" % (
        len(delta_zeilen), sorted({e["zellen"] for e in delta_zeilen})))
    for e in gold:
        print("Gold %-20r -> %d Treffer %s" % (
            e["outcome_gold"], len(e["treffer"]),
            [t["faktor"] for t in e["treffer"]]))
    print("Dublette: %d/%d Schluessel wertegleich" % (
        dublette["wertegleich"], dublette["gemeinsame_schluessel"]))
    print("geschrieben:", ZIEL.name, "und", BERICHT.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
