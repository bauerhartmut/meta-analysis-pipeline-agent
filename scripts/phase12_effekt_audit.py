#!/usr/bin/env python3
"""Phase 12B: Effektstaerken-Audit S001 - unabhaengig vom Resolver.

Frage: Warum liegt die aus den aufgeloesten Armen gerechnete Effektstaerke
weit vom Goldwert entfernt? Geprueft werden Mittelwerte, SD, n, Effektmass,
gepoolte SD, Richtung und Einheiten - jede Variante einzeln, mit den
gedruckten Originalwerten.

Kein Modellaufruf. Der Goldstandard wird nicht veraendert.
"""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATEN = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431" / "daten"
ZIEL = ROOT / "data" / "meta_nachbau" / "phase12_effektaudit"


def gold_s001() -> dict:
    pfad = DATEN / "effects_raw.csv"
    with pfad.open(encoding="utf-8") as f:
        zeile = f.readline()
        kopf = zeile.rstrip("\n").split(";")
        for roh in f:
            felder = roh.rstrip("\n").split(";")
            if felder[0] == "S001":
                return dict(zip(kopf, felder))
    raise RuntimeError("S001 nicht gefunden")


def hedges(m1, sd1, n1, m2, sd2, n2) -> dict:
    df = n1 + n2 - 2
    sp = math.sqrt(((n1 - 1) * sd1 ** 2 + (n2 - 1) * sd2 ** 2) / df)
    d = (m1 - m2) / sp
    j = 1 - 3 / (4 * df - 1)
    return {"df": df, "sp": sp, "d": d, "j": j, "g": j * d}


def main() -> int:
    gold = gold_s001()
    felder = {k: gold.get(k, "") for k in
              ("n_treatment", "M_treatment", "SD_treatment",
               "n_control", "M_control", "SD_control", "t_value", "df",
               "M_treatment_perc", "M_control_perc", "cohens_d", "hedges_g",
               "M_diff", "SE_treatment", "SE_control")}

    n_t, n_c = int(float(felder["n_treatment"])), int(float(felder["n_control"]))
    m_t, sd_t = float(felder["M_treatment"]), float(felder["SD_treatment"])
    m_c, sd_c = float(felder["M_control"]), float(felder["SD_control"])

    varianten = {}
    # A: gedruckte Prozentwerte, wie in Tabelle 1
    varianten["A_prozentwerte"] = hedges(67.52, 20.21, n_t, 59.91, 19.44, n_c)
    # B: Goldfelder auf Anteile normiert (beide SD in Anteilen)
    varianten["B_anteile_normiert"] = hedges(m_t, sd_t, n_t, m_c, sd_c / 100, n_c)
    # C: Goldfelder genau wie eingetragen (M in Anteilen, SD_control in Prozent)
    varianten["C_goldfelder_wie_eingetragen"] = hedges(m_t, sd_t, n_t, m_c, sd_c, n_c)
    # D: nur SD_treatment verwendet (zweiter Arm ohne Streuung)
    varianten["D_nur_sd_treatment"] = hedges(67.52 - 59.91, 20.21, n_t, 0, 20.21, n_c)

    rekon = json.loads((DATEN / "effect_size_reconstruction.json").read_text(encoding="utf-8"))
    gold_g = next(e["hedge_g"] for e in rekon["effekte"]
                  if e["Study_ID"] == "S001" and e["Report_ID"] == "R001")

    # Kontrollrechnung: t aus M_diff und SE_diff
    m_diff = 67.52 - 59.91
    se_diff = math.sqrt(20.21 ** 2 / n_t + 19.44 ** 2 / n_c)
    t_aus_werten = m_diff / se_diff

    ergebnis = {
        "gold_rohzeile": felder,
        "gold_hedge_g_datei": gold_g,
        "rechnungen": {k: {kk: round(vv, 9) for kk, vv in v.items()}
                       for k, v in varianten.items()},
        "kontrolle_t": {"gedruckt": float(felder["t_value"]),
                        "aus_m_diff_und_se": round(t_aus_werten, 4),
                        "m_diff": m_diff, "se_diff": round(se_diff, 4)},
        "einheiten": {"M_treatment": m_t, "SD_treatment": sd_t,
                      "M_control": m_c, "SD_control": sd_c,
                      "hinweis": "M in Anteilen (0,6752), SD_control in Prozent (19,44)"},
    }

    ZIEL.mkdir(parents=True, exist_ok=True)
    (ZIEL / "audit.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")

    print("Goldzeile:", felder)
    print(f"\nGold hedge_g (Datei): {gold_g}")
    for k, v in varianten.items():
        print(f"  {k:<32} sp={v['sp']:.6f} d={v['d']:.9f} g={v['g']:.9f}")
    print(f"\nKontrolle t: gedruckt {felder['t_value']} | "
          f"aus M_diff/SE = {t_aus_werten:.4f}")
    print(f"Abweichung A gegen Gold: {varianten['A_prozentwerte']['g'] - gold_g:+.6f}")
    print(f"Abweichung C gegen Gold: {varianten['C_goldfelder_wie_eingetragen']['g'] - gold_g:+.6f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
