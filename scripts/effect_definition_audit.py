"""Effektgroessen-Audit HbA1c: Definitionen, Vergleichbarkeit, Zerlegung.

Referenz ist der HbA1c-Forest-Plot aus Wu et al. 2019 (Abb. 3, Open Access,
CC BY-NC), lokal als quellen/wu2019_abb3_hba1c.jpg gesichert und in
effect_definition/abb3_zoom/ vergroessert abgelegt. Die 17 Zeilen wurden
abgelesen; die Transkription ist durch zwei unabhaengige Summenproben
(2782 und 2377 Teilnehmer) und die Nachrechnung von Chi-Quadrat, tau^2 und
I^2 gegen die im Plot gedruckten Werte gesichert.

Varianten:
  V1  Original exakt: 17 Zeilen, armweise Mittelwerte/SD, Kontrollgruppe
      mehrfach gezaehlt (so wie im Plot gerechnet)
  V2  eine Zeile je Studie (hoechster bzw. in der Extraktion genutzter Arm),
      weiterhin armweise Mittelwerte/SD
  V3  unsere Extraktion: 8 Studien, berichtete adjustierte Differenzen
  V4  V1 mit korrigierter Verdopplung der Kontrollgruppe (Kontroll-n
      gleichmaessig auf die Arme verteilt, Arme studienintern per
      Inverse-Varianz zusammengefasst)

Keine Aenderung am Harness, keine Aenderung der Originalextraktion.
"""

from __future__ import annotations

import csv
import json
import math
import os

import numpy as np

BASIS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAUF = os.path.join(BASIS, "data", "meta_nachbau", "rebuild01_wu2019",
                    "partial_reproduction_v1")
AUSGABE = os.path.join(LAUF, "effect_definition")

# --- Abb. 3, Zeile fuer Zeile abgelesen -------------------------------------
# (studie, arm, mean_e, sd_e, n_e, mean_c, sd_c, n_c, md_gedruckt, lo, hi, gewicht)
ABB3 = [
    ("BN 2015", "300 mg", -0.69, 0.9663, 664, 0.03, 0.9227, 639, -0.72, -0.82, -0.62, 6.8),
    ("BN 2015", "100 mg", -0.55, 0.9405, 664, 0.03, 0.9227, 639, -0.58, -0.68, -0.48, 6.8),
    ("Eiichi 2016", "5 mg", -0.60, 1.4092, 118, 0.04, 0.64549, 55, -0.64, -0.95, -0.33, 6.1),
    ("HI 2016", "50 mg", -1.07, 1.6017, 168, 0.27, 0.65, 87, -1.34, -1.62, -1.06, 6.2),
    ("JPW 2009", "10 mg", -0.70, 1.0067, 23, 0.09, 0.622, 19, -0.79, -1.29, -0.29, 5.1),
    ("JPW 2009", "20 mg", -0.78, 1.0067, 23, 0.09, 0.622, 19, -0.87, -1.37, -0.37, 5.1),
    ("JPW 2014", "gesamt", -0.21, 1.5775, 132, -0.43, 0.783, 107, 0.22, -0.09, 0.53, 6.1),
    ("JPW 2014", "05/10 mg", -0.39, 1.6034, 128, -0.43, 0.783, 107, 0.04, -0.27, 0.35, 6.1),
    ("JPW 2014", "10 mg", -0.35, 1.6004, 139, -0.43, 0.783, 107, 0.08, -0.22, 0.38, 6.1),
    ("JR 2015", "10 mg", -0.50, 1.8572, 127, 0.00, 0.9899, 98, -0.50, -0.88, -0.12, 5.7),
    ("JR 2014", "10 mg", -0.38, 1.678, 119, -0.81, 0.869, 118, 0.43, 0.09, 0.77, 5.9),
    ("JR 2014", "25 mg", -0.46, 1.6355, 118, -0.81, 0.869, 118, 0.35, 0.02, 0.68, 6.0),
    ("JR 2015", "25 mg", -0.60, 1.7766, 110, 0.00, 0.9899, 98, -0.60, -0.99, -0.21, 5.7),
    ("KS 2016", "glargine 20 mg", -0.80, 1.10, 19, -0.30, 0.56, 15, -0.50, -1.07, 0.07, 4.7),
    ("KS 2016", "insulin 20 mg", -1.00, 0.93, 19, -0.30, 0.56, 15, -0.70, -1.21, -0.19, 5.1),
    ("NI 2016", "100 mg", -1.10, 1.406, 76, 0.13, 0.6693, 70, -1.23, -1.58, -0.88, 5.9),
    ("YT 2017", "einziger Arm", -0.72, 0.71, 135, 0.35, 0.74, 66, -1.07, -1.28, -0.86, 6.5),
]

# im Plot gedruckte Zusammenfassung
GEDRUCKT = {"md": -0.49, "lo": -0.71, "hi": -0.28, "tau2": 0.18,
            "chi2": 194.03, "df": 16, "i2": 92.0, "z": 4.44,
            "n_e": 2782, "n_c": 2377}

# Arm, der in unserer Extraktion verwendet wurde (fuer den Einzelstudienvergleich)
UNSER_ARM = {
    "BN 2015": "300 mg", "Eiichi 2016": "5 mg", "HI 2016": "50 mg",
    "JPW 2009": "20 mg", "JPW 2014": "10 mg", "JR 2015": "25 mg",
    "JR 2014": "25 mg", "KS 2016": "insulin 20 mg", "NI 2016": "100 mg",
    "YT 2017": "einziger Arm",
}

# Effektdefinition je Studie, aus dem Quelltext belegt
DEFINITION = {
    "JPW 2009": ("berichtete Differenz der Veraenderungen", "unadjustiert (einfache Differenz)",
                 "Veraenderung", "Woche 12", "berichtete Differenz und KI"),
    "JPW 2014": ("adjustierte Differenz", "adjustiert (MMRM)", "Veraenderung",
                 "Woche 104", "berichtete Differenz und KI"),
    "JR 2014": ("adjustierte Differenz", "adjustiert", "Veraenderung",
                "Woche 18", "berichtete Differenz und KI"),
    "JR 2015": ("adjustierte Differenz", "adjustiert", "Veraenderung",
                "Woche 18", "berichtete Differenz und KI"),
    "NI 2016": ("adjustierte Differenz", "adjustiert (ANCOVA)", "Veraenderung",
                "Ende Behandlung", "berichtete Differenz und KI"),
    "HI 2016": ("adjustierte Differenz (AMD)", "adjustiert", "Veraenderung",
                "Ende Behandlung", "berichtete Differenz und KI"),
    "KS 2016": ("Differenz zweier adjustierter Mittelwerte", "adjustiert je Arm",
                "Veraenderung", "Woche 24", "aus Arm-KI abgeleitet (Unabhaengigkeit unterstellt)"),
    "YT 2017": ("LS-Mean-Differenz", "adjustiert", "Veraenderung",
                "Woche 16", "berichteter Standardfehler"),
}


def md_und_se(mean_e, sd_e, n_e, mean_c, sd_c, n_c):
    md = mean_e - mean_c
    var = sd_e ** 2 / n_e + sd_c ** 2 / n_c
    return md, math.sqrt(var)


def pool_dl(y, v, ci_faktor=1.959964):
    y = np.asarray(y, dtype=float)
    v = np.asarray(v, dtype=float)
    k = len(y)
    w = 1.0 / v
    fe = float(np.sum(w * y) / np.sum(w))
    q = float(np.sum(w * y * y) - (np.sum(w * y) ** 2) / np.sum(w))
    df = k - 1
    c = float(np.sum(w) - np.sum(w * w) / np.sum(w))
    tau2 = max(0.0, (q - df) / c) if df > 0 and c > 0 else 0.0
    ws = 1.0 / (v + tau2)
    est = float(np.sum(ws * y) / np.sum(ws))
    se = math.sqrt(1.0 / float(np.sum(ws)))
    i2 = max(0.0, 1.0 - df / q) * 100.0 if q > 0 and df > 0 else 0.0
    return {"k": k, "md": est, "se": se, "lo": est - ci_faktor * se,
            "hi": est + ci_faktor * se, "tau2": tau2, "chi2": q, "df": df,
            "i2": i2, "z": est / se if se else float("nan"), "fe": fe}


def zeilen_zu_pool(zeilen):
    """zeilen: Liste (md, se) -> Pool."""
    return pool_dl([z[0] for z in zeilen], [z[1] ** 2 for z in zeilen])


def main() -> int:
    os.makedirs(AUSGABE, exist_ok=True)

    # --- Transkription sichern und pruefen --------------------------------
    with open(os.path.join(AUSGABE, "abb3_zeilen.csv"), "w", encoding="utf-8",
              newline="") as fh:
        schreiber = csv.writer(fh, delimiter=";")
        schreiber.writerow(["studie", "arm", "mean_exp", "sd_exp", "n_exp",
                            "mean_ctrl", "sd_ctrl", "n_ctrl", "md_gedruckt",
                            "ci_lo_gedruckt", "ci_hi_gedruckt", "gewicht_prozent",
                            "md_gerechnet", "se_gerechnet", "ki_lo_gerechnet",
                            "ki_hi_gerechnet", "abweichung_md"])
        summe_e = summe_c = 0
        for zeile in ABB3:
            studie, arm, me, sde, ne, mc, sdc, nc, md_g, lo_g, hi_g, gew = zeile
            md, se = md_und_se(me, sde, ne, mc, sdc, nc)
            summe_e += ne
            summe_c += nc
            schreiber.writerow([studie, arm, f"{me:g}", f"{sde:g}", ne, f"{mc:g}",
                                f"{sdc:g}", nc, f"{md_g:g}", f"{lo_g:g}", f"{hi_g:g}",
                                f"{gew:g}", f"{md:.4f}", f"{se:.4f}",
                                f"{md - 1.959964 * se:.3f}",
                                f"{md + 1.959964 * se:.3f}", f"{md_g - md:+.4f}"])

    v1 = zeilen_zu_pool([md_und_se(*z[2:8]) for z in ABB3])
    probe = {
        "n_exp_summe": summe_e, "n_exp_gedruckt": GEDRUCKT["n_e"],
        "n_ctrl_summe": summe_c, "n_ctrl_gedruckt": GEDRUCKT["n_c"],
        "md_gerechnet": round(v1["md"], 4), "md_gedruckt": GEDRUCKT["md"],
        "ci_gerechnet": [round(v1["lo"], 3), round(v1["hi"], 3)],
        "ci_gedruckt": [GEDRUCKT["lo"], GEDRUCKT["hi"]],
        "tau2_gerechnet": round(v1["tau2"], 4), "tau2_gedruckt": GEDRUCKT["tau2"],
        "chi2_gerechnet": round(v1["chi2"], 2), "chi2_gedruckt": GEDRUCKT["chi2"],
        "df_gerechnet": v1["df"], "df_gedruckt": GEDRUCKT["df"],
        "i2_gerechnet": round(v1["i2"], 1), "i2_gedruckt": GEDRUCKT["i2"],
        "z_gerechnet": round(v1["z"], 2), "z_gedruckt": GEDRUCKT["z"],
    }

    # --- V2: eine Zeile je Studie, weiter armweise Mittelwerte ------------
    zeilen_v2 = []
    for zeile in ABB3:
        studie, arm = zeile[0], zeile[1]
        if UNSER_ARM[studie] == arm:
            zeilen_v2.append(md_und_se(*zeile[2:8]))
    v2 = zeilen_zu_pool(zeilen_v2)

    # --- V3: unsere Extraktion (adjustierte Differenzen) ------------------
    with open(os.path.join(LAUF, "extraction_results.csv"), encoding="utf-8-sig",
              newline="") as fh:
        unsere = [z for z in csv.DictReader(fh, delimiter=";") if z["outcome"] == "HbA1c"]
    v3 = zeilen_zu_pool([(float(z["effekt"]), float(z["se"])) for z in unsere])

    # --- V5: unsere 8 Studien, aber armweise Werte aus dem Plot -----------
    unsere_namen = {z["studie"] for z in unsere}
    zeilen_v5 = []
    for zeile in ABB3:
        if zeile[0] in unsere_namen and UNSER_ARM[zeile[0]] == zeile[1]:
            zeilen_v5.append(md_und_se(*zeile[2:8]))
    v5 = zeilen_zu_pool(zeilen_v5)

    # --- V6: alle 10 Studien, berichtete Differenzen ---------------------
    # fuer BN 2015 und Eiichi 2016 liegen die Volltexte nicht vor; dort wird der
    # Armwert als Naeherung benutzt, weil die Kontrollveraenderung +0,03 bzw.
    # +0,04 betraegt und die Differenz damit praktisch gleich dem Armwert ist.
    zeilen_v6 = [(float(z["effekt"]), float(z["se"])) for z in unsere]
    for zeile in ABB3:
        if zeile[0] in ("BN 2015", "Eiichi 2016") and UNSER_ARM[zeile[0]] == zeile[1]:
            zeilen_v6.append(md_und_se(*zeile[2:8]))
    v6 = zeilen_zu_pool(zeilen_v6)

    # --- V4: Original mit korrigierter Kontrollverdopplung ---------------
    nach_studie = {}
    anzahl = {}
    for zeile in ABB3:
        anzahl[zeile[0]] = anzahl.get(zeile[0], 0) + 1
    for zeile in ABB3:
        studie, arm, me, sde, ne, mc, sdc, nc = zeile[:8]
        nc_geteilt = nc / anzahl[studie]
        md, se = md_und_se(me, sde, ne, mc, sdc, nc_geteilt)
        nach_studie.setdefault(studie, []).append((md, se, 1.0 / se ** 2))
    zeilen_v4 = []
    for studie, arme in nach_studie.items():
        if len(arme) == 1:
            zeilen_v4.append((arme[0][0], arme[0][1]))
        else:
            gew = sum(a[2] for a in arme)
            md = sum(a[0] * a[2] for a in arme) / gew
            zeilen_v4.append((md, math.sqrt(1.0 / gew)))
    v4 = zeilen_zu_pool(zeilen_v4)

    # --- Sensitivitaetstabelle -------------------------------------------
    varianten = [
        ("V1 Original exakt (17 Zeilen, Kontrolle mehrfach)", v1),
        ("V2 eine Zeile je Studie, armweise Mittelwerte/SD", v2),
        ("V3 unsere Extraktion, adjustierte Differenzen (8 Studien)", v3),
        ("V4 Original mit korrigierter Kontrollverdopplung", v4),
        ("V5 unsere 8 Studien, armweise Plotwerte", v5),
        ("V6 alle 10 Studien, berichtete Differenzen (BN/Eiichi genaehert)", v6),
    ]
    with open(os.path.join(AUSGABE, "sensitivitaet_hba1c.csv"), "w",
              encoding="utf-8", newline="") as fh:
        schreiber = csv.writer(fh, delimiter=";")
        schreiber.writerow(["variante", "k", "md", "ci_low", "ci_high", "tau2",
                            "chi2", "df", "i2_prozent", "z", "differenz_zu_publiziert"])
        for name, p in varianten:
            schreiber.writerow([name, p["k"], f"{p['md']:.4f}", f"{p['lo']:.3f}",
                                f"{p['hi']:.3f}", f"{p['tau2']:.4f}",
                                f"{p['chi2']:.2f}", p["df"], f"{p['i2']:.1f}",
                                f"{p['z']:.2f}", f"{p['md'] - GEDRUCKT['md']:+.4f}"])

    # --- Einzelstudienvergleich: unsere Werte vs. Plotwerte --------------
    einzelfall = {}
    for z in unsere:
        einzelfall[z["studie"]] = (float(z["effekt"]), float(z["se"]))
    for zeile in ABB3:
        if UNSER_ARM[zeile[0]] == zeile[1]:
            md, se = md_und_se(*zeile[2:8])
            einzelfall.setdefault(zeile[0], None)
            einzelfall[zeile[0]] = einzelfall[zeile[0]] or (None, None)
    with open(os.path.join(AUSGABE, "vergleich_einzelstudien.csv"), "w",
              encoding="utf-8", newline="") as fh:
        schreiber = csv.writer(fh, delimiter=";")
        schreiber.writerow(["studie", "unser_effekt", "unser_se", "plot_md",
                            "plot_se", "differenz", "richtung"])
        for zeile in ABB3:
            studie, arm = zeile[0], zeile[1]
            if UNSER_ARM[studie] != arm:
                continue
            md_plot, se_plot = md_und_se(*zeile[2:8])
            unser = einzelfall.get(studie)
            if unser and unser[0] is not None:
                diff = unser[0] - md_plot
                richtung = ("Plot schwaecher (naeher 0)" if abs(md_plot) < abs(unser[0])
                            else "Plot staerker" if abs(md_plot) > abs(unser[0])
                            else "gleich")
                schreiber.writerow([studie, f"{unser[0]:.3f}", f"{unser[1]:.3f}",
                                    f"{md_plot:.3f}", f"{se_plot:.3f}",
                                    f"{diff:+.3f}", richtung])
            else:
                schreiber.writerow([studie, "nicht beschafft", "", f"{md_plot:.3f}",
                                    f"{se_plot:.3f}", "", ""])

    # --- Inventar der Effektdefinitionen (8 Studien) ---------------------
    with open(os.path.join(AUSGABE, "inventar_effektdefinition.csv"), "w",
              encoding="utf-8", newline="") as fh:
        schreiber = csv.writer(fh, delimiter=";")
        schreiber.writerow(["studie", "effektgroesse", "adjustierung", "bezug",
                            "zeitpunkt", "se_quelle", "n_exp", "n_ctrl",
                            "effekt", "se", "gewicht_prozent"])
        ws = 1.0 / (np.array([float(z["se"]) for z in unsere]) ** 2 + v3["tau2"])
        for z, w in zip(unsere, ws):
            eff, adj, bezug, zeit, se_q = DEFINITION[z["studie"]]
            schreiber.writerow([z["studie"], eff, adj, bezug, zeit, se_q,
                                z["n_int"], z["n_ctrl"], z["effekt"], z["se"],
                                f"{100 * w / ws.sum():.1f}"])

    # --- Zerlegung der Differenz ----------------------------------------
    zerlegung = {
        "publiziert": GEDRUCKT["md"],
        "V1_original": round(v1["md"], 4),
        "V2_eine_zeile_je_studie": round(v2["md"], 4),
        "V3_unsere_acht": round(v3["md"], 4),
        "V5_acht_armweise": round(v5["md"], 4),
        "V6_zehn_berichtet": round(v6["md"], 4),
        "anteil_kontrollverdopplung": round(v2["md"] - v1["md"], 4),
        "anteil_effektdefinition": round(v3["md"] - v5["md"], 4),
        "anteil_studiensatz": round(v5["md"] - v2["md"], 4),
        "summe_der_drei_anteile": round(v3["md"] - v1["md"], 4),
        "gesamt_zu_publiziert": round(v3["md"] - GEDRUCKT["md"], 4),
    }
    with open(os.path.join(AUSGABE, "zerlegung.json"), "w", encoding="utf-8") as fh:
        json.dump({"probe_transkription": probe, "varianten": {
            n: {k: (round(v, 4) if isinstance(v, float) else v) for k, v in p.items()}
            for n, p in varianten}, "zerlegung": zerlegung}, fh, indent=2,
            ensure_ascii=False)

    print("=== Transkriptionsprobe ===")
    for k, v in probe.items():
        print(f"  {k}: {v}")
    print("=== Varianten ===")
    for name, p in varianten:
        print(f"  {name}: k={p['k']} {p['md']:+.4f} [{p['lo']:+.3f}; {p['hi']:+.3f}] "
              f"tau2={p['tau2']:.4f} I2={p['i2']:.1f}% chi2={p['chi2']:.2f}")
    print("=== Zerlegung ===")
    for k, v in zerlegung.items():
        print(f"  {k}: {v:+}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
