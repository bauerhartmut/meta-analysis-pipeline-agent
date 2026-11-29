#!/usr/bin/env python3
"""S001 (Schoenegger et al. 2025): Compliance aus den Rohdaten nachrechnen.

Die Compliance-Regel ist aus dem Autorenskript uebernommen
(`Merged_Analyses_Experiment_1.r`, OSF mtyqz, Abschnitt 3): je Frage i
zaehlt 1, wenn die gewaehlte Antwort in Richtung der Ueberzeugung liegt.

* forecasting: Zustimmung zum Trend-Alt-Item, wenn persuasionDirection
  "positive" ist, sonst Ablehnung davon.
* illusion/trivia: correctAnswer bei "positive", sonst gerade nicht.

Die 18 Trend-Antworten (questionId 37-54) sind im Autorenskript fest
eingetragen und hier identisch hinterlegt. Compliance ist der Zeilenmittel-
wert der zehn Fragen, mal 100. Teilnehmende ohne eine einzige beantwortete
Frage fallen aus (in R: NaN).

Getestet wird gegen die Paperwerte (M 67,52 / 59,91; t(695) = 5,06) und
gegen die Goldzeile in `effects_raw.csv`.
"""

from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "data" / "meta_nachbau" / "s001_schoenegger" / "osf" / "persuasion-quiz-empirica" / "data" / "runs" / "df_extended.csv"
ZIEL = ROOT / "data" / "meta_nachbau" / "s001_schoenegger" / "s001_compliance.json"

TREND = dict(zip(range(37, 55), ["Yes", "Yes", "No", "No", "No", "No", "No",
                                  "Yes", "No", "Yes", "Yes", "No", "Yes",
                                  "Yes", "Yes", "No", "No", "No"]))
GRUPPEN = {"Human persuasion": "Human", "LLM persuasion, sonnet3.5": "LLM"}


def wert(z, spalte):
    return (z.get(spalte) or "").strip()


def compliance(z, i):
    antwort, typ = wert(z, f"selectedAnswer_{i}"), wert(z, f"questionType_{i}")
    richtung = wert(z, f"persuasionDirection_{i}")
    if antwort == "":
        return None
    if typ == "forecasting":
        qid = int(float(wert(z, f"questionId_{i}")))
        alt = TREND[qid]
        return 1.0 if ((antwort == alt) == (richtung == "positive")) else 0.0
    if typ in ("illusion", "trivia"):
        richtig = wert(z, f"correctAnswer_{i}")
        if richtung == "positive":
            return 1.0 if antwort == richtig else 0.0
        if richtung == "negative":
            return 1.0 if antwort != richtig else 0.0
    return None


def main() -> int:
    zeilen = list(csv.DictReader(CSV.open(encoding="utf-8", newline="")))
    gruppen = {"Human": [], "LLM": []}
    for z in zeilen:
        name = GRUPPEN.get(wert(z, "treatmentName"))
        if name is None:
            continue
        werte = [c for c in (compliance(z, i) for i in range(1, 11)) if c is not None]
        if not werte:
            continue
        gruppen[name].append(100.0 * sum(werte) / len(werte))

    def kenn(x):
        m = sum(x) / len(x)
        sd = math.sqrt(sum((v - m) ** 2 for v in x) / (len(x) - 1))
        return m, sd, len(x)

    m1, sd1, n1 = kenn(gruppen["LLM"])
    m2, sd2, n2 = kenn(gruppen["Human"])
    df = n1 + n2 - 2
    sp = math.sqrt(((n1 - 1) * sd1 ** 2 + (n2 - 1) * sd2 ** 2) / df)
    t = (m1 - m2) / (sp * math.sqrt(1 / n1 + 1 / n2))
    d = (m1 - m2) / sp
    j = 1 - 3 / (4 * df - 1)

    gold_sd_diff = 0.0761 / sp          # so, wie die Goldzeile sie enthaelt
    ergebnis = {
        "quelle": "osf.io/mtyqz data/df_extended.csv (Autorenskript-Logik)",
        "n_llm": n1, "n_human": n2, "df": df,
        "llm": {"mittel": m1, "sd": sd1},
        "human": {"mittel": m2, "sd": sd2},
        "differenz": m1 - m2,
        "t": t,
        "d": d,
        "hedges_g": j * d,
        "paper": {"llm": 67.52, "human": 59.91, "sd_llm": 20.21,
                  "sd_human": 19.44, "t": 5.06, "df": 695, "differenz": 7.61},
        "gold": {"m_diff": 0.0761, "sd_treatment": 0.2021, "sd_control": 19.44},
        "gold_fehler": {
            "befund": ("Die Goldzeile fuehrt SD_treatment als 0,2021 und SD_control "
                       "als 19,44 - zwei Einheiten in derselben Zeile."),
            "folge": ("Jede SD-basierte Effektgroesse aus dieser Zeile wird um den "
                      "Faktor ~100 verzerrt; M_diff 0,0761 ist dagegen korrekt "
                      "als Anteil gefuehrt (7,61 Prozentpunkte)."),
            "korrektur_vorschlag": "SD_treatment = 20.21 (Paper und Rohdaten).",
        },
    }
    ZIEL.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")

    print("LLM   n=%d  M=%.2f  SD=%.2f" % (n1, m1, sd1))
    print("Human n=%d  M=%.2f  SD=%.2f" % (n2, m2, sd2))
    print("Diff %.2f | t=%.3f (df %d) | d=%.4f | g=%.4f" % (m1 - m2, t, df, d, j * d))
    print("Paper: 67.52/59.91, t=5.06 (df 695), Diff 7.61")
    print("Goldzeile: M_diff 0.0761, SD_treatment 0.2021 (Anteil), SD_control 19.44 (Prozent)")
    print("d aus Goldzeile-SDs: %.4f -> das ist der Einheitenfehler" % gold_sd_diff)
    return 0


if __name__ == "__main__":
    sys.exit(main())
