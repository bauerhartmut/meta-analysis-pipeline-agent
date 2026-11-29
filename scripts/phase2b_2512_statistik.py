#!/usr/bin/env python3
"""Phase 2B: unabhaengige Nachrechnung von arXiv 2512.01431.

Nachgebaut wird die Kette aus dem Autoren-Repo (Meta_Analysis_Markdown.Rmd):
  escalc(measure="SMD") je Primaerstudie -> Prioritaetswahl -> J-Korrektur
  -> rma(method="REML") -> Q, I2 -> Egger-Regression -> Trim-and-Fill (L0).

Keine Schaetzung fehlender Werte: fehlt eine Eingabe, faellt der Fall aus der
Kette und wird als Luecke gemeldet.
"""

from __future__ import annotations

import csv
import json
import math
import statistics
import sys
from pathlib import Path

BASE = Path("data/meta_nachbau/arxiv_2512.01431")
DATEN = BASE / "daten"

Z = 1.959963984540054
LOG_TO_D = math.sqrt(3) / math.pi

# Zielwerte aus dem Autoren-Repo (Plots/*.txt, robustness_*.csv)
ZIELE = {
    "estimate": 0.0226,
    "se": 0.0360,
    "ci_lo": -0.0479,
    "ci_hi": 0.0932,
    "tau2": 0.0101,
    "I2": 75.97,
    "Q": 40.0665,
    "egger_z": 2.3698,
    "egger_b": -0.1358,
    "trimfill_fehlend": 0,
}


def f(wert: str) -> float | None:
    if wert is None:
        return None
    wert = str(wert).strip().replace(",", ".")
    if not wert:
        return None
    try:
        return float(wert)
    except ValueError:
        return None


def smd_msd(m1: float, sd1: float, n1: int, m2: float, sd2: float, n2: int) -> tuple[float, float]:
    """escalc(measure="SMD"): Hedges' g aus Mittelwerten und SDs."""
    df = n1 + n2 - 2
    sp = math.sqrt(((n1 - 1) * sd1 ** 2 + (n2 - 1) * sd2 ** 2) / df)
    d = (m1 - m2) / sp
    j = 1 - 3 / (4 * df - 1)
    g = j * d
    vi = (n1 + n2) / (n1 * n2) + g ** 2 / (2 * (n1 + n2))
    return g, vi


def smd_t(t: float, n1: int, n2: int) -> tuple[float, float]:
    """escalc(measure="SMD", ti=...)."""
    df = n1 + n2 - 2
    d = t * math.sqrt(1 / n1 + 1 / n2)
    j = 1 - 3 / (4 * df - 1)
    g = j * d
    vi = (n1 + n2) / (n1 * n2) + g ** 2 / (2 * (n1 + n2))
    return g, vi


def fall_effekte(r: dict) -> list[dict]:
    """Alle anwendbaren Konversionsfaelle eines Datensatzes (wie im R-Code)."""
    n1, n2 = f(r.get("n_treatment")), f(r.get("n_control"))
    faelle = []
    if n1 and n2:
        m1, sd1 = f(r.get("M_treatment")), f(r.get("SD_treatment"))
        m2, sd2 = f(r.get("M_control")), f(r.get("SD_control"))
        if None not in (m1, sd1, m2, sd2):
            g, vi = smd_msd(m1, sd1, int(n1), m2, sd2, int(n2))
            faelle.append({"methode": "Mean+SD", "yi": g, "vi": vi, "is_g": True})
        t = f(r.get("t_value"))
        if t is not None:
            g, vi = smd_t(t, int(n1), int(n2))
            faelle.append({"methode": "t to d", "yi": g, "vi": vi, "is_g": True})
        fv = f(r.get("F_value"))
        if fv is not None:
            g, vi = smd_t(math.sqrt(fv), int(n1), int(n2))
            m1v, m2v = f(r.get("M_treatment")), f(r.get("M_control"))
            richtung = 1.0
            if m1v is not None and m2v is not None:
                richtung = 1.0 if (m1v - m2v) >= 0 else -1.0
            faelle.append({"methode": "F to d", "yi": g * richtung, "vi": vi, "is_g": True})
        mdiff, sediff = f(r.get("M_diff")), f(r.get("SE_diff"))
        if mdiff is not None and sediff not in (None, 0):
            g, vi = smd_t(mdiff / sediff, int(n1), int(n2))
            faelle.append({"methode": "Reg b/SE -> t -> SMD", "yi": g, "vi": vi, "is_g": True})

    # OR + 95%-CI -> d
    orv = f(r.get("odds_ratio"))
    clo, chi = f(r.get("CI_lower_or")), f(r.get("CI_upper_or"))
    if orv and clo and chi and orv > 0 and clo > 0 and chi > clo:
        se_log_or = (math.log(chi) - math.log(clo)) / (2 * Z)
        faelle.append({
            "methode": "OR to d",
            "yi": math.log(orv) * LOG_TO_D,
            "vi": se_log_or ** 2 * (3 / math.pi ** 2),
            "is_g": False,
        })

    # Proportionen (Anteil + CI) -> logit -> d
    pt, pc = f(r.get("M_treatment_perc")), f(r.get("M_control_perc"))
    tl, tu = f(r.get("CI_lower_treatment")), f(r.get("CI_upper_treatment"))
    cl, cu = f(r.get("CI_lower_control")), f(r.get("CI_upper_control"))
    if None not in (pt, pc, tl, tu, cl, cu) and tu > tl and cu > cl:
        pt = pt / 100 if pt > 1 else pt
        pc = pc / 100 if pc > 1 else pc
        se_t = (tu - tl) / (2 * Z)
        se_c = (cu - cl) / (2 * Z)
        if 0 < pt < 1 and 0 < pc < 1 and se_t > 0 and se_c > 0:
            lt, lc = math.log(pt / (1 - pt)), math.log(pc / (1 - pc))
            var = (se_t / (pt * (1 - pt))) ** 2 + (se_c / (pc * (1 - pc))) ** 2
            faelle.append({"methode": "Prop (CI orig) to d", "yi": (lt - lc) * LOG_TO_D,
                           "vi": var * (3 / math.pi ** 2), "is_g": False})

    # EMM + CI -> SMD
    mt, mc = f(r.get("M_treatment_emm")), f(r.get("M_control_emm"))
    if None not in (mt, mc, tl, tu, cl, cu, n1, n2) and tu > tl and cu > cl:
        sd_t = (tu - tl) / (2 * Z) * math.sqrt(n1)
        sd_c = (cu - cl) / (2 * Z) * math.sqrt(n2)
        if sd_t > 0 and sd_c > 0:
            g, vi = smd_msd(mt, sd_t, int(n1), mc, sd_c, int(n2))
            faelle.append({"methode": "EMM + CI to SMD", "yi": g, "vi": vi, "is_g": True})
    return faelle


PRIORITAET = ["Mean+SD", "t to d", "F to d", "EMM + CI to SMD",
              "Prop (CI orig) to d", "OR to d", "Reg b/SE -> t -> SMD"]


def waehle(faelle: list[dict]) -> dict | None:
    if not faelle:
        return None
    return sorted(faelle, key=lambda x: PRIORITAET.index(x["methode"]))[0]


def j_korrektur(gewaehlt: dict, n1: int, n2: int) -> tuple[float, float]:
    """safe_calc_effects(): J erneut anwenden, wenn is_g == FALSE."""
    yi, vi = gewaehlt["yi"], gewaehlt["vi"]
    if gewaehlt["is_g"]:
        return yi, vi
    df = n1 + n2 - 2
    j = 1 - 3 / max(4 * df - 1, 1e-8)
    return yi * j, vi * j ** 2


def reml(y: list[float], vi: list[float], tol: float = 1e-12, max_iter: int = 1000):
    k = len(y)
    tau2 = max(0.0, statistics.variance(y) - sum(vi) / k) if k > 1 else 0.0
    for _ in range(max_iter):
        w = [1 / (v + tau2) for v in vi]
        mu = sum(wi * yi for wi, yi in zip(w, y)) / sum(w)
        num = sum(wi ** 2 * ((yi - mu) ** 2 - v) for wi, yi, v in zip(w, y, vi))
        neu = num / sum(wi ** 2 for wi in w) + 1 / sum(w)
        neu = max(neu, 0.0)
        if abs(neu - tau2) < tol:
            tau2 = neu
            break
        tau2 = neu
    w = [1 / (v + tau2) for v in vi]
    mu = sum(wi * yi for wi, yi in zip(w, y)) / sum(w)
    se = math.sqrt(1 / sum(w))
    return mu, se, tau2, w


def q_stat(y: list[float], vi: list[float]) -> tuple[float, float]:
    w = [1 / v for v in vi]
    mu = sum(wi * yi for wi, yi in zip(w, y)) / sum(w)
    q = sum(wi * (yi - mu) ** 2 for wi, yi in zip(w, y))
    return q, len(y) - 1


def egger(y: list[float], vi: list[float], tau2: float) -> dict:
    """regtest(model="rma"): gewichtete Regression von yi auf sei.

    metafor nutzt hier die modellbasierte Kovarianz (X'WX)^-1, nicht die mit
    der Residualvarianz skalierte Variante.
    """
    sei = [math.sqrt(v) for v in vi]
    # metafor schaetzt tau^2 im Modell mit Moderator neu (REML), nicht aus dem
    # Nullmodell. Deshalb hier dieselbe Iteration wie in reml().
    for _ in range(500):
        w = [1 / (v + tau2) for v in vi]
        sw, swx, swy = sum(w), sum(wi * x for wi, x in zip(w, sei)), sum(wi * yi for wi, yi in zip(w, y))
        swxx = sum(wi * x * x for wi, x in zip(w, sei))
        swxy = sum(wi * x * yi for wi, x, yi in zip(w, sei, y))
        det = sw * swxx - swx ** 2
        b0 = (swxx * swy - swx * swxy) / det
        b1 = (sw * swxy - swx * swy) / det
        num = sum(wi ** 2 * ((yi - b0 - b1 * x) ** 2 - v)
                  for wi, x, yi, v in zip(w, sei, y, vi))
        neu = max(0.0, num / sum(wi ** 2 for wi in w) + 1 / sum(w))
        if abs(neu - tau2) < 1e-12:
            tau2 = neu
            break
        tau2 = neu
    w = [1 / (v + tau2) for v in vi]
    sw, swx, swy = sum(w), sum(wi * x for wi, x in zip(w, sei)), sum(wi * yi for wi, yi in zip(w, y))
    swxx = sum(wi * x * x for wi, x in zip(w, sei))
    swxy = sum(wi * x * yi for wi, x, yi in zip(w, sei, y))
    det = sw * swxx - swx ** 2
    b0 = (swxx * swy - swx * swxy) / det
    b1 = (sw * swxy - swx * swy) / det
    se_b1 = math.sqrt(sw / det)
    se_b0 = math.sqrt(swxx / det)
    return {
        "b0": b0, "b1": b1, "se_b1": se_b1,
        "z": b1 / se_b1,
        "ci_b0": (b0 - Z * se_b0, b0 + Z * se_b0),
        "p": 2 * (1 - 0.5 * (1 + math.erf(abs(b1 / se_b1) / math.sqrt(2)))),
    }


def i2_metafor(vi: list[float], tau2: float) -> float:
    """metafor: I2 = tau2 / (tau2 + vbar), vbar aus den FE-Gewichten."""
    w = [1 / v for v in vi]
    sw, sw2 = sum(w), sum(wi * wi for wi in w)
    k = len(vi)
    vbar = (k - 1) * sw / (sw ** 2 - sw2)
    return 100 * tau2 / (tau2 + vbar)


def trimfill_L0(y: list[float], vi: list[float], tau2: float) -> dict:
    """Duval-Tweedie L0: Anzahl fehlender Studien auf der linken Seite.

    Raenge werden ueber die Betraege der Residuen vergeben (Bindungen:
    mittlerer Rang); L0 = max(0, (4*S - k*(k+1)) / (2k-1)).
    """
    w = [1 / (v + tau2) for v in vi]
    mu = sum(wi * yi for wi, yi in zip(w, y)) / sum(w)
    abw = [(abs(yi - mu), 1 if yi > mu else -1) for yi in y]
    sortiert = sorted(range(len(abw)), key=lambda i: abw[i][0])
    raenge = [0.0] * len(abw)
    i = 0
    while i < len(sortiert):
        j = i
        while j + 1 < len(sortiert) and abs(abw[sortiert[j + 1]][0] - abw[sortiert[i]][0]) < 1e-12:
            j += 1
        mittel = (i + 1 + j + 1) / 2
        for m in range(i, j + 1):
            raenge[sortiert[m]] = mittel
        i = j + 1
    k = len(y)
    s = sum(r for r, (_, vorz) in zip(raenge, abw) if vorz > 0)
    l0 = max(0.0, (4 * s - k * (k + 1)) / (2 * k - 1))
    return {"L0": l0, "k": k, "positiv": sum(1 for _, v in abw if v > 0), "rangsumme": s}


def main() -> int:
    pfad = DATEN / "effects_raw.csv"
    rows = list(csv.DictReader(pfad.open(encoding="utf-8"), delimiter=";"))
    echte = [r for r in rows if (r.get("Include/Exclude") or "").strip().upper() == "INCLUDE"]

    # Effekte je Zeile
    rekon = []
    for r in echte:
        gewaehlt = waehle(fall_effekte(r))
        n1, n2 = int(f(r["n_treatment"])), int(f(r["n_control"]))
        if gewaehlt is None:
            rekon.append({"Study_ID": r["Study_ID"], "Report_ID": r["Report_ID"],
                          "methode": None, "fehler": "keine Konversion moeglich"})
            continue
        yi, vi = j_korrektur(gewaehlt, n1, n2)
        rekon.append({
            "Study_ID": r["Study_ID"], "Report_ID": r["Report_ID"],
            "methode": gewaehlt["methode"],
            "hedge_g": round(yi, 10), "vi_g": round(vi, 12),
            "n_treatment": n1, "n_control": n2,
            "ist_g": gewaehlt["is_g"],
        })

    # Vergleich mit der Autoren-Tabelle
    from phase2b_2512_daten import lesen
    autoren = {}
    for blatt in lesen(BASE / "quellen" / "all_effect_sizes.xlsx").values():
        for z in blatt[1:]:
            sid = z.get("A", "")
            if not sid:
                continue
            autoren[(sid, z.get("B", ""))] = {
                "methode": z.get("C", ""),
                "hedge_g": f(z.get("G", "")),
                "vi_g": f(z.get("H", "")),
            }
    max_diff = 0.0
    for e in rekon:
        a = autoren.get((e["Study_ID"], e["Report_ID"]))
        if not a or e.get("hedge_g") is None:
            e["autoren_vergleich"] = "fehlt"
            continue
        d = abs(e["hedge_g"] - (a["hedge_g"] or 0))
        max_diff = max(max_diff, d)
        e["autoren_g"] = a["hedge_g"]
        e["autoren_methode"] = a["methode"]
        e["diff"] = round(d, 10)
        e["ok"] = d < 1e-6

    (DATEN / "effect_size_reconstruction.json").write_text(
        json.dumps({"effekte": rekon, "max_abweichung_g": max_diff}, ensure_ascii=False, indent=2),
        encoding="utf-8")

    # Statistik
    y = [e["hedge_g"] for e in rekon]
    vi = [e["vi_g"] for e in rekon]
    mu, se, tau2, w = reml(y, vi)
    q, df = q_stat(y, vi)
    i2 = i2_metafor(vi, tau2)
    eg = egger(y, vi, tau2)
    tf = trimfill_L0(y, vi, tau2)

    ergebnis = {
        "k_effekte": len(y), "k_studien": len({e["Study_ID"] for e in rekon}),
        "eigene": {
            "estimate": mu, "se": se, "ci_lo": mu - Z * se, "ci_hi": mu + Z * se,
            "z": mu / se, "tau2": tau2, "Q": q, "Q_df": df, "I2": i2,
            "egger_b0": eg["b0"], "egger_b1": eg["b1"], "egger_z": eg["z"],
            "egger_p": eg["p"], "trimfill_L0": tf["L0"],
        },
        "ziele": ZIELE,
        "abweichungen": {
            "estimate": round(abs(mu - ZIELE["estimate"]), 4),
            "se": round(abs(se - ZIELE["se"]), 4),
            "tau2": round(abs(tau2 - ZIELE["tau2"]), 4),
            "Q": round(abs(q - ZIELE["Q"]), 4),
            "I2": round(abs(i2 - ZIELE["I2"]), 2),
            "egger_z": round(abs(eg["z"] - ZIELE["egger_z"]), 4),
            "egger_b0": round(abs(eg["b0"] - ZIELE["egger_b"]), 4),
        },
        "gewichte_prozent": [round(100 * wi / sum(w), 2) for wi in w],
        "reihenfolge": ["%s/%s" % (e["Study_ID"], e["Report_ID"]) for e in rekon],
        "max_abweichung_g": max_diff,
        "trimfill_detail": tf,
    }
    # Sensitivitaet: S001 wurde mit SD_treatment = 0,2021 (Anteil) und
    # SD_control = 19,44 (Prozent-Skala) kodiert. Die Primaerstudie nennt
    # M = 67,52 % (SD 20,21) gegen M = 59,91 % (SD 19,44). Hier wird nur die
    # Einheit der Kontroll-SD korrigiert, nichts geschaetzt.
    sens = None
    for i, e in enumerate(rekon):
        if e["Study_ID"] == "S001":
            g_korr, vi_korr = smd_msd(0.6752, 0.2021, 354, 0.5991, 0.1944, 354)
            y2 = list(y)
            vi2 = list(vi)
            y2[i], vi2[i] = g_korr, vi_korr
            mu2, se2, tau2_2, _ = reml(y2, vi2)
            sens = {
                "grund": "SD_control in Prozent-Skala (19,44) statt Anteil (0,1944)",
                "g_original": y[i], "g_korrigiert": g_korr,
                "vi_original": vi[i], "vi_korrigiert": vi_korr,
                "estimate_korrigiert": mu2, "se_korrigiert": se2,
                "ci_korrigiert": [mu2 - Z * se2, mu2 + Z * se2],
                "tau2_korrigiert": tau2_2,
                "I2_korrigiert": i2_metafor(vi2, tau2_2),
            }
    ergebnis["sensitivitaet_s001"] = sens

    (DATEN / "statistical_reproduction.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")

    print("k = %d Effekte aus %d Studien" % (ergebnis["k_effekte"], ergebnis["k_studien"]))
    print("max |g_eigen - g_autoren| = %.2e" % max_diff)
    print("\n%-14s %12s %12s %10s" % ("Groesse", "eigen", "Autoren", "|diff|"))
    print("%-14s %12.6f %12.4f %10.6f" % ("estimate", mu, ZIELE["estimate"], abs(mu - ZIELE["estimate"])))
    print("%-14s %12.6f %12.4f %10.6f" % ("SE", se, ZIELE["se"], abs(se - ZIELE["se"])))
    print("%-14s %12.6f %12.4f %10.6f" % ("CI unten", mu - Z * se, ZIELE["ci_lo"], abs(mu - Z * se - ZIELE["ci_lo"])))
    print("%-14s %12.6f %12.4f %10.6f" % ("CI oben", mu + Z * se, ZIELE["ci_hi"], abs(mu + Z * se - ZIELE["ci_hi"])))
    print("%-14s %12.6f %12.4f %10.6f" % ("tau^2", tau2, ZIELE["tau2"], abs(tau2 - ZIELE["tau2"])))
    print("%-14s %12.4f %12.2f %10.4f" % ("Q", q, ZIELE["Q"], abs(q - ZIELE["Q"])))
    print("%-14s %12.4f %12.2f %10.4f" % ("I^2", i2, ZIELE["I2"], abs(i2 - ZIELE["I2"])))
    print("%-14s %12.4f %12.4f %10.4f" % ("Egger b0", eg["b0"], ZIELE["egger_b"], abs(eg["b0"] - ZIELE["egger_b"])))
    print("%-14s %12.4f %12.4f %10.4f" % ("Egger z", eg["z"], ZIELE["egger_z"], abs(eg["z"] - ZIELE["egger_z"])))
    print("%-14s %12s %12d" % ("TrimFill L0", round(tf["L0"], 3), ZIELE["trimfill_fehlend"]))
    if sens:
        print("\nSensitivitaet S001 (nur Einheit der Kontroll-SD korrigiert):")
        print("  g: %.4f -> %.4f" % (sens["g_original"], sens["g_korrigiert"]))
        print("  Pool: %.4f -> %.4f  CI [%.4f; %.4f]  tau2 %.4f  I2 %.2f" % (
            mu, sens["estimate_korrigiert"], sens["ci_korrigiert"][0],
            sens["ci_korrigiert"][1], sens["tau2_korrigiert"], sens["I2_korrigiert"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
