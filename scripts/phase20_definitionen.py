#!/usr/bin/env python3
"""Phase 20: Operative Definition jeder Gold-Effektzeile.

Kein Modellaufruf. Jede Komponente traegt ihren Belegstatus:
`belegt` (mit Fundstelle) oder `unbestimmt` (mit Grund). Nichts wird geraten.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ZIEL = ROOT / "data" / "meta_nachbau" / "phase20_definition"

KOMPONENTEN = ["studie", "tabelle", "endpunkt", "zeitpunkt", "kontrast", "zeile", "spalte"]


def d(studie, tabelle, endpunkt, zeitpunkt, kontrast, zeile, spalte, struktur,
      benoetigt, abgrenzung, belege) -> dict:
    return {"studie": studie, "tabelle": tabelle, "endpunkt": endpunkt,
            "zeitpunkt": zeitpunkt, "kontrast": kontrast, "zeile": zeile,
            "spalte": spalte, "struktur": struktur, "benoetigt": benoetigt,
            "abgrenzung": abgrenzung, "belege": belege}


B = "belegt"
U = "unbestimmt"

DEFINITIONEN = {
    "S001/R001": d(
        {"wert": "S001", "status": B},
        {"wert": "Table 1 (S. 7)", "status": B, "fundstelle": "S001.txt:245"},
        {"wert": "compliance rate", "status": B, "fundstelle": "effects_raw.csv Spalte Outcome variable"},
        {"wert": "post", "status": B, "fundstelle": "S001.txt:251 (Messung nach der Interaktion)"},
        {"wert": "Claude (treatment) vs. Human (control)", "status": B,
         "fundstelle": "S001.txt:251, Spalten 'Claude M (SD)' und 'Human M (SD)'"},
        {"wert": "Overall", "status": B, "fundstelle": "S001.txt:251"},
        {"wert": "Claude M (SD) | Human M (SD)", "status": B, "fundstelle": "S001.txt:247"},
        "mean_sd", ["M_treatment", "SD_treatment", "n_treatment",
                    "M_control", "SD_control", "n_control"],
        "Truthful/Deceptive sind zusaetzliche Bedingungen (S001.txt:253-255); "
        "Differenz- und t-Spalten sind zusaetzliche Statistik.",
        ["S001.txt:245", "S001.txt:247", "S001.txt:251"]),

    "S002/R001": d(
        {"wert": "S002", "status": B},
        {"wert": "Table A.10 (S. 28)", "status": B, "fundstelle": "S002.txt:1023"},
        {"wert": "attitude change", "status": B, "fundstelle": "effects_raw.csv"},
        {"wert": "post", "status": B, "fundstelle": "S002.txt:1023 ('post_...' Outcome-Namen)"},
        {"wert": "Chatbot vs. Human", "status": B,
         "fundstelle": "S002.txt:1025-1026, dritte Kontrastspalte"},
        {"wert": None, "status": U,
         "grund": "Textlayer versetzt: Labels und Werte stehen auf getrennten Zeilen "
                  "(S002.txt:1027-1034); 0.014 (0.020) ist der dritten Spalte zuzuordnen, "
                  "die Zeile nicht sicher"},
        {"wert": "Chatbot vs. Human Coefficient | SE", "status": B,
         "fundstelle": "S002.txt:1026 und Wert 0.014 (0.020) in Zeile 1032"},
        "md_se", ["M_diff", "SE_diff"],
        "Placebo-Kontraste (Spalten 1 und 2) sind NICHT der Zielkontrast; "
        "A.11 ist eine andere Tabelle.",
        ["S002.txt:1023", "S002.txt:1025", "S002.txt:1032"]),

    "S002/R002": d(
        {"wert": "S002", "status": B},
        {"wert": "Table A.11 (S. 28)", "status": B, "fundstelle": "S002.txt:1041"},
        {"wert": "pooled attitude, Scale DVs", "status": B, "fundstelle": "S002.txt:1045"},
        {"wert": "post", "status": B, "fundstelle": "S002.txt:1041"},
        {"wert": "Chatbot vs. Human", "status": B, "fundstelle": "S002.txt:1043"},
        {"wert": "Scale DVs", "status": B, "fundstelle": "S002.txt:1045"},
        {"wert": "Coefficient | SE", "status": B, "fundstelle": "S002.txt:1043"},
        "md_se", ["M_diff", "SE_diff"],
        "Binary DVs sind die andere Zeile derselben Tabelle.",
        ["S002.txt:1041", "S002.txt:1043", "S002.txt:1045"]),

    "S004/R001": d(
        {"wert": "S004", "status": B},
        {"wert": "Table 2 (S. 7)", "status": B, "fundstelle": "S004.txt:337"},
        {"wert": "policy support", "status": B, "fundstelle": "S004.txt:369 (Label) mit Werten 371"},
        {"wert": "post", "status": B, "fundstelle": "S004.txt:371"},
        {"wert": "AI (treatment) vs. Human (control)", "status": B,
         "fundstelle": "S004.txt:340-341, Spalten 'Human M (SD)' und 'AI M (SD)'"},
        {"wert": "Policy Support", "status": B,
         "fundstelle": "S004.txt:369 (Label), Werte 4.21 (0.51) / 4.17 (0.62) in Zeile 371"},
        {"wert": "Human M (SD) = control | AI M (SD) = treatment", "status": B,
         "fundstelle": "S004.txt:371"},
        "mean_sd", ["M_treatment", "SD_treatment", "n_treatment",
                    "M_control", "SD_control", "n_control"],
        "Die F-Spalte derselben Zeile (0.34, S004.txt:369) ist die ANOVA-Zusatzanalyse; "
        "F (1,343) in der Kopfzeile gilt fuer die Varianzanalyse, nicht fuer den Armvergleich.",
        ["S004.txt:337", "S004.txt:369", "S004.txt:371"]),

    "S004/R002": d(
        {"wert": "S004", "status": B},
        {"wert": "Table 2 (S. 7)", "status": B, "fundstelle": "S004.txt:337"},
        {"wert": "behavioral intention", "status": B, "fundstelle": "effects_raw.csv"},
        {"wert": "post", "status": B, "fundstelle": "S004.txt:386-393"},
        {"wert": "AI (treatment) vs. Human (control)", "status": B},
        {"wert": None, "status": U,
         "grund": "Goldpaar 3.85 (0.87) / 3.88 (0.81) steht in zwei verschiedenen Zeilen: "
                  "3.85 in Zeile 386 (Perceived Susceptibility), 3.88 in Zeile 393 "
                  "(Behavioral Intention). Kein kohaerentes Zellenpaar im Textlayer."},
        {"wert": "Human M (SD) | AI M (SD)", "status": B, "fundstelle": "S004.txt:340-341"},
        "mean_sd", ["M_treatment", "SD_treatment", "n_treatment",
                    "M_control", "SD_control", "n_control"],
        "Nicht bestimmbar, solange das Zellenpaar nicht kohaerent ist.",
        ["S004.txt:386", "S004.txt:393"]),
}

# Die uebrigen sieben Effekte: Struktur aus der Referenz, Rest ohne belastbaren Anker.
REST = {
    "S003/R001": ("or", "odds_ratio, CI_lower_or, CI_upper_or"),
    "S003/R002": ("or", "odds_ratio, CI_lower_or, CI_upper_or"),
    "S005/R001": ("mean_sd", "M/SD/n je Arm"),
    "S006/R001": ("f", "F_value, df"),
    "S006/R002": ("mean_sd", "M/SD/n je Arm"),
    "S007/R001": ("md_se", "M_diff, SE_diff"),
    "S007/R002": ("md_se", "M_diff, SE_diff"),
}


def main() -> int:
    ZIEL.mkdir(parents=True, exist_ok=True)
    alle = dict(DEFINITIONEN)
    for ident, (struktur, benoetigt) in REST.items():
        alle[ident] = d(
            {"wert": ident.split("/")[0], "status": B},
            {"wert": None, "status": U, "grund": "kein Tabellenanker im Textlayer"},
            {"wert": None, "status": U, "grund": "kein Volltextbeleg in dieser Phase"},
            {"wert": None, "status": U, "grund": "kein Volltextbeleg in dieser Phase"},
            {"wert": None, "status": U, "grund": "kein Volltextbeleg in dieser Phase"},
            {"wert": None, "status": U, "grund": "kein Volltextbeleg in dieser Phase"},
            {"wert": None, "status": U, "grund": "kein Volltextbeleg in dieser Phase"},
            struktur, benoetigt.split(", "),
            "Struktur stammt aus calculation_method der Referenz, nicht aus der Quelle.",
            [])

    vollstaendig = [i for i, v in alle.items()
                    if all(v[k]["status"] == B for k in KOMPONENTEN)]
    teilweise = [i for i, v in alle.items()
                 if any(v[k]["status"] == U for k in KOMPONENTEN)]
    kontrast_belegt = [i for i, v in alle.items() if v["kontrast"]["status"] == B]

    ergebnis = {"komponenten": KOMPONENTEN, "definitionen": alle,
                "vollstaendig_belegt": vollstaendig,
                "unvollstaendig": teilweise,
                "kontrast_belegt": kontrast_belegt,
                "zaehlung": {"gesamt": len(alle), "vollstaendig": len(vollstaendig),
                             "unvollstaendig": len(teilweise),
                             "kontrast_belegt": len(kontrast_belegt)}}
    (ZIEL / "definitionen.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"{'Effekt':<12} {'vollst.':<8} fehlende Komponenten")
    for i, v in alle.items():
        fehlt = [k for k in KOMPONENTEN if v[k]["status"] == U]
        print(f"{i:<12} {'ja' if not fehlt else 'nein':<8} {', '.join(fehlt) or '-'}")
    print(f"\nVollstaendig belegt: {len(vollstaendig)}/{len(alle)} | "
          f"Kontrast belegt: {len(kontrast_belegt)}/{len(alle)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
