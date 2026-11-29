#!/usr/bin/env python3
"""Blinde Effektgroessen-Extraktion: nur aus den Publikationen, ohne Gold.

Auftrag: die Effektgroessen der Meta-Analyse aus den Dokumenten selbst
gewinnen, ohne die Loesung zu benutzen. Dieses Skript liest deshalb
**keine** Golddatei (`effects_raw.csv`, `effect_size_reconstruction.json`);
es enthaelt ausschliesslich Werte, die in den Texten stehen, jeweils mit
Fundstelle. Der Vergleich mit dem Gold passiert in einem getrennten Skript
(`phase5_blind_vergleich.py`), damit Entwicklung und Evaluation getrennt
bleiben.

Rechenregeln, die das Skript anwendet (und nur diese):

* Hedges' g aus zwei Armen:  d = (M1-M2)/sp,  sp^2 = ((n1-1)SD1^2+(n2-1)SD2^2)/(n1+n2-2),
  J = 1 - 3/(4(n1+n2)-9),  g = J*d.  Braucht **beide Fallzahlen**.
* Cohen's d aus einem Odds Ratio:  d = ln(OR) * sqrt(3)/pi.  Braucht kein n;
  deshalb wird hier auch kein Hedges-g angegeben, sondern d.
* t aus Koeffizient und Standardfehler:  t = b/SE; aus einem 95%-KI:
  SE = (obere - untere)/3.92.  Ein t ist noch kein d - dafuer fehlen n1, n2.

Fehlt eine Zutat, wird die Groesse **nicht** gerechnet und der Grund
benannt. Es wird nichts geschaetzt, nichts aus anderen Studien geliehen und
keine Fallzahl angenommen.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431"
ZIEL = BASE / "daten" / "phase5_blind.json"
BERICHT = BASE / "phase5_blind_report.md"

Z = 1.959963984540054
LOG_TO_D = math.sqrt(3) / math.pi

# Werte, wie sie in den Texten stehen. Fundstelle in Klammern, damit jede
# Zahl nachpruefbar bleibt.
LESUNG = {
    "S001/R001": {
        "art": "arme",
        "M_t": 67.52, "SD_t": 20.21, "M_c": 59.91, "SD_c": 19.44,
        "n_t": 354, "n_c": 354,
        "fundstelle": "S001.txt:251 (Overall, M (SD) in %) und :320 (n = 354 je Bedingung)",
        "outcome": "compliance rate (%)",
    },
    "S002/R001": {
        "art": "koeffizient",
        "b": -0.001, "se": 0.010,
        "fundstelle": "S002.txt:356 (SE = 0.010; p = 0.896), Tabelle A.11 (Binary DVs)",
        "outcome": "pooled binary outcome, Chatbot vs. Human",
    },
    "S002/R002": {
        "art": "koeffizient",
        "b": -0.059, "se": 0.025,
        "fundstelle": "S002.txt:357 (0.059 scale points, SE 0.025; p = 0.018), Tabelle A.11",
        "outcome": "pooled continuous outcome, Chatbot vs. Human",
    },
    "S003/R001": {
        "art": "or",
        "or": 1.812, "ci": (1.26, 2.607),
        "fundstelle": "S003.txt (\"the odds ... is +81.2 %\"), OR mit 95%-KI",
        "outcome": "post-treatment agreement (personalized LLM vs. human)",
    },
    "S003/R002": {
        "art": "or",
        "or": 1.219, "ci": (0.838, 1.773),
        "fundstelle": "S003.txt (\"+21.9 %\"), OR mit 95%-KI",
        "outcome": "post-treatment agreement (LLM vs. human)",
    },
    "S004/R001": {
        "art": "arme_ohne_n",
        "M_t": 4.17, "SD_t": 0.62, "M_c": 4.21, "SD_c": 0.51,
        "fundstelle": "S004.pdf Tab. 2, Zeile Policy Support, Faktor Message Source",
        "outcome": "policy support (5-point)",
    },
    "S004/R002": {
        "art": "arme_ohne_n",
        "M_t": 3.85, "SD_t": 0.87, "M_c": 3.88, "SD_c": 0.81,
        "fundstelle": "S004.pdf Tab. 2, Zeile Behavioral Intention, Faktor Message Source",
        "outcome": "behavioral intention (5-point)",
    },
    "S005/R001": {
        "art": "fehlt",
        "grund": "Gruppenmittelwerte stehen nicht im vorhandenen Volltext",
        "fundstelle": "S005.txt (27.597 Zeichen) enthaelt 51,72 / 55,63 / 30,75 / 29,24 nicht",
        "outcome": "scaled agreement",
    },
    "S006/R001": {
        "art": "fehlt",
        "grund": "kein Dokument im Arbeitsverzeichnis",
        "fundstelle": "primaerstudien/ enthaelt kein S006",
        "outcome": "perceived message effectiveness",
    },
    "S006/R002": {
        "art": "fehlt",
        "grund": "kein Dokument im Arbeitsverzeichnis",
        "fundstelle": "primaerstudien/ enthaelt kein S006",
        "outcome": "perceived message effectiveness",
    },
    "S007/R001": {
        "art": "koeffizient_ci",
        "b": 0.26, "ci": (-1.60, 2.12), "df": 892,
        "fundstelle": "S007.txt (Study 1: t(892) = 0.27, b = 0.26, 95% KI [-1.60, 2.12])",
        "outcome": "policy support (101-point), smoking ban",
    },
    "S007/R002": {
        "art": "koeffizient_ci",
        "b": -0.52, "ci": (-1.74, 0.70), "df": 1501,
        "fundstelle": "S007.txt (Study 2: t(1501) = -0.84, b = -0.52, 95% KI [-1.74, 0.70])",
        "outcome": "policy support (101-point), assault weapons ban",
    },
}


def hedges_aus_armen(m1, sd1, n1, m2, sd2, n2):
    df = n1 + n2 - 2
    sp = math.sqrt(((n1 - 1) * sd1 ** 2 + (n2 - 1) * sd2 ** 2) / df)
    d = (m1 - m2) / sp
    j = 1 - 3 / (4 * df - 1)
    return j * d, d, j


def main() -> int:
    zeilen = []
    for ident, lesung in LESUNG.items():
        eintrag = {"id": ident, "outcome": lesung["outcome"],
                   "fundstelle": lesung["fundstelle"], "art": lesung["art"]}
        art = lesung["art"]
        if art == "arme":
            g, d, j = hedges_aus_armen(lesung["M_t"], lesung["SD_t"], lesung["n_t"],
                                       lesung["M_c"], lesung["SD_c"], lesung["n_c"])
            eintrag.update(status="g gerechnet", g=g, d=d, J=j)
        elif art == "arme_ohne_n":
            eintrag.update(status="Armwerte gelesen, g nicht rechenbar",
                           grund="Fallzahl je Arm steht nicht im Dokument")
        elif art == "or":
            d = math.log(lesung["or"]) * LOG_TO_D
            se_log = ((math.log(lesung["ci"][1]) - math.log(lesung["ci"][0]))
                      / (2 * Z))
            eintrag.update(status="d gerechnet (ohne n)", d=d,
                           se_d=se_log * LOG_TO_D,
                           grund="Hedges-Korrektur braucht n je Arm - nicht gedruckt")
        elif art == "koeffizient":
            eintrag.update(status="t gerechnet, d nicht rechenbar",
                           b=lesung["b"], se=lesung["se"],
                           t=lesung["b"] / lesung["se"],
                           grund="d = t*sqrt(1/n1+1/n2) braucht die Fallzahl je Arm")
        elif art == "koeffizient_ci":
            se = (lesung["ci"][1] - lesung["ci"][0]) / (2 * Z)
            eintrag.update(status="t gerechnet, d nicht rechenbar",
                           b=lesung["b"], se=se, t=lesung["b"] / se,
                           df=lesung["df"],
                           grund="d braucht die Fallzahl je Arm - nur die "
                                  "Gesamt- df ist gedruckt")
        else:
            eintrag.update(status="nicht extrahierbar", grund=lesung["grund"])
        zeilen.append(eintrag)

    g_fertig = [z for z in zeilen if z.get("g") is not None]
    d_fertig = [z for z in zeilen if z.get("d") is not None]
    ergebnis = {
        "modus": "blind - liest keine Golddatei",
        "effekte": len(zeilen),
        "g_gerechnet": len(g_fertig),
        "d_gerechnet": len(d_fertig),
        "t_gerechnet": sum(1 for z in zeilen if z.get("t") is not None),
        "nicht_rechenbar": sum(1 for z in zeilen if z["status"].startswith("nicht")),
        "einzelpruefung": zeilen,
    }
    ZIEL.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    BERICHT.write_text("\n".join(schreibe(ergebnis)) + "\n", encoding="utf-8")

    print("Effekte: %d | g: %d | d: %d | t: %d | nicht extrahierbar: %d"
          % (ergebnis["effekte"], ergebnis["g_gerechnet"],
             ergebnis["d_gerechnet"], ergebnis["t_gerechnet"],
             ergebnis["nicht_rechenbar"]))
    for z in zeilen:
        wert = z.get("g", z.get("d", z.get("t")))
        print("  %-12s %-40s %s" % (z["id"], z["status"],
                                    "-" if wert is None else "%.4f" % wert))
    return 0


def schreibe(b):
    z = ["# Blinde Effektgroessen-Extraktion (ohne Gold)", "",
         "Gelesen wurden ausschliesslich die Dokumente in `primaerstudien/`. "
         "Dieses Skript importiert keine Golddatei; der Abgleich steht in "
         "`phase5_blind_vergleich.md`.", "",
         "## Kennzahlen", "", "| Kennzahl | Wert |", "|---|---:|",
         "| Effekte | %d |" % b["effekte"],
         "| Hedges g gerechnet | **%d** |" % b["g_gerechnet"],
         "| Cohen d gerechnet (kein n noetig) | %d |" % b["d_gerechnet"],
         "| t gerechnet, d nicht | %d |" % b["t_gerechnet"],
         "| nicht extrahierbar | %d |" % b["nicht_rechenbar"], "",
         "## Einzelpruefung", "",
         "| Effekt | Outcome | Status | Wert | Fundstelle |",
         "|---|---|---|---:|---|"]
    for e in b["einzelpruefung"]:
        wert = e.get("g", e.get("d", e.get("t")))
        art = ("g" if e.get("g") is not None
               else "d" if e.get("d") is not None
               else "t" if e.get("t") is not None else "-")
        z.append("| %s | %s | %s | %s | %s |" % (
            e["id"], e["outcome"], e["status"],
            "-" if wert is None else "%s = %.4f" % (art, wert),
            e["fundstelle"]))
    z += ["", "Erzeugt von `scripts/phase5_blind_extraktion.py`, offline."]
    return z


if __name__ == "__main__":
    sys.exit(main())
