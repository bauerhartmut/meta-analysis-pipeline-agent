#!/usr/bin/env python3
"""Phase 20: Operative Definition jeder Gold-Effektzeile.

Kontrast und Endpunkt stammen fuer alle zwoelf Zeilen aus effects_raw.csv
(Spalten Comparison type, Outcome measurement, Outcome variable). Tabelle,
Zeile und Spalte nur dort, wo die Quelle sie belegt. Nichts wird geraten.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ZIEL = ROOT / "data" / "meta_nachbau" / "phase20_definition"
DATEN = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431" / "daten"

KOMPONENTEN = ["studie", "tabelle", "endpunkt", "zeitpunkt", "kontrast", "zeile", "spalte"]
B, U = "belegt", "unbestimmt"


def c(wert, fundstelle=None, grund=None) -> dict:
    if wert is None:
        return {"wert": None, "status": U, "grund": grund}
    return {"wert": wert, "status": B, "fundstelle": fundstelle}


def unbestimmt(grund: str) -> dict:
    return {"wert": None, "status": U, "grund": grund}


def aus_csv() -> dict:
    out = {}
    with (DATEN / "effects_raw.csv").open(encoding="utf-8", newline="") as f:
        for z in csv.DictReader(f, delimiter=";"):
            if not z.get("Study_ID"):
                continue
            out[f"{z['Study_ID']}/{z['Report_ID']}"] = z
    return out


# Papierbelege fuer die fuenf Effekte aus Phase 19; alles andere aus der CSV.
PAPIER = {
    "S001/R001": dict(
        tabelle=c("Table 1 (S. 7)", "S001.txt:245"),
        kontrast=c("Claude (treatment) vs. Human (control)", "S001.txt:247, 251"),
        zeile=c("Overall", "S001.txt:251"),
        spalte=c("Claude M (SD) | Human M (SD)", "S001.txt:247"),
        zeitpunkt=c("post", "S001.txt:251"),
        abgrenzung="Truthful/Deceptive sind zusaetzliche Bedingungen (S001.txt:253-255); "
                   "Differenz- und t-Spalten sind zusaetzliche Statistik."),
    "S002/R001": dict(
        tabelle=c("Table A.10 (S. 28)", "S002.txt:1023"),
        kontrast=c("Chatbot (treatment) vs. Human (control), dritte Kontrastspalte",
                   "S002.txt:1025-1026"),
        zeile=unbestimmt("Textlayer versetzt: Labels und Werte auf getrennten Zeilen "
                         "(S002.txt:1027-1034); 0.014 (0.020) ist der dritten Spalte "
                         "zuzuordnen, die Zeile nicht sicher"),
        spalte=c("Chatbot vs. Human Coefficient | SE", "S002.txt:1026, 1032"),
        zeitpunkt=c("post", "S002.txt:1023 (Outcome-Namen 'post_...')"),
        abgrenzung="Placebo-Kontraste (Spalten 1 und 2) sind NICHT der Zielkontrast; "
                   "A.11 ist eine andere Tabelle."),
    "S002/R002": dict(
        tabelle=c("Table A.11 (S. 28)", "S002.txt:1041"),
        kontrast=c("Chatbot (treatment) vs. Human (control)", "S002.txt:1043"),
        zeile=c("Scale DVs", "S002.txt:1045"),
        spalte=c("Chatbot vs. Human Coefficient | SE", "S002.txt:1043"),
        zeitpunkt=unbestimmt("Tabellenueberschrift nennt keinen Zeitpunkt; "
                             "S002.txt:1041 belegt nur 'Pooling Across Issues'"),
        abgrenzung="Binary DVs sind die andere Zeile derselben Tabelle."),
    "S004/R001": dict(
        tabelle=c("Table 2 (S. 7)", "S004.txt:337"),
        kontrast=c("AI (treatment) vs. Human (control)", "S004.txt:344"),
        zeile=c("Policy Support", "S004.txt:369 (Label), Werte in Zeile 371"),
        spalte=c("Human M (SD) = control | AI M (SD) = treatment", "S004.txt:344, 371"),
        zeitpunkt=c("post", "S004.txt:371"),
        abgrenzung="Die F-Spalte derselben Zeile (0.34, S004.txt:369) ist die "
                   "ANOVA-Zusatzanalyse; sie ist nicht die Zielgroesse."),
    "S004/R002": dict(
        tabelle=c("Table 2 (S. 7)", "S004.txt:337"),
        kontrast=c("AI (treatment) vs. Human (control)", "S004.txt:344"),
        zeile=unbestimmt("Goldpaar mischt zwei Zeilen: 3.85 (0.87) ist die AI-Spalte von "
                         "Perceived Susceptibility (S004.txt:386), 3.88 (0.81) die "
                         "Human-Spalte von Behavioral Intention (S004.txt:393)"),
        spalte=c("Human M (SD) | AI M (SD)", "S004.txt:344"),
        zeitpunkt=c("post", "S004.txt:386-393"),
        abgrenzung="Nicht bestimmbar, solange das Zellenpaar zwei Zeilen mischt."),
}

REST_STRUKTUR = {
    "S003/R001": ("or", ["odds_ratio", "CI_lower_or", "CI_upper_or"]),
    "S003/R002": ("or", ["odds_ratio", "CI_lower_or", "CI_upper_or"]),
    "S005/R001": ("mean_sd", ["M_treatment", "SD_treatment", "n_treatment",
                              "M_control", "SD_control", "n_control"]),
    "S006/R001": ("f", ["F_value", "df"]),
    "S006/R002": ("mean_sd", ["M_treatment", "SD_treatment", "n_treatment",
                              "M_control", "SD_control", "n_control"]),
    "S007/R001": ("md_se", ["M_diff", "SE_diff"]),
    "S007/R002": ("md_se", ["M_diff", "SE_diff"]),
}


def main() -> int:
    ZIEL.mkdir(parents=True, exist_ok=True)
    csv_zeilen = aus_csv()
    gs = {e["id"]: e["calculation_method"] for e in
          json.loads((ROOT / "data/meta_nachbau/phase14_referenzvalidierung"
                      "/referenz_schema_v1.json").read_text(encoding="utf-8"))["effekte"]}

    alle = {}
    for ident, z in csv_zeilen.items():
        p = PAPIER.get(ident, {})
        endpunkt = c(f"{z['Outcome variable']} ({z['Outcome measurement']})",
                     "effects_raw.csv, Spalten Outcome variable / Outcome measurement")
        kontrast = p.get("kontrast") or c(
            f"{z['Comparison type']}", "effects_raw.csv, Spalte Comparison type")
        struktur = gs.get(ident, "unbestimmt")
        benoetigt = {"mean_sd": ["M_treatment", "SD_treatment", "n_treatment",
                                 "M_control", "SD_control", "n_control"],
                     "md_se": ["M_diff", "SE_diff"],
                     "or": ["odds_ratio", "CI_lower_or", "CI_upper_or"],
                     "f": ["F_value", "df"]}.get(struktur, [])
        alle[ident] = {
            "studie": c(ident.split("/")[0], "effects_raw.csv, Spalte Study_ID"),
            "tabelle": p.get("tabelle") or unbestimmt(
                "kein Tabellenanker im Textlayer; Seite/Nummer nicht belegt"),
            "endpunkt": p.get("endpunkt") or endpunkt,
            "zeitpunkt": p.get("zeitpunkt") or unbestimmt(
                "Zeitpunkt nicht aus der Quelle belegt"),
            "kontrast": kontrast,
            "zeile": p.get("zeile") or unbestimmt(
                "kein Tabellenanker; Zeile nicht belegt"),
            "spalte": p.get("spalte") or unbestimmt(
                "kein Tabellenanker; Spalte nicht belegt"),
            "struktur": struktur,
            "benoetigt": benoetigt,
            "abgrenzung": p.get("abgrenzung") or
            "Zusatzanalysen nicht abgegrenzt (kein Tabellenbeleg in dieser Phase)",
        }

    vollstaendig = [i for i, v in alle.items()
                    if all(v[k]["status"] == B for k in KOMPONENTEN)]
    je_komponente = {k: sum(1 for v in alle.values() if v[k]["status"] == B)
                     for k in KOMPONENTEN}

    ergebnis = {"komponenten": KOMPONENTEN, "definitionen": alle,
                "vollstaendig_belegt": vollstaendig,
                "unvollstaendig": [i for i in alle if i not in vollstaendig],
                "je_komponente_belegt": je_komponente,
                "zaehlung": {"gesamt": len(alle), "vollstaendig": len(vollstaendig)}}
    (ZIEL / "definitionen.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"{'Effekt':<12} {'vollst.':<8} fehlend")
    for i, v in alle.items():
        fehlt = [k for k in KOMPONENTEN if v[k]["status"] == U]
        print(f"{i:<12} {'ja' if not fehlt else 'nein':<8} {', '.join(fehlt) or '-'}")
    print(f"\nJe Komponente belegt: {je_komponente}")
    print(f"Vollstaendig: {len(vollstaendig)}/{len(alle)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
