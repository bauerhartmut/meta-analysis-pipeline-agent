"""Missing-Study-Sensitivitaet fuer den HbA1c-Pool aus partial_reproduction_v1.

Fragestellung: Welche HbA1c-Effekte muessten BN 2015 und EA 2016 zeigen, damit
der gepoolte Wert den publizierten -0,49 % erreicht?

Wichtig: Der Punktwert allein genuegt nicht. Jede hinzugefuegte Studie aendert
(a) ihr eigenes Gewicht ueber ihre Varianz und (b) tau^2 und damit ALLE
Gewichte, weil DerSimonian-Laird tau^2 aus Q schaetzt. Deshalb wird fuer jedes
Szenario tau^2 neu geschaetzt und die gesuchte Effektgroesse numerisch geloest
(dichtes Gitter mit Vorzeichenwechsel, deterministisch).

Szenarien:
  A  BN 2015 allein im Pool
  B  EA 2016 allein im Pool
  C  beide, gleicher Effekt
  D  beide, EA in Abhaengigkeit von BN (Kurve)
  E  plausibles Gitter: gepoolter Wert und I^2 in Abhaengigkeit der Annahmen
  F  Praezisionsprobe: welche Studienzahl passt zur Breite des publizierten KI?

Keine Netzabrufe, keine Modellaufrufe, keine Aenderung am Harness.
"""

from __future__ import annotations

import csv
import math
import os

import numpy as np

BASIS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAUF = os.path.join(BASIS, "data", "meta_nachbau", "rebuild01_wu2019",
                    "partial_reproduction_v1")
AUSGABE = os.path.join(LAUF, "missing_study")
ZIEL = -0.49
ZIEL_CI = (-0.71, -0.28)
ZIEL_SE = (ZIEL_CI[1] - ZIEL_CI[0]) / (2 * 1.959964)


def pool_dl(y, v):
    """Random Effects (DL) mit neu geschaetztem tau^2."""
    y = np.asarray(y, dtype=float)
    v = np.asarray(v, dtype=float)
    k = len(y)
    w = 1.0 / v
    fe = float(np.sum(w * y) / np.sum(w))
    q = float(np.sum(w * y * y) - (np.sum(w * y) ** 2) / np.sum(w))
    df = k - 1
    c = float(np.sum(w) - np.sum(w * w) / np.sum(w))
    tau2 = max(0.0, (q - df) / c) if c > 0 and k > 1 else 0.0
    ws = 1.0 / (v + tau2)
    est = float(np.sum(ws * y) / np.sum(ws))
    se = math.sqrt(1.0 / float(np.sum(ws)))
    i2 = max(0.0, 1.0 - df / q) * 100.0 if q > 0 and df > 0 else 0.0
    return {"k": k, "est": est, "se": se, "tau2": tau2, "i2": i2, "q": q, "df": df,
            "ci_low": est - 1.959964 * se, "ci_high": est + 1.959964 * se}


def loese_effekt(basis_y, basis_v, se_list, ziel=ZIEL, fest=None,
                 spanne=(-5.0, 5.0), schritt=0.001):
    """Sucht den Effekt, bei dem der Pool ``ziel`` trifft.

    ``se_list`` gibt die Standardfehler der hinzugefuegten Studien vor. Ist
    ``fest`` None, bekommen ALLE hinzugefuegten Studien denselben variierten
    Effekt (Szenario "beide gleich"); sonst bleibt jede Studie auf ihrem
    festen Wert und nur die erste wird variiert.
    """
    def pool_mit(e):
        y = list(basis_y) + [e if fest is None else (e if i == 0 else fest[i])
                             for i in range(len(se_list))]
        v = list(basis_v) + [s ** 2 for s in se_list]
        return pool_dl(y, v)

    vorher = None
    e = spanne[0]
    while e <= spanne[1] + 1e-12:
        ergebnis = pool_mit(e)
        diff = ergebnis["est"] - ziel
        if vorher is not None and vorher[1] * diff < 0:
            # lineare Interpolation zwischen den beiden Gitterpunkten
            e_treffer = vorher[0] + schritt * abs(vorher[1]) / (abs(vorher[1]) + abs(diff))
            return e_treffer, pool_mit(e_treffer)
        if abs(diff) < 1e-12:
            return e, ergebnis
        vorher = (e, diff)
        e += schritt
    return None, None


def main() -> int:
    os.makedirs(AUSGABE, exist_ok=True)
    with open(os.path.join(LAUF, "extraction_results.csv"), encoding="utf-8-sig",
              newline="") as fh:
        zeilen = [z for z in csv.DictReader(fh, delimiter=";") if z["outcome"] == "HbA1c"]
    basis_y = [float(z["effekt"]) for z in zeilen]
    basis_v = [float(z["se"]) ** 2 for z in zeilen]
    basis = pool_dl(basis_y, basis_v)

    se_kandidaten = [0.06, 0.08, 0.10, 0.12, 0.15]
    ergebnisse = []

    # A und B: je eine fehlende Studie allein
    for name in ("A: BN 2015 allein", "B: EA 2016 allein"):
        for se_wert in se_kandidaten:
            e, pool = loese_effekt(basis_y, basis_v, [se_wert])
            ergebnisse.append([name, f"SE {se_wert:.2f}",
                               f"{e:.3f}" if e is not None else "nicht erreichbar",
                               f"{pool['est']:.4f}" if pool else "",
                               f"{pool['ci_low']:.3f}" if pool else "",
                               f"{pool['ci_high']:.3f}" if pool else "",
                               f"{pool['se']:.4f}" if pool else "",
                               f"{pool['i2']:.1f}" if pool else "",
                               f"{pool['tau2']:.4f}" if pool else ""])

    # C: beide mit gleichem Effekt
    for se_wert in se_kandidaten:
        e, pool = loese_effekt(basis_y, basis_v, [se_wert, se_wert])
        ergebnisse.append(["C: beide, gleicher Effekt", f"SE {se_wert:.2f}",
                           f"{e:.3f}" if e is not None else "nicht erreichbar",
                           f"{pool['est']:.4f}" if pool else "",
                           f"{pool['ci_low']:.3f}" if pool else "",
                           f"{pool['ci_high']:.3f}" if pool else "",
                           f"{pool['se']:.4f}" if pool else "",
                           f"{pool['i2']:.1f}" if pool else "",
                           f"{pool['tau2']:.4f}" if pool else ""])

    # C2: verlangt schon die obere KI-Grenze -0,28 einen positiven Effekt?
    for ziel, label in [(ZIEL_CI[1], "C2: Ziel = obere KI-Grenze -0.28"),
                        (ZIEL_CI[0], "C2: Ziel = untere KI-Grenze -0.71")]:
        e, pool = loese_effekt(basis_y, basis_v, [0.10, 0.10], ziel=ziel)
        ergebnisse.append([label, "SE 0.10, beide gleich",
                           f"{e:.3f}" if e is not None else "nicht erreichbar",
                           f"{pool['est']:.4f}" if pool else "",
                           f"{pool['ci_low']:.3f}" if pool else "",
                           f"{pool['ci_high']:.3f}" if pool else "",
                           f"{pool['se']:.4f}" if pool else "",
                           f"{pool['i2']:.1f}" if pool else "",
                           f"{pool['tau2']:.4f}" if pool else ""])

    with open(os.path.join(AUSGABE, "missing_study_scenarios.csv"), "w",
              encoding="utf-8", newline="") as fh:
        schreiber = csv.writer(fh, delimiter=";")
        schreiber.writerow(["szenario", "annahme", "noetiger_effekt_fuer_ziel",
                            "gepoolt", "ci_low", "ci_high", "se", "i2_prozent", "tau2"])
        schreiber.writerows(ergebnisse)

    # D: Kurve - fuer jeden BN-Effekt der noetige EA-Effekt
    kurve = []
    for e_bn in [-1.1, -0.9, -0.8, -0.7, -0.6, -0.5, -0.4, -0.3, -0.2, 0.0, 0.2, 0.4]:
        # Kurve: BN auf e_bn festhalten, gesucht wird EA (variierter Index 0)
        e_ea, pool = loese_effekt(basis_y, basis_v, [0.10, 0.10],
                                  fest=[0.0, e_bn])
        kurve.append([f"{e_bn:.1f}", f"{e_ea:.3f}" if e_ea is not None else "kein Treffer"])
    with open(os.path.join(AUSGABE, "missing_study_kurve.csv"), "w", encoding="utf-8",
              newline="") as fh:
        schreiber = csv.writer(fh, delimiter=";")
        schreiber.writerow(["bn_effekt", "noetiger_ea_effekt_fuer_ziel"])
        schreiber.writerows(kurve)

    # E: plausibles Gitter - was passiert, wenn die fehlenden Studien wie die
    # vorhandenen aussehen? (Bereich der 8 beobachteten Effekte)
    gitter = []
    for e_bn in [-0.3, -0.4, -0.5, -0.6, -0.7, -0.8, -0.9, -1.0]:
        for e_ea in [-0.3, -0.5, -0.7, -0.9]:
            y = basis_y + [e_bn, e_ea]
            v = basis_v + [0.10 ** 2, 0.10 ** 2]
            pool = pool_dl(y, v)
            gitter.append([f"{e_bn:.1f}", f"{e_ea:.1f}", f"{pool['est']:.4f}",
                           f"{pool['ci_low']:.3f}", f"{pool['ci_high']:.3f}",
                           f"{pool['i2']:.1f}", f"{pool['tau2']:.4f}",
                           "erreicht_ziel" if abs(pool["est"] - ZIEL) < 0.05 else ""])
    with open(os.path.join(AUSGABE, "missing_study_gitter.csv"), "w", encoding="utf-8",
              newline="") as fh:
        schreiber = csv.writer(fh, delimiter=";")
        schreiber.writerow(["bn_effekt", "ea_effekt", "gepoolt", "ci_low", "ci_high",
                            "i2_prozent", "tau2", "hinweis"])
        schreiber.writerows(gitter)

    # F: Praezisionsprobe - welche Studienzahl passt zur Breite des publizierten KI?
    praezision = []
    w_summe = float(np.sum(1.0 / (np.array(basis_v) + basis["tau2"])))
    for k in range(8, 13):
        se = math.sqrt(1.0 / (w_summe + (k - 8) / (0.10 ** 2 + basis["tau2"])))
        praezision.append([k, f"{se:.4f}", f"{2 * 1.959964 * se:.4f}",
                           f"{(se - ZIEL_SE) / ZIEL_SE * 100:+.1f}"])
    with open(os.path.join(AUSGABE, "missing_study_praezision.csv"), "w",
              encoding="utf-8", newline="") as fh:
        schreiber = csv.writer(fh, delimiter=";")
        schreiber.writerow(["studienzahl", "re_se", "ki_breite",
                            "abweichung_zur_publizierten_breite_prozent"])
        schreiber.writerows(praezision)

    print(f"Basis (8 Studien): {basis['est']:+.3f} [{basis['ci_low']:+.3f}; "
          f"{basis['ci_high']:+.3f}]  tau2 {basis['tau2']:.4f}  I2 {basis['i2']:.1f}%")
    print(f"publiziertes KI: [{ZIEL_CI[0]:.2f}; {ZIEL_CI[1]:.2f}] "
          f"-> implizites SE {ZIEL_SE:.4f}")
    for zeile in ergebnisse:
        print(zeile[0], "|", zeile[1], "| noetig", zeile[2], "| Pool", zeile[3])
    print("geschrieben:", AUSGABE)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
