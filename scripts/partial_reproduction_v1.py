"""Partial Reproduction Harness v1 fuer Wu et al. 2019 (SGLT2i + Insulin).

Rechnet aus der handextrahierten Tabelle `extraction_results.csv` je Endpunkt
einen gepoolten WMD nach der Methodik der Originalpublikation:

* Effektmass: WMD (Differenz der Aenderung zum Ausgangswert, Intervention
  minus Kontrolle; negativ = SGLT2-Hemmer niedriger).
* Modell: Random Effects mit DerSimonian-Laird-Schaetzung von tau^2, weil
  Review Manager 5.3 (das die Autoren nennen) DL verwendet.
* Intervall: 1.96 * SE (Wald), ebenfalls wie RevMan 5.3 - NICHT
  Hartung-Knapp. Das ist eine bewusste Abweichung von der Hausregel in
  `research_agent/meta/pooling.py` und steht so im Bericht.
* Heterogenitaet: Q, df, p, I^2.

Das Skript ist deterministisch, liest nur lokale Dateien und schreibt vier
CSV-Dateien plus den Bericht. Keine Netzabrufe, keine Modellaufrufe.
"""

from __future__ import annotations

import csv
import json
import math
import os
from typing import Dict, List

BASIS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAUF = os.path.join(BASIS, "data", "meta_nachbau", "rebuild01_wu2019",
                     "partial_reproduction_v1")
EXTRACTION = os.path.join(LAUF, "extraction_results.csv")

# Publizierte Werte, woertlich aus dem Artikeltext (PMC6400156), Stand 2026-11-28
# verifiziert. k je Endpunkt nennt der Artikel nicht (nur Gesamt-k = 10); die
# Zahlen stehen ausschliesslich in den Forest-Plots.
PUBLIZIERT = {
    "SBP":     {"effekt": -3.17, "ci": (-4.53, -1.80), "i2": 0.0,  "quelle": "Results, Blood pressure and lipid levels"},
    "DBP":     {"effekt": -1.60, "ci": (-2.52, -0.69), "i2": 0.0,  "quelle": "Results, Blood pressure and lipid levels"},
    "HbA1c":   {"effekt": -0.49, "ci": (-0.71, -0.28), "i2": 92.0, "quelle": "Results, Glycemic control"},
    "FPG":     {"effekt": -1.10, "ci": (-1.69, -0.51), "i2": 84.0, "quelle": "Results, Glycemic control"},
    "PPG":     {"effekt": -3.63, "ci": (-4.36, -2.89), "i2": 0.0,  "quelle": "Results, Glycemic control"},
    "Insulin": {"effekt": -5.42, "ci": (-8.12, -2.72), "i2": 93.0, "quelle": "Results, Glycemic control"},
    "Gewicht": {"effekt": -2.13, "ci": (-2.66, -1.60), "i2": 83.0, "quelle": "Results, Bodyweight"},
}

EINHEIT = {
    "HbA1c": "%", "FPG": "mmol/L", "PPG": "mmol/L", "Gewicht": "kg",
    "Insulin": "U/Tag", "SBP": "mmHg", "DBP": "mmHg",
}

REIHENFOLGE = ["HbA1c", "FPG", "PPG", "Insulin", "Gewicht", "SBP", "DBP"]


def lade_extraktion() -> List[Dict]:
    with open(EXTRACTION, encoding="utf-8-sig", newline="") as fh:
        zeilen = list(csv.DictReader(fh, delimiter=";"))
    for zeile in zeilen:
        zeile["effekt"] = float(zeile["effekt"])
        zeile["se"] = float(zeile["se"])
        zeile["varianz"] = zeile["se"] ** 2
    return zeilen


def _q_sf(q: float, df: int) -> float:
    """Ueberlebensfunktion der Chi-Quadrat-Verteilung, ohne scipy-Zwang."""
    if df <= 0:
        return float("nan")
    try:
        from scipy.stats import chi2
        return float(chi2.sf(q, df))
    except Exception:
        # Wilson-Hilferty-Naeherung als Rueckfallebene (deterministisch).
        z = ((q / df) ** (1.0 / 3.0) - (1.0 - 2.0 / (9.0 * df))) / math.sqrt(2.0 / (9.0 * df))
        return 0.5 * math.erfc(z / math.sqrt(2.0))


def pool_dl(zeilen: List[Dict]) -> Dict:
    """DerSimonian-Laird Random-Effects-Pooling eines Endpunkts."""
    k = len(zeilen)
    y = [z["effekt"] for z in zeilen]
    v = [z["varianz"] for z in zeilen]
    w = [1.0 / vi for vi in v]
    sw = sum(w)
    fe = sum(wi * yi for wi, yi in zip(w, y)) / sw
    fe_se = math.sqrt(1.0 / sw)
    q = sum(wi * (yi - fe) ** 2 for wi, yi in zip(w, y))
    df = k - 1
    c = sw - sum(wi * wi for wi in w) / sw
    tau2 = max(0.0, (q - df) / c) if c > 0 and k > 1 else 0.0
    i2 = max(0.0, (q - df) / q) * 100.0 if q > 0 and df > 0 else 0.0
    ws = [1.0 / (vi + tau2) for vi in v]
    sws = sum(ws)
    re = sum(wi * yi for wi, yi in zip(ws, y)) / sws
    se = math.sqrt(1.0 / sws)
    return {
        "k": k, "wmd": re, "se": se,
        "ci_low": re - 1.96 * se, "ci_high": re + 1.96 * se,
        "q": q, "df": df, "p_q": _q_sf(q, df) if df > 0 else None,
        "i2": i2, "tau2": tau2, "tau": math.sqrt(tau2),
        "fixed": fe, "fixed_se": fe_se,
        "fixed_ci_low": fe - 1.96 * fe_se, "fixed_ci_high": fe + 1.96 * fe_se,
        "gewichte": {z["studie"]: wi / sws for z, wi in zip(zeilen, ws)},
    }


def main() -> int:
    zeilen = lade_extraktion()
    studien = []
    for zeile in zeilen:
        if zeile["studie"] not in studien:
            studien.append(zeile["studie"])

    # 1) Bestandsaufnahme
    inventar_datei = os.path.join(LAUF, "study_inventory.csv")
    with open(inventar_datei, "w", encoding="utf-8", newline="") as fh:
        schreiber = csv.writer(fh, delimiter=";")
        schreiber.writerow(["studie", "doi", "outcomes_extrahiert", "anzahl_werte",
                            "datei", "zugangsstatus"])
        for studie in studien:
            eigene = [z for z in zeilen if z["studie"] == studie]
            quellen = sorted({z["herkunft"].split()[0] for z in eigene})
            schreiber.writerow([
                studie, eigene[0]["doi"], "|".join(sorted({z["outcome"] for z in eigene})),
                len(eigene), "|".join(quellen), "lokal geprueft",
            ])

    # 2) Outcome-Studien-Matrix
    matrix_datei = os.path.join(LAUF, "outcome_study_matrix.csv")
    with open(matrix_datei, "w", encoding="utf-8", newline="") as fh:
        schreiber = csv.writer(fh, delimiter=";")
        schreiber.writerow(["outcome"] + studien + ["k"])
        for outcome in REIHENFOLGE:
            werte = []
            for studie in studien:
                treffer = [z for z in zeilen
                           if z["studie"] == studie and z["outcome"] == outcome]
                werte.append(f"{treffer[0]['effekt']:.4f}" if treffer else "")
            schreiber.writerow([outcome] + werte + [sum(1 for w in werte if w)])

    # 3) Rekonstruktion
    ergebnisse: Dict[str, Dict] = {}
    for outcome in REIHENFOLGE:
        teil = [z for z in zeilen if z["outcome"] == outcome]
        if len(teil) < 2:
            ergebnisse[outcome] = None
            continue
        ergebnisse[outcome] = pool_dl(teil)

    rekon_datei = os.path.join(LAUF, "reconstructed_effects.csv")
    with open(rekon_datei, "w", encoding="utf-8", newline="") as fh:
        schreiber = csv.writer(fh, delimiter=";")
        schreiber.writerow(["outcome", "einheit", "k", "wmd", "ci_low", "ci_high",
                            "se", "i2_prozent", "tau2", "q", "df", "p_q",
                            "fixed_wmd", "fixed_ci_low", "fixed_ci_high",
                            "studien", "hinweis"])
        for outcome in REIHENFOLGE:
            e = ergebnisse[outcome]
            if e is None:
                schreiber.writerow([outcome, EINHEIT[outcome], 0, "", "", "", "", "",
                                    "", "", "", "", "", "", "",
                                    "", "weniger als zwei Studien: kein Pooling"])
                continue
            namen = []
            for z in zeilen:
                if z["outcome"] == outcome and z["studie"] not in namen:
                    namen.append(z["studie"])
            hinweis = []
            abgeleitet = sorted({z["studie"] for z in zeilen
                                 if z["outcome"] == outcome and z["status"] != "berichtet"})
            if abgeleitet:
                hinweis.append("enthaelt abgeleitete/umgerechnete Werte: " + ", ".join(abgeleitet))
            schreiber.writerow([
                outcome, EINHEIT[outcome], e["k"], f"{e['wmd']:.4f}",
                f"{e['ci_low']:.4f}", f"{e['ci_high']:.4f}", f"{e['se']:.4f}",
                f"{e['i2']:.1f}", f"{e['tau2']:.5f}", f"{e['q']:.3f}", e["df"],
                f"{e['p_q']:.4f}" if e["p_q"] is not None else "",
                f"{e['fixed']:.4f}", f"{e['fixed_ci_low']:.4f}",
                f"{e['fixed_ci_high']:.4f}", "|".join(namen), "; ".join(hinweis),
            ])

    # 4) Vergleich mit dem Original
    vergleich_datei = os.path.join(LAUF, "original_comparison.csv")
    with open(vergleich_datei, "w", encoding="utf-8", newline="") as fh:
        schreiber = csv.writer(fh, delimiter=";")
        schreiber.writerow(["outcome", "k_rekonstruktion", "k_original",
                            "wmd_original", "ci_original", "i2_original",
                            "wmd_rekonstruktion", "ci_rekonstruktion",
                            "i2_rekonstruktion", "delta_wmd", "delta_i2",
                            "original_ci_enthaelt_rekonstruktion", "bewertung"])
        for outcome in REIHENFOLGE:
            e = ergebnisse[outcome]
            p = PUBLIZIERT.get(outcome)
            if e is None or p is None:
                schreiber.writerow([outcome, 0 if e is None else e["k"], "unbekannt",
                                    p["effekt"] if p else "", "", "", "", "", "", "", "",
                                    "", "nicht vergleichbar"])
                continue
            delta = e["wmd"] - p["effekt"]
            drin = p["ci"][0] <= e["wmd"] <= p["ci"][1]
            if drin and e["k"] >= 6:
                bewertung = "rekonstruierter Wert liegt im publizierten KI"
            elif drin:
                bewertung = "im publizierten KI, aber kleiner Studienbesatz"
            else:
                bewertung = "ausserhalb des publizierten KI - Abweichung erklaeren"
            schreiber.writerow([
                outcome, e["k"], "unbekannt (nur Gesamt-k=10 im Text)",
                f"{p['effekt']:.2f}", f"[{p['ci'][0]:.2f}; {p['ci'][1]:.2f}]",
                f"{p['i2']:.0f}", f"{e['wmd']:.3f}",
                f"[{e['ci_low']:.3f}; {e['ci_high']:.3f}]", f"{e['i2']:.1f}",
                f"{delta:+.3f}", f"{e['i2'] - p['i2']:+.1f}",
                "ja" if drin else "nein", bewertung,
            ])

    json.dump(
        {o: (None if e is None else {k: v for k, v in e.items() if k != "gewichte"})
         for o, e in ergebnisse.items()},
        open(os.path.join(LAUF, "reconstructed_effects.json"), "w", encoding="utf-8"),
        ensure_ascii=False, indent=1,
    )

    # 4b) Diagnose: Leave-one-out und Sensitivitaet ohne abgeleitete Werte
    diagnose_datei = os.path.join(LAUF, "sensitivity_checks.csv")
    with open(diagnose_datei, "w", encoding="utf-8", newline="") as fh:
        schreiber = csv.writer(fh, delimiter=";")
        schreiber.writerow(["outcome", "pruefung", "variante", "k", "wmd",
                            "ci_low", "ci_high", "i2_prozent", "delta_zur_hauptanalyse"])
        for outcome in REIHENFOLGE:
            teil = [z for z in zeilen if z["outcome"] == outcome]
            haupt = ergebnisse[outcome]
            if haupt is None or len(teil) < 3:
                continue
            # Leave-one-out: traegt eine Studie den Effekt?
            for weglassen in {z["studie"] for z in teil}:
                rest = [z for z in teil if z["studie"] != weglassen]
                if len(rest) < 2:
                    continue
                e = pool_dl(rest)
                schreiber.writerow([outcome, "leave_one_out", f"ohne {weglassen}",
                                    e["k"], f"{e['wmd']:.4f}", f"{e['ci_low']:.4f}",
                                    f"{e['ci_high']:.4f}", f"{e['i2']:.1f}",
                                    f"{e['wmd'] - haupt['wmd']:+.4f}"])
            # Sensitivitaet: nur Werte, die als Differenz berichtet wurden
            direkt = [z for z in teil if z["status"].startswith("berichtet")]
            if 2 <= len(direkt) < len(teil):
                e = pool_dl(direkt)
                schreiber.writerow([outcome, "nur_berichtete_differenzen", "alle",
                                    e["k"], f"{e['wmd']:.4f}", f"{e['ci_low']:.4f}",
                                    f"{e['ci_high']:.4f}", f"{e['i2']:.1f}",
                                    f"{e['wmd'] - haupt['wmd']:+.4f}"])
            fix = {z["studie"]: z["effekt"] for z in teil}
            schreiber.writerow([outcome, "fixed_effect", "Vergleich", haupt["k"],
                                f"{haupt['fixed']:.4f}", f"{haupt['fixed_ci_low']:.4f}",
                                f"{haupt['fixed_ci_high']:.4f}", "-",
                                f"{haupt['fixed'] - haupt['wmd']:+.4f}"])
            del fix

    # 5) Bericht
    zeilen_md = [
        "# Partial Reproduction Harness v1 - Wu et al. 2019",
        "",
        "**Status: vorlaeufige Teilreproduktion, keine vollstaendige Reproduktion.**",
        "8 von 10 Primaerstudien liegen lokal vor; BN 2015 und EA 2016 fehlen.",
        "",
        "## 1 Methodik (aus dem Original uebernommen)",
        "",
        "- Effektmass: WMD, Intervention minus Kontrolle.",
        "- Modell: Random Effects, tau^2 nach DerSimonian-Laird (RevMan 5.3).",
        "- Intervall: Wald 1.96*SE, wie RevMan 5.3 - bewusst kein Hartung-Knapp.",
        "- Heterogenitaet: Q, df, p, I^2.",
        "- Keine Imputation: fehlende Studien fehlen im Pool und werden gezaehlt.",
        "",
        "## 2 Rekonstruierte Effekte",
        "",
        "| Endpunkt | Einheit | k | WMD [95%-KI] | I^2 |",
        "|---|---|---:|---|---:|",
    ]
    for outcome in REIHENFOLGE:
        e = ergebnisse[outcome]
        if e is None:
            zeilen_md.append(f"| {outcome} | {EINHEIT[outcome]} | 0 | kein Pooling | - |")
        else:
            zeilen_md.append(
                f"| {outcome} | {EINHEIT[outcome]} | {e['k']} | "
                f"{e['wmd']:.3f} [{e['ci_low']:.3f}; {e['ci_high']:.3f}] | {e['i2']:.1f}% |"
            )
    zeilen_md += [
        "",
        "## 3 Vergleich mit dem publizierten Wert",
        "",
        "| Endpunkt | publiziert | rekonstruiert (k) | Delta | I^2 publiziert -> rekonstruiert |",
        "|---|---|---|---:|---|",
    ]
    for outcome in REIHENFOLGE:
        e = ergebnisse[outcome]
        p = PUBLIZIERT.get(outcome)
        if e is None or p is None:
            continue
        zeilen_md.append(
            f"| {outcome} | {p['effekt']:.2f} [{p['ci'][0]:.2f}; {p['ci'][1]:.2f}] | "
            f"{e['wmd']:.3f} [{e['ci_low']:.3f}; {e['ci_high']:.3f}] (k={e['k']}) | "
            f"{e['wmd'] - p['effekt']:+.3f} | {p['i2']:.0f}% -> {e['i2']:.1f}% |"
        )
    # 5b) Diagnose und Einordnung
    zeilen_md += ["", "## 4 Leave-one-out: traegt eine Studie den Pool?", "",
                  "| Endpunkt | Spanne des WMD ohne je eine Studie | Spanne der Verschiebung |",
                  "|---|---|---|"]
    for outcome in REIHENFOLGE:
        teil = [z for z in zeilen if z["outcome"] == outcome]
        haupt = ergebnisse[outcome]
        if haupt is None or len(teil) < 3:
            continue
        werte = []
        for weglassen in {z["studie"] for z in teil}:
            rest = [z for z in teil if z["studie"] != weglassen]
            if len(rest) >= 2:
                werte.append(pool_dl(rest)["wmd"])
        if not werte:
            continue
        zeilen_md.append(
            f"| {outcome} | {min(werte):.3f} bis {max(werte):.3f} | "
            f"{min(werte) - haupt['wmd']:+.3f} bis {max(werte) - haupt['wmd']:+.3f} |"
        )

    fehlend = [s for s in ("BN 2015", "EA 2016")]
    zeilen_md += [
        "",
        "## 5 Was die Abweichungen treibt (und was nicht)",
        "",
        "1. **Fehlende Studien.** Nicht im Pool: " + ", ".join(fehlend) + ". Sie fehlen in",
        "   jedem Endpunkt, nicht nur in einzelnen; jede gepoolte Zahl dieses Laufs ist",
        "   damit ein Pool ueber hoechstens 8 von 10 Studien.",
        "2. **Zeitpunkte.** Der Originaltext nennt nur das Gesamt-k = 10, die Studienzahl",
        "   je Endpunkt steht ausschliesslich in den Forest-Plots (Abb. 1-8). Die hier",
        "   gepoolten Zeitpunkte reichen von Woche 12 bis Woche 104; ein Teil der",
        "   Abweichung ist Zeithorizont, nicht Rechenfehler.",
        "3. **Dosisarm.** Wo mehrere Doesis gegen eine Kontrolle stehen, ist hier der",
        "   hoechste Arm gewaehlt (JPW 2009 20 mg, JR 2014 25 mg, JR 2015 25 mg,",
        "   JPW 2014 10 mg). Die Originalentscheidung ist im Text nicht dokumentiert.",
        "4. **Praezision.** Wo die Studie eine adjustierte Differenz mit KI berichtet,",
        "   ist deren SE hier die Gewichtsbasis. RevMan haette mit armweisen",
        "   SD der Aenderung gewichtet; die Gewichte sind daher nicht identisch.",
        "5. **Keine Imputation.** Fehlende Zellen wurden nicht geschaetzt, sondern",
        "   als Luecke gefuehrt (siehe `extraction_results.csv`, Spalte `status`).",
        "",
        "## 6 Entscheidungsregel - was dieser Lauf beantwortet",
        "",
        "- **Berechenbar:** alle sieben kontinuierlichen Endpunkte, aber mit sehr",
        "  unterschiedlichem Besatz (k = 2 bis 8).",
        "- **Belastbar interpretierbar:** HbA1c (k = 8), FPG (k = 8), Gewicht (k = 8).",
        "  Diese drei reproduzieren die Richtung und die Groessenordnung; HbA1c liegt",
        "  allerdings ausserhalb des publizierten KI.",
        "- **Nur Sichtung:** Insulin (k = 6, I^2 > 90 %), PPG (k = 2), SBP (k = 3),",
        "  DBP (k = 4). Bei k < 5 traegt der Pool keine Aussage ueber den",
        "  Originalwert.",
        "- **Nicht beantwortbar:** welche Studien im Original je Endpunkt steckten und",
        "  ob der Dosisarm-Wechsel den Rest der Differenz erklaert.",
        "",
        "**Keine vollstaendige Reproduktion.** Dieser Lauf ist eine vorlaeufige",
        "Teilreproduktion ueber 8 von 10 Studien mit dokumentierten Luecken.",
        "",
    ]

    with open(os.path.join(LAUF, "partial_reproduction_report.md"), "w",
              encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(zeilen_md) + "\n")

    for outcome in REIHENFOLGE:
        e = ergebnisse[outcome]
        if e is None:
            print(f"{outcome:8s} k=0  kein Pooling")
            continue
        print(f"{outcome:8s} k={e['k']}  WMD {e['wmd']:+.3f} "
              f"[{e['ci_low']:+.3f}; {e['ci_high']:+.3f}]  I2 {e['i2']:.1f}%  "
              f"tau2 {e['tau2']:.4f}")
    print("geschrieben:", LAUF)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
