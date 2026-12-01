#!/usr/bin/env python3
"""Phase 19: Auswertung nach den praeregistrierten Diagnosen."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from phase17_evidenzschema import validiere  # noqa: E402

ZIEL = ROOT / "data" / "meta_nachbau" / "phase19_vision_struktur"
REF = ROOT / "data" / "meta_nachbau" / "phase14_referenzvalidierung"
SOLL = ROOT / "data" / "meta_nachbau" / "phase9_zellvergleich" / "soll_zellen.json"

TABELLE_JE_EFFEKT = {"S001/R001": "S001_T1", "S002/R001": "S002_A11",
                     "S002/R002": "S002_A11", "S004/R001": "S004_T2",
                     "S004/R002": "S004_T2"}
CAPTION = {"S001/R001": "compliance by persuasion direction",
           "S002/R001": "pooling across issues",
           "S002/R002": "pooling across issues",
           "S004/R001": "message source and label",
           "S004/R002": "message source and label"}
PFLICHT = {"mean_sd": ["M_treatment", "SD_treatment", "M_control", "SD_control",
                       "n_treatment", "n_control"],
           "md_se": ["M_diff", "SE_diff"],
           "or": ["odds_ratio", "CI_lower_or", "CI_upper_or"],
           "f": ["F_value", "df"]}


def norm(s) -> str:
    s = str(s).replace("\u2212", "-").replace("*", "")
    return re.sub(r"\s+", " ", s).strip()


def main() -> int:
    lauf = json.loads((ZIEL / "lauf.json").read_text(encoding="utf-8"))
    gs = {e["id"]: e["calculation_method"] for e in
          json.loads((REF / "referenz_schema_v1.json").read_text(encoding="utf-8"))["effekte"]}
    soll = json.loads(SOLL.read_text(encoding="utf-8"))["tabellen"]
    zellen = {t["id"]: t for t in soll}

    details = []
    struktur_ok = 0
    lok_praesenz = lok_n = 0
    tabelle_ok = zeile_ok = 0
    treu = treu_n = 0
    herkunft: dict[str, int] = {}
    struktur_aus_a = {}
    validator_fehler = []

    for e in lauf:
        ident = e["id"]
        kopf = e["stufe_a"]["zeilen"][0] if e["stufe_a"]["zeilen"] else {}
        st = (kopf.get("struktur") or "unbestimmt").strip()
        struktur_aus_a[ident] = st
        if st == gs.get(ident):
            struktur_ok += 1

        t = zellen[TABELLE_JE_EFFEKT[ident]]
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
            hat_alle = all(z.get(k) for k in ("tabelle", "zeile", "spalte"))
            lok_praesenz += hat_alle
            if CAPTION[ident] in norm(z.get("tabelle") or "").lower():
                tabelle_ok += 1
            if norm(z.get("zeile") or "") in zeilen_gold:
                zeile_ok += 1
            if hk == "berichtet":
                treu_n += 1
                w = norm(z.get("wert") or "")
                reihe = next((r for r in t["zeilen"]
                              if norm(r["r"]) == norm(z.get("zeile") or "")), None)
                if reihe and any(w and w in norm(v) for v in reihe["v"]):
                    treu += 1

        validator_fehler.append({"id": ident,
                                 "fehler": validiere({"id": ident, "struktur": st,
                                                      "arm": "intervention" if st == "mean_sd"
                                                      else "not_applicable",
                                                      "felder": felder})})
        print(f"{ident}: A={st} (gold {gs.get(ident)}) "
              f"{'OK' if st == gs.get(ident) else 'FALSCH'} | "
              f"B {len(e['stufe_b']['zeilen'])} Zeilen")

    ergebnis = {
        "struktur_accuracy": struktur_ok / len(lauf),
        "struktur_pro_effekt": {k: {"ist": v, "soll": gs.get(k)}
                                for k, v in struktur_aus_a.items()},
        "lokalisierung_praesenz": lok_praesenz / lok_n if lok_n else None,
        "tabelle_korrekt": tabelle_ok / lok_n if lok_n else None,
        "zeile_korrekt": zeile_ok / lok_n if lok_n else None,
        "werttreue": treu / treu_n if treu_n else None,
        "werte_berichtet": treu_n,
        "herkunft": herkunft,
        "validator": validator_fehler,
        "tokens": sum((e["stufe_a"]["usage"].get("total_tokens", 0) or 0) +
                      (e["stufe_b"]["usage"].get("total_tokens", 0) or 0) for e in lauf),
    }
    (ZIEL / "auswertung.json").write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2),
                                          encoding="utf-8")
    print(f"\nStruktur-Accuracy: {struktur_ok}/{len(lauf)}")
    print(f"Lokalisierung (Tabelle+Zeile+Spalte): {lok_praesenz}/{lok_n}")
    print(f"Tabelle korrekt: {tabelle_ok}/{lok_n} | Zeile korrekt: {zeile_ok}/{lok_n}")
    print(f"Werttreue (berichtet): {treu}/{treu_n}")
    print(f"Herkunft: {herkunft} | Tokens: {ergebnis['tokens']}")
    for v in validator_fehler:
        if v["fehler"]:
            print("  Validator:", v["id"], v["fehler"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
