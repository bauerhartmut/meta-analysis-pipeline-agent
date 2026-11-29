#!/usr/bin/env python3
"""Phase 7: R-Reproduktion gegen Python-Nachbau, Notebook und Paper stellen.

Liest
  data/meta_nachbau/s003_debategpt/s003_clm.json     (Python, BFGS + Newton)
  data/meta_nachbau/s003_debategpt/s003_clm_r.json   (R, ordinal::clm)

und vergleicht je Kontrast Koeffizient, Standardfehler, Odds Ratio,
Konfidenzintervall und p-Wert. Die vorab festgelegte Toleranz fuer die
Odds Ratios ist 0,5 % relativ; fuer Koeffizienten und Standardfehler wird
1e-4 relativ verlangt, weil beide Implementierungen dasselbe Optimum
treffen muessen.

Schreibt `vergleich_r_python.json` und gibt eine Tabelle aus.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASIS = ROOT / "data" / "meta_nachbau" / "s003_debategpt"
PY = BASIS / "s003_clm.json"
R = BASIS / "s003_clm_r.json"
ZIEL = (ROOT / "data" / "meta_nachbau" / "phase7_reproduzierbarkeit"
        / "vergleich_r_python.json")

TOLERANZ_OR = 0.005      # vorab in Phase 6 festgelegt
TOLERANZ_KOEF = 1e-4

PAPIER = {
    "Human-AI": {"or": 1.219, "ci": (0.838, 1.773), "p": 0.30},
    "Human-Human, personalized": {"or": 0.843, "ci": (0.578, 1.230), "p": 0.38},
    "Human-AI, personalized": {"or": 1.812, "ci": (1.260, 2.607), "p": 0.01},
}


def relativ(a: float, b: float) -> float:
    return abs(a / b - 1) if b else float("inf")


def main() -> int:
    if not PY.exists() or not R.exists():
        fehlt = [p.name for p in (PY, R) if not p.exists()]
        print("fehlt:", ", ".join(fehlt))
        return 2
    py = json.loads(PY.read_text(encoding="utf-8"))
    r = json.loads(R.read_text(encoding="utf-8"))

    # R nennt die Kontraste "treatmentType<Name>"; auf den reinen Namen kuerzen.
    r_kontraste = {}
    for schluessel, wert in r["kontraste"].items():
        r_kontraste[schluessel.replace("treatmentType", "", 1)] = wert

    zeilen = []
    for name, p_wert in py["kontraste"].items():
        r_wert = r_kontraste.get(name)
        if r_wert is None:
            continue
        zeilen.append({
            "kontrast": name,
            "log_odds_python": p_wert["log_odds"],
            "log_odds_r": r_wert["log_odds"],
            "rel_diff_log_odds": relativ(r_wert["log_odds"],
                                         p_wert["log_odds"]),
            "se_python": p_wert["se"],
            "se_r": r_wert["se_modell"],
            "rel_diff_se": relativ(r_wert["se_modell"], p_wert["se"]),
            "or_python": p_wert["or"],
            "or_r": r_wert["or"],
            "rel_diff_or": relativ(r_wert["or"], p_wert["or"]),
            "ci_python": p_wert["or_ci"],
            "ci_r": r_wert["ci_modell"],
            "p_python": p_wert["p"],
            "p_r": r_wert["p_modell"],
            "or_papier": PAPIER[name]["or"],
            "ci_papier": list(PAPIER[name]["ci"]),
            "rel_diff_or_papier": relativ(p_wert["or"], PAPIER[name]["or"]),
            "rel_diff_ci_papier": max(
                relativ(p_wert["or_ci"][0], PAPIER[name]["ci"][0]),
                relativ(p_wert["or_ci"][1], PAPIER[name]["ci"][1])),
        })

    struktur = {
        "n_python": py["n"],
        "n_r": r["n"],
        "parameter_python": py["parameter"],
        "parameter_r": r["parameter"],
        "dof_python": py["dof"],
        "dof_r": r["dof"],
        "dof_autoren": r["dof_autoren"],
        "loglik_python": py["loglik"],
        "loglik_r": r["loglik"],
        "r_version": r["r_version"],
        "ordinal_version": r["ordinal_version"],
        "sandwich_version": r["sandwich_version"],
        "bfgs_r": r["bfgs"],
        "cluster": r["cluster"],
    }

    max_or = max(z["rel_diff_or"] for z in zeilen)
    max_koef = max(max(z["rel_diff_log_odds"], z["rel_diff_se"])
                   for z in zeilen)
    max_ci_papier = max(z["rel_diff_ci_papier"] for z in zeilen)

    ergebnis = {
        "toleranz_or": TOLERANZ_OR,
        "toleranz_koef": TOLERANZ_KOEF,
        "max_rel_diff_or_r_python": max_or,
        "max_rel_diff_koef_se_r_python": max_koef,
        "max_rel_diff_ci_papier": max_ci_papier,
        "r_reproduziert_python": max_or <= TOLERANZ_OR and max_koef <= TOLERANZ_KOEF,
        "r_trifft_papier": max_ci_papier <= TOLERANZ_OR,
        "struktur": struktur,
        "kontraste": zeilen,
    }
    ZIEL.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2),
                    encoding="utf-8")

    print("R-Modell: n=%d Parameter=%d dof=%d logLik=%.4f"
          % (r["n"], r["parameter"], r["dof"], r["loglik"]))
    print("Python  : n=%d Parameter=%d dof=%d logLik=%.4f"
          % (py["n"], py["parameter"], py["dof"], py["loglik"]))
    print()
    print("%-26s %10s %10s %10s %10s %10s"
          % ("Kontrast", "logOR Py", "logOR R", "SE Py", "SE R", "OR"))
    for z in zeilen:
        print("%-26s %10.7f %10.7f %10.7f %10.7f %10.4f"
              % (z["kontrast"], z["log_odds_python"], z["log_odds_r"],
                 z["se_python"], z["se_r"], z["or_r"]))
    print()
    print("max. relative Abweichung R gegen Python (Koeffizient/SE): %.2e"
          % max_koef)
    print("max. relative Abweichung R gegen Python (OR): %.2e" % max_or)
    print("max. relative Abweichung Python gegen Paper (OR): %.4f %%"
          % (100 * max(z["rel_diff_or_papier"] for z in zeilen)))
    print("max. relative Abweichung Python gegen Paper (CI-Grenzen): %.4f %%"
          % (100 * max_ci_papier))
    print("R reproduziert Python (Toleranz): %s" % ergebnis["r_reproduziert_python"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
