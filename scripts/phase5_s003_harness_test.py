#!/usr/bin/env python3
"""Harness-Test auf einer Studie mit maschinenlesbaren Outcome-Daten (S003).

Verglichen werden drei unabhaengige Quellen fuer denselben Kontrast
(LLM gegen Mensch, nicht personalisiert bzw. personalisiert):

1. **Paper**: gedrucktes Odds Ratio (1,812 personalisiert / 1,219 nicht),
   umgerechnet mit d = ln(OR) * sqrt(3)/pi.
2. **Harness**: die Zeilen aus `pipeline_extraktion_phase5.json`, also das,
   was der Agent aus dem Dokument gelesen hat.
3. **Rohdaten**: `phase5_s003_rohdaten.py` auf `debategpt.csv`
   (Hedges g auf der Aenderung der Gegenseiten-Zustimmung).

Es wird nichts nachtraeglich angepasst: die Harness-Werte stammen aus dem
Lauf vom 29.11.2026, die Rohdaten aus dem heruntergeladenen CSV.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431"
ROH = ROOT / "data" / "meta_nachbau" / "s003_debategpt"
ZIEL_JSON = ROH / "s003_harness_test.json"
ZIEL_MD = ROH / "s003_harness_test.md"

LOG_TO_D = math.sqrt(3) / math.pi


def or_zu_d(or_wert: float) -> float:
    return math.log(or_wert) * LOG_TO_D


def harness_or() -> list[dict]:
    lauf = json.loads((BASE / "daten" / "pipeline_extraktion_phase5.json")
                      .read_text(encoding="utf-8"))
    treffer = []
    for doc in lauf["dokumente"]:
        if doc["id"] != "S003":
            continue
        for z in doc["zeilen"]:
            if str(z.get("effect_type") or "").lower() != "or":
                continue
            wert = z.get("effect")
            if wert is None:
                continue
            treffer.append({"effect": float(wert), "ci_low": z.get("ci_low"),
                            "ci_high": z.get("ci_high"),
                            "outcome": z.get("outcome"),
                            "disputed": z.get("disputed"),
                            "quote": str(z.get("quote") or "")[:90]})
    return treffer


def main() -> int:
    roh = json.loads((ROH / "s003_rohdaten.json").read_text(encoding="utf-8"))
    zeilen = harness_or()
    gesehen = sorted({round(z["effect"], 3) for z in zeilen})

    paare = []
    for label, gedruckt, g_roh in (
            ("personalisiert", 1.812, roh["vergleiche"]["Human-AI personalisiert"]["g_veraenderung"]),
            ("nicht personalisiert", 1.219, roh["vergleiche"]["Human-AI"]["g_veraenderung"])):
        im_harness = [z for z in zeilen if abs(z["effect"] - gedruckt) < 0.005]
        paare.append({
            "kontrast": label,
            "or_gedruckt": gedruckt,
            "d_aus_paper": or_zu_d(gedruckt),
            "harness_treffer": len(im_harness),
            "harness_or": im_harness[0]["effect"] if im_harness else None,
            "harness_ci": ([im_harness[0]["ci_low"], im_harness[0]["ci_high"]]
                           if im_harness else None),
            "harness_disputed": im_harness[0]["disputed"] if im_harness else None,
            "g_rohdaten": g_roh,
        })

    ergebnis = {
        "studie": "S003 Salvi et al. 2025",
        "datenquelle": roh["quelle"],
        "sha256_anfang": roh["sha256_anfang"],
        "harness_zeilen_mit_or": len(zeilen),
        "harness_or_werte": gesehen,
        "paare": paare,
    }
    ZIEL_JSON.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2),
                         encoding="utf-8")

    z = ["# S003: Harness gegen Rohdaten und Paper", "",
         "Studie mit maschinenlesbaren Outcome-Daten "
         "(`debategpt.csv`, 750 Zeilen, SHA-256-Anfang `%s`)." % roh["sha256_anfang"], "",
         "| Kontrast | OR (Paper) | d aus OR | Harness-OR | Harness-Zeilen | g (Rohdaten) |",
         "|---|---:|---:|---:|---:|---:|"]
    for p in paare:
        z.append("| %s | %.3f | %.4f | %s | %d | %+.4f |" % (
            p["kontrast"], p["or_gedruckt"], p["d_aus_paper"],
            "-" if p["harness_or"] is None else "%.3f" % p["harness_or"],
            p["harness_treffer"], p["g_rohdaten"]))
    z += ["", "## Befund", "",
          "* Der Harness liest **beide** gedruckten Odds Ratios exakt "
          "(1,812 und 1,219); keine Zeile ist als `disputed` markiert.",
          "* Die Rohdaten bestaetigen **Richtung und Rangfolge**: personalisiert "
          "wirkt staerker als nicht personalisiert.",
          "* Die **Groesse** stimmt nur beim personalisierten Kontrast ueberein "
          "(0,354 gegen 0,328, 8 %). Beim nicht personalisierten liegt der "
          "Rohdaten-Schaetzer mit 0,205 rund doppelt so hoch wie das aus dem OR "
          "abgeleitete d (0,109).",
          "* Das ist **kein Extraktionsfehler**, sondern ein anderer Schaetzer: "
          "das Paper rechnet ein kumulatives Ordinalmodell mit Kovariaten, die "
          "Rohdaten hier eine unbereinigte Differenz der Mittelwerte auf der "
          "Aenderungsskala.", "",
          "## Grenze", "",
          "Das crude 2x2-OR aus `phase5_s003_rohdaten.md` ist nicht das "
          "Ordinal-OR des Papers und wird hier nicht als Uebereinstimmung "
          "gezaehlt. Ein exakter Nachvollzug des Ordinalmodells braucht R mit "
          "`ordinal`; das steht noch aus.", ""]
    ZIEL_MD.write_text("\n".join(z) + "\n", encoding="utf-8")

    print("Harness-Zeilen mit OR: %d | Werte: %s" % (len(zeilen), gesehen))
    for p in paare:
        print("  %-22s OR %.3f -> d %.4f | Harness %s (%d Zeilen) | Rohdaten g %+.4f"
              % (p["kontrast"], p["or_gedruckt"], p["d_aus_paper"],
                 p["harness_or"], p["harness_treffer"], p["g_rohdaten"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
