#!/usr/bin/env python3
"""PAGR-01: Scoring-Varianten und modellfreie Simulation.

Zwei neue Varianten, plus die historische Regel als Referenz:

* ``publikation`` — das Modell darf beliebig genau liefern; verglichen wird auf
  der **gedruckten** Stellenzahl. ``round(vorhersage, decimals)`` muss dem
  gedruckten Wert entsprechen. Ganzzahlen (Armgroessen, Ereignisse) muessen
  exakt sein.
* ``toleranz`` — strenge numerische Bewertung mit vorab festgelegter Toleranz:
  ``|delta| <= max(1e-3, 1e-3 * |gold|)``; Ganzzahlen exakt.
* ``historisch`` — die bestehende Regel ``abs_tol = 1e-6`` (unveraendert).

Kein Modellaufruf. Simuliert werden zwei Antwortgeber:

* ``oracle_paper``  — antwortet exakt mit dem Paper-Gold (Konsistenzpruefung:
  muss in allen Varianten 1,0 ergeben).
* ``antwort_register`` — antwortet mit dem alten Registerwert. Damit wird
  sichtbar, wie die Varianten Registerrundung behandeln. Das ist **keine**
  Modellleistung, sondern eine Eigenschaft der Gold-/Scoring-Konstruktion.

Die historische Variante wird zusaetzlich mit dem unveraenderten
Produktionsscorer ``evaluate_extended.evaluate_numeric`` gegengerechnet; weicht
das Ergebnis ab, bricht das Skript ab.

Aufruf::

    python pagr_scoring.py
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
BENCH = BASE.parent
sys.path.insert(0, str(BENCH / "extended_benchmark"))

from evaluate_extended import evaluate_numeric  # noqa: E402

RECORDS = HERE / "records_pagr.jsonl"
GOLD = HERE / "pagr_gold.csv"
OUT = HERE / "pagr_scoring.json"
BERICHT = HERE / "pagr_scoring.md"


def akzeptiert(vorhersage: float, gold: dict[str, Any], modus: str) -> bool:
    wert = float(gold["value"])
    dezimalen = int(gold.get("decimals", 0))
    ganzzahlig = dezimalen == 0 and abs(wert - round(wert)) < 1e-9
    if ganzzahlig:
        return abs(vorhersage - wert) < 1e-9
    if modus == "publikation":
        return abs(round(vorhersage, dezimalen) - wert) < 1e-9
    if modus == "toleranz":
        return abs(vorhersage - wert) <= max(1e-3, 1e-3 * abs(wert))
    if modus == "historisch":
        return abs(vorhersage - wert) <= 1e-6
    raise ValueError(modus)


def bewerte(records: list[dict[str, Any]], vorhersagen: dict[str, list[dict[str, Any]]], modus: str) -> dict[str, Any]:
    tp = fp = fn = 0
    zellen: list[dict[str, Any]] = []
    for record in records:
        gold = {(c["field"], c["arm"]): c for c in record["gold"]["cells"]}
        getroffen: set[tuple[str, str]] = set()
        for pred in vorhersagen.get(record["record_id"], []):
            schluessel = (pred["field"], pred["arm"])
            ziel = gold.get(schluessel)
            if ziel is not None and schluessel not in getroffen and akzeptiert(float(pred["value"]), ziel, modus):
                tp += 1
                getroffen.add(schluessel)
                zellen.append({"record": record["record_id"], "field": pred["field"], "arm": pred["arm"], "status": "TP"})
            else:
                fp += 1
                zellen.append({"record": record["record_id"], "field": pred["field"], "arm": pred["arm"], "status": "FP"})
        for schluessel, ziel in gold.items():
            if schluessel not in getroffen:
                fn += 1
                zellen.append({"record": record["record_id"], "field": ziel["field"], "arm": ziel["arm"], "status": "FN"})
    praezision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * praezision * recall / (praezision + recall) if praezision + recall else 0.0
    return {
        "tp": tp, "fp": fp, "fn": fn,
        "precision": round(praezision, 4), "recall": round(recall, 4), "f1": round(f1, 4),
        "zellen": zellen,
    }


def main() -> int:
    records = [json.loads(line) for line in RECORDS.read_text(encoding="utf-8").splitlines() if line.strip()]
    register = {
        (row["study_id"], row["field"]): row
        for row in csv.DictReader(GOLD.open(encoding="utf-8", newline=""))
    }

    oracle: dict[str, list[dict[str, Any]]] = {}
    aus_register: dict[str, list[dict[str, Any]]] = {}
    for record in records:
        nct = record["provenance"]["nct"]
        oracle[record["record_id"]] = [
            {"field": c["field"], "arm": c["arm"], "value": c["value"]}
            for c in record["gold"]["cells"]
        ]
        antworten = []
        for c in record["gold"]["cells"]:
            zeile = register.get((nct, c["field"]))
            if zeile is None:
                continue
            antworten.append({"field": c["field"], "arm": c["arm"], "value": float(zeile["register_value"])})
        aus_register[record["record_id"]] = antworten

    varianten = ("publikation", "toleranz", "historisch")
    ergebnis: dict[str, Any] = {"varianten": {}, "zellmatrix": []}

    for modus in varianten:
        ergebnis["varianten"][modus] = {
            "definition": {
                "publikation": "round(vorhersage, gedruckte Dezimalstellen) == gedruckter Wert; Ganzzahlen exakt",
                "toleranz": "|delta| <= max(1e-3, 1e-3 * |gold|); Ganzzahlen exakt",
                "historisch": "|delta| <= 1e-6 (unveraenderte Produktionsregel)",
            }[modus],
            "oracle_paper": {k: v for k, v in bewerte(records, oracle, modus).items() if k != "zellen"},
            "antwort_register": {k: v for k, v in bewerte(records, aus_register, modus).items() if k != "zellen"},
        }

    # Zellmatrix: Registerantwort je Zelle unter jeder Variante
    for record in records:
        nct = record["provenance"]["nct"]
        for c in record["gold"]["cells"]:
            zeile = register.get((nct, c["field"]))
            if zeile is None:
                continue
            wert = float(zeile["register_value"])
            ergebnis["zellmatrix"].append({
                "cell_id": f"{nct}:{c['field']}",
                "register_value": wert,
                "paper_value": c["value"],
                "decimals": c["decimals"],
                "relation": "identisch" if abs(wert - float(c["value"])) < 1e-9 else "korrigiert",
                **{modus: akzeptiert(wert, c, modus) for modus in varianten},
            })

    # Gegenrechnung mit dem unveraenderten Produktionsscorer (historische Regel)
    def produktions_format(recs: list[dict[str, Any]], preds: dict[str, list[dict[str, Any]]]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        daten = []
        for record in recs:
            daten.append({
                "record_id": record["record_id"],
                "gold": {"cells": [{"field": c["field"], "arm": c["arm"], "value": c["value"]} for c in record["gold"]["cells"]]},
            })
        return daten, {rid: {"predicted": {"cells": cells}} for rid, cells in preds.items()}

    recs, preds = produktions_format(records, oracle)
    kontrolle = evaluate_numeric(recs, preds)
    ergebnis["kontrolle_produktionsscorer"] = {
        "matched_cells": kontrolle["matched_cells"],
        "cell_f1": kontrolle["cell_f1"],
        "gleich_mit_eigener_historischer_variante": abs(kontrolle["cell_f1"] - ergebnis["varianten"]["historisch"]["oracle_paper"]["f1"]) < 1e-9,
    }
    if not ergebnis["kontrolle_produktionsscorer"]["gleich_mit_eigener_historischer_variante"]:
        print("ABBRUCH: eigene historische Variante weicht vom Produktionsscorer ab", file=sys.stderr)
        return 1

    OUT.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    matrix = ergebnis["zellmatrix"]
    for modus in varianten:
        bestanden = sum(1 for z in matrix if z[modus])
        ergebnis["varianten"][modus]["registerantwort_bestanden"] = bestanden
    unterschiede = [
        z["cell_id"] for z in matrix
        if z["publikation"] != z["toleranz"] or z["publikation"] != z["historisch"]
    ]

    zeilen = [
        "# PAGR-01: Scoring-Varianten",
        "",
        "Kein Modellaufruf. Alle Zahlen entstehen aus Paper-Gold (44 Zellen) und zwei",
        "simulierten Antwortgebern. Die historische Variante ist mit dem unveraenderten",
        "Produktionsscorer gegengerechnet.",
        "",
        "## Orakel (antwortet exakt mit dem Paper-Gold)",
        "",
        "| Variante | TP | FP | FN | Precision | Recall | F1 |",
        "|---|---|---|---|---|---|---|",
    ]
    for modus in varianten:
        o = ergebnis["varianten"][modus]["oracle_paper"]
        zeilen.append(f"| {modus} | {o['tp']} | {o['fp']} | {o['fn']} | {o['precision']:.2f} | {o['recall']:.2f} | {o['f1']:.2f} |")
    zeilen += [
        "",
        "## Antwortgeber \"Registerwert\" (kein Modell, Konstruktionspruefung)",
        "",
        "| Variante | TP | FP | FN | Precision | Recall | F1 | akzeptierte Zellen |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for modus in varianten:
        r = ergebnis["varianten"][modus]["antwort_register"]
        zeilen.append(
            f"| {modus} | {r['tp']} | {r['fp']} | {r['fn']} | {r['precision']:.2f} | {r['recall']:.2f} | {r['f1']:.2f} | {ergebnis['varianten'][modus]['registerantwort_bestanden']}/{len(matrix)} |"
        )
    zeilen += [
        "",
        f"Zellen mit unterschiedlichem Ergebnis zwischen den Varianten: {len(unterschiede)}.",
        "",
        "## Zellmatrix (Registerwert gegen Paper-Gold)",
        "",
        "| Zelle | Register | Paper | Dezimalstellen | publiziert | Toleranz | historisch |",
        "|---|---|---|---|---|---|---|",
    ]
    for z in matrix:
        zeilen.append(
            f"| {z['cell_id']} | {z['register_value']} | {z['paper_value']} | {z['decimals']} | "
            f"{'ja' if z['publikation'] else 'nein'} | {'ja' if z['toleranz'] else 'nein'} | {'ja' if z['historisch'] else 'nein'} |"
        )
    BERICHT.write_text("\n".join(zeilen) + "\n", encoding="utf-8")

    o = ergebnis["varianten"]["publikation"]["oracle_paper"]
    r = ergebnis["varianten"]["publikation"]["antwort_register"]
    print(f"Orakel (publiziert) TP {o['tp']} FP {o['fp']} FN {o['fn']} F1 {o['f1']}")
    print(f"Registerantwort (publiziert) TP {r['tp']} FP {r['fp']} FN {r['fn']} F1 {r['f1']}")
    for modus in varianten:
        v = ergebnis["varianten"][modus]
        print(f"  {modus}: oracle F1 {v['oracle_paper']['f1']:.2f} | register F1 {v['antwort_register']['f1']:.2f} | akzeptiert {v['registerantwort_bestanden']}/{len(matrix)}")
    print(f"Zellen mit Variantenunterschied: {len(unterschiede)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
