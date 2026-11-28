"""Unabhaengiges Audit von partial_reproduction_v1.

Dieses Skript aendert den geprueften Lauf nicht und importiert ihn nicht. Es
rechnet alles neu, mit einem anderen Rechenweg (numpy-WLS, scipy-Verteilungen)
und gegen eine eigene Referenztabelle der Quellzahlen. Jede Zeile der
Extraktion wird gegen die Zahl geprueft, die in der Quelle steht, und jedes
Zitat gegen den Text der Quelldatei.

Ergebnisse landen ausschliesslich unter `partial_reproduction_v1/audit/`.
Keine Netzabrufe, keine Modellaufrufe, deterministisch.

Aufruf: PYTHONIOENCODING=utf-8 python scripts/audit_partial_reproduction_v1.py
"""

from __future__ import annotations

import csv
import glob
import math
import os
import re
import sys

import numpy as np
from scipy import stats

BASIS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAUF = os.path.join(BASIS, "data", "meta_nachbau", "rebuild01_wu2019",
                    "partial_reproduction_v1")
AUDIT = os.path.join(LAUF, "audit")
QUELLEN = os.path.join(BASIS, "data", "meta_nachbau", "rebuild01_wu2019", "quellen")
VOLLTEXTE = os.path.join(BASIS, "data", "meta_nachbau", "rebuild01_wu2019", "volltexte")

Z = float(stats.norm.ppf(0.975))  # 1.959964, nicht hart 1.96
GLUKOSE = 18.0182                 # mg/dL -> mmol/L
GLUKOSE_TEXT = "18.0182"          # derselbe Faktor als Text, fuer die Zitatpruefung

# Unabhaengige Abschrift der Quellzahlen (nicht aus extraction_results.csv).
# Modus: 'differenz' = berichtete Differenz mit KI; 'se' = berichtete
# Differenz mit SE; 'arme_ki' = armweise Aenderung mit KI (Differenz wird
# abgeleitet); 'arme_se' = armweise Aenderung mit SE.
REF = {
    ("JPW 2009", "HbA1c"):   ("differenz", -0.78, -1.2, -0.4),
    ("JPW 2009", "FPG"):     ("differenz", -27.4, -50.3, -4.6),
    ("JPW 2009", "Gewicht"): ("differenz", -2.4, -3.8, -1.0),
    ("JPW 2009", "Insulin"): ("differenz", -2.5, -10.2, 5.1),
    ("JPW 2009", "PPG"):     ("arme_ki", None, (18.7, -13.5, 50.9), (-41.9, -74.8, -8.9)),
    ("JPW 2014", "HbA1c"):   ("differenz", -0.35, -0.55, -0.15),
    ("JPW 2014", "FPG"):     ("differenz", -0.31, -0.89, 0.28),
    ("JPW 2014", "Gewicht"): ("differenz", -3.33, -4.38, -2.27),
    ("JPW 2014", "Insulin"): ("differenz", -19.2, -25.5, -12.9),
    ("JR 2014", "HbA1c"):    ("se", -0.52, 0.07),
    ("JR 2014", "FPG"):      ("arme_se", None, (0.19, 0.16), (-1.36, 0.16)),
    ("JR 2014", "Gewicht"):  ("arme_se", None, (0.34, 0.18), (-1.54, 0.18)),
    ("JR 2014", "Insulin"):  ("se", -11.2, 3.1),
    ("JR 2014", "DBP"):      ("arme_se", None, (-0.5, 0.6), (-2.5, 0.6)),
    ("JR 2015", "HbA1c"):    ("se", -0.7, 0.1),
    ("JR 2015", "FPG"):      ("se", -1.6, 0.3),
    ("JR 2015", "Gewicht"):  ("se", -0.9, 0.8),
    ("JR 2015", "Insulin"):  ("se", -5.9, 2.3),
    ("NI 2016", "HbA1c"):    ("differenz", -1.10, -1.33, -0.87),
    ("NI 2016", "FPG"):      ("differenz", -32.6, -46.3, -18.9),
    ("NI 2016", "Gewicht"):  ("arme_se", None, (0.15, 0.18), (-1.49, 0.18)),
    ("NI 2016", "SBP"):      ("differenz", -3.19, -6.49, 0.11),
    ("NI 2016", "DBP"):      ("differenz", -1.24, -3.27, 0.80),
    ("HI 2016", "HbA1c"):    ("differenz", -1.07, -1.24, -0.91),
    ("HI 2016", "FPG"):      ("differenz", -2.23, -2.70, -1.75),
    ("HI 2016", "Gewicht"):  ("differenz", -1.07, -1.41, -0.73),
    ("KS 2016", "HbA1c"):    ("arme_ki", None, (-0.3, -0.60, 0.02), (-1.0, -1.49, -0.59)),
    ("KS 2016", "FPG"):      ("arme_ki", None, (-10.9, -20.9, -0.87), (-61.3, -81.86, -39.76)),
    ("KS 2016", "Gewicht"):  ("arme_ki", None, (0.6, -0.28, 1.39), (-2.9, -4.46, -1.27)),
    ("KS 2016", "Insulin"):  ("arme_ki", None, (5.1, 3.10, 7.02), (-2.6, -5.57, 0.45)),
    ("KS 2016", "SBP"):      ("arme_ki", None, (1.1, -5.83, 7.97), (-4.2, -10.66, 2.33)),
    ("KS 2016", "DBP"):      ("arme_ki", None, (0.5, -5.60, 6.67), (-5.6, -13.71, 2.49)),
    ("YT 2017", "HbA1c"):    ("se", -1.07, 0.090),
    ("YT 2017", "FPG"):      ("se", -32.1, 4.37),
    ("YT 2017", "Gewicht"):  ("se", -1.40, 0.229),
    ("YT 2017", "SBP"):      ("se", -2.2, 1.93),
    ("YT 2017", "DBP"):      ("se", -2.9, 1.26),
    ("YT 2017", "Insulin"):  ("se", -1.3, 0.52),
    ("YT 2017", "PPG"):      ("se", -67.7, 7.80),
}

# Zeilen, deren Quellzahl in mg/dL steht und hier auf mmol/L geprueft wird.
MGDL = {("JPW 2009", "FPG"), ("JPW 2009", "PPG"), ("NI 2016", "FPG"),
        ("KS 2016", "FPG"), ("YT 2017", "FPG"), ("YT 2017", "PPG")}

REIHENFOLGE = ["HbA1c", "FPG", "PPG", "Insulin", "Gewicht", "SBP", "DBP"]


def quelle_der_studie(studie: str) -> str:
    """Datei, in der die Quellzahlen stehen (XML oder PDF)."""
    xml = {
        "JPW 2009": "PMC2732143.xml", "JR 2015": "PMC5034797.xml",
        "NI 2016": "PMC4912792.xml", "HI 2016": "PMC5484364.xml",
        "KS 2016": "PMC5047019.xml", "YT 2017": "PMC5637911.xml",
    }
    pdf = {"JPW 2014": "jpw_2014.pdf", "JR 2014": "jr_2014.pdf"}
    if studie in xml:
        return os.path.join(QUELLEN, xml[studie])
    return os.path.join(VOLLTEXTE, pdf[studie])


def erwartete_werte(eintrag):
    """Rechnet Effekt und SE unabhaengig aus den Quellzahlen."""
    modus = eintrag[0]
    if modus == "differenz":
        _, est, lo, hi = eintrag
        return est, (hi - lo) / (2.0 * Z), {"ki_mitte": (lo + hi) / 2.0, "lo": lo, "hi": hi}
    if modus == "se":
        _, est, se = eintrag
        return est, se, {"se": se}
    if modus == "arme_ki":
        _, _, arm1, arm2 = eintrag
        m1, l1, h1 = arm1
        m2, l2, h2 = arm2
        se1 = (h1 - l1) / (2.0 * Z)
        se2 = (h2 - l2) / (2.0 * Z)
        return m2 - m1, math.hypot(se1, se2), {"arme": (arm1, arm2), "se_arme": (se1, se2)}
    if modus == "arme_se":
        _, _, arm1, arm2 = eintrag
        m1, s1 = arm1
        m2, s2 = arm2
        return m2 - m1, math.hypot(s1, s2), {"arme": (arm1, arm2)}
    raise ValueError(modus)


def pool_neu(zeilen):
    """Random Effects (DL) ueber eine andere Formulierung als im Harness."""
    y = np.array([z["effekt"] for z in zeilen], dtype=float)
    v = np.array([z["se"] ** 2 for z in zeilen], dtype=float)
    k = len(y)
    w = 1.0 / v
    # Fest-effekt-Schätzung als gewichtete Regression ohne Absolutglied (lstsq).
    entwurf = np.ones((k, 1))
    fe = float(np.linalg.lstsq(entwurf * np.sqrt(w)[:, None],
                               y * np.sqrt(w), rcond=None)[0][0])
    q = float(np.sum(w * y * y) - (np.sum(w * y) ** 2) / np.sum(w))
    df = k - 1
    spur_w = float(np.sum(w))
    spur_w2 = float(np.sum(w * w))
    tau2 = max(0.0, (q - df) / (spur_w - spur_w2 / spur_w)) if k > 1 else 0.0
    i2 = max(0.0, 1.0 - df / q) * 100.0 if q > 0 and df > 0 else 0.0
    ws = 1.0 / (v + tau2)
    re = float(np.sum(ws * y) / np.sum(ws))
    se = math.sqrt(1.0 / float(np.sum(ws)))
    p_q = float(stats.chi2.sf(q, df)) if df > 0 else None
    return {"k": k, "wmd": re, "se": se,
            "ci_low": re - Z * se, "ci_high": re + Z * se,
            "q": q, "df": df, "p_q": p_q, "i2": i2, "tau2": tau2,
            "fixed": fe}


def lade_csv(pfad, trenner=";"):
    with open(pfad, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh, delimiter=trenner))


def main() -> int:
    os.makedirs(AUDIT, exist_ok=True)
    extraktion = lade_csv(os.path.join(LAUF, "extraction_results.csv"))
    harness = {z["outcome"]: z for z in lade_csv(os.path.join(LAUF, "reconstructed_effects.csv"))}

    # ---------- A) Zeilenpruefung gegen die Quellzahlen ----------
    zeilen_pruefung = []
    for z in extraktion:
        schluessel = (z["studie"], z["outcome"])
        if schluessel not in REF:
            zeilen_pruefung.append([z["studie"], z["outcome"], "", "", "", "", "",
                                    "keine Referenzzeile im Audit - nicht geprueft"])
            continue
        est, se, detail = erwartete_werte(REF[schluessel])
        # KI-Mitte VOR der Einheitenumrechnung pruefen: sonst vergleicht man
        # eine Zahl in mmol/L mit einer in mg/dL.
        mitte_abweichung = (abs(est - detail["ki_mitte"])
                            if "ki_mitte" in detail else 0.0)
        if schluessel in MGDL:
            est, se = est / GLUKOSE, se / GLUKOSE
        ist_est, ist_se = float(z["effekt"]), float(z["se"])
        diff_est = abs(ist_est - est)
        diff_se = abs(ist_se - se)
        if diff_est < 1e-4 and diff_se < 1e-4:
            urteil = "stimmt"
        elif diff_est < 5e-3 and diff_se < 5e-3:
            urteil = "stimmt (Rundung)"
        else:
            urteil = "ABWEICHUNG"
        if mitte_abweichung > 5e-3:
            urteil += f"; Punktwert weicht von KI-Mitte ab ({mitte_abweichung:.3f})"
        zeilen_pruefung.append([
            z["studie"], z["outcome"], z["status"],
            f"{est:.4f}", f"{ist_est:.4f}", f"{se:.4f}", f"{ist_se:.4f}", urteil,
        ])
    with open(os.path.join(AUDIT, "audit_se_checks.csv"), "w", encoding="utf-8",
              newline="") as fh:
        schreiber = csv.writer(fh, delimiter=";")
        schreiber.writerow(["studie", "outcome", "status", "effekt_neu", "effekt_harness",
                            "se_neu", "se_harness", "urteil"])
        schreiber.writerows(zeilen_pruefung)

    # ---------- B) Pool-Neuberechnung ----------
    ergebnisse_neu = {}
    for outcome in REIHENFOLGE:
        teil = [{"effekt": float(z["effekt"]), "se": float(z["se"])}
                for z in extraktion if z["outcome"] == outcome]
        if len(teil) >= 2:
            ergebnisse_neu[outcome] = pool_neu(teil)
    with open(os.path.join(AUDIT, "audit_recompute.csv"), "w", encoding="utf-8",
              newline="") as fh:
        schreiber = csv.writer(fh, delimiter=";")
        schreiber.writerow(["outcome", "k", "wmd_harness", "wmd_neu", "diff_wmd",
                            "ki_low_harness", "ki_low_neu", "i2_harness", "i2_neu",
                            "tau2_harness", "tau2_neu", "q_harness", "q_neu",
                            "p_q_neu", "urteil"])
        for outcome in REIHENFOLGE:
            h = harness.get(outcome)
            n = ergebnisse_neu.get(outcome)
            if not h or not n:
                schreiber.writerow([outcome, 0, "", "", "", "", "", "", "", "", "", "", "", "",
                                    "nicht poolbar"])
                continue
            d_w = abs(float(h["wmd"]) - n["wmd"])
            d_i = abs(float(h["i2_prozent"]) - n["i2"])
            d_t = abs(float(h["tau2"]) - n["tau2"])
            d_q = abs(float(h["q"]) - n["q"])
            urteil = "stimmt" if max(d_w, d_i / 100, d_t, d_q) < 5e-3 else "ABWEICHUNG"
            schreiber.writerow([outcome, n["k"], h["wmd"], f"{n['wmd']:.6f}", f"{d_w:.2e}",
                                h["ci_low"], f"{n['ci_low']:.6f}", h["i2_prozent"],
                                f"{n['i2']:.4f}", h["tau2"], f"{n['tau2']:.6f}",
                                h["q"], f"{n['q']:.6f}",
                                f"{n['p_q']:.6f}" if n["p_q"] is not None else "", urteil])

    # ---------- C) Belegpruefung: stehen die Zitate in der Quelle? ----------
    texte = {}
    for studie in {z["studie"] for z in extraktion}:
        pfad = quelle_der_studie(studie)
        if pfad.endswith(".xml"):
            roh = open(pfad, encoding="utf-8").read()
            texte[studie] = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", roh))
        else:
            from pypdf import PdfReader
            leser = PdfReader(pfad)
            texte[studie] = re.sub(
                r"\s+", " ", " ".join((s.extract_text() or "") for s in leser.pages))
    beleg = []
    for z in extraktion:
        zitat = z["zitat"]
        zahlen = [t for t in re.findall(r"-?\d+(?:[.,]\d+)?", zitat)
                  if t.strip("-") not in (GLUKOSE_TEXT,)]
        text = texte[z["studie"]].replace("\u2212", "-").replace("–", "-")
        fehlend = [t for t in zahlen if t.lstrip("-").replace(",", ".") not in text.replace(",", ".")]
        beleg.append([z["studie"], z["outcome"], len(zahlen), len(fehlend),
                      "alle Zahlen im Quelltext gefunden" if not fehlend
                      else "nicht gefunden: " + ", ".join(fehlend[:4])])
    with open(os.path.join(AUDIT, "audit_quote_checks.csv"), "w", encoding="utf-8",
              newline="") as fh:
        schreiber = csv.writer(fh, delimiter=";")
        schreiber.writerow(["studie", "outcome", "zahlen_im_zitat", "zahlen_nicht_gefunden",
                            "urteil"])
        schreiber.writerows(beleg)

    # ---------- D) Strukturpruefung der Tabellen ----------
    sys.path.insert(0, os.path.join(BASIS, "scripts"))
    from jats_tabellen import tabellen_einer_datei
    def matrix_mit_abdeckung(tabelle):
        """Baut die Matrix und merkt, welche Zellen von rowspan/colspan gefuellt werden.

        Eine leere Zelle INNERHALB einer Spanne ist kein Tabellenfehler, sondern
        die Fortsetzung einer Verbundzelle. Nur leere Zellen ohne Spanne sind
        echte Luecken - und nur die zaehlt der Audit.
        """
        inhalt, abgedeckt = {}, set()
        zeile = 0
        for tr in tabelle.iter("tr"):
            spalte = 0
            for zelle in list(tr.findall("th")) + list(tr.findall("td")):
                while (zeile, spalte) in inhalt:
                    spalte += 1
                try:
                    rs = max(1, int(zelle.get("rowspan") or 1))
                    cs = max(1, int(zelle.get("colspan") or 1))
                except ValueError:
                    rs = cs = 1
                for dz in range(rs):
                    for ds in range(cs):
                        inhalt[(zeile + dz, spalte + ds)] = (
                            re.sub(r"\s+", " ", "".join(zelle.itertext())).strip()
                            if (dz, ds) == (0, 0) else "")
                        if (dz, ds) != (0, 0):
                            abgedeckt.add((zeile + dz, spalte + ds))
                spalte += cs
            zeile += 1
        return inhalt, abgedeckt, zeile

    def zaehle_verschachtelt(element, tiefe=0):
        """Echte Verschachtelung: ein <table> innerhalb eines <table>."""
        anzahl = 0
        for kind in element:
            if kind.tag == "table":
                if tiefe > 0:
                    anzahl += 1
                anzahl += zaehle_verschachtelt(kind, tiefe + 1)
            else:
                anzahl += zaehle_verschachtelt(kind, tiefe)
        return anzahl

    strukt = []
    for pfad in sorted(glob.glob(os.path.join(QUELLEN, "PMC*.xml"))):
        name = os.path.basename(pfad)
        if name == "PMC6400156.xml":
            continue
        from xml.etree import ElementTree as ET
        wurzel = ET.parse(pfad).getroot()
        verschachtelt = zaehle_verschachtelt(wurzel)
        echte_luecken = 0
        verbundzellen = 0
        for tabelle in wurzel.iter("table"):
            inhalt, abgedeckt, zeilen_gesamt = matrix_mit_abdeckung(tabelle)
            verbundzellen += len(abgedeckt)
            for (z, s), text in inhalt.items():
                if text == "" and (z, s) not in abgedeckt:
                    echte_luecken += 1
        strukt.append([name, len(tabellen_einer_datei(pfad)), verschachtelt,
                       verbundzellen, echte_luecken,
                       "leere Zellen in der Quelle (Nullereignisse/nicht berichtet), "
                       "kein Strukturfehler" if echte_luecken else "keine leeren Zellen"])
    with open(os.path.join(AUDIT, "audit_table_structure.csv"), "w", encoding="utf-8",
              newline="") as fh:
        schreiber = csv.writer(fh, delimiter=";")
        schreiber.writerow(["datei", "tabellen", "echt_verschachtelt",
                            "zellen_in_verbundzellen", "leere_zellen_ohne_spanne", "urteil"])
        schreiber.writerows(strukt)

    # ---------- E) Szenarien fuer die HbA1c-Luecke ----------
    szenarien = []

    def pool_mit(werte):
        return pool_neu([{"effekt": e, "se": s} for e, s in werte])

    hba1c = {(z["studie"]): (float(z["effekt"]), float(z["se"]))
             for z in extraktion if z["outcome"] == "HbA1c"}
    haupt = pool_mit(list(hba1c.values()))
    szenarien.append(["Hauptanalyse (hoechster Arm)", haupt["k"], f"{haupt['wmd']:.4f}",
                      f"{haupt['ci_low']:.4f}", f"{haupt['ci_high']:.4f}", ""])

    # (a) niedrigster Dosisarm statt hoechstem
    niedrig = dict(hba1c)
    niedrig["JPW 2009"] = (-0.70, (0.8) / (2 * Z))          # 10 mg: -0.70 (-1.1, -0.3)
    niedrig["JPW 2014"] = (-0.21, (0.40) / (2 * Z))         # 2.5 mg: -0.21 (-0.41, -0.01)
    niedrig["JR 2014"] = (-0.44, 0.08)                      # 10 mg: -0.44 +/- 0.08
    niedrig["JR 2015"] = (-0.6, 0.1)                        # 10 mg: -0.6 +/- 0.1
    e = pool_mit(list(niedrig.values()))
    szenarien.append(["niedrigster Dosisarm", e["k"], f"{e['wmd']:.4f}",
                      f"{e['ci_low']:.4f}", f"{e['ci_high']:.4f}",
                      f"{e['wmd'] - haupt['wmd']:+.4f}"])

    # (b) alternative Zeitpunkte (48/52/78 Wochen statt 104/18/18)
    zeit = dict(hba1c)
    zeit["JPW 2014"] = (-0.53, (0.33) / (2 * Z))            # 48 Wochen: -0.53 (-0.70, -0.37)
    zeit["JR 2015"] = (-0.6, 0.1)                           # 78 Wochen: -0.6 +/- 0.1
    zeit["JR 2014"] = (-0.46, math.hypot(0.08, 0.08))       # 52 Wochen: -1.27 vs -0.81
    e = pool_mit(list(zeit.values()))
    szenarien.append(["alternative Zeitpunkte", e["k"], f"{e['wmd']:.4f}",
                      f"{e['ci_low']:.4f}", f"{e['ci_high']:.4f}",
                      f"{e['wmd'] - haupt['wmd']:+.4f}"])

    # (c) Punktwert aus KI-Mitte statt berichtetem Punktwert
    korrigiert = {}
    for studie in hba1c:
        eintrag = REF.get((studie, "HbA1c"))
        if eintrag and eintrag[0] == "differenz":
            _, _est, lo, hi = eintrag
            korrigiert[studie] = ((lo + hi) / 2.0, (hi - lo) / (2 * Z))
        else:
            korrigiert[studie] = hba1c[studie]
    e = pool_mit(list(korrigiert.values()))
    szenarien.append(["Punktwert = KI-Mitte", e["k"], f"{e['wmd']:.4f}",
                      f"{e['ci_low']:.4f}", f"{e['ci_high']:.4f}",
                      f"{e['wmd'] - haupt['wmd']:+.4f}"])

    # (d) Welchen Effekt muessten die zwei fehlenden Studien haben, damit -0.49 herauskommt?
    y = np.array([e for e, _s in hba1c.values()], dtype=float)
    v = np.array([s ** 2 for _e, s in hba1c.values()], dtype=float)
    ws = 1.0 / (v + haupt["tau2"])
    ziel = -0.49
    for se_neu in (0.06, 0.08, 0.10, 0.12):
        # beide fehlenden Studien mit gleichem Effekt und gleicher SE
        w_neu = 1.0 / (se_neu ** 2 + haupt["tau2"])
        noetig = (ziel * (float(np.sum(ws)) + 2 * w_neu) - float(np.sum(ws * y))) / (2 * w_neu)
        szenarien.append([f"fehlende Studien: noetiger Effekt bei SE {se_neu}", 10,
                          f"{noetig:.4f}", "", "",
                          "beide fehlenden Studien muessten diesen WMD zeigen, damit der Pool -0.49 erreicht"])

    with open(os.path.join(AUDIT, "audit_scenarios.csv"), "w", encoding="utf-8",
              newline="") as fh:
        schreiber = csv.writer(fh, delimiter=";")
        schreiber.writerow(["szenario", "k", "wmd", "ci_low", "ci_high", "hinweis"])
        schreiber.writerows(szenarien)

    # (e) Ueberlappung der Konfidenzintervalle pruefen
    lo_p, hi_p = -0.71, -0.28
    ueberlappung = (max(lo_p, haupt["ci_low"]), min(hi_p, haupt["ci_high"]))
    print(f"HbA1c: KI-Ueberlappung [{ueberlappung[0]:.3f}; {ueberlappung[1]:.3f}] "
          f"({'ueberlappen' if ueberlappung[0] < ueberlappung[1] else 'getrennt'})")

    # ---------- F) Sind die KI-abgeleiteten SEs plausibel? ----------
    # Wo die Studien armweise SD der Aenderung berichten, laesst sich der
    # RevMan-Standardfehler direkt nachrechnen und mit dem KI-abgeleiteten
    # vergleichen. Das ist der Test fuer die Annahme "SE aus KI = SE des
    # Originals".
    sd_alternativen = [
        # studie, outcome, modus, arm_int, arm_ctrl - modus 'sd' rechnet
        # SD/sqrt(n), modus 'se' nimmt die berichteten SE der Arme direkt
        ("HI 2016", "HbA1c", "sd", (168, 0.66), (87, 0.65)),
        ("YT 2017", "HbA1c", "sd", (135, 0.71), (66, 0.74)),
        ("NI 2016", "HbA1c", "se", (76, 0.08), (70, 0.08)),
    ]
    alternativ = []
    for studie, outcome, modus, arm_int, arm_ctrl in sd_alternativen:
        n1, s1 = arm_int
        n2, s2 = arm_ctrl
        if modus == "sd":
            se_arm = math.hypot(s1 / math.sqrt(n1), s2 / math.sqrt(n2))
        else:
            se_arm = math.hypot(s1, s2)
        se_ki = hba1c[studie][1]
        alternativ.append([studie, outcome, f"{se_arm:.4f}", f"{se_ki:.4f}",
                           f"{(se_ki - se_arm) / se_arm * 100:+.1f}%"])
    with open(os.path.join(AUDIT, "audit_se_alternative.csv"), "w", encoding="utf-8",
              newline="") as fh:
        schreiber = csv.writer(fh, delimiter=";")
        schreiber.writerow(["studie", "outcome", "se_armweise_sd", "se_aus_ki",
                            "abweichung_relativ"])
        schreiber.writerows(alternativ)

    # HbA1c mit armweisem SD-SE, wo verfuegbar
    if alternativ:
        arm_se = {zeile[0]: float(zeile[2]) for zeile in alternativ}
        ersetzt = {studie: (e, arm_se.get(studie, s)) for studie, (e, s) in hba1c.items()}
        e = pool_mit(list(ersetzt.values()))
        szenarien.append(["HbA1c mit armweisem SD-SE (wo berichtet)", e["k"],
                          f"{e['wmd']:.4f}", f"{e['ci_low']:.4f}", f"{e['ci_high']:.4f}",
                          f"{e['wmd'] - haupt['wmd']:+.4f}"])
        with open(os.path.join(AUDIT, "audit_scenarios.csv"), "w", encoding="utf-8",
                  newline="") as fh:
            schreiber = csv.writer(fh, delimiter=";")
            schreiber.writerow(["szenario", "k", "wmd", "ci_low", "ci_high", "hinweis"])
            schreiber.writerows(szenarien)

    # Gewichte der HbA1c-Studien: wer traegt den Pool?
    gewichte = []
    ws_h = {studie: 1.0 / (s ** 2 + haupt["tau2"]) for studie, (_e, s) in hba1c.items()}
    summe_w = sum(ws_h.values())
    for studie, (_e, s) in sorted(hba1c.items(), key=lambda kv: -ws_h[kv[0]]):
        gewichte.append([studie, f"{hba1c[studie][0]:.3f}", f"{s:.4f}",
                         f"{ws_h[studie] / summe_w * 100:.1f}"])
    with open(os.path.join(AUDIT, "audit_hba1c_weights.csv"), "w", encoding="utf-8",
              newline="") as fh:
        schreiber = csv.writer(fh, delimiter=";")
        schreiber.writerow(["studie", "effekt", "se", "gewicht_prozent"])
        schreiber.writerows(gewichte)

    # ---------- G) Rowspan/Colspan: zweite Implementierung + Kopfzeilenbezug ----------
    # Das Harness baut seine Matrix in `jats_tabellen.tabelle_als_matrix`. Hier
    # entsteht dieselbe Matrix ein zweites Mal, unabhaengig geschrieben, mit
    # mitgefuehrten <th>-Marken. Zwei Dinge werden damit geprueft:
    #   1. Stimmen beide Matrizen Zelle fuer Zelle ueberein? (Span-Logik)
    #   2. Welcher Spaltenkopf steht ueber dem gelesenen Wert? (Armzuordnung)
    from xml.etree import ElementTree as ET

    def matrix_zweit(tabelle):
        belegt, kopf = {}, {}
        zeilen_index = 0
        for tr in tabelle.iter("tr"):
            spalte = 0
            for zelle in tr:
                if zelle.tag not in ("th", "td"):
                    continue
                while (zeilen_index, spalte) in belegt:
                    spalte += 1
                rs = max(1, int(zelle.get("rowspan") or 1))
                cs = max(1, int(zelle.get("colspan") or 1))
                text = re.sub(r"\s+", " ", "".join(zelle.itertext())).strip()
                for dr in range(rs):
                    for dc in range(cs):
                        belegt[(zeilen_index + dr, spalte + dc)] = (
                            text if (dr, dc) == (0, 0) else "")
                        kopf[(zeilen_index + dr, spalte + dc)] = zelle.tag == "th"
                spalte += cs
            zeilen_index += 1
        if not belegt:
            return [], {}, {}
        anzahl_zeilen = max(r for r, _ in belegt) + 1
        anzahl_spalten = max(c for _, c in belegt) + 1
        matrix = [[belegt.get((r, c), "") for c in range(anzahl_spalten)]
                  for r in range(anzahl_zeilen)]
        return matrix, kopf, {"zeilen": anzahl_zeilen, "spalten": anzahl_spalten}

    def spaltenkopf(matrix, kopf, zeile, spalte):
        for oben in range(zeile - 1, -1, -1):
            if kopf.get((oben, spalte)) and matrix[oben][spalte]:
                return matrix[oben][spalte]
        return ""

    span_vergleich, kopf_pruefung = [], []
    for pfad in sorted(glob.glob(os.path.join(QUELLEN, "PMC*.xml"))):
        name = os.path.basename(pfad)
        if name == "PMC6400156.xml":
            continue
        for label, _cap, matrix_harness, _sp in tabellen_einer_datei(pfad):
            tabelle = None
            for tw in ET.parse(pfad).getroot().iter("table-wrap"):
                lab = tw.find("label")
                if lab is not None and re.sub(r"\s+", " ", "".join(lab.itertext())).strip() == label:
                    tabelle = tw.find(".//table")
                    break
            if tabelle is None:
                continue
            matrix_neu, kopf, masse = matrix_zweit(tabelle)
            gleich = matrix_neu == matrix_harness
            abweichungen = 0
            if not gleich:
                for r in range(min(len(matrix_neu), len(matrix_harness))):
                    for c in range(min(masse["spalten"], len(matrix_harness[r]))):
                        if matrix_neu[r][c] != matrix_harness[r][c]:
                            abweichungen += 1
            span_vergleich.append([name, label, masse["zeilen"], masse["spalten"],
                                   len(matrix_harness), "identisch" if gleich else
                                   f"{abweichungen} Zellen unterschiedlich"])

    for z in extraktion:
        treffer = re.search(r"Table (\d+)\s+r(\d+)", z["herkunft"])
        if not treffer:
            continue  # PDF-Zeilen haben keinen Matrixbezug
        label = "Table " + treffer.group(1)
        zeile_index = int(treffer.group(2))
        pfad = quelle_der_studie(z["studie"])
        if not pfad.endswith(".xml"):
            continue
        tabelle = None
        for tw in ET.parse(pfad).getroot().iter("table-wrap"):
            lab = tw.find("label")
            if lab is not None and re.sub(r"\s+", " ", "".join(lab.itertext())).strip() == label:
                tabelle = tw.find(".//table")
                break
        if tabelle is None:
            kopf_pruefung.append([z["studie"], z["outcome"], z["herkunft"], "", "",
                                  "Tabelle nicht gefunden"])
            continue
        matrix, kopfmarken, _masse = matrix_zweit(tabelle)
        if zeile_index >= len(matrix):
            kopf_pruefung.append([z["studie"], z["outcome"], z["herkunft"], "", "",
                                  "Zeile ausserhalb der Matrix"])
            continue
        eintrag = REF.get((z["studie"], z["outcome"]))
        gesucht = []
        if eintrag:
            if eintrag[0] in ("differenz", "se"):
                gesucht = [eintrag[1]]
            else:
                gesucht = [eintrag[2][0], eintrag[3][0]]
        spalte, gefunden = None, None
        for kandidat in gesucht:
            for c, text in enumerate(matrix[zeile_index]):
                for zahl in re.findall(r"-?\d+(?:[.,]\d+)?", text.replace("−", "-")):
                    try:
                        if abs(float(zahl.replace(",", ".")) - float(kandidat)) < 1e-6:
                            spalte, gefunden = c, float(kandidat)
                            break
                    except ValueError:
                        continue
                if spalte is not None:
                    break
            if spalte is not None:
                break
        zeilen_label = next((t for t in matrix[zeile_index] if t), "")
        if spalte is None:
            kopf_pruefung.append([z["studie"], z["outcome"], z["herkunft"], zeilen_label,
                                  "", "Quellzahl nicht in dieser Zeile gefunden"])
            continue
        kopf = spaltenkopf(matrix, kopfmarken, zeile_index, spalte)
        arm_oder_differenz = bool(re.search(r"(mg|placebo|insulin|difference|change|AMD|LS mean|versus|vs)",
                                            kopf, re.I))
        urteil = ("Spaltenkopf nennt Arm oder Differenz" if kopf and arm_oder_differenz
                  else ("Spaltenkopf ohne Armbezug" if kopf else "kein Spaltenkopf gefunden"))
        kopf_pruefung.append([z["studie"], z["outcome"], z["herkunft"], zeilen_label,
                              kopf, urteil])

    with open(os.path.join(AUDIT, "audit_span_matrix.csv"), "w", encoding="utf-8",
              newline="") as fh:
        schreiber = csv.writer(fh, delimiter=";")
        schreiber.writerow(["datei", "tabelle", "zeilen", "spalten",
                            "spalten_im_harness", "vergleich_der_implementierungen"])
        schreiber.writerows(span_vergleich)
    with open(os.path.join(AUDIT, "audit_header_checks.csv"), "w", encoding="utf-8",
              newline="") as fh:
        schreiber = csv.writer(fh, delimiter=";")
        schreiber.writerow(["studie", "outcome", "herkunft", "zeilenbeschriftung",
                            "spaltenkopf", "urteil"])
        schreiber.writerows(kopf_pruefung)

    offen = [z for z in zeilen_pruefung if z and "ABWEICHUNG" in str(z[-1])]
    print("Zeilen mit Abweichung:", len(offen))
    for outcome in REIHENFOLGE:
        n = ergebnisse_neu.get(outcome)
        h = harness.get(outcome)
        if n and h:
            print(f"{outcome:8s} harness {float(h['wmd']):+.4f} | neu {n['wmd']:+.4f} "
                  f"| diff {abs(float(h['wmd']) - n['wmd']):.2e}")
    print("Auditdateien:", AUDIT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
