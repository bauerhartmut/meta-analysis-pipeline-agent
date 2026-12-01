#!/usr/bin/env python3
"""Phase 18: Auswertung des Vorher-nachher-Vergleichs.

Metriken wie in der Praeregistrierung festgelegt. `not_applicable`,
`unverified` und `unresolved` zaehlen als geliefert, nie als FN oder FP.
"""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ZIEL = ROOT / "data" / "meta_nachbau" / "phase18_schemavergleich"
DATEN = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431" / "daten"
REF = ROOT / "data" / "meta_nachbau" / "phase14_referenzvalidierung"
TOL = 0.005

PFLICHT = {
    "mean_sd": ["M_treatment", "SD_treatment", "M_control", "SD_control",
                "n_treatment", "n_control"],
    "md_se": ["M_diff", "SE_diff"],
    "or": ["odds_ratio", "CI_lower_or", "CI_upper_or"],
    "f": ["F_value", "df"],
}
FELDTYP = {"M_treatment": "mean", "M_control": "mean", "SD_treatment": "sd",
           "SD_control": "sd", "n_treatment": "n", "n_control": "n",
           "M_diff": "md", "SE_diff": "se", "odds_ratio": "or",
           "CI_lower_or": "or", "CI_upper_or": "or", "F_value": "f", "df": "df"}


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


def parse(zeilen: list[dict]) -> dict:
    struktur = None
    felder = {}
    doppelt = {}
    for z in zeilen:
        if "struktur" in z:
            struktur = z["struktur"]
            continue
        feld = z.get("feld")
        if not feld:
            continue
        wert = z.get("wert")
        try:
            zahl = float(str(wert).replace(",", ".").replace("%", "").strip())
        except Exception:
            zahl = None
        if feld in felder:
            doppelt[feld] = doppelt.get(feld, 1) + 1
        felder[feld] = {"wert": zahl, "roh": wert, "einheit": z.get("einheit"),
                        "status": (z.get("status") or "present").lower(),
                        "zitat": z.get("zitat")}
    return {"struktur": struktur, "felder": felder, "doppelt": doppelt}


def naehe(ist, soll) -> bool:
    if ist is None or soll is None:
        return False
    typ = "n"
    if soll == 0:
        return abs(ist) <= 1e-9
    return abs(ist - soll) / abs(soll) <= TOL


def hedges(m1, sd1, n1, m2, sd2, n2):
    if not all(v and v > 0 for v in (sd1, sd2, n1, n2)):
        return None
    sp = math.sqrt(((n1 - 1) * sd1 ** 2 + (n2 - 1) * sd2 ** 2) / (n1 + n2 - 2))
    d = (m1 - m2) / sp
    j = 1 - 3 / (4 * (n1 + n2) - 9)
    return d * j


def kennzahlen(erg: dict, g: dict, gs: dict) -> dict:
    details = []
    tp = fp = fn = uns = 0
    status_treffer = status_gesamt = 0
    still = 0
    geliefert = 0
    alle_geliefert = 0
    schema_treffer = schema_gesamt = 0
    b_tp = b_fn = b_uns = 0
    duplicates = 0
    parse_ok = 0

    for eintrag in erg:
        if eintrag["zeilen"]:
            parse_ok += 1
        ident = eintrag["id"]
        p = parse(eintrag["zeilen"])
        soll_struktur = gs.get(ident)
        soll = g.get(ident, {})
        pflicht = PFLICHT.get(soll_struktur, [])

        duplicates += sum(1 for v in p["doppelt"].values() if v > 1)
        if p["struktur"] is not None and soll_struktur:
            schema_gesamt += 1
            schema_treffer += p["struktur"] == soll_struktur

        for feld in pflicht:
            f = p["felder"].get(feld)
            if f is None:
                still += 1
                fn += 1
                details.append({"id": ident, "feld": feld, "zustand": "FN",
                                "grund": "stillschweigend ausgelassen"})
                continue
            geliefert += 1
            if f["status"] in ("not_applicable", "unverified", "unresolved", "missing"):
                # Aussage, keine Luecke: kein TP/FP, aber auch kein FN
                if f["status"] == "missing":
                    fn += 1
                uns += 0
                continue
            if feld in soll:
                ok = naehe(f["wert"], soll[feld])
                tp += ok
                fp += not ok
                details.append({"id": ident, "feld": feld,
                                "ist": f["wert"], "soll": soll[feld],
                                "zustand": "TP" if ok else "FP"})
                if f["status"] == "present":
                    status_treffer += 1
                status_gesamt += 1
            else:
                fp += 1
                details.append({"id": ident, "feld": feld, "ist": f["wert"],
                                "soll": None, "zustand": "FP"})
        alle_geliefert += len(p["felder"])

        # Ebene B: g aus gelieferten Feldern
        if soll_struktur == "mean_sd":
            need = ["M_treatment", "SD_treatment", "n_treatment",
                    "M_control", "SD_control", "n_control"]
            if all(k in p["felder"] and p["felder"][k]["wert"] is not None for k in need):
                berechnet = hedges(*[p["felder"][k]["wert"] for k in need])
                soll_g = None
                v3 = json.loads((REF / "referenz_v3.json").read_text(encoding="utf-8"))
                for k in v3.get("korrigiert", []):
                    if k["id"] == ident:
                        soll_g = k.get("gold_g_neu")
                if soll_g is None:
                    soll_g = json.loads((DATEN / "effect_size_reconstruction.json")
                                        .read_text(encoding="utf-8"))
                    soll_g = next((e["hedge_g"] for e in soll_g["effekte"]
                                   if f"{e['Study_ID']}/{e['Report_ID']}" == ident), None)
                if berechnet is None or soll_g is None:
                    b_uns += 1
                else:
                    ok = naehe(berechnet, soll_g)
                    b_tp += ok
                    b_fn += not ok
                    details.append({"id": ident, "ebene": "B", "ist": round(berechnet, 6),
                                    "soll": round(soll_g, 6),
                                    "zustand": "TP" if ok else "FN"})

    p_ = tp / (tp + fp) if (tp + fp) else None
    r_ = tp / (tp + fn) if (tp + fn) else None
    return {"TP": tp, "FP": fp, "FN": fn, "UNSCORABLE": uns,
            "precision": p_, "recall": r_,
            "f1": (2 * p_ * r_ / (p_ + r_)) if p_ and r_ else None,
            "pflichtfeld_recall": geliefert / (geliefert + still) if (geliefert + still) else None,
            "pflichtfeld_precision": (geliefert / alle_geliefert) if alle_geliefert else None,
            "schema_accuracy": (schema_treffer / schema_gesamt) if schema_gesamt else None,
            "status_accuracy": (status_treffer / status_gesamt) if status_gesamt else None,
            "stillschweigend_ausgelassen": still,
            "gelieferte_pflichtfelder": geliefert,
            "parse_rate": parse_ok / len(erg) if erg else None,
            "doppelte_felder": duplicates,
            "ebene_b": {"TP": b_tp, "FN": b_fn, "UNSCORABLE": b_uns},
            "details": details}


def main() -> int:
    lauf = json.loads((ZIEL / "lauf.json").read_text(encoding="utf-8"))
    g, gs = gold(), gold_struktur()
    ergebnis = {}
    for konfig in ("alt", "neu"):
        teil = [e for e in lauf if e["konfiguration"] == konfig]
        ergebnis[konfig] = kennzahlen(teil, g, gs)
        k = ergebnis[konfig]
        print(f"\n=== {konfig} ({len(teil)} Effekte) ===")
        print(f"  TP {k['TP']} FP {k['FP']} FN {k['FN']} | P {k['precision']} R {k['recall']}")
        print(f"  Pflichtfeld-Recall {k['pflichtfeld_recall']}  Precision {k['pflichtfeld_precision']}")
        print(f"  Schema-Accuracy {k['schema_accuracy']}  Status-Accuracy {k['status_accuracy']}")
        print(f"  stillschweigend ausgelassen {k['stillschweigend_ausgelassen']}  "
              f"geliefert {k['gelieferte_pflichtfelder']}")
        print(f"  Ebene B {k['ebene_b']}")
        for d in k["details"][:6]:
            print("   ", d)

    (ZIEL / "auswertung.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\ngeschrieben:", ZIEL / "auswertung.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
