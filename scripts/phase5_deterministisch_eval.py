#!/usr/bin/env python3
"""Phase 5: Evaluation der deterministischen Lesung gegen die 12 Goldeffekte.

Offline, ohne Modellaufruf. Gemessen wird getrennt:

1. Extraktionsabdeckung (Zeile gefunden? Armwerte gelesen?),
2. Rohwertgenauigkeit (gedruckter Wert gegen `effects_raw.csv`),
3. Studien- und Armzuordnung (eindeutig? Faktor benannt?),
4. Effektstaerkengenauigkeit (g gegen Gold, nur wo rechenbar),
5. Reproduktion des gepoolten Effekts (Substitutionstest).

Die Fallzahl kommt - wo die Tabelle sie nicht druckt - aus dem
Studiendatensatz; das wird je Zeile als `n_aus_datensatz` ausgewiesen, damit
ein Rechenergebnis nicht mit einer gelesenen Zahl verwechselt wird.
Gold, Matching und Metriken der Vorphasen bleiben unveraendert: dieses Skript
liest `effects_raw.csv` nur, es schreibt nichts daran.
"""

from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for pfad in (str(ROOT), str(ROOT / "scripts")):
    if pfad not in sys.path:
        sys.path.insert(0, pfad)

import phase2b_2512_statistik as referenz  # noqa: E402

from research_agent.meta.arm_level import ArmStats, smd_from_arms  # noqa: E402
from research_agent.meta.deterministic import regression_zeilen, arm_zeilen  # noqa: E402

BASE = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431"
DATEN = BASE / "daten"
QUELLEN = BASE / "primaerstudien"
ZIEL_JSON = DATEN / "phase5_deterministisch.json"
ZIEL_MD = BASE / "phase5_deterministisch_report.md"

DOKUMENT = {
    "S001": ("S001.pdf", "S001.txt"),
    "S002": ("S002.pdf", "S002.txt"),
    "S003": ("", "S003.txt"),
    "S004": ("S004.pdf", "S004.txt"),
    "S005": ("", "S005.txt"),
    "S006": ("", ""),
    "S007": ("", "S007.txt"),
}

TOL = 0.005


def zahl(wert):
    text = str(wert or "").strip().replace(",", ".")
    try:
        return float(text) if text else None
    except ValueError:
        return None


def gold_effekte():
    with (DATEN / "effects_raw.csv").open(encoding="utf-8", newline="") as handle:
        rows = [r for r in csv.DictReader(handle, delimiter=";") if r.get("Study_ID")]
    ergebnis = []
    for r in rows:
        faelle = referenz.fall_effekte(r)
        gewaehlt = referenz.waehle(faelle)
        n1, n2 = zahl(r.get("n_treatment")), zahl(r.get("n_control"))
        if gewaehlt is None or n1 is None or n2 is None:
            continue
        yi, vi = referenz.j_korrektur(gewaehlt, int(n1), int(n2))
        ergebnis.append({
            "id": "%s/%s" % (r["Study_ID"], r["Report_ID"]),
            "studie": r["Study_ID"],
            "replikation": r["Report_ID"],
            "outcome": r.get("Outcome variable", ""),
            "methode": gewaehlt["methode"],
            "yi": yi, "vi": vi,
            "n_treatment": int(n1), "n_control": int(n2),
            "M_t": zahl(r.get("M_treatment")), "SD_t": zahl(r.get("SD_treatment")),
            "M_c": zahl(r.get("M_control")), "SD_c": zahl(r.get("SD_control")),
            "M_diff": zahl(r.get("M_diff")), "SE_diff": zahl(r.get("SE_diff")),
        })
    return ergebnis


def pool(effekte):
    y = [e["yi"] for e in effekte]
    vi = [e["vi"] for e in effekte]
    mu, se, tau2, _ = referenz.reml(y, vi)
    q, df = referenz.q_stat(y, vi)
    return {"k": len(y), "estimate": mu, "se": se,
            "ci_lo": mu - referenz.Z * se, "ci_hi": mu + referenz.Z * se,
            "tau2": tau2, "Q": q, "I2": referenz.i2_metafor(vi, tau2)}


def naehe(a, b, tol=TOL):
    return a is not None and b is not None and abs(a - b) <= tol * max(abs(b), 1e-9)


def main() -> int:
    effekte = gold_effekte()
    basis = pool(effekte)

    texte, arme = {}, {}
    for studie, (pdf, txt) in DOKUMENT.items():
        texte[studie] = (QUELLEN / txt).read_text(encoding="utf-8", errors="replace") \
            if txt and (QUELLEN / txt).exists() else ""
        arme[studie] = arm_zeilen(str(QUELLEN / pdf), studie, "t") \
            if pdf and (QUELLEN / pdf).exists() else []

    reg = {s: regression_zeilen(t, s, "t") for s, t in texte.items()}

    geprueft = []
    for e in effekte:
        eintrag = {k: e[k] for k in ("id", "studie", "outcome", "methode", "yi")}
        eintrag.update(abdeckung="keine", rohwert="", effekt_g=None,
                       g_quelle="", n_aus_datensatz=False, hinweis="")
        # (a) Regression mit benannten Spalten
        kandidaten = [r for r in reg[e["studie"]]
                      if naehe(r.effect, e["M_diff"]) and naehe(r.se, e["SE_diff"])]
        if e["M_diff"] is not None and kandidaten:
            r = kandidaten[0]
            t = r.effect / r.se
            d = t * math.sqrt(1 / e["n_treatment"] + 1 / e["n_control"])
            j = 1 - 3 / (4 * (e["n_treatment"] + e["n_control"]) - 9)
            eintrag.update(abdeckung="Rohwert", rohwert="%s (SE %s)" % (r.effect, r.se),
                           effekt_g=j * d, g_quelle="b/SE -> t -> d",
                           n_aus_datensatz=True, hinweis=r.section)
        # (b) Armwerte
        elif e["M_t"] is not None and e["M_c"] is not None:
            treffer = [r for r in arme[e["studie"]]
                       if naehe(r.arm1_mean, e["M_t"]) and naehe(r.arm1_sd, e["SD_t"])
                       and naehe(r.arm2_mean, e["M_c"]) and naehe(r.arm2_sd, e["SD_c"])]
            if treffer:
                r = treffer[0]
                wirkung = smd_from_arms(
                    ArmStats(label=r.arm1_label, mean=r.arm1_mean, sd=r.arm1_sd,
                             n=e["n_treatment"]),
                    ArmStats(label=r.arm2_label, mean=r.arm2_mean, sd=r.arm2_sd,
                             n=e["n_control"]))
                eintrag.update(
                    abdeckung="Armwerte",
                    rohwert="%s %.2f (%.2f) / %s %.2f (%.2f)" % (
                        r.arm1_label, r.arm1_mean, r.arm1_sd,
                        r.arm2_label, r.arm2_mean, r.arm2_sd),
                    effekt_g=wirkung.effect if wirkung else None,
                    g_quelle="smd_from_arms" if wirkung else "",
                    n_aus_datensatz=True,
                    hinweis="%s | %s" % (r.comparison, r.confidence))
            else:
                eintrag["hinweis"] = ("keine Armzeile mit diesen Werte (Tabelle ohne "
                                      "M (SD)-Kopf oder Dokument fehlt)")
        eintrag["delta"] = (abs(eintrag["effekt_g"] - e["yi"])
                            if eintrag["effekt_g"] is not None else None)
        geprueft.append(eintrag)

    gelesen = [e for e in geprueft if e["abdeckung"] != "keine"]
    gerechnet = [e for e in geprueft if e["effekt_g"] is not None]
    genau = [e for e in gerechnet
             if e["delta"] is not None and e["delta"] <= max(0.001, 0.01 * abs(e["yi"]))]

    ersetzt = {e["id"]: e for e in gerechnet}
    nachher_effekte = []
    for e in effekte:
        neu = dict(e)
        if e["id"] in ersetzt:
            neu["yi"] = ersetzt[e["id"]]["effekt_g"]
        nachher_effekte.append(neu)
    nachher = pool(nachher_effekte)

    bericht = {
        "modus": "offline, deterministisch, kein Modellaufruf",
        "gold_effekte": len(geprueft),
        "abdeckung": len(gelesen),
        "armen_abgedeckt": sum(1 for e in geprueft if e["abdeckung"] == "Armwerte"),
        "rohwert_abgedeckt": sum(1 for e in geprueft if e["abdeckung"] == "Rohwert"),
        "effekt_gerechnet": len(gerechnet),
        "effekt_innerhalb_1pct": len(genau),
        "basis_pool": basis,
        "pool_nach_substitution": nachher,
        "pool_differenz": {k: abs(nachher[k] - basis[k])
                           for k in ("estimate", "se", "ci_lo", "ci_hi", "tau2", "I2")},
        "einzelpruefung": geprueft,
    }
    ZIEL_JSON.write_text(json.dumps(bericht, ensure_ascii=False, indent=2),
                         encoding="utf-8")
    ZIEL_MD.write_text("\n".join(schreibe(bericht)) + "\n", encoding="utf-8")

    print("Abdeckung: %d/%d (Armwerte %d, Rohwert %d) | Effekt gerechnet: %d | "
          "innerhalb 1 %%: %d"
          % (bericht["abdeckung"], bericht["gold_effekte"],
             bericht["armen_abgedeckt"], bericht["rohwert_abgedeckt"],
             len(gerechnet), len(genau)))
    print("Pool Basis %.6f -> Substitution %.6f (diff %.2e)"
          % (basis["estimate"], nachher["estimate"],
             abs(nachher["estimate"] - basis["estimate"])))
    return 0


def schreibe(b):
    z = ["# Phase 5: deterministische Lesung, Evaluation", "",
         "Offline, ohne Modellaufruf. Gold, Matching und Metriken der Vorphasen "
         "sind unveraendert; die Fallzahl kommt dort aus dem Studiendatensatz, "
         "wo die Tabelle sie nicht druckt (je Zeile ausgewiesen).", "",
         "## Kennzahlen", "", "| Kennzahl | Wert |", "|---|---:|",
         "| Goldeffekte | %d |" % b["gold_effekte"],
         "| deterministisch abgedeckt | **%d** |" % b["abdeckung"],
         "| davon ueber Armwerte | %d |" % b["armen_abgedeckt"],
         "| davon ueber Rohwert (Regression) | %d |" % b["rohwert_abgedeckt"],
         "| Effektstärke gerechnet | %d |" % b["effekt_gerechnet"],
         "| davon innerhalb 1 %% des Gold-g | **%d** |" % b["effekt_innerhalb_1pct"],
         "", "## Einzelpruefung", "",
         "| Effekt | Abdeckung | Rohwert | g deterministisch | g Gold | |diff| | Hinweis |",
         "|---|---|---|---:|---:|---:|---|"]
    for e in b["einzelpruefung"]:
        z.append("| %s | %s | %s | %s | %.6f | %s | %s |" % (
            e["id"], e["abdeckung"], e["rohwert"] or "-",
            "-" if e["effekt_g"] is None else "%.6f" % e["effekt_g"],
            e["yi"],
            "-" if e["delta"] is None else "%.2e" % e["delta"],
            (e["hinweis"] or "")[:60]))
    z += ["", "## Substitutionstest", "",
          "| Groesse | Basis | nach Substitution | |diff| |", "|---|---:|---:|---:|"]
    for schluessel, label in (("estimate", "Pooled g"), ("se", "SE"),
                              ("ci_lo", "KI unten"), ("ci_hi", "KI oben"),
                              ("tau2", "tau^2"), ("I2", "I^2")):
        z.append("| %s | %.6f | %.6f | %.2e |" % (
            label, b["basis_pool"][schluessel], b["pool_nach_substitution"][schluessel],
            b["pool_differenz"][schluessel]))
    z += ["", "Erzeugt von `scripts/phase5_deterministisch_eval.py`, offline."]
    return z


if __name__ == "__main__":
    sys.exit(main())
