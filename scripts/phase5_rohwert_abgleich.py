#!/usr/bin/env python3
"""Phase 5: Rohwertabgleich der Pipeline-Zeilen gegen die 12 Goldeffekte.

Warum nicht ueber das gerechnete g paaren: die Naehe zweier g-Werte ist kein
Nachweis, dass dieselbe Zahl gelesen wurde. Der Bericht der Phase 2B belegt
das an S002/R001 - dort paart der g-Abgleich eine Zeile, die zu einem anderen
Kontrast gehoert.

Hier wird deshalb der **gedruckte Rohwert** verglichen, mit 0,5 % relativ:
Odds Ratio gegen `odds_ratio`, Mittelwertdifferenz gegen `M_diff`, F-Wert
gegen `F_value`. Armwerte (M/SD) sind mit dem Zeilenschema der Pipeline nicht
vergleichbar - sie gelten als "nicht pruefbar", nicht als Treffer.

Liest `daten/pipeline_extraktion_phase5.json`, schreibt
`daten/pipeline_rohwert_abgleich_phase5.json` und `phase5_rohwert_report.md`.
Offline, kein Modellaufruf.
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431"
DATEN = BASE / "daten"
TOLERANZ = 0.005

GOLD_ART = {
    ("S003", "R001"): "or", ("S003", "R002"): "or",
    ("S002", "R001"): "md", ("S002", "R002"): "md",
    ("S007", "R001"): "md", ("S007", "R002"): "md",
    ("S006", "R001"): "f",
    ("S001", "R001"): "arme", ("S004", "R001"): "arme",
    ("S004", "R002"): "arme", ("S005", "R001"): "arme",
    ("S006", "R002"): "arme",
}


def zahl(wert):
    text = str(wert or "").strip().replace(",", ".")
    try:
        return float(text) if text else None
    except ValueError:
        return None


def gold_rohwerte() -> dict:
    with (DATEN / "effects_raw.csv").open(encoding="utf-8", newline="") as handle:
        rows = [r for r in csv.DictReader(handle, delimiter=";") if r.get("Study_ID")]
    roh = {}
    for r in rows:
        art = GOLD_ART.get((r["Study_ID"], r["Report_ID"]), "arme")
        if art == "or":
            wert = zahl(r.get("odds_ratio"))
        elif art == "md":
            wert = zahl(r.get("M_diff"))
        elif art == "f":
            wert = zahl(r.get("F_value"))
        else:
            wert = None
        roh[(r["Study_ID"], r["Report_ID"])] = {"art": art, "wert": wert,
                                                "outcome": r.get("Outcome variable")}
    return roh


def main() -> int:
    lauf = json.loads((DATEN / "pipeline_extraktion_phase5.json").read_text(encoding="utf-8"))
    zeilen = {d["id"]: d["zeilen"] for d in lauf["dokumente"]}
    gold = gold_rohwerte()

    ergebnis = []
    for (sid, rid), g in sorted(gold.items()):
        eintrag = {"studie": sid, "report": rid, "outcome": g["outcome"],
                   "art": g["art"], "gold_rohwert": g["wert"]}
        if g["art"] == "arme":
            eintrag.update(status="nicht pruefbar", treffer=[],
                           grund="Armwerte (M/SD) - das Zeilenschema kennt keine Arme")
            ergebnis.append(eintrag)
            continue
        treffer = []
        for z in zeilen.get(sid, []):
            wert = zahl(z.get("effect"))
            if wert is None or g["wert"] in (None, 0):
                continue
            et = str(z.get("effect_type") or "").lower()
            if g["art"] == "or" and et != "or":
                continue
            if g["art"] == "md" and et not in ("mean_diff", "md", ""):
                continue
            if g["art"] == "f" and et not in ("f", "other", ""):
                continue
            if abs(wert - g["wert"]) / abs(g["wert"]) <= TOLERANZ:
                treffer.append({"effect_type": et, "effect": wert,
                                "ci": [z.get("ci_low"), z.get("ci_high")],
                                "n": z.get("n"), "outcome": z.get("outcome"),
                                "disputed": z.get("disputed")})
        eintrag["treffer"] = treffer
        eintrag["status"] = "Rohwert gelesen" if treffer else "Rohwert nicht gelesen"
        ergebnis.append(eintrag)

    gelesen = [e for e in ergebnis if e["status"] == "Rohwert gelesen"]
    pruefbar = [e for e in ergebnis if e["status"] != "nicht pruefbar"]
    bericht = {
        "gold_effekte": len(ergebnis),
        "rohwert_pruefbar": len(pruefbar),
        "rohwert_gelesen": len(gelesen),
        "arme_nicht_pruefbar": len(ergebnis) - len(pruefbar),
        "toleranz_relativ": TOLERANZ,
        "einzelpruefung": ergebnis,
    }
    (DATEN / "pipeline_rohwert_abgleich_phase5.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=2), encoding="utf-8")

    z = ["# Phase 5: Rohwertabgleich der Pipeline-Zeilen", "",
         "Gepaart wird ueber den **gedruckten Rohwert** (0,5 % relativ), nicht "
         "ueber die Naehe zweier g-Werte. Armwerte sind mit dem Zeilenschema "
         "der Pipeline nicht vergleichbar und zaehlen nicht als Treffer.", "",
         "| Kennzahl | Wert |", "|---|---:|",
         "| Goldeffekte | %d |" % len(ergebnis),
         "| ueber Rohwert pruefbar | %d |" % len(pruefbar),
         "| davon Rohwert gelesen | **%d** |" % len(gelesen),
         "| nur als Armwerte berichtet (nicht pruefbar) | %d |"
         % (len(ergebnis) - len(pruefbar)), "",
         "## Einzelpruefung", "",
         "| Effekt | Art | Gold-Rohwert | Status | Pipeline-Wert |",
         "|---|---|---:|---|---:|"]
    for e in ergebnis:
        wert = "-" if e["gold_rohwert"] is None else "%.4f" % e["gold_rohwert"]
        if e["treffer"]:
            pip = ", ".join("%.4f" % t["effect"] for t in e["treffer"])
        else:
            pip = "-"
        z.append("| %s/%s | %s | %s | %s | %s |"
                 % (e["studie"], e["report"], e["art"], wert, e["status"], pip))
    z += ["", "## Grenze", "",
          "Ein gelesener Rohwert ist noch kein reproduzierter Effekt: die "
          "Konversion braucht die richtige Skala und Fallzahl. Er belegt nur, "
          "dass die Zahl im Output steht - die Voraussetzung dafuer.", "",
          "Erzeugt von `scripts/phase5_rohwert_abgleich.py`, offline."]
    (BASE / "phase5_rohwert_report.md").write_text("\n".join(z) + "\n", encoding="utf-8")

    print("Gold-Effekte: %d | pruefbar: %d | Rohwert gelesen: %d"
          % (len(ergebnis), len(pruefbar), len(gelesen)))
    for e in ergebnis:
        if e["status"] == "Rohwert gelesen":
            print("  gelesen:", e["studie"], e["report"], e["gold_rohwert"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
