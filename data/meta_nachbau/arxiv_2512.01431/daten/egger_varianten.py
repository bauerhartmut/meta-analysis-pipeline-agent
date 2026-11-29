#!/usr/bin/env python3
"""Probe: welche Gewichtung/SE-Variante trifft den metafor-regtest-Wert?

Nur Diagnose, kein Produktivpfad. Ziel: z = 2.3698, b0 = -0.1358.
"""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
Z = 1.959963984540054


def daten():
    eff = json.loads((BASE / "daten" / "effect_size_reconstruction.json").read_text(encoding="utf-8"))
    y = [e["hedge_g"] for e in eff["effekte"]]
    vi = [e["vi_g"] for e in eff["effekte"]]
    return y, vi


def wls(y, vi, tau2, sei=None, s2_skala=False, df_skala=None):
    sei = sei or [math.sqrt(v) for v in vi]
    w = [1 / (v + tau2) for v in vi]
    sw = sum(w)
    swx = sum(wi * x for wi, x in zip(w, sei))
    swy = sum(wi * yi for wi, yi in zip(w, y))
    swxx = sum(wi * x * x for wi, x in zip(w, sei))
    swxy = sum(wi * x * yi for wi, x, yi in zip(w, sei, y))
    det = sw * swxx - swx ** 2
    b0 = (swxx * swy - swx * swxy) / det
    b1 = (sw * swxy - swx * swy) / det
    se = math.sqrt(sw / det)
    if s2_skala:
        rss = sum(wi * (yi - b0 - b1 * x) ** 2 for wi, x, yi in zip(w, sei, y))
        se *= math.sqrt(rss / df_skala)
    return b0, b1, se, b1 / se


def main() -> int:
    y, vi = daten()
    eff = json.loads((BASE / "daten" / "statistical_reproduction.json").read_text(encoding="utf-8"))
    tau2_null = eff["eigene"]["tau2"]
    k = len(y)
    print("Ziel: b0=-0.1358  z=2.3698 (k=%d, tau2_null=%.5f)" % (k, tau2_null))
    varianten = []
    for bez, t2 in [("tau2=0 (FE)", 0.0), ("tau2_null", tau2_null), ("tau2_reg", None)]:
        if t2 is None:
            continue
        for skala in (False, True):
            b0, b1, se, z = wls(y, vi, t2, s2_skala=skala, df_skala=k - 2)
            varianten.append((bez + (" +s2" if skala else " +modell"), b0, b1, se, z))
    # Regression mit Neuberechnung von tau2 (REML) und s2-Skalierung
    tau2 = tau2_null
    for _ in range(500):
        sei = [math.sqrt(v) for v in vi]
        w = [1 / (v + tau2) for v in vi]
        sw, swx, swy = sum(w), sum(wi * x for wi, x in zip(w, sei)), sum(wi * yi for wi, yi in zip(w, y))
        swxx = sum(wi * x * x for wi, x in zip(w, sei))
        swxy = sum(wi * x * yi for wi, x, yi in zip(w, sei, y))
        det = sw * swxx - swx ** 2
        b0 = (swxx * swy - swx * swxy) / det
        b1 = (sw * swxy - swx * swy) / det
        num = sum(wi ** 2 * ((yi - b0 - b1 * x) ** 2 - v) for wi, x, yi, v in zip(w, sei, y, vi))
        neu = max(0.0, num / sum(wi ** 2 for wi in w) + 1 / sum(w))
        if abs(neu - tau2) < 1e-13:
            tau2 = neu
            break
        tau2 = neu
    b0, b1, se, z = wls(y, vi, tau2, s2_skala=True, df_skala=k - 2)
    varianten.append(("tau2_reg (%.5f) +s2" % tau2, b0, b1, se, z))
    b0, b1, se, z = wls(y, vi, tau2)
    varianten.append(("tau2_reg (%.5f) +modell" % tau2, b0, b1, se, z))
    # ungewichtete Regression
    n = len(y)
    sx = sum(math.sqrt(v) for v in vi); sy = sum(y)
    sxx = sum(v for v in vi); sxy = sum(math.sqrt(v) * yi for v, yi in zip(vi, y))
    det = n * sxx - sx ** 2
    b0u = (sxx * sy - sx * sxy) / det
    b1u = (n * sxy - sx * sy) / det
    rss = sum((yi - b0u - b1u * math.sqrt(v)) ** 2 for v, yi in zip(vi, y))
    seu = math.sqrt(rss / (n - 2) * n / det)
    varianten.append(("ungewichtet OLS", b0u, b1u, seu, b1u / seu))

    print("%-24s %9s %9s %9s %8s" % ("Variante", "b0", "b1", "SE(b1)", "z"))
    for v in varianten:
        print("%-24s %9.4f %9.4f %9.4f %8.4f" % v)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
