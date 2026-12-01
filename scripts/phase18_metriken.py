#!/usr/bin/env python3
"""Phase 18: Auswertung des Vergleichs — mit dem Scorer aus Phase 16.

Ein Scorer, nicht zwei: `bewerte` und `naehe` kommen aus
`phase16_scorer.py`. Regeln wie dort: strukturfremde Felder sind FP,
jede zusätzliche Zeile eines doppelt gelieferten Feldes ist FP,
`UNSCORABLE` zählt nicht als TP/FP/FN.
"""

from __future__ import annotations

import csv
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from phase16_scorer import bewerte  # noqa: E402
from phase17_evidenzschema import PFLICHT  # noqa: E402  (eine Quelle fuer Pflichtfelder)

ZIEL = ROOT / "data" / "meta_nachbau" / "phase18_schemavergleich"
DATEN = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431" / "daten"
REF = ROOT / "data" / "meta_nachbau" / "phase14_referenzvalidierung"

FELDTYP = {"M_treatment": "mean", "M_control": "mean", "SD_treatment": "sd",
           "SD_control": "sd", "n_treatment": "n", "n_control": "n",
           "M_diff": "md", "SE_diff": "se", "odds_ratio": "or",
           "CI_lower_or": "or", "CI_upper_or": "or", "F_value": "f", "df": "df"}
NICHT_LAUFFAEHIG = ["S003/R001", "S003/R002", "S005/R001",
                    "S006/R001", "S006/R002", "S007/R001", "S007/R002"]


def gold() -> dict:
    out = {}
    with (DATEN / "effects_raw.csv").open(encoding="utf-8", newline="") as f:
        for z in csv.DictReader(f, delimiter=";"):
            if not z.get("Study_ID"):
                continue
            ident = f"{z['Study_ID']}/{z['Report_ID']}"
            werte = {}
            for feld in FELDTYP:
                roh = (z.get(feld) or "").strip().replace(",", ".")
                if roh:
                    werte[feld] = float(roh)
            out[ident] = werte
    return out


def gold_struktur() -> dict:
    s = json.loads((REF / "referenz_schema_v1.json").read_text(encoding="utf-8"))
    return {e["id"]: e["calculation_method"] for e in s["effekte"]}


def gold_g(ident: str) -> float | None:
    v3 = json.loads((REF / "referenz_v3.json").read_text(encoding="utf-8"))
    for k in v3.get("korrigiert", []):
        if k["id"] == ident:
            return k.get("gold_g_neu")
    r = json.loads((DATEN / "effect_size_reconstruction.json").read_text(encoding="utf-8"))
    return next((e["hedge_g"] for e in r["effekte"]
                 if f"{e['Study_ID']}/{e['Report_ID']}" == ident), None)


def zahl(wert) -> float | None:
    """`1,290` ist 1290 (Tausendertrenner), `0,014` ist 0,014 (Dezimalkomma).
    Tausendertrenner nur bei fuehrender Ziffer ungleich 0 und Ergebnis >= 1000."""
    s = str(wert).replace("%", "").strip()
    m = re.fullmatch(r"(-?)(\d{1,3}(?:,\d{3})+)", s)
    if m and m.group(2).split(",")[0] != "0" and len(m.group(2).replace(",", "")) > 3:
        s = m.group(1) + m.group(2).replace(",", "")
    else:
        s = s.replace(",", ".")
    try:
        return float(s)
    except Exception:
        return None


def vergleiche(wert, soll) -> str:
    """Einheitenbewusst: Prozent gegen Anteil ist kein Fehler, sondern eine
    Umrechnung. Reihenfolge: roh, /100, *100. Ohne Treffer: FP."""
    if wert is None or soll is None:
        return "FN"
    for kandidat in (wert, wert / 100, wert * 100):
        if bewerte("A", "mean", kandidat, soll, True) == "TP":
            return "TP"
    return "FP"


def retten(antwort: str, bereits: list[dict]) -> list[dict]:
    """Objekte aus einer degenerierten Zeile bergen (`{...},{...}`).
    Sie gelten als geliefert, aber als unparsebar - nicht als Auslassung."""
    bekannt = {(z.get("feld"), str(z.get("wert"))) for z in bereits if z.get("feld")}
    gerettet = []
    # Paare direkt aus dem Rohtext: das Modell trennt Objekte auch mit `},"id"`
    for feld, wert in re.findall(
            r'"feld"\s*:\s*"([^"]+)"[^{}]*?"wert"\s*:\s*"([^"]*)"', antwort):
        if (feld, wert) in bekannt:
            continue
        bekannt.add((feld, wert))
        gerettet.append({"feld": feld, "wert": wert})
    return gerettet


def hedges(m1, sd1, n1, m2, sd2, n2):
    if not all(v and v > 0 for v in (sd1, sd2, n1, n2)):
        return None
    sp = math.sqrt(((n1 - 1) * sd1 ** 2 + (n2 - 1) * sd2 ** 2) / (n1 + n2 - 2))
    return (m1 - m2) / sp * (1 - 3 / (4 * (n1 + n2) - 9))


def zeilen_je_feld(zeilen: list[dict]) -> tuple[str | None, dict[str, list[dict]], int]:
    """Behält jede Zeile. Gibt Struktur, Feld -> Zeilenliste, Duplikatzahl."""
    struktur, felder, doppelt = None, {}, 0
    for z in zeilen:
        if "struktur" in z:
            struktur = z["struktur"]
            continue
        feld = z.get("feld")
        if not feld:
            continue
        if feld in felder:
            doppelt += 1
        felder.setdefault(feld, []).append(z)
    return struktur, felder, doppelt


def gold_status() -> set[str]:
    """Welche Goldstatus kommen bei den lauffaehigen Effekten vor?"""
    s = json.loads((ZIEL / "schema.json").read_text(encoding="utf-8")) \
        if (ZIEL / "schema.json").exists() else None
    quelle = s or json.loads((ROOT / "data/meta_nachbau/phase17_evidenzschema/schema.json")
                             .read_text(encoding="utf-8"))
    werte = set()
    for e in quelle["effekte"]:
        if e["id"] in NICHT_LAUFFAEHIG:
            continue
        werte |= set(e["status_zaehlung"].keys())
    return werte


def auswerten(erg: list[dict], g: dict, gs: dict) -> dict:
    details = []
    tp = fp = fn = 0
    doppelt = 0
    fremd = 0
    still = 0
    geliefert_pflicht = 0
    alle_zeilen = 0
    schema_ok = schema_n = 0
    parse_ok = 0
    status_verteilung: dict[str, int] = {}
    status_hit = status_n = 0
    b_tp = b_fn = b_uns = 0

    unparsebar = 0
    for eintrag in erg:
        ident = eintrag["id"]
        if eintrag["zeilen"]:
            parse_ok += 1
        gerettet = retten(eintrag.get("antwort") or "", eintrag["zeilen"])
        unparsebar += len(gerettet)
        struktur, felder, d = zeilen_je_feld(eintrag["zeilen"] + gerettet)
        doppelt += d
        alle_zeilen += sum(len(v) for v in felder.values())
        soll_struktur = gs.get(ident)
        pflicht = PFLICHT.get(soll_struktur, [])
        soll = g.get(ident, {})

        if struktur is not None and soll_struktur:
            schema_n += 1
            schema_ok += struktur == soll_struktur

        for feld in pflicht:
            zeilen = felder.get(feld)
            if not zeilen:
                still += 1
                fn += 1
                details.append({"id": ident, "feld": feld, "zustand": "FN",
                                "grund": "stillschweigend ausgelassen"})
                continue
            geliefert_pflicht += 1
            for i, z in enumerate(zeilen):
                st = (z.get("status") or "present").lower()
                status_verteilung[st] = status_verteilung.get(st, 0) + 1
                # Goldstatus fuer die lauffaehigen Effekte ist durchgehend `present`
                status_n += 1
                status_hit += st == "present"
                wert = zahl(z.get("wert"))
                if i > 0:                       # Duplikat: jede weitere Zeile FP
                    fp += 1
                    details.append({"id": ident, "feld": feld, "zustand": "FP",
                                    "grund": "doppelte Extraktion", "wert": z.get("wert")})
                    continue
                if st in ("not_applicable", "unverified", "unresolved"):
                    continue                    # Aussage, keine Lücke
                if st == "missing":
                    fn += 1
                    continue
                if wert is None:
                    # geliefert, aber nicht als Zahl lesbar (z. B. "3.47 (0.66)")
                    unparsebar += 1
                    details.append({"id": ident, "feld": feld, "zustand": "UNPARSEBAR",
                                    "ist": z.get("wert")})
                    continue
                zustand = vergleiche(wert, soll.get(feld))
                if zustand == "TP":
                    tp += 1
                elif zustand == "FP":
                    fp += 1
                else:
                    fn += 1
                details.append({"id": ident, "feld": feld, "ist": z.get("wert"),
                                "soll": soll.get(feld), "zustand": zustand})

        for feld, zeilen in felder.items():
            if feld in pflicht:
                continue
            for z in zeilen:
                fremd += 1
                fp += 1
                details.append({"id": ident, "feld": feld, "zustand": "FP",
                                "grund": "Feld nicht in der Goldstruktur",
                                "wert": z.get("wert")})

        if soll_struktur == "mean_sd":
            need = ["M_treatment", "SD_treatment", "n_treatment",
                    "M_control", "SD_control", "n_control"]
            if all(k in felder and zahl(felder[k][0].get("wert")) is not None for k in need):
                b = hedges(*[zahl(felder[k][0]["wert"]) for k in need])
                gg = gold_g(ident)
                if b is None or gg is None:
                    b_uns += 1
                elif bewerte("B", "g", b, gg, True) == "TP":
                    b_tp += 1
                else:
                    b_fn += 1
            else:
                b_uns += 1
        else:
            b_uns += 1

    p = tp / (tp + fp) if (tp + fp) else None
    r = tp / (tp + fn) if (tp + fn) else None
    return {"TP": tp, "FP": fp, "FN": fn,
            "precision": p, "recall": r,
            "f1": (2 * p * r / (p + r)) if p and r else None,
            "pflichtfeld_recall": (geliefert_pflicht /
                                   (geliefert_pflicht + still)) if (geliefert_pflicht + still) else None,
            "schema_accuracy": (schema_ok / schema_n) if schema_n else None,
            "status_accuracy": (status_hit / status_n) if status_n else None,
            "status_accuracy_n": status_n,
            # degeneriert, wenn kein Goldfeld einen anderen Status als `present` hat
            "status_degeneriert": gold_status() == {"present"},
            "gold_status_werte": sorted(gold_status()),
            "geliefert_unparsebar": unparsebar,
            "stillschweigend_ausgelassen": still,
            "gelieferte_pflichtfelder": geliefert_pflicht,
            "strukturfremde_zeilen": fremd,
            "doppelte_zeilen": doppelt,
            "feldzeilen_gesamt": alle_zeilen,
            "parse_rate": (parse_ok / len(erg)) if erg else None,
            "status_verteilung": status_verteilung,
            "ebene_b": {"TP": b_tp, "FN": b_fn, "UNSCORABLE": b_uns},
            "details": details}


def main() -> int:
    lauf = json.loads((ZIEL / "lauf.json").read_text(encoding="utf-8"))
    nach = ZIEL / "lauf_S004.json"
    if nach.exists():
        ersetzt = {e["id"] for e in json.loads(nach.read_text(encoding="utf-8"))}
        neu = json.loads(nach.read_text(encoding="utf-8"))
        lauf = [e for e in lauf if e["id"] not in ersetzt] + neu
    g, gs = gold(), gold_struktur()
    ergebnis = {}
    for konfig in ("alt", "neu"):
        teil = sorted([e for e in lauf if e["konfiguration"] == konfig],
                      key=lambda x: x["id"])
        ergebnis[konfig] = auswerten(teil, g, gs)
        k = ergebnis[konfig]
        print(f"\n=== {konfig} ({len(teil)} Effekte) ===")
        print(f"  TP {k['TP']} FP {k['FP']} FN {k['FN']} | P {k['precision']} R {k['recall']}")
        print(f"  Pflichtfeld-Recall {k['pflichtfeld_recall']}  Schema-Accuracy {k['schema_accuracy']}")
        print(f"  still {k['stillschweigend_ausgelassen']} | fremd {k['strukturfremde_zeilen']} "
              f"| doppelt {k['doppelte_zeilen']} | Feldzeilen {k['feldzeilen_gesamt']}")
        print(f"  Status {k['status_verteilung']}  Parse {k['parse_rate']}  B {k['ebene_b']}")
        for d in k["details"]:
            if d["zustand"] == "TP":
                print("    TP", d["id"], d["feld"], d.get("ist"))

    tokens = sum((e.get("usage") or {}).get("total_tokens", 0) or 0 for e in lauf)
    ergebnis["tokens_gesamt"] = tokens
    ergebnis["nicht_lauffaehig_UNSCORABLE"] = NICHT_LAUFFAEHIG
    (ZIEL / "auswertung.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nTokens gesamt: {tokens}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
