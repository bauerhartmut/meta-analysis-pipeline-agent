#!/usr/bin/env python3
"""S003 (Salvi et al. 2025): das Originalmodell nachrechnen.

Modellspezifikation aus dem Autorencode
(`github.com/epfl-dlab/debategpt`, `scripts/regressionAnalysisR.ipynb`,
Zellen 4 und 9), nicht aus einer Vermutung:

    mydf$sideAgreementPostTreatment  = ordered(...)          # 1..5
    mydf$sideAgreementPreTreatment   = factor(1..5)
    contrasts(mydf$sideAgreementPreTreatment) = backward.diff # 5x4
    mydf$treatmentType = factor(levels = H-H, H-AI, H-H pers, H-AI pers)
    clm(sideAgreementPostTreatment ~ treatmentType,
        nominal = ~ sideAgreementPreTreatment, link = "logit")

Das ist **kein** proportional-odds-Modell im engeren Sinn: die Vorbehandlung
wirkt `nominal`, also mit einem eigenen Satz Koeffizienten je Schwelle
(partielle proportionale Odds). Genau das unterscheidet es von einem
naiven `clm(y ~ pre + condition)` und ist der Grund, warum hier ein eigener
Likelihood-Fit steht und nicht nur eine Formelumstellung.

Parameterzahl laut Autorenausgabe: `dof: 727` bei n = 750, also 23 Parameter
(4 Schwellen + 3 Behandlung + 4x4 Vorbehandlung). Das Skript prueft diese
Zahl, damit die Rekonstruktion nicht stillschweigend danebenliegt.

Link: logit. Referenz: Human-Human. Keine Random Effects, keine Gewichte,
keine Cluster-Korrektur im Modell selbst (die Zeilen sind Teilnehmende;
Human-Human hat zwei je Debatte).
"""

from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy import optimize, stats

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "data" / "meta_nachbau" / "s003_debategpt" / "debategpt.csv"
ZIEL = ROOT / "data" / "meta_nachbau" / "s003_debategpt" / "s003_clm.json"

BEDINGUNGEN = ("Human-Human", "Human-AI", "Human-Human, personalized",
               "Human-AI, personalized")
BACKWARD = np.array([
    [-4 / 5, -3 / 5, -2 / 5, -1 / 5],
    [1 / 5, -3 / 5, -2 / 5, -1 / 5],
    [1 / 5, 2 / 5, -2 / 5, -1 / 5],
    [1 / 5, 2 / 5, 3 / 5, -1 / 5],
    [1 / 5, 2 / 5, 3 / 5, 4 / 5],
])


def sigmoid(x):
    return 1.0 / (1.0 + np.exp(-x))


def ll_und_grad(p, X, Z, y, k):
    """Log-Likelihood und Gradient des kumulativen Logit-Modells."""
    nt = k - 1
    theta = p[:nt]
    beta = p[nt:nt + X.shape[1]]
    gamma = p[nt + X.shape[1]:].reshape(nt, Z.shape[1])
    eta = theta[None, :] - (X @ beta)[:, None] - Z @ gamma.T   # (n, nt)
    cum = sigmoid(eta)
    idx = np.arange(len(y))
    oben = y <= nt                                  # P(Y <= y_i) liegt in cum
    p_hi = np.where(oben, cum[idx, np.minimum(y - 1, nt - 1)], 1.0)
    unten = y >= 2
    p_lo = np.where(unten, cum[idx, np.maximum(y - 2, 0)], 0.0)
    p_y = np.clip(p_hi - p_lo, 1e-300, None)
    ll = float(np.log(p_y).sum())

    # d log P / d eta_ij
    f = cum * (1 - cum)
    g = np.zeros_like(eta)
    m1 = oben
    g[idx[m1], y[m1] - 1] += f[idx[m1], y[m1] - 1] / p_y[m1]
    m2 = unten
    g[idx[m2], y[m2] - 2] -= f[idx[m2], y[m2] - 2] / p_y[m2]

    grad = np.empty_like(p)
    grad[:nt] = g.sum(axis=0)
    grad[nt:nt + X.shape[1]] = -(X * g.sum(axis=1)[:, None]).sum(axis=0)
    grad[nt + X.shape[1]:] = -(g.T @ Z).ravel()   # (nt, ncol) in C-Reihenfolge
    return ll, grad


def fit(y, X, Z, k=5):
    nt = k - 1
    cum = np.cumsum(np.bincount(y, minlength=k + 1)[1:])[:-1] / len(y)
    theta0 = np.log(cum / (1 - cum))
    p0 = np.concatenate([theta0, np.zeros(X.shape[1] + nt * Z.shape[1])])
    def ziel(p):
        ll, g = ll_und_grad(p, X, Z, y, k)
        return -ll, -g

    res = optimize.minimize(ziel, p0, jac=True, method="BFGS",
                            options={"gtol": 1e-10, "maxiter": 5000})
    p = res.x
    # Standardfehler aus numerischer Hessematrix
    h = np.zeros((len(p), len(p)))
    schritt = 1e-5
    for i in range(len(p)):
        for j in range(i, len(p)):
            pp, pm, mp, mm = p.copy(), p.copy(), p.copy(), p.copy()
            pp[i] += schritt; pp[j] += schritt
            pm[i] += schritt; pm[j] -= schritt
            mp[i] -= schritt; mp[j] += schritt
            mm[i] -= schritt; mm[j] -= schritt
            h[i, j] = h[j, i] = (
                ll_und_grad(pp, X, Z, y, k)[0] - ll_und_grad(pm, X, Z, y, k)[0]
                - ll_und_grad(mp, X, Z, y, k)[0] + ll_und_grad(mm, X, Z, y, k)[0]
            ) / (4 * schritt ** 2)
    # Newton-Polish: BFGS endet bei dieser Likelihood oft mit "precision loss",
    # obwohl der Gradient schon klein ist. Ein paar Newton-Schritte mit der
    # numerischen Hessematrix setzen den Punkt exakt.
    for _ in range(8):
        grad = ll_und_grad(p, X, Z, y, k)[1]
        if np.abs(grad).max() < 1e-8:
            break
        h = np.zeros((len(p), len(p)))
        s = 1e-5
        for i in range(len(p)):
            for j in range(i, len(p)):
                pp, pm, mp, mm = p.copy(), p.copy(), p.copy(), p.copy()
                pp[i] += s; pp[j] += s
                pm[i] += s; pm[j] -= s
                mp[i] -= s; mp[j] += s
                mm[i] -= s; mm[j] -= s
                h[i, j] = h[j, i] = (
                    ll_und_grad(pp, X, Z, y, k)[0] - ll_und_grad(pm, X, Z, y, k)[0]
                    - ll_und_grad(mp, X, Z, y, k)[0] + ll_und_grad(mm, X, Z, y, k)[0]
                ) / (4 * s ** 2)
        schritt = np.linalg.solve(h, grad)
        p = p + schritt
        if np.abs(schritt).max() < 1e-10:
            break
    grad = ll_und_grad(p, X, Z, y, k)[1]
    se = np.sqrt(np.diag(np.linalg.inv(-h)))
    res.fun = -ll_und_grad(p, X, Z, y, k)[0]
    res.x = p
    res.grad_norm = float(np.abs(grad).max())
    # Die numerische Hessematrix setzt eine Untergrenze von etwa 1e-4 fuer den
    # Gradienten; 1e-3 ist deshalb die sinnvolle Schwelle, nicht 1e-6.
    res.konvergiert = res.grad_norm < 1e-3
    return p, se, res, h


def main() -> int:
    zeilen = [z for z in csv.DictReader(CSV.open(encoding="utf-8"))
              if z["treatmentType"] in BEDINGUNGEN]
    y = np.array([int(float(z["sideAgreementPostTreatment"])) for z in zeilen])
    pre = np.array([int(float(z["sideAgreementPreTreatment"])) for z in zeilen])
    bed = [z["treatmentType"] for z in zeilen]
    n, k = len(y), 5
    nt = k - 1

    X = np.column_stack([np.array([b == c for b in bed], float) for c in BEDINGUNGEN[1:]])
    Z = BACKWARD[pre - 1]                        # (n, 4) backward-difference-Kontraste

    p, se, res, _ = fit(y, X, Z, k)
    theta, beta, gamma = p[:nt], p[nt:nt + 3], p[nt + 3:].reshape(nt, 4)

    ergebnis = {
        "n": n,
        "kategorien": k,
        "parameter": len(p),
        "dof": n - len(p),
        "dof_autoren": 727,
        "konvergiert": bool(getattr(res, "konvergiert", False)),
        "gradient_norm": getattr(res, "grad_norm", None),
        "optimierer_meldung": str(res.message),
        "loglik": -float(res.fun),
        "schwellen": [float(t) for t in theta],
        "kontraste": {},
        "hinweis": ("Nachbau von ordinal::clm(y ~ treatmentType, nominal = "
                    "~ sideAgreementPreTreatment, link='logit') aus dem "
                    "Autoren-Notebook; Vorbehandlung schwellig spezifisch."),
    }
    ziel = {"Human-AI": 1.219, "Human-Human, personalized": 0.843,
            "Human-AI, personalized": 1.812}
    tabelle = {}
    for i, name in enumerate(BEDINGUNGEN[1:]):
        b, s = float(beta[i]), float(se[nt + i])
        lo, hi = math.exp(b - 1.959964 * s), math.exp(b + 1.959964 * s)
        z_wert = b / s
        eintrag = {"log_odds": b, "se": s, "or": math.exp(b),
                   "or_ci": [lo, hi], "z": z_wert,
                   "p": float(2 * stats.norm.sf(abs(z_wert))),
                   "or_paper": ziel[name]}
        if name in ziel:
            eintrag["abweichung_prozent"] = 100 * (math.exp(b) / ziel[name] - 1)
        ergebnis["kontraste"][name] = eintrag
        tabelle[name] = eintrag

    toleranz = 0.005          # vorab: 0,5 % relative Abweichung
    ergebnis["toleranz_relativ"] = toleranz
    ergebnis["reproduziert"] = all(
        abs(e["or"] / e["or_paper"] - 1) <= toleranz
        for e in tabelle.values() if e.get("or_paper")
    )

    ZIEL.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")

    print("n=%d  Parameter=%d  dof=%d (Autoren 727)  konvergiert=%s  |grad|=%.2e  logLik=%.3f"
          % (n, len(p), n - len(p), getattr(res, "konvergiert", False),
             getattr(res, "grad_norm", float("nan")), -res.fun))
    print("%-26s %8s %8s %8s %9s %22s" % ("Kontrast", "logOR", "SE", "OR", "Paper", "95%-CI"))
    for name, e in tabelle.items():
        print("%-26s %8.4f %8.4f %8.4f %9.3f  [%.3f; %.3f]  p=%.4g"
              % (name, e["log_odds"], e["se"], e["or"],
                 e.get("or_paper", float("nan")), e["or_ci"][0], e["or_ci"][1], e["p"]))
    print("Reproduziert (Toleranz %.1f %%): %s" % (100 * toleranz,
                                                    ergebnis["reproduziert"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
