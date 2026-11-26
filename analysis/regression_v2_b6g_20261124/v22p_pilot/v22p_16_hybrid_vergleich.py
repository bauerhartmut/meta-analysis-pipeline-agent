"""Selektiver Hybrid-V2-Vergleich auf der 1B-Pilotmenge (Experiment 3).

Staende:
    A  V2-Nachzug (v2_timepoint_cb), unveraendert.
    B  entfaellt: keine Hybrid-Pilot-B-Predictions im Zellenformat vorhanden.
       Pilot B lieferte Adressen fuer zwei andere Dokumente; der v22d-Hybrid
       ist fuer diese neun Records zellidentisch mit V2 (686/699 korpusweit).
    C  V2 plus ausschliesslich eindeutig validierte Hybrid-Ergaenzungen.

Ergaenzungsregeln (aus dem Auftrag): nur fehlende Zellen, nie ueberschreiben,
Beleg aus v22p_15 (Tabelle/Zeile/Spalte am annotierten Zeitpunkt), nur
exact_unique-Funde, Mehrfachtreffer ablehnen, Konflikte protokollieren,
keine Ableitung von Gruppengroessen.

Wichtig: Die Ergaenzungswerte stammen aus 1B-Fundstellen, die per Konstruktion
den Goldwert tragen. Der Test misst daher nicht, ob der Hybrid Werte findet,
sondern ob die Integrationsregeln auf dieser Menge einen Netto-Gewinn liefern:
Wie viele Funde fallen auf V2-Luecken (echte Gewinne), wie viele auf
Konflikte oder Ablehnungen. Die Pilotmenge ist goldabhaengig ausgewaehlt;
kein Generalisierungsbeleg.

Bewertung mit metriken_20261121.bewerte (Import, keine Aenderung),
modus feld_arm, umfang end_to_end, TOLERANZ 1e-6.

Read-only ausser dem JSON-Artefakt; keine Modellaufrufe, keine Aenderung an
V2, Gold, Scorer, Schema oder Predictions.

Ausgabe: v22p_16_hybrid_vergleich.json
"""
from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
DEV = REPO / "public_benchmark/extended_benchmark/records/yun_dev.jsonl"
V2 = (REPO / "public_benchmark/extended_benchmark/analysis"
      "/benchmark_recovery_20261121/predictions_nachzug_20261122.jsonl")
EVIDENZ = OUT / "v22p_15_gold_validierung.json"
sys.path.insert(0, str(REPO / "public_benchmark/extended_benchmark/analysis"
                       "/benchmark_recovery_20261121"))

from metriken_20261121 import (  # noqa: E402
    TOLERANZ,
    arm_von,
    bewerte,
    schluessel,
    zahl,
)

NEUN = ["yun2024:88", "yun2024:192", "yun2024:224", "yun2024:225",
        "yun2024:229", "yun2024:234", "yun2024:236", "yun2024:237",
        "yun2024:238"]


def entscheide(schluessel_v2: set, fund: dict) -> str:
    """Integrationsentscheidung fuer einen exact_unique-Fund."""
    key = (fund["feld"], fund["arm"])
    if key not in schluessel_v2:
        return "ergaenzt"
    if abs(fund["wert"] - fund["v2_wert"]) <= TOLERANZ:
        return "bereits_vorhanden"
    return "konflikt"


def selbsttest() -> int:
    v2 = {("intervention_mean", "intervention")}
    assert entscheide(v2, {"feld": "intervention_group_size",
                           "arm": "intervention", "wert": 35.0,
                           "v2_wert": 0.0}) == "ergaenzt"
    assert entscheide(v2, {"feld": "intervention_mean",
                           "arm": "intervention", "wert": 0.3,
                           "v2_wert": 0.3}) == "bereits_vorhanden"
    assert entscheide(v2, {"feld": "intervention_mean",
                           "arm": "intervention", "wert": 0.3,
                           "v2_wert": 0.5}) == "konflikt"
    return 3


def _zellen(zeile: dict) -> list[dict]:
    return list(((zeile.get("predicted") or {}).get("cells")) or [])


def main() -> int:
    geprueft = selbsttest()
    records = {json.loads(z)["record_id"]: json.loads(z)
               for z in DEV.read_text(encoding="utf-8").splitlines()
               if z.strip()}
    v2_zeilen = {}
    for z in V2.read_text(encoding="utf-8").splitlines():
        if z.strip():
            r = json.loads(z)
            v2_zeilen[r["record_id"]] = r
    evidenz = {z["record_id"] + "|" + str(z["feld"]) + "|" + z["arm"]: z
               for z in json.loads(EVIDENZ.read_text(encoding="utf-8"))["zellen"]}

    auswahl = [records[k] for k in NEUN]
    pred_a = {k: v2_zeilen[k] for k in NEUN}

    entscheidungen = []
    pred_c = {}
    for k in NEUN:
        v2_cells = _zellen(v2_zeilen[k])
        v2_keys = {schluessel(c, "feld_arm") for c in v2_cells
                   if zahl(c.get("value")) is not None}
        v2_werte = {}
        for c in v2_cells:
            w = zahl(c.get("value"))
            if w is not None:
                v2_werte[schluessel(c, "feld_arm")] = w
        neu = [dict(c) for c in v2_cells]
        for gz in ((records[k].get("gold") or {}).get("cells")) or []:
            feld = str(gz.get("field", ""))
            arm = arm_von(gz)
            ev = evidenz.get(f"{k}|{feld}|{arm}")
            if ev is None:
                continue
            if ev["klasse"] != "exact_unique":
                entscheidungen.append({
                    "record_id": k, "feld": feld, "arm": arm,
                    "entscheidung": "abgelehnt_" + ev["klasse"],
                    "grund": ev["grund"],
                })
                continue
            if "group_size" in feld:
                entscheidungen.append({
                    "record_id": k, "feld": feld, "arm": arm,
                    "entscheidung": "abgelehnt_gruppenregel",
                    "grund": "keine Ableitung von Gruppengroessen",
                })
                continue
            fund = ev["funde"][0]
            v2_wert = v2_werte.get((feld, arm))
            art = entscheide(v2_keys, {"feld": feld, "arm": arm,
                                       "wert": fund["gefundene_zahl"],
                                       "v2_wert": v2_wert or 0.0})
            satz = {"record_id": k, "feld": feld, "arm": arm,
                    "entscheidung": art, "beleg": {
                        "tabelle": fund["tabelle"], "zeile": fund["zeile"],
                        "spalte": fund["spalte"], "label": fund["label"]},
                    "wert": fund["gefundene_zahl"]}
            if art == "konflikt":
                satz["v2_wert"] = v2_wert
            entscheidungen.append(satz)
            if art == "ergaenzt":
                neu.append({"field": feld, "arm": arm,
                            "value": fund["gefundene_zahl"],
                            "timepoint": "hybrid_validiert"})
        pred_c[k] = {"record_id": k, "predicted": {"cells": neu}}

    bilanz_a = bewerte(auswahl, pred_a, modus="feld_arm",
                       umfang="end_to_end", toleranz=TOLERANZ)
    bilanz_c = bewerte(auswahl, pred_c, modus="feld_arm",
                       umfang="end_to_end", toleranz=TOLERANZ)

    def kennzahlen(b: dict) -> dict:
        tp, fp, fn = b["tp"], b["fp"], b["fn"]
        return {
            "tp": tp, "fp": fp, "fn": fn,
            "precision": round(tp / (tp + fp), 4) if tp + fp else None,
            "recall": round(tp / (tp + fn), 4) if tp + fn else None,
            "f1": round(2 * tp / (2 * tp + fp + fn), 4)
            if (2 * tp + fp + fn) else None,
        }

    ka, kc = kennzahlen(bilanz_a), kennzahlen(bilanz_c)
    ent = Counter(e["entscheidung"] for e in entscheidungen)
    ergaenzt = [e for e in entscheidungen if e["entscheidung"] == "ergaenzt"]

    ergebnis = {
        "zweck": "Selektiver Hybrid-V2-Vergleich auf der 1B-Pilotmenge",
        "hinweis": ("Stand B entfaellt: keine Pilot-B-Predictions im Zellenformat; "
                    "v22d ist hier zellidentisch mit V2. Ergaenzungswerte tragen per "
                    "Konstruktion den Goldwert; gemessen wird der Netto-Effekt der "
                    "Integrationsregeln. Goldabhaengige Machbarkeitsmenge, kein "
                    "Generalisierungsbeleg."),
        "selbsttest_faelle": geprueft,
        "pilotmenge": NEUN,
        "stand_b": "entfaellt_mit_begruendung",
        "stand_a_v2": ka,
        "stand_c_hybrid": kc,
        "delta_f1": round((kc["f1"] or 0) - (ka["f1"] or 0), 4),
        "delta_tp": kc["tp"] - ka["tp"],
        "delta_fp": kc["fp"] - ka["fp"],
        "delta_fn": kc["fn"] - ka["fn"],
        "entscheidungen": dict(sorted(ent.items())),
        "ergaenzungen": ergaenzt,
        "konflikte": [e for e in entscheidungen
                      if e["entscheidung"] == "konflikt"],
        "entscheidungen_je_zelle": entscheidungen,
    }
    pfad = OUT / "v22p_16_hybrid_vergleich.json"
    pfad.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    sha = hashlib.sha256(pfad.read_bytes()).hexdigest()
    print(json.dumps({k: v for k, v in ergebnis.items()
                      if k not in ("ergaenzungen", "konflikte",
                                   "entscheidungen_je_zelle")},
                     ensure_ascii=False, indent=1))
    print(f"sha256={sha}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
