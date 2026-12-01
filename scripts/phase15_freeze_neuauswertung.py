#!/usr/bin/env python3
"""Phase 15: Referenz-Freeze und Neuauswertung gegen v3.

Kein Modellaufruf. Keine Aenderung an Extraktion, Matching oder Scorer.

Integritaetsbefund vorab: Ein historischer Scorer mit TP/FP/FN ueber die
zwoelf Effekte existiert nicht. `phase6_zusammenfassung.py` ist ein
Aggregator vorhandener JSONs (90 Zeilen, kein Scorer). Die historische
Bewertung war der Rohwertabgleich mit 0,5 % Toleranz. Die Neuauswertung
verwendet deshalb genau diese Toleranz und dieselben Rohdaten - sie erfindet
keine neue Metrik.
"""

from __future__ import annotations

import hashlib
import json
import math
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATEN = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431" / "daten"
REF = ROOT / "data" / "meta_nachbau" / "phase14_referenzvalidierung"
ZIEL = ROOT / "data" / "meta_nachbau" / "phase15_freeze"
TOLERANZ = 0.005  # wie phase5_rohwert_abgleich.py


def sha256(pfad: Path) -> str:
    h = hashlib.sha256()
    h.update(pfad.read_bytes())
    return h.hexdigest()


def main() -> int:
    ZIEL.mkdir(parents=True, exist_ok=True)
    v3 = json.loads((REF / "referenz_v3.json").read_text(encoding="utf-8"))
    schema = json.loads((REF / "referenz_schema_v1.json").read_text(encoding="utf-8"))
    audit = json.loads((ROOT / "data/meta_nachbau/phase13_goldaudit/gold_audit.json")
                       .read_text(encoding="utf-8"))
    blind = json.loads((DATEN / "phase5_blind.json").read_text(encoding="utf-8"))
    abgleich = json.loads((DATEN / "pipeline_rohwert_abgleich_phase5.json")
                          .read_text(encoding="utf-8"))

    # --- Schritt 1: Freeze-Bericht ---
    zaehl = v3["zaehlung"]
    freeze = {
        "version": "referenz-v3",
        "erstellt": date.today().isoformat(),
        "sha256_referenz_v3": sha256(REF / "referenz_v3.json"),
        "sha256_schema_v1": sha256(REF / "referenz_schema_v1.json"),
        "sha256_effects_raw": sha256(DATEN / "effects_raw.csv"),
        "sha256_reconstruction": sha256(DATEN / "effect_size_reconstruction.json"),
        "sha256_pipeline_phase5": sha256(DATEN / "pipeline_extraktion_phase5.json"),
        "effekte_gesamt": zaehl["effekte"],
        "formula_verified": f"{zaehl['formula_verified']}/{zaehl['effekte']}",
        "source_verified": f"{zaehl['source_verified']}/{zaehl['effekte']}",
        "method_verified": f"{zaehl['method_verified']}/{zaehl['effekte']}",
        "offene_faelle": [k["id"] for k in v3["offen"]] +
                          [u["id"] for u in v3["unveraendert_nicht_quellenvalidiert"]],
        "quellenvalidierte_effekte": v3["unveraendert_validiert"],
        "s001_korrektur": v3["korrigiert"][0],
        "s006_csv_fehler": v3["offen"][0],
        "regel": "Nach dem Freeze unveraenderlich; jede Korrektur erhaelt eine neue Version.",
    }
    (ZIEL / "freeze_v3.json").write_text(
        json.dumps(freeze, ensure_ascii=False, indent=2), encoding="utf-8")

    # --- Schritt 2: Integritaetspruefung ---
    pruefungen = []
    def p(nr, name, ok, detail):
        pruefungen.append({"nr": nr, "name": name, "ok": ok, "detail": detail})
        print(f"{'OK  ' if ok else 'STOP'} {nr}. {name}: {detail}")

    p(1, "Phase-5-Extraktionsergebnisse vorhanden",
      (DATEN / "pipeline_extraktion_phase5.json").exists(),
      f"{sha256(DATEN / 'pipeline_extraktion_phase5.json')[:16]}…")
    p(2, "Zuordnung Extraktion zu Referenzeffekt eindeutig",
      len({e["id"] for e in schema["effekte"]}) == len(schema["effekte"]),
      f"{len(schema['effekte'])} IDs, eindeutig")
    p(3, "Nur belegte Korrekturen in v3",
      len(v3["korrigiert"]) == 1 and v3["korrigiert"][0]["id"] == "S001/R001",
      "genau eine Korrektur (S001), offene Faelle nicht uebernommen")
    p(4, "Offene Faelle wie bisher behandelt",
      all(o.get("keine_korrektur") for o in v3["offen"]),
      "S006 nicht korrigiert, S005/S006 unveraendert")
    p(5, "Scorer identisch zur historischen Auswertung",
      False, "kein historischer TP/FP/FN-Scorer vorhanden; Rohwertabgleich "
             "mit 0,5 % Toleranz uebernommen aus phase5_rohwert_abgleich.py")

    # --- Schritt 3: Neuberechnung ---
    gold_alt = {f"{e['Study_ID']}/{e['Report_ID']}": e["hedge_g"] for e in
                json.loads((DATEN / "effect_size_reconstruction.json")
                           .read_text(encoding="utf-8"))["effekte"]}
    gold_v3 = dict(gold_alt)
    for k in v3["korrigiert"]:
        gold_v3[k["id"]] = k["gold_g_neu"]

    extrahiert = {}
    for e in blind["einzelpruefung"]:
        if e.get("g") is not None:
            extrahiert[e["id"]] = ("g", e["g"])

    def bewerte(gold):
        tp = fp = fn = tn = 0
        details = []
        for ident, (art, ist) in extrahiert.items():
            soll = gold.get(ident)
            if soll is None:
                continue
            rel = abs(ist - soll) / abs(soll) if soll else math.inf
            treffer = rel <= TOLERANZ
            tp += treffer
            fn += not treffer
            details.append({"id": ident, "ist": round(ist, 6),
                            "soll": round(soll, 6), "rel": round(rel, 6),
                            "status": "TP" if treffer else "FN"})
        precision = tp / (tp + fp) if (tp + fp) else None
        recall = tp / (tp + fn) if (tp + fn) else None
        f1 = (2 * precision * recall / (precision + recall)
              if precision is not None and recall is not None and (precision + recall) else None)
        return {"TP": tp, "FP": fp, "FN": fn, "TN": tn,
                "precision": precision, "recall": recall, "f1": f1,
                "bewertbar": tp + fn, "details": details}

    alt = bewerte(gold_alt)
    neu = bewerte(gold_v3)

    roh = {"toleranz_relativ": TOLERANZ,
           "rohwert_pruefbar": abgleich["rohwert_pruefbar"],
           "rohwert_gelesen": abgleich["rohwert_gelesen"],
           "arme_nicht_pruefbar": abgleich["arme_nicht_pruefbar"],
           "hinweis": "Der Rohwertabgleich ist von der v3-Korrektur nicht "
                      "beruehrt: er vergleicht gedruckte Rohwerte, nicht g."}

    ergebnis = {"freeze": freeze, "pruefungen": pruefungen,
                "extraktion_mit_g": len(extrahiert),
                "alt": alt, "neu": neu, "rohwert": roh}
    (ZIEL / "neuauswertung.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"\nExtraktionen mit g-Wert: {len(extrahiert)} von 12")
    for name, b in (("alt", alt), ("v3", neu)):
        print(f"  {name}: TP {b['TP']} FP {b['FP']} FN {b['FN']} | "
              f"Precision {b['precision']} Recall {b['recall']} F1 {b['f1']}")
        for d in b["details"]:
            print(f"     {d['id']} ist {d['ist']} soll {d['soll']} rel {d['rel']} {d['status']}")
    print("\ngeschrieben:", ZIEL / "freeze_v3.json", "|", ZIEL / "neuauswertung.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
