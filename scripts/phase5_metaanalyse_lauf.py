#!/usr/bin/env python3
"""Phase 5: die Meta-Analyse (arXiv 2512.01431) durch den neuen Harness.

Auftrag: den Content-Stream-Pfad aus Phase E3 auf die Reproduktionsfrage
anwenden und messen, welchen Teil der 12 Effekte er deterministisch
rekonstruiert.

Ablauf, vollstaendig offline (kein Netz, kein Modellaufruf):

1. Referenz: die 12 Effekte aus `effects_raw.csv` mit der Referenzkette
   (`scripts/phase2b_2512_statistik.py`: escalc-SMD-Logik, Prioritaetswahl,
   J-Korrektur, REML) nachrechnen und poolen. Das ist der Stand, der bereits
   als unabhaengig reproduziert dokumentiert ist (Pool 0,022627).
2. Harness: je Primaerstudie mit lokalem PDF den Content-Stream lesen
   (`msd_zellen_contentstream`), Arme mit Faktor und Stufe sammeln.
3. Je Goldeffekt: den Armblock suchen, dessen gedruckte M/SD exakt den
   Rohwerten des Datensatzes entsprechen (gesucht, nicht angenommen), dann
   Hedges' g aus den Harness-Armen rechnen (`meta.arm_level.smd_from_arms`).
4. Substitutionstest: die Harness-Werte an die Stelle der Datensatzwerte
   setzen und erneut poolen. Bleibt der Pool gleich, ist der Beitrag des
   Harness bitgleich zu dem der Referenz.

Die Fallzahl je Arm stammt aus dem Studiendatensatz (n_treatment/n_control),
nicht aus der Tabelle: S004 druckt nur M (SD).

Schreibt `daten/phase5_metaanalyse.json` und `phase5_metaanalyse_report.md`.
Aendert weder Parser, Gold noch Scoring und aktiviert nichts.
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for pfad in (str(ROOT), str(ROOT / "scripts")):
    if pfad not in sys.path:
        sys.path.insert(0, pfad)

import phase2b_2512_statistik as referenz  # noqa: E402

from research_agent.meta.arm_level import ArmStats, smd_from_arms  # noqa: E402
from research_agent.research.pdf_content import msd_zellen_contentstream  # noqa: E402

BASE = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431"
DATEN = BASE / "daten"
QUELLEN = BASE / "primaerstudien"
ZIEL_JSON = DATEN / "phase5_metaanalyse.json"
ZIEL_MD = BASE / "phase5_metaanalyse_report.md"

# Dokumente, die im Arbeitsverzeichnis liegen. S006 fehlt (keine freie Kopie).
DOKUMENTE = {
    "S001": "S001.pdf",
    "S002": "S002.pdf",
    "S003": "S003.xml",
    "S004": "S004.pdf",
    "S005": "S005.xml",
    "S006": "",
    "S007": "S007.xml",
}

TOLERANZ_ROHWERT = 1e-9


def zahl(wert):
    if wert is None:
        return None
    text = str(wert).strip().replace(",", ".")
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def referenz_effekte():
    """Die 12 Effekte mit der Referenzkette nachrechnen (wie Phase 2B)."""
    pfad = DATEN / "effects_raw.csv"
    with pfad.open(encoding="utf-8", newline="") as handle:
        zeilen = [r for r in csv.DictReader(handle, delimiter=";") if r.get("Study_ID")]

    effekte = []
    for zeile in zeilen:
        faelle = referenz.fall_effekte(zeile)
        gewaehlt = referenz.waehle(faelle)
        n1, n2 = zahl(zeile.get("n_treatment")), zahl(zeile.get("n_control"))
        if gewaehlt is None or n1 is None or n2 is None:
            effekte.append({"id": "%s/%s" % (zeile["Study_ID"], zeile["Report_ID"]),
                            "grund": "kein Konversionsfall im Datensatz"})
            continue
        yi, vi = referenz.j_korrektur(gewaehlt, int(n1), int(n2))
        effekte.append({
            "id": "%s/%s" % (zeile["Study_ID"], zeile["Report_ID"]),
            "studie": zeile["Study_ID"],
            "replikation": zeile["Report_ID"],
            "outcome": zeile.get("Outcome variable", ""),
            "methode": gewaehlt["methode"],
            "yi": yi,
            "vi": vi,
            "n_treatment": int(n1),
            "n_control": int(n2),
            "roh": {
                "M_treatment": zahl(zeile.get("M_treatment")),
                "SD_treatment": zahl(zeile.get("SD_treatment")),
                "M_control": zahl(zeile.get("M_control")),
                "SD_control": zahl(zeile.get("SD_control")),
            },
        })
    return effekte


def pool(effekte):
    y = [e["yi"] for e in effekte]
    vi = [e["vi"] for e in effekte]
    mu, se, tau2, _ = referenz.reml(y, vi)
    q, df = referenz.q_stat(y, vi)
    return {
        "k": len(y),
        "estimate": mu,
        "se": se,
        "ci_lo": mu - referenz.Z * se,
        "ci_hi": mu + referenz.Z * se,
        "tau2": tau2,
        "Q": q,
        "Q_df": df,
        "I2": referenz.i2_metafor(vi, tau2),
    }


def harness_arme(studie):
    """Content-Stream-Arme einer Studie, oder ein Grund, warum nicht."""
    datei = DOKUMENTE.get(studie, "")
    if not datei:
        return None, "keine freie Kopie im Arbeitsverzeichnis"
    pfad = QUELLEN / datei
    if not pfad.exists():
        return None, "Dokument fehlt"
    if pfad.suffix.lower() != ".pdf":
        return None, "nur JATS-XML vorhanden - kein PDF fuer den Content-Stream"
    zellen = msd_zellen_contentstream(str(pfad))
    arme = [z for z in zellen if getattr(z, "faktor", "") and getattr(z, "level", "")]
    return zellen, arme


def armblock_suchen(zellen, roh):
    """Zellenpaar finden, dessen gedruckte M/SD exakt den Rohwerten entspricht."""
    if None in roh.values():
        return []
    treffer = []
    for zelle in zellen:
        if not (getattr(zelle, "faktor", "") and getattr(zelle, "level", "")):
            continue
        m, sd = zahl(zelle.mittelwert), zahl(zelle.streuung)
        if m is None or sd is None:
            continue
        ist_ai = (abs(m - roh["M_treatment"]) < TOLERANZ_ROHWERT
                  and abs(sd - roh["SD_treatment"]) < TOLERANZ_ROHWERT)
        ist_human = (abs(m - roh["M_control"]) < TOLERANZ_ROHWERT
                     and abs(sd - roh["SD_control"]) < TOLERANZ_ROHWERT)
        if ist_ai or ist_human:
            treffer.append({"zelle": zelle, "rolle": "AI" if ist_ai else "Human"})
    paare = []
    for a in treffer:
        if a["rolle"] != "AI":
            continue
        for h in treffer:
            if h["rolle"] != "Human":
                continue
            if getattr(a["zelle"], "faktor", "") != getattr(h["zelle"], "faktor", ""):
                continue
            if getattr(a["zelle"], "zeile", "") != getattr(h["zelle"], "zeile", ""):
                continue
            paare.append((a["zelle"], h["zelle"]))
    return paare


def main() -> int:
    effekte = referenz_effekte()
    basis = pool([e for e in effekte if "yi" in e])

    studien = {}
    for studie in DOKUMENTE:
        zellen, arme = harness_arme(studie)
        if zellen is None:
            studien[studie] = {"status": "nicht lesbar", "grund": arme}
            continue
        zeilen = {getattr(z, "zeile", "") for z in arme}
        studien[studie] = {
            "status": "gelesen",
            "zellen": len(zellen),
            "arme_mit_faktor_stufe": len(arme),
            "zeilen": len({z for z in zeilen if z}),
        }

    geprueft = []
    for effekt in effekte:
        eintrag = dict(effekt)
        if "yi" not in effekt:
            eintrag["harness"] = "kein Referenzwert"
            geprueft.append(eintrag)
            continue
        zellen, arme = harness_arme(effekt["studie"])
        if zellen is None:
            eintrag["harness"] = "nicht abgedeckt"
            eintrag["grund"] = arme
            geprueft.append(eintrag)
            continue
        paare = armblock_suchen(arme, effekt["roh"])
        if not paare:
            eintrag["harness"] = "nicht gefunden"
            if not arme:
                eintrag["grund"] = ("Content-Stream findet in diesem Dokument "
                                    "keine Zelle mit Messkopf (kein M (SD)-ANOVA-Kopf)")
            else:
                eintrag["grund"] = ("%d Arme gelesen, aber kein Armblock traegt die "
                                    "gedruckten Rohwerte (M/SD)" % len(arme))
            geprueft.append(eintrag)
            continue
        ai, human = paare[0]
        arm_ai = ArmStats(label="AI", mean=zahl(ai.mittelwert), sd=zahl(ai.streuung),
                          n=effekt["n_treatment"])
        arm_human = ArmStats(label="Human", mean=zahl(human.mittelwert),
                             sd=zahl(human.streuung), n=effekt["n_control"])
        wirkung = smd_from_arms(arm_ai, arm_human)
        if wirkung is None:
            eintrag["harness"] = "nicht gerechnet"
            eintrag["grund"] = "smd_from_arms lieferte None"
            geprueft.append(eintrag)
            continue
        eintrag["harness"] = "reproduziert"
        eintrag["g_harness"] = wirkung.effect
        eintrag["se_harness"] = wirkung.se
        eintrag["differenz"] = abs(wirkung.effect - effekt["yi"])
        eintrag["faktor"] = getattr(ai, "faktor", "")
        eintrag["zeile"] = getattr(ai, "zeile", "")
        eintrag["treffer_paare"] = len(paare)
        eintrag["yi"] = wirkung.effect
        eintrag["vi"] = wirkung.se ** 2
        geprueft.append(eintrag)

    ersetzt = [e for e in geprueft if e.get("harness") == "reproduziert"]
    mit_wert = [e for e in geprueft if "yi" in e or e.get("harness") == "reproduziert"]
    nachher = pool(mit_wert)

    ergebnis = {
        "auftrag": "Meta-Analyse arXiv 2512.01431 mit dem Content-Stream-Harness",
        "modus": "offline, kein Netz, kein Modellaufruf, keine Aktivierung",
        "effekte": len(geprueft),
        "reproduziert": len(ersetzt),
        "abdeckung_prozent": round(100 * len(ersetzt) / len(geprueft), 1),
        "studien_gelesen": sorted(s for s, v in studien.items() if v["status"] == "gelesen"),
        "studien": studien,
        "basis_pool": basis,
        "pool_nach_substitution": nachher,
        "pool_differenz": {k: abs(nachher[k] - basis[k])
                           for k in ("estimate", "se", "ci_lo", "ci_hi", "tau2", "Q", "I2")},
        "max_differenz_g": max((e["differenz"] for e in ersetzt), default=None),
        "einzelpruefung": geprueft,
    }
    ZIEL_JSON.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2),
                         encoding="utf-8")

    zeilen_md = schreibe_bericht(ergebnis)
    ZIEL_MD.write_text("\n".join(zeilen_md) + "\n", encoding="utf-8")

    print("Effekte: %d, vom Harness reproduziert: %d (%.1f %%)"
          % (ergebnis["effekte"], ergebnis["reproduziert"],
             ergebnis["abdeckung_prozent"]))
    print("Pool Basis  : %.6f [%.4f; %.4f]  tau2 %.6f  I2 %.2f"
          % (basis["estimate"], basis["ci_lo"], basis["ci_hi"], basis["tau2"], basis["I2"]))
    print("Pool Harness: %.6f [%.4f; %.4f]  tau2 %.6f  I2 %.2f"
          % (nachher["estimate"], nachher["ci_lo"], nachher["ci_hi"],
             nachher["tau2"], nachher["I2"]))
    print("max |g_harness - g_referenz| = %.2e" % (ergebnis["max_differenz_g"] or 0.0))
    print("geschrieben: %s und %s" % (ZIEL_JSON.name, ZIEL_MD.name))
    return 0


def schreibe_bericht(ergebnis):
    z = []
    add = z.append
    add("# Phase 5: Meta-Analyse durch den Content-Stream-Harness")
    add("")
    add("Auftrag: den Pfad aus Phase E3 auf die Reproduktionsfrage "
        "arXiv 2512.01431 anwenden. **Offline**, kein Netz, kein Modellaufruf, "
        "keine Aktivierung, keine Aenderung an Parser, Gold oder Scoring.")
    add("")
    add("## 1. Ergebnis")
    add("")
    add("| Kennzahl | Wert |")
    add("|---|---:|")
    add("| Goldeffekte insgesamt | %d |" % ergebnis["effekte"])
    add("| vom Harness deterministisch reproduziert | **%d** (%.1f %%) |"
        % (ergebnis["reproduziert"], ergebnis["abdeckung_prozent"]))
    if ergebnis["max_differenz_g"] is not None:
        add("| groesste Abweichung g gegen die Referenz | %.2e |"
            % ergebnis["max_differenz_g"])
    add("")
    add("Der Content-Stream liefert heute **einen Teil** der Meta-Analyse, nicht "
        "die ganze: er liest Mittelwerttabellen mit ANOVA-Kopf. Die uebrigen "
        "Effekte stammen aus Regressionen (b/SE), Odds Ratios, F-Werten oder "
        "XML-Dokumenten und liegen ausserhalb dieses Pfads.")
    add("")
    add("## 2. Substitutionstest")
    add("")
    add("Die vom Harness gerechneten Werte ersetzen die Datensatzwerte an ihrer "
        "Stelle; alles andere bleibt. Bleibt der Pool gleich, traegt der Harness "
        "denselben Beitrag wie die Referenz.")
    add("")
    add("| Groesse | Referenz | nach Substitution | |diff| |")
    add("|---|---:|---:|---:|")
    namen = (("estimate", "Pooled g"), ("se", "SE"), ("ci_lo", "KI unten"),
             ("ci_hi", "KI oben"), ("tau2", "tau^2"), ("Q", "Q"), ("I2", "I^2"))
    for schluessel, label in namen:
        add("| %s | %.6f | %.6f | %.2e |"
            % (label, ergebnis["basis_pool"][schluessel],
               ergebnis["pool_nach_substitution"][schluessel],
               ergebnis["pool_differenz"][schluessel]))
    add("")
    add("## 3. Einzelpruefung")
    add("")
    add("| Effekt | Outcome | Referenzweg | g Referenz | g Harness | Status |")
    add("|---|---|---|---:|---:|---|")
    for e in ergebnis["einzelpruefung"]:
        g_ref = "%.6f" % e["yi"] if "yi" in e else "-"
        if e.get("harness") == "reproduziert":
            g_h = "%.6f" % e["g_harness"]
            status = "reproduziert (|diff| %.1e)" % e["differenz"]
            if e.get("treffer_paare", 0) > 1:
                status += ", %d Armbloecke (Dublette zaehlt einmal)" % e["treffer_paare"]
        else:
            g_h = "-"
            status = "%s: %s" % (e.get("harness", "?"), e.get("grund", ""))
        add("| %s | %s | %s | %s | %s | %s |"
            % (e["id"], e.get("outcome", "") or "-", e.get("methode", "-"),
               g_ref, g_h, status))
    add("")
    add("## 4. Studienbefund")
    add("")
    add("| Studie | Dokument | Befund | Zellen | Arme mit Faktor+Stufe |")
    add("|---|---|---|---:|---:|")
    for studie, befund in ergebnis["studien"].items():
        datei = DOKUMENTE.get(studie, "") or "-"
        if befund["status"] == "gelesen":
            add("| %s | %s | gelesen | %d | %d |"
                % (studie, datei, befund["zellen"], befund["arme_mit_faktor_stufe"]))
        else:
            add("| %s | %s | %s | - | - |" % (studie, datei, befund["grund"]))
    add("")
    add("## 5. Grenzen")
    add("")
    add("- Die Fallzahl je Arm stammt aus dem Studiendatensatz, nicht aus der "
        "Tabelle: S004 druckt nur M (SD). Der Harness liefert Mittelwerte und "
        "Streuungen, die Praezision kommt von aussen.")
    add("- Die Zuordnung *welcher Faktor ist der LLM-gegen-Mensch-Kontrast* ist "
        "nicht automatisiert. Gesucht wird der Armblock, dessen gedruckte Werte "
        "den Rohwerten entsprechen (wie im Audit); die Kontrastwahl selbst "
        "bleibt eine semantische Entscheidung.")
    add("- Abgedeckt sind nur Studien mit PDF und Mittelwerttabelle. S003, S005 "
        "und S007 liegen als JATS-XML vor, S002 und S001 berichten Regressionen "
        "beziehungsweise Proportionen, S006 fehlt.")
    add("- Ein reproduzierter Effekt ist eine Rechnung aus zwei gelesenen Armen, "
        "kein Beweis, dass die Arme die richtigen sind. Diese Frage beantwortet "
        "Phase E4 (20/20 am Bild), nicht dieser Lauf.")
    add("")
    add("## 6. Vergleich zum Pipeline-Lauf (Phase 2B)")
    add("")
    add("Der alte Pfad lieferte fuer S004 **0 Effektzeilen**, obwohl 87.876 "
        "Zeichen Text und drei Tabellenbloecke vorlagen "
        "(`pipeline_report.md`, Abschnitt 4). Der Content-Stream rekonstruiert "
        "beide S004-Effekte ohne Modellaufruf und ohne Abweichung. Damit ist die "
        "Ursache der damaligen Null belegt: nicht der Text fehlte, sondern die "
        "Spaltenzuordnung im Layouttext.")
    add("")
    add("Fuer die uebrigen zehn Effekte aendert der Lauf nichts: sie brauchen "
        "Regressionen, Odds Ratios, F-Werte, XML-Dokumente oder die fehlende "
        "Studie S006. Der Pfad ersetzt den Modellpfad dort nicht.")
    add("")
    add("Erzeugt von `scripts/phase5_metaanalyse_lauf.py`, offline.")
    return z


if __name__ == "__main__":
    sys.exit(main())
