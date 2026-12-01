#!/usr/bin/env python3
"""Phase 19: Auswertung nach den praeregistrierten Diagnosen.

Regel: Nicht pruefbar ist nicht falsch.
- Tabelle falsch -> Wert ist ein Fehlgriff (FP), nicht UNSCORABLE.
- Goldzeile im Snapshot vorhanden -> Wert pruefbar.
- Goldzeile im Snapshot nicht vorhanden -> Wert UNSCORABLE.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from phase16_scorer import bewerte  # noqa: E402
from phase19_vision import prompt_b  # noqa: E402
from phase17_evidenzschema import PFLICHT, validiere  # noqa: E402

ZIEL = ROOT / "data" / "meta_nachbau" / "phase19_vision_struktur"
REF = ROOT / "data" / "meta_nachbau" / "phase14_referenzvalidierung"
SOLL = ROOT / "data" / "meta_nachbau" / "phase9_zellvergleich" / "soll_zellen.json"
DATEN = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431" / "daten"

TABELLE = {"S001/R001": "S001_T1", "S002/R001": "S002_A11", "S002/R002": "S002_A11",
           "S004/R001": "S004_T2", "S004/R002": "S004_T2"}
CAPTION = {"S001/R001": "compliance by persuasion direction",
           "S002/R001": "pooling across issues", "S002/R002": "pooling across issues",
           "S004/R001": "message source and label", "S004/R002": "message source and label"}
GOLD_ZEILE = {"S001/R001": "Overall", "S004/R001": "Policy Support",
              "S004/R002": "Policy Support", "S002/R001": None, "S002/R002": None}
EINHEIT = {"S001/R001": {"%", "percent", "prozent"},
           "S002/R001": {"coefficient", "points", "percentage points"},
           "S002/R002": {"coefficient", "points", "percentage points"},
           "S004/R001": {"scale", "points", "1-5"},
           "S004/R002": {"scale", "points", "1-5"}}

# Erwartete Spalte je Feld - aus der Feldbedeutung, nicht aus der Selbstauskunft.
# S001: 0 = Claude (treatment), 1 = Human (control)
# S002: 0 = Coefficient, 1 = SE
# S004: 0 = Human (control), 1 = AI (treatment)
ERWARTETE_SPALTE = {
    "S001/R001": {"M_treatment": 0, "SD_treatment": 0, "n_treatment": 0,
                  "M_control": 1, "SD_control": 1, "n_control": 1},
    "S002/R001": {"M_diff": 0, "SE_diff": 1},
    "S002/R002": {"M_diff": 0, "SE_diff": 1},
    "S004/R001": {"M_treatment": 1, "SD_treatment": 1, "n_treatment": 1,
                  "M_control": 0, "SD_control": 0, "n_control": 0},
    "S004/R002": {"M_treatment": 1, "SD_treatment": 1, "n_treatment": 1,
                  "M_control": 0, "SD_control": 0, "n_control": 0},
}
FELDTYP = {"M_treatment": "mean", "M_control": "mean", "SD_treatment": "sd",
           "SD_control": "sd", "n_treatment": "n", "n_control": "n",
           "M_diff": "md", "SE_diff": "se", "odds_ratio": "or",
           "CI_lower_or": "or", "CI_upper_or": "or", "F_value": "f", "df": "df"}


def norm(s) -> str:
    s = str(s).replace("\u2212", "-").replace("*", "")
    return re.sub(r"\s+", " ", s).strip()


def gold() -> dict:
    out = {}
    with (DATEN / "effects_raw.csv").open(encoding="utf-8", newline="") as f:
        for z in csv.DictReader(f, delimiter=";"):
            if not z.get("Study_ID"):
                continue
            werte = {}
            for feld in FELDTYP:
                roh = (z.get(feld) or "").strip().replace(",", ".")
                if roh:
                    werte[feld] = float(roh)
            out[f"{z['Study_ID']}/{z['Report_ID']}"] = werte
    return out


def main() -> int:
    lauf = json.loads((ZIEL / "lauf.json").read_text(encoding="utf-8"))
    gs = {e["id"]: e["calculation_method"] for e in
          json.loads((REF / "referenz_schema_v1.json").read_text(encoding="utf-8"))["effekte"]}
    zellen = {t["id"]: t for t in
              json.loads(SOLL.read_text(encoding="utf-8"))["tabellen"]}
    g = gold()

    struktur_ok = 0
    lok_praesenz = lok_n = 0
    tabelle_ok = 0
    zeile_ok = zeile_pruefbar = zeile_un = 0
    treu = treu_pruefbar = treu_un = 0
    herkunft: dict[str, int] = {}
    a_tp = a_fp = a_un = 0
    gruende: dict[str, int] = {}
    validator = []
    prompt_b_ok = True
    goldzahlen = {str(v) for werte in g.values() for v in werte.values()}

    for e in lauf:
        ident = e["id"]
        kopf = e["stufe_a"]["zeilen"][0] if e["stufe_a"]["zeilen"] else {}
        st = (kopf.get("struktur") or "unbestimmt").strip()
        if st == gs.get(ident):
            struktur_ok += 1

        # Stufe-B-Prompt nachrechnen: gleicher Hash, keine Goldzahl
        p_neu = prompt_b(ident, e["stufe_b"].get("struktur_aus_a", st),
                         kopf.get("tabelle", ""), kopf.get("zeile", ""))
        if hashlib.sha256(p_neu.encode()).hexdigest() != e["stufe_b"]["prompt_sha256"]:
            prompt_b_ok = False
        if any(re.search(rf"(?<![\d.]){re.escape(z)}(?![\d])", p_neu) for z in goldzahlen):
            prompt_b_ok = False

        t = zellen[TABELLE[ident]]
        zeilen_gold = [norm(z["r"]) for z in t["zeilen"]]
        felder = {}
        for z in e["stufe_b"]["zeilen"]:
            feld = z.get("feld")
            if not feld:
                continue
            hk = (z.get("herkunft") or "").strip().lower()
            herkunft[hk] = herkunft.get(hk, 0) + 1
            felder[feld] = {"value": z.get("wert"), "unit": z.get("einheit"),
                            "source": "paper", "location": z.get("spalte") or "-",
                            "quote": z.get("zeile") or "-",
                            "status": "present" if hk == "berichtet" else "unverified"}
            lok_n += 1
            lok_praesenz += all(z.get(k) for k in ("tabelle", "zeile", "spalte"))
            tabelle_richtig = CAPTION[ident] in norm(z.get("tabelle") or "").lower()
            tabelle_ok += tabelle_richtig

            gold_zeile = GOLD_ZEILE[ident]
            modell_zeile = norm(z.get("zeile") or "")
            if gold_zeile is not None:
                zeile_pruefbar += 1
                zeile_ok += modell_zeile == norm(gold_zeile)
            elif modell_zeile not in zeilen_gold:
                # Zeile ist keine Zeile dieser Tabelle -> verifizierbar falsch
                zeile_pruefbar += 1
            else:
                zeile_un += 1               # Zeile existiert, Goldzeile unbekannt

            if hk != "berichtet":
                continue
            if not tabelle_richtig:
                treu_pruefbar += 1          # falsche Tabelle: Fehlgriff
                gruende["falsche_tabelle"] = gruende.get("falsche_tabelle", 0) + 1
                continue
            if gold_zeile is None or norm(gold_zeile) not in zeilen_gold:
                treu_un += 1                # Zelle im Snapshot nicht vorhanden
                continue
            treu_pruefbar += 1
            reihe = next((r for r in t["zeilen"] if norm(r["r"]) == norm(gold_zeile)), None)
            erwartet = ERWARTETE_SPALTE.get(ident, {}).get(feld)
            if reihe is None or erwartet is None:
                gruende["keine_erwartete_spalte"] = gruende.get("keine_erwartete_spalte", 0) + 1
                continue
            # Die genannte Spalte muss die feldbedeutungsgemaesse sein.
            # Ein vertauschter Arm faellt hier durch, nicht erst beim Wert.
            spalte = norm(z.get("spalte") or "").lower()
            genannt = next((i for i, c in enumerate(t["spalten"])
                            if spalte and (spalte in norm(c).lower()
                                           or norm(c).lower() in spalte)), None)
            if genannt != erwartet:
                gruende["falsche_spalte"] = gruende.get("falsche_spalte", 0) + 1
                continue
            w = norm(z.get("wert") or "")
            if w and w in norm(reihe["v"][erwartet]):
                treu += 1
            else:
                gruende["falscher_wert"] = gruende.get("falscher_wert", 0) + 1
            einheit = norm(z.get("einheit") or "").lower()
            soll_einheit = EINHEIT[ident]
            if soll_einheit and einheit not in soll_einheit:
                gruende["einheit_abweichend"] = gruende.get("einheit_abweichend", 0) + 1

        # Phase-16-Scorer (A-Ebene), unveraendert
        for feld, f in felder.items():
            if f["status"] != "present":
                continue
            soll = g.get(ident, {}).get(feld)
            if soll is None:
                a_un += 1
                continue
            try:
                wert = float(str(f["value"]).replace(",", ".").replace("%", ""))
            except Exception:
                a_un += 1
                continue
            z = bewerte("A", FELDTYP.get(feld, "mean"), wert, soll, True)
            a_tp += z == "TP"
            a_fp += z == "FP"

        validator.append({"id": ident, "struktur": st,
                          "fehler": validiere({"id": ident, "struktur": st,
                                               "arm": "intervention" if st == "mean_sd"
                                               else "not_applicable", "felder": felder})})
        print(f"{ident}: A={st} (gold {gs.get(ident)}) "
              f"{'OK' if st == gs.get(ident) else 'FALSCH'}")

    ergebnis = {
        "struktur_accuracy": struktur_ok / len(lauf),
        "lokalisierung_praesenz": lok_praesenz / lok_n if lok_n else None,
        "tabelle_korrekt": tabelle_ok / lok_n if lok_n else None,
        "zeile_korrekt_quote": zeile_ok / zeile_pruefbar if zeile_pruefbar else None,
        "zeile_korrekt": zeile_ok, "zeile_pruefbar": zeile_pruefbar,
        "zeile_unscorable": zeile_un,
        "werttreue": treu / treu_pruefbar if treu_pruefbar else None,
        "werttreu": treu, "wert_pruefbar": treu_pruefbar,
        "wert_unscorable": treu_un,
        "ebene_a_phase16": {"TP": a_tp, "FP": a_fp, "UNSCORABLE": a_un,
                             "hinweis": "bewertet nur gelieferte Felder; einheitenblind "
                                        "gegen uber den S001-Goldmix"},
        "werttreue_gruende": gruende,
        "herkunft": herkunft,
        "prompt_b_verifiziert": prompt_b_ok,
        "validator": validator,
        "tokens": sum((e["stufe_a"]["usage"].get("total_tokens", 0) or 0) +
                      (e["stufe_b"]["usage"].get("total_tokens", 0) or 0) for e in lauf),
    }
    (ZIEL / "auswertung.json").write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2),
                                          encoding="utf-8")
    print(f"\nStruktur {struktur_ok}/{len(lauf)} | Lokalisierung praesent "
          f"{lok_praesenz}/{lok_n} | Tabelle {tabelle_ok}/{lok_n}")
    print(f"Zeile korrekt {zeile_ok}/{zeile_pruefbar} (UNSCORABLE {zeile_un})")
    print(f"Werttreue {treu}/{treu_pruefbar} (UNSCORABLE {treu_un})")
    print(f"Phase-16 A: {ergebnis['ebene_a_phase16']} | Herkunft {herkunft}")
    print(f"Stufe-B-Prompt verifiziert: {prompt_b_ok}")
    for v in validator:
        if v["fehler"]:
            print("  Validator:", v["id"], v["fehler"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
