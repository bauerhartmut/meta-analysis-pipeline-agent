#!/usr/bin/env python3
"""Phase 2B: Schema, Lesefehler oder Extraktion? Kausalzuordnung je Gold-Effekt.

Der Abgleich in `phase2b_2512_pipeline_abgleich.py` paart Pipeline-Zeile und
Gold-Effekt ueber die Wertnaehe. Das erzeugt Zufallstreffer: S002/R001 "traf"
eine Zeile mit 0.018, obwohl der Effekt 0.014 ist und die Zeile zu einem
anderen Outcome gehoert. Diese Diagnose paart stattdessen ueber die ROHWERTE
aus effects_raw.csv (M_diff, M_t-M_c, OR) mit enger Toleranz und meldet fuer
jede Paarung drei Rechnungen:

    g_schema  = Konversion der Pipeline (n1 = n2 = n/2)
    g_arme    = dieselbe Zeile mit den berichteten Armgroessen
    g_gold    = Goldwert des Datensatzes

Klassen:
  * keine Zeile mit passendem Rohwert    -> Extraktion (Text/Dokument)
  * Lesefehler (Zeile weicht ab)         -> Lesen (Ziffer verloren, Skala)
  * Zeile ohne Praezision                -> Schema (keine SE/KI)
  * Schema (Armgroessen)                 -> mit Armen rekonstruiert
  * Zeile vorhanden, Konversion passt nicht -> Zuordnung/Konversion

Read-only, kein Modellaufruf. Aufruf:
    .venv/bin/python.exe scripts/phase2b_2512_schema_diagnose.py
"""

from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

from phase2b_2512_pipeline_abgleich import zu_g  # noqa: E402

BASE = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431"
DATEN = BASE / "daten"
ZIEL = DATEN / "schema_diagnose.json"

FELDER = ("n_total", "n_treatment", "n_control", "M_treatment", "M_control",
          "SD_treatment", "SD_control", "t_value", "df", "odds_ratio",
          "CI_lower_or", "CI_upper_or", "cohens_d", "hedges_g", "M_diff",
          "SE_diff")

# Streng: 0,5 % relativ, mindestens 0,0005 absolut. Der alte Abgleich nahm
# 0,01 absolut - auf der Skala von S002 (Effekte um 0,01) ist das ein
# Freibrief fuer Nachbarzeilen.
TOL_REL = 0.005
TOL_ABS = 0.0001
# Ab hier gilt eine Zeile als "gemeint, aber falsch gelesen".
LESE_REL = 0.05

# Faelle, deren Ursache nicht in den Daten dieses Skripts steht.
# S001: `pipeline_lauf_neu.log` Zeile 20-23 - drei JSON-Parseversuche
# fehlgeschlagen ("Failed to parse LLM JSON after 3 attempts"), Antwort am
# Token-Limit (max_tokens 4096) abgeschnitten; die Reparatur fuer abgeschnittene
# Antworten griff nicht.
HINWEISE = {("S001", "R001"): "keine Zeile (Antwort am Token-Limit abgeschnitten)"}


def zahl(wert):
    try:
        return float(str(wert).replace(",", ".").strip())
    except (TypeError, ValueError):
        return None


def nahe(a, b) -> bool:
    if a is None or b is None:
        return False
    return abs(a - b) <= max(TOL_ABS, TOL_REL * abs(b))


def varianten(t: float, typ: str) -> list[tuple[float, str]]:
    """Lesarten, die eine Zeile zu diesem Rohwert machen koennen.

    Die OR-Variante ist an S003 belegt: das Papier schreibt "the odds ... is
    +81.2%", also OR 1.812; die Zeile liest 0.812, also den Prozentwert als
    Proportion. Dasselbe bei +21.9 % (OR 1.219) und der Zeile 0.219.
    """
    aus = [(t, "1:1")]
    if typ in ("or", "odds_ratio", "oddsratio"):
        aus.append((t - 1.0, "OR aus Prozent: (OR-1) gelesen"))
    aus += [(t * 10, "x10"), (t / 10, "/10"), (t * 100, "x100"),
            (t / 100, "/100"), (t + 1.0, "+1")]
    return aus


def rohwerte() -> dict:
    with (DATEN / "effects_raw.csv").open(encoding="utf-8", newline="") as handle:
        return {(r["Study_ID"], r["Report_ID"]): r
                for r in csv.DictReader(handle, delimiter=";")}


def zielwerte(raw: dict) -> list[float]:
    aus = []
    m_diff = zahl(raw.get("M_diff"))
    if m_diff is not None:
        aus.append(m_diff)
    m_t, m_c = zahl(raw.get("M_treatment")), zahl(raw.get("M_control"))
    if m_t is not None and m_c is not None:
        aus.append(m_t - m_c)
    or_wert = zahl(raw.get("odds_ratio"))
    if or_wert is not None:
        aus.append(or_wert)
    return aus


def g_mit_armen(zeile: dict, n_t: int, n_c: int) -> float | None:
    eff, se = zahl(zeile.get("effect")), zahl(zeile.get("se"))
    if eff is None or se in (None, 0) or not n_t or not n_c:
        return None
    typ = str(zeile.get("effect_type") or "").lower()
    if typ in ("mean_diff", "md", "mean_difference", "diff", ""):
        t = eff / se
        d = t * math.sqrt(1.0 / n_t + 1.0 / n_c)
        df = n_t + n_c - 2
        return (1.0 - 3.0 / (4.0 * df - 1.0)) * d if df > 1 else d
    return None


def main() -> int:
    gold = json.loads((DATEN / "effect_size_reconstruction.json").read_text(encoding="utf-8"))
    lauf = json.loads((DATEN / "pipeline_extraktion.json").read_text(encoding="utf-8"))
    roh = rohwerte()
    zeilen = {d["id"]: d["zeilen"] for d in lauf["dokumente"]}
    fehlschlaege = {d["id"]: str(d.get("fehlschlag") or "")
                    for d in lauf["dokumente"]}

    ergebnis = []
    for e in gold["effekte"]:
        sid, rid = e["Study_ID"], e["Report_ID"]
        g_gold = float(e["hedge_g"])
        n_t, n_c = int(e["n_treatment"]), int(e["n_control"])
        raw = roh.get((sid, rid), {})
        ziel = zielwerte(raw)
        schwelle = max(0.001, 0.01 * abs(g_gold))

        genau, lesefehler, ohne_praezision = [], [], []
        for z in zeilen.get(sid, []):
            eff = zahl(z.get("effect"))
            if eff is None:
                continue
            typ = str(z.get("effect_type") or "").lower()
            strikt = [t for t in ziel if nahe(eff, t)]
            lesart, rohwert = "", None
            if strikt:
                lesart, rohwert = "1:1", strikt[0]
            else:
                for t in ziel:
                    for v, lab in varianten(t, typ):
                        if lab != "1:1" and nahe(eff, v):
                            lesart, rohwert = lab, v
                            break
                    if lesart:
                        break
            if not lesart:
                # Gemeint, aber falsch gelesen: bis 5 % neben dem Rohwert.
                for t in ziel:
                    if t:
                        rel = abs(eff - t) / abs(t)
                        if rel <= LESE_REL:
                            lesart = "%.1f %% neben dem Rohwert" % (100.0 * rel)
                            rohwert = t
                            break
            if not lesart:
                continue
            g_schema = (zu_g(z) or {}).get("g")
            g_arme = g_mit_armen(z, n_t, n_c)
            eintrag = {
                "effect": eff, "effect_type": z.get("effect_type"),
                "se": zahl(z.get("se")), "n": z.get("n"),
                "outcome": z.get("outcome"), "variante": lesart,
                "rohwert": rohwert, "g_schema": g_schema, "g_arme": g_arme,
                "delta_schema": (abs(g_schema - g_gold)
                                 if g_schema is not None else None),
                "delta_arme": (abs(g_arme - g_gold) if g_arme is not None else None),
                "schema_ok": (g_schema is not None and abs(g_schema - g_gold) <= schwelle),
                "arme_ok": (g_arme is not None and abs(g_arme - g_gold) <= schwelle),
                "zitat": str(z.get("quote") or "")[:160],
            }
            if lesart == "1:1":
                genau.append(eintrag)
            else:
                lesefehler.append(eintrag)
            if eintrag["se"] is None and g_schema is None:
                ohne_praezision.append(eintrag)

        # Drei getrennte Kennzahlen je Effekt: gefunden, gerechnet, getroffen.
        # Der beste Kandidat ist der mit der kleinsten Abweichung - gewaehlt
        # nur unter Zeilen, die den Rohwert bereits tragen (kein Vergleich
        # ueber Effekte hinweg).
        beste = None
        for k in genau + lesefehler:
            for g, d in ((k["g_arme"], k["delta_arme"]),
                         (k["g_schema"], k["delta_schema"])):
                if g is not None and d is not None and (beste is None or d < beste[1]):
                    beste = (g, d)

        if sid not in zeilen:
            art = "Studie nicht im Lauf (keine freie Kopie)"
        elif (sid, rid) in HINWEISE and not (genau or lesefehler):
            # Belegt im Lauf-Log: drei JSON-Parseversuche am Token-Limit.
            art = HINWEISE[(sid, rid)]
        elif fehlschlaege.get(sid) and not (genau or lesefehler):
            # Der Lauf hat den Modellaufruf als Fehlschlag markiert - das ist
            # kein "nichts gefunden", sondern ein Abbruch mit Ursache.
            art = "keine Zeile (JSON-Fehlschlag: %s)" % fehlschlaege[sid]
        elif any(k["arme_ok"] for k in genau):
            art = "Schema (Armgroessen) - mit Armen rekonstruiert"
        elif any(k["schema_ok"] for k in lesefehler):
            art = "Skala normalisiert - rekonstruiert"
        elif any(k["schema_ok"] for k in genau):
            art = "rekonstruiert"
        elif genau:
            art = "Zeile mit richtigem Rohwert, aber Wert passt nicht"
        elif lesefehler:
            lesarten = {k["variante"] for k in lesefehler}
            if any(l.startswith("OR aus Prozent") for l in lesarten):
                art = "Skala: OR aus Prozentangabe ((OR-1) gelesen)"
            else:
                art = "Lesefehler (Zeile weicht vom Rohwert ab)"
        elif zeilen.get(sid):
            art = "keine Zeile mit passendem Rohwert"
        else:
            # Dokument lag vor, das Modell las aber keine Effekte.
            art = "keine Zeile (0 Zeilen trotz Text)"
        ergebnis.append({
            "studie": sid, "report": rid, "g_gold": g_gold,
            "schwelle_1pct": schwelle, "n_treatment": n_t, "n_control": n_c,
            "rohwerte": {k: raw.get(k) for k in FELDER},
            "zielwerte": ziel, "art": art,
            "kandidaten_genau": genau, "kandidaten_lesefehler": lesefehler,
            "zeilen_der_studie": len(zeilen.get(sid, [])),
            "ohne_praezision": len(ohne_praezision),
            "extrahiert": bool(genau or lesefehler),
            "g_rekonstruiert": beste[0] if beste else None,
            "rekonstruiert": beste is not None,
            "stimmt": bool(beste is not None and beste[1] <= schwelle),
        })

    zaehlung: dict[str, int] = {}
    for e in ergebnis:
        zaehlung[e["art"]] = zaehlung.get(e["art"], 0) + 1
    bericht = {"gold_effekte": len(ergebnis), "toleranz": {
        "rel": TOL_REL, "abs": TOL_ABS, "lesefehler_rel": LESE_REL},
        "klassen": zaehlung, "effekte": ergebnis}
    ZIEL.write_text(json.dumps(bericht, ensure_ascii=False, indent=2), encoding="utf-8")

    print("%-6s %-5s %9s %-46s %-9s %-9s" % ("Studie", "Rep", "g Gold",
                                             "Befund", "g Schema", "g Arme"))
    for e in ergebnis:
        k = (e["kandidaten_genau"] or e["kandidaten_lesefehler"] or [{}])[0]
        print("%-6s %-5s %9.4f %-46s %-9s %-9s" % (
            e["studie"], e["report"], e["g_gold"], e["art"][:46],
            "-" if k.get("g_schema") is None else "%.4f" % k["g_schema"],
            "-" if k.get("g_arme") is None else "%.4f" % k["g_arme"]))
    print("\nKlassen:")
    for art, n in sorted(zaehlung.items(), key=lambda x: -x[1]):
        print("  %2d  %s" % (n, art))
    print("\ngeschrieben:", ZIEL)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
