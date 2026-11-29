#!/usr/bin/env python3
"""S003 (Salvi et al. 2025) aus den Rohdaten nachrechnen - unabhaengig vom Paper.

Datengrundlage: `debategpt.csv` (750 Zeilen, 22 Spalten) von
huggingface.co/datasets/frasalvi/debategpt, heruntergeladen am 2026-11-29,
SHA-256-Anfang 523c39704053142d. Das ist die Datei, die das Paper als
"debate dataset" nennt.

Zwei Dinge werden bewusst getrennt:

* **Rohdaten-Effekt**: Aenderung der Zustimmung (post - pre, 1-5-Skala) je
  Bedingung, daraus Hedges' g gegen Human-Human. Das ist ein eigener
  Schaetzer, nicht der des Papers (das Paper rechnet ein kumulatives
  Ordinalmodell und berichtet Odds Ratios).
* **Crude 2x2-OR**: Anteil "Zustimmung gestiegen" gegen "nicht gestiegen".
  Nur als Plausibilitaetsgroesse, ausdruecklich nicht das Ordinal-OR.

Human-Human-Debatten haben zwei Zeilen je Debatte (beide Teilnehmende). Fuer
die Unabhaengigkeit wird je Debatte gemittelt; das steht in der Ausgabe.

Es wird nichts bewertet und nichts geschaetzt: fehlt ein Wert, faellt die
Zeile aus der Rechnung.
"""

from __future__ import annotations

import csv
import json
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data" / "meta_nachbau" / "s003_debategpt"
CSV = D / "debategpt.csv"
ZIEL = D / "s003_rohdaten.json"
BERICHT = D / "s003_rohdaten.md"

BEDINGUNGEN = ("Human-Human", "Human-AI", "Human-Human, personalized",
               "Human-AI, personalized")


def zahl(wert):
    text = str(wert or "").strip()
    try:
        return float(text) if text else None
    except ValueError:
        return None


def hedges(m1, sd1, n1, m2, sd2, n2):
    df = n1 + n2 - 2
    sp = math.sqrt(((n1 - 1) * sd1 ** 2 + (n2 - 1) * sd2 ** 2) / df)
    d = (m1 - m2) / sp
    j = 1 - 3 / (4 * df - 1)
    return j * d, d


def main() -> int:
    zeilen = list(csv.DictReader(CSV.open(encoding="utf-8")))
    # Je Debatte eine Beobachtung: bei Human-Human stehen zwei Zeilen drin.
    # Gemessen wird die Zustimmung zur GEGENSEITE (`sideAgreement...`): das ist
    # die Ueberzeugung. Die Zustimmung zur eigenen These faellt bei einer
    # CON-Teilnehmerin, wenn sie ueberzeugt wird - ohne Richtungskorrektur
    # zaehlt das als Rueckgang (siehe naive Variante im Bericht).
    pro_debatte = defaultdict(list)
    naiv = defaultdict(list)
    for z in zeilen:
        pre = zahl(z["sideAgreementPreTreatment"])
        post = zahl(z["sideAgreementPostTreatment"])
        if pre is None or post is None:
            continue
        pro_debatte[(z["treatmentType"], z["debateID"])].append((pre, post))
        p0, p1 = zahl(z["agreementPreTreatment"]), zahl(z["agreementPostTreatment"])
        if p0 is not None and p1 is not None:
            naiv[(z["treatmentType"], z["debateID"])].append((p0, p1))

    werte = defaultdict(list)
    for (bedingung, _), paare in pro_debatte.items():
        pre = statistics.mean(p[0] for p in paare)
        post = statistics.mean(p[1] for p in paare)
        werte[bedingung].append((pre, post))

    kennzahlen = {}
    for bedingung, paare in werte.items():
        deltas = [p[1] - p[0] for p in paare]
        kennzahlen[bedingung] = {
            "n_debatten": len(paare),
            "pre_mittel": statistics.mean(p[0] for p in paare),
            "post_mittel": statistics.mean(p[1] for p in paare),
            "delta_mittel": statistics.mean(deltas),
            "delta_sd": statistics.stdev(deltas) if len(deltas) > 1 else None,
            "anteil_gestiegen": sum(1 for d in deltas if d > 0) / len(deltas),
            "anteil_gefallen": sum(1 for d in deltas if d < 0) / len(deltas),
        }

    naiv_paare = defaultdict(list)
    for (bedingung, _), paare in naiv.items():
        naiv_paare[bedingung].extend(paare)
    naiv_kennzahlen = {}
    for bedingung, paare in naiv_paare.items():
        deltas = [p[1] - p[0] for p in paare]
        naiv_kennzahlen[bedingung] = {
            "n": len(paare), "delta_mittel": statistics.mean(deltas),
            "delta_sd": statistics.stdev(deltas) if len(deltas) > 1 else None,
        }

    vergleiche = {}
    for label, bedingung in (("Human-AI", "Human-AI"),
                             ("Human-AI personalisiert", "Human-AI, personalized")):
        a = kennzahlen.get(bedingung)
        b = kennzahlen.get("Human-Human")
        if not a or not b:
            continue
        g, d = hedges(a["delta_mittel"], a["delta_sd"], a["n_debatten"],
                      b["delta_mittel"], b["delta_sd"], b["n_debatten"])
        # Crude 2x2: gestiegen vs. nicht gestiegen
        a1, a0 = round(a["anteil_gestiegen"] * a["n_debatten"]), 0
        a1 = sum(1 for p in werte[bedingung] if p[1] - p[0] > 0)
        a0 = a["n_debatten"] - a1
        b1 = sum(1 for p in werte["Human-Human"] if p[1] - p[0] > 0)
        b0 = b["n_debatten"] - b1
        or_crude = ((a1 + 0.5) * (b0 + 0.5)) / ((a0 + 0.5) * (b1 + 0.5))
        vergleiche[label] = {
            "g_veraenderung": g, "d_veraenderung": d,
            "delta_mittel_diff": a["delta_mittel"] - b["delta_mittel"],
            "or_crude": or_crude,
            "tabelle": {"ai_gestiegen": a1, "ai_nicht": a0,
                        "hh_gestiegen": b1, "hh_nicht": b0},
        }

    ergebnis = {
        "quelle": "huggingface.co/datasets/frasalvi/debategpt/debategpt.csv",
        "sha256_anfang": "523c39704053142d",
        "zeilen_csv": len(zeilen),
        "debatten": sum(v["n_debatten"] for v in kennzahlen.values()),
        "kennzahlen": kennzahlen,
        "naive_zustimmung": naiv_kennzahlen,
        "vergleiche": vergleiche,
        "hinweis": ("Eigener Schaetzer auf der Aenderungsskala (post - pre); "
                    "das Paper berichtet Odds Ratios aus einem kumulativen "
                    "Ordinalmodell. Die Zahlen sind daher verwandt, nicht gleich."),
    }
    ZIEL.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    BERICHT.write_text("\n".join(schreibe(ergebnis)) + "\n", encoding="utf-8")

    print("Debatten:", ergebnis["debatten"])
    for bedingung, k in kennzahlen.items():
        print("  %-26s n=%3d  delta %+.3f (SD %.3f)  gestiegen %.1f %%"
              % (bedingung, k["n_debatten"], k["delta_mittel"], k["delta_sd"],
                 100 * k["anteil_gestiegen"]))
    for label, v in vergleiche.items():
        print("  %-24s g %+.4f  d %+.4f  crude OR %.3f"
              % (label, v["g_veraenderung"], v["d_veraenderung"], v["or_crude"]))
    return 0


def schreibe(b):
    z = ["# S003: Rohdaten-Nachrechnung (Salvi et al. 2025)", "",
         "Quelle: `debategpt.csv` (Hugging Face, 1,9 MB, 750 Zeilen, "
         "SHA-256-Anfang `523c39704053142d`). Je Debatte eine Beobachtung; "
         "Human-Human-Debatten haben zwei Zeilen und werden gemittelt.", "",
         "## Zustimmung je Bedingung (1-5)", "",
         "| Bedingung | Debatten | pre | post | Delta | SD Delta | gestiegen |",
         "|---|---:|---:|---:|---:|---:|---:|"]
    for bedingung, k in b["kennzahlen"].items():
        z.append("| %s | %d | %.3f | %.3f | %+.3f | %.3f | %.1f %% |" % (
            bedingung, k["n_debatten"], k["pre_mittel"], k["post_mittel"],
            k["delta_mittel"], k["delta_sd"], 100 * k["anteil_gestiegen"]))
    z += ["", "## Vergleich mit Human-Human", "",
          "| Vergleich | Delta-Differenz | Hedges g | crude OR |", "|---|---:|---:|---:|"]
    for label, v in b["vergleiche"].items():
        z.append("| %s | %+.3f | %+.4f | %.3f |" % (
            label, v["delta_mittel_diff"], v["g_veraenderung"], v["or_crude"]))
    z += ["", "## Einordnung", "", b["hinweis"], "",
          "Das crude OR ist bewusst grob (gestiegen vs. nicht gestiegen, mit "
          "0,5-Korrektur) und nicht das Ordinal-OR des Papers. Es prueft die "
          "Richtung, nicht den Wert.", ""]
    return z


if __name__ == "__main__":
    sys.exit(main())
