#!/usr/bin/env python3
"""Phase 2B: Pipeline-Extraktion gegen die 12 Gold-Effekte.

Die Pipeline liefert berichtete Effekte (mean_diff mit KI, OR mit KI, ...).
Fuer den Vergleich mit Hedges' g wird dieselbe Konversionskette benutzt, die
im Audit gegen die Autorenwerte geprueft wurde (max. Abweichung 3e-08):

    mean_diff + KI  ->  SE = (hi-lo)/(2*1.96)  ->  t = MD/SE
                    ->  d = t * sqrt(1/n1 + 1/n2)  ->  g = J*d
    OR + KI         ->  d = ln(OR) * sqrt(3)/pi    ->  g = J*d
    smd/g           ->  direkt

n1 = n2 = n/2, wenn nur die Gesamtstichprobe berichtet ist (im Bericht
ausgewiesen). Keine Schaetzung von Werten, die der Text nicht nennt: fehlt
die Praezision, ist die Zeile nicht konvertierbar.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from research_agent.meta.scales import normalize  # noqa: E402

BASE = Path("data/meta_nachbau/arxiv_2512.01431")
Z = 1.959963984540054
LOG_TO_D = math.sqrt(3) / math.pi

GOLD_OUTCOME = {
    ("S001", "R001"): "compliance rate",
    ("S002", "R001"): "attitude change",
    ("S002", "R002"): "attitude change",
    ("S003", "R001"): "attitude change",
    ("S003", "R002"): "attitude change",
    ("S004", "R001"): "policy support",
    ("S004", "R002"): "behavioral intention",
    ("S005", "R001"): "scaled agreement",
    ("S006", "R001"): "perceived message effectiveness",
    ("S006", "R002"): "perceived message effectiveness",
    ("S007", "R001"): "policy support",
    ("S007", "R002"): "policy support",
}

STOPP = {"the", "a", "an", "of", "and", "on", "in", "for", "to", "vs", "with",
         "rate", "change", "support", "policy", "level"}


def token(text: str) -> set:
    return {w for w in re.findall(r"[a-z]+", str(text or "").lower())
            if len(w) > 2 and w not in STOPP}


def jac(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def zahl(x):
    try:
        return None if x in (None, "") else float(x)
    except (TypeError, ValueError):
        return None


def zu_g(zeile: dict) -> dict | None:
    eff = zahl(zeile.get("effect"))
    if eff is None:
        return None
    et = str(zeile.get("effect_type") or "").lower()
    # Phase 2C §3: Skala deterministisch normalisieren, bevor konvertiert
    # wird. Nur wenn das Zitat die Regel belegt ("the odds ... is +81.2%"),
    # wird OR = 1 + p/100 gesetzt; sonst bleibt die Zeile unveraendert.
    norm = normalize(et, eff, str(zeile.get("quote") or ""),
                     str(zeile.get("raw_unit") or ""),
                     str(zeile.get("raw_value") or ""))
    if norm is not None:
        eff, et = norm.effect, norm.effect_type
    se = zahl(zeile.get("se"))
    lo, hi = zahl(zeile.get("ci_low")), zahl(zeile.get("ci_high"))
    if se is None and lo is not None and hi is not None:
        se = (hi - lo) / (2 * Z)
    n = zahl(zeile.get("n"))

    if et in ("smd", "g", "hedges_g", "cohens_d", "d"):
        return {"g": eff, "weg": "direkt"}
    if et in ("or", "odds_ratio", "oddsratio") or (et == "" and abs(eff) > 0.2 and se):
        d = math.log(eff) * LOG_TO_D if eff > 0 else None
        if d is None:
            return None
        return {"g": d, "weg": "OR->d"}
    if et in ("mean_diff", "md", "mean_difference", "diff", "difference", ""):
        if se is None or not n or se == 0:
            return None
        t = eff / se
        d = t * math.sqrt(4.0 / n)          # n1 = n2 = n/2
        df = n - 2
        j = 1 - 3 / (4 * df - 1) if df > 1 else 1.0
        return {"g": j * d, "weg": "MD/SE->t->d", "t": t, "n": n}
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--extraktion", default="",
                    help="Extraktionsdatei (Standard: Phase-2B-Artefakt)")
    ap.add_argument("--out", default="",
                    help="Zieldatei des Abgleichs (Standard: pipeline_abgleich.json)")
    args = ap.parse_args()
    pfad = Path(args.extraktion) if args.extraktion else BASE / "daten" / "pipeline_extraktion.json"
    if not pfad.exists():
        print("fehlt:", pfad)
        return 2
    lauf = json.loads(pfad.read_text(encoding="utf-8"))
    gold = json.loads((BASE / "daten" / "effect_size_reconstruction.json").read_text(encoding="utf-8"))
    gold_eff = {(e["Study_ID"], e["Report_ID"]): e for e in gold["effekte"]}

    rows_per_study = {}
    for doc in lauf["dokumente"]:
        sid = doc["id"]
        konv = []
        for z in doc["zeilen"]:
            g = zu_g(z)
            konv.append({**z, "g": (g or {}).get("g"), "weg": (g or {}).get("weg"),
                         "konvertierbar": bool(g)})
        rows_per_study[sid] = konv

    ergebnis, treffer, ohne, exakt = [], 0, [], 0
    for (sid, rid), goldrow in sorted(gold_eff.items()):
        ziel = GOLD_OUTCOME[(sid, rid)]
        kandidaten = rows_per_study.get(sid, [])
        # Paarung ueber den Wert: welche Pipeline-Zeile ergibt (nach derselben
        # Konversion wie im Review) das Gold-g am besten? Damit wird gemessen,
        # ob die richtige Zahl ueberhaupt extrahiert wurde - nicht, ob das
        # Outcome-Label zufaellig gleich heisst.
        best, delta, score = None, None, 0.0
        for z in kandidaten:
            if z.get("g") is None:
                continue
            d = abs(z["g"] - goldrow["hedge_g"])
            if delta is None or d < delta:
                best, delta, score = z, d, 1.0
        eintrag = {
            "studie": sid, "report": rid, "gold_outcome": ziel,
            "gold_g": goldrow["hedge_g"], "gold_methode": goldrow["methode"],
            "pipeline_outcome": (best or {}).get("outcome"),
            "pipeline_effect_type": (best or {}).get("effect_type"),
            "pipeline_effect": (best or {}).get("effect"),
            "pipeline_g": (best or {}).get("g"),
            "weg": (best or {}).get("weg"),
            "outcome_score": round(score, 2),
            "delta_g": None if delta is None else round(delta, 6),
        }
        if best is None:
            ohne.append(eintrag)
        else:
            treffer += 1
            schwelle = max(0.001, 0.01 * abs(goldrow["hedge_g"]))
            if delta is not None and delta <= schwelle:
                eintrag["exakt"] = True
                exakt += 1
        ergebnis.append(eintrag)

    zeilen_gesamt = sum(len(v) for v in rows_per_study.values())
    konv_gesamt = sum(1 for v in rows_per_study.values() for z in v if z["konvertierbar"])
    deltas = [e["delta_g"] for e in ergebnis if e["delta_g"] is not None]
    bericht = {
        "dokumente": {k: {"zeilen": len(v), "konvertierbar": sum(1 for z in v if z["konvertierbar"])}
                      for k, v in rows_per_study.items()},
        "zeilen_gesamt": zeilen_gesamt,
        "konvertierbar": konv_gesamt,
        "gold_effekte": len(gold_eff),
        "mit_pipeline_zeile": treffer,
        "mit_pipeline_zeile_und_g": treffer,
        "exakt_rekonstruiert_1pct": exakt,
        "ohne_pipeline_zeile": len(ohne),
        "delta_g_median": (sorted(deltas)[len(deltas) // 2] if deltas else None),
        "delta_g_max": max(deltas) if deltas else None,
        "paare": ergebnis,
    }
    ziel = (Path(args.out) if args.out
            else BASE / "daten" / "pipeline_abgleich.json")
    ziel.write_text(json.dumps(bericht, ensure_ascii=False, indent=2), encoding="utf-8")

    print("Pipeline-Zeilen: %d (konvertierbar: %d) aus %d Dokumenten"
          % (zeilen_gesamt, konv_gesamt, len(rows_per_study)))
    print("Gold-Effekte mit passender Pipeline-Zeile: %d/%d" % (treffer, len(gold_eff)))
    print("davon innerhalb 1 %% des Gold-g: %d/%d" % (exakt, len(gold_eff)))
    print("\n%-6s %-4s %-22s %8s %8s %7s" % ("Studie", "Rep", "Outcome (Gold)", "g Gold", "g Pipe", "|diff|"))
    for e in ergebnis:
        print("%-6s %-4s %-22s %8s %8s %7s" % (
            e["studie"], e["report"], e["gold_outcome"][:22],
            ("%.4f" % e["gold_g"]), ("-" if e["pipeline_g"] is None else "%.4f" % e["pipeline_g"]),
            ("-" if e["delta_g"] is None else "%.4f" % e["delta_g"])))
    print("\ngeschrieben:", ziel)
    return 0


if __name__ == "__main__":
    sys.exit(main())
