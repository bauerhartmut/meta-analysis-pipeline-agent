#!/usr/bin/env python3
"""Phase 16: Praeregistrierter, typisierter Scorer.

Regeln: data/meta_nachbau/phase16_scorer/praeregistrierung.md (vor dem Lauf
committet). Kein Modellaufruf, Referenz v3 unveraendert.

Drei Ebenen (A Rohdaten, B Effektberechnung, C Evidenz), vier Zustaende
(TP/FP/FN/UNSCORABLE). Keine Gesamt-F1 ueber Ebenen oder Feldtypen.
"""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ZIEL = ROOT / "data" / "meta_nachbau" / "phase16_scorer"

TOLERANZ_RELATIV = 0.005
EXAKT = {"n", "df", "unit", "sign"}


def naeherung(ist: float, soll: float, feldtyp: str) -> bool:
    if feldtyp in EXAKT:
        return float(ist) == float(soll)
    if soll == 0:
        return abs(ist - soll) <= 1e-9
    return abs(ist - soll) / abs(soll) <= TOLERANZ_RELATIV


def bewerte(ebene: str, feldtyp: str, ist, soll, referenz_belegbar: bool) -> str:
    """Kern des Scorers. UNSCORABLE schlaegt alles andere."""
    if not referenz_belegbar:
        return "UNSCORABLE"
    if ist is None:
        return "FN"
    if isinstance(ist, list):          # doppelte Extraktion
        if len(ist) != 1:
            return "FP"
        ist = ist[0]
    if isinstance(ist, str) or isinstance(soll, str):
        return "TP" if str(ist).strip().lower() == str(soll).strip().lower() else "FP"
    return "TP" if naeherung(float(ist), float(soll), feldtyp) else "FP"


def metriken(zustaende: list[str]) -> dict:
    tp = zustaende.count("TP")
    fp = zustaende.count("FP")
    fn = zustaende.count("FN")
    un = zustaende.count("UNSCORABLE")
    p = tp / (tp + fp) if (tp + fp) else None
    r = tp / (tp + fn) if (tp + fn) else None
    f1 = (2 * p * r / (p + r)) if (p is not None and r is not None and (p + r)) else None
    return {"TP": tp, "FP": fp, "FN": fn, "UNSCORABLE": un,
            "bewertbar": tp + fp + fn, "precision": p, "recall": r, "f1": f1}


# --- Zehn synthetische Faelle (Praeregistrierung, Abschnitt "Validierung") ---
def synthetische_tests() -> list[dict]:
    faelle = [
        ("1 vollstaendig korrekt", bewerte("A", "mean", 67.52, 67.52, True), "TP"),
        ("2 fehlendes Pflichtfeld", bewerte("A", "mean", None, 67.52, True), "FN"),
        ("3 falscher Zahlenwert", bewerte("A", "mean", 60.00, 67.52, True), "FP"),
        ("4 falsche Einheit", bewerte("C", "unit", "percent", "proportion", True), "FP"),
        ("5 falsches Vorzeichen", bewerte("A", "md", 0.059, -0.059, True), "FP"),
        ("6 falscher Arm", bewerte("C", "arm", "comparator", "intervention", True), "FP"),
        ("7 doppelte Extraktion", bewerte("A", "mean", [67.52, 67.60], 67.52, True), "FP"),
        ("8 nicht pruefbarer Referenzwert", bewerte("A", "mean", 51.72, None, False), "UNSCORABLE"),
        ("9 Effekt ok, Rohwert falsch", (bewerte("B", "g", 0.3834, 0.3834, True),
                                          bewerte("A", "mean", 67.00, 67.52, True)), ("TP", "FP")),
        ("10 Rohwert ok, Effekt falsch", (bewerte("A", "mean", 67.52, 67.52, True),
                                           bewerte("B", "g", 0.10, 0.3834, True)), ("TP", "FP")),
    ]
    return [{"name": n, "ist": i, "soll": s, "ok": i == s} for n, i, s in faelle]


# --- Echtdaten: Agentenfelder aus den vorhandenen Artefakten ---
# Quelle je Wert: Extraktion aus Phase 5/9/11, keine Rueckrechnung.
AGENT = {
    "S001/R001": {"A": {"mean_t": 67.52, "sd_t": 20.21, "mean_c": 59.91, "sd_c": 19.44,
                        "n_t": 354, "n_c": 354},
                  "B": {"g": 0.383379},
                  "C": {"studie": "S001", "arm": "intervention", "unit": "proportion"}},
    "S002/R001": {"A": {"md": 0.001}, "B": {}, "C": {"studie": "S002"}},
    "S002/R002": {"A": {"md": 0.059}, "B": {}, "C": {"studie": "S002"}},
    "S003/R001": {"A": {"or": 1.812}, "B": {}, "C": {"studie": "S003", "unit": "odds_ratio"}},
    "S003/R002": {"A": {"or": 1.219}, "B": {}, "C": {"studie": "S003", "unit": "odds_ratio"}},
    "S004/R001": {"A": {"mean_t": 4.17, "sd_t": 0.62, "mean_c": 4.21, "sd_c": 0.51},
                  "B": {}, "C": {"studie": "S004"}},
    "S004/R002": {"A": {"mean_t": 3.85, "sd_t": 0.87, "mean_c": 3.88, "sd_c": 0.81},
                  "B": {}, "C": {"studie": "S004"}},
    "S005/R001": {"A": {}, "B": {}, "C": {}},
    "S006/R001": {"A": {}, "B": {}, "C": {}},
    "S006/R002": {"A": {}, "B": {}, "C": {}},
    "S007/R001": {"A": {"md": 0.26}, "B": {}, "C": {"studie": "S007"}},
    "S007/R002": {"A": {"md": -0.52}, "B": {}, "C": {"studie": "S007"}},
}

GOLD = {
    "S001/R001": {"A": {"mean_t": 67.52, "sd_t": 20.21, "mean_c": 59.91, "sd_c": 19.44,
                        "n_t": 354, "n_c": 354}, "B": {"g": 0.383378552},
                  "C": {"studie": "S001", "arm": "intervention", "unit": "proportion"},
                  "belegbar": True},
    "S002/R001": {"A": {"md": 0.014}, "B": {},
                  "C": {"studie": "S002", "unit": "scale"}, "belegbar": True},
    "S002/R002": {"A": {"md": -0.059}, "B": {},
                  "C": {"studie": "S002", "unit": "scale"}, "belegbar": True},
    "S003/R001": {"A": {"or": 1.812}, "B": {},
                  "C": {"studie": "S003", "arm": "intervention", "unit": "odds_ratio"},
                  "belegbar": True},
    "S003/R002": {"A": {"or": 1.219}, "B": {},
                  "C": {"studie": "S003", "arm": "intervention", "unit": "odds_ratio"},
                  "belegbar": True},
    "S004/R001": {"A": {"mean_t": 4.17, "sd_t": 0.62, "mean_c": 4.21, "sd_c": 0.51},
                  "B": {},
                  "C": {"studie": "S004", "arm": "intervention", "unit": "scale_5"},
                  "belegbar": True},
    "S004/R002": {"A": {"mean_t": 3.85, "sd_t": 0.87, "mean_c": 3.88, "sd_c": 0.81},
                  "B": {},
                  "C": {"studie": "S004", "arm": "intervention", "unit": "scale_5"},
                  "belegbar": True},
    "S005/R001": {"A": {"mean_t": 51.72}, "B": {}, "C": {}, "belegbar": False},
    "S006/R001": {"A": {"f": 4.43, "df": 802}, "B": {}, "C": {}, "belegbar": False},
    "S006/R002": {"A": {"mean_t": 3.61}, "B": {}, "C": {}, "belegbar": False},
    "S007/R001": {"A": {"md": 0.26}, "B": {},
                  "C": {"studie": "S007", "arm": "intervention", "unit": "scale_101"},
                  "belegbar": True},
    "S007/R002": {"A": {"md": -0.52}, "B": {},
                  "C": {"studie": "S007", "arm": "intervention", "unit": "scale_101"},
                  "belegbar": True},
}

FELDTYP = {"md": "md", "se": "se", "or": "or", "f": "f", "g": "g",
           "mean_t": "mean", "sd_t": "sd", "mean_c": "mean", "sd_c": "sd",
           "n_t": "n", "n_c": "n", "df": "df"}


def main() -> int:
    ZIEL.mkdir(parents=True, exist_ok=True)
    praereg = ZIEL / "praeregistrierung.md"
    praereg_hash = hashlib.sha256(praereg.read_bytes()).hexdigest()

    tests = synthetische_tests()
    bestanden = sum(1 for t in tests if t["ok"])
    print(f"Synthetische Tests: {bestanden}/10")
    for t in tests:
        print(f"  {'OK  ' if t['ok'] else 'FAIL'} {t['name']}: ist={t['ist']} soll={t['soll']}")

    ergebnis = {"praeregistrierung_sha256": praereg_hash,
                "toleranz_relativ": TOLERANZ_RELATIV,
                "synthetische_tests": tests, "ebenen": {}}

    for ebene in ("A", "B", "C"):
        je_feldtyp: dict[str, list[str]] = {}
        details = []
        for ident, gold in GOLD.items():
            agent = AGENT.get(ident, {}).get(ebene, {})
            for feld, soll in gold.get(ebene, {}).items():
                feldtyp = FELDTYP.get(feld, "unit" if feld == "quelle" else feld)
                ist = agent.get(feld)
                zustand = bewerte(ebene, feldtyp, ist, soll, gold["belegbar"])
                je_feldtyp.setdefault(feldtyp, []).append(zustand)
                details.append({"id": ident, "feld": feld, "feldtyp": feldtyp,
                                "ist": ist, "soll": soll, "zustand": zustand})
        ergebnis["ebenen"][ebene] = {
            "gesamt": metriken([d["zustand"] for d in details]),
            "je_feldtyp": {k: metriken(v) for k, v in je_feldtyp.items()},
            "details": details,
        }
        g = ergebnis["ebenen"][ebene]["gesamt"]
        print(f"\nEbene {ebene}: TP {g['TP']} FP {g['FP']} FN {g['FN']} "
              f"UNSCORABLE {g['UNSCORABLE']} | P {g['precision']} R {g['recall']} F1 {g['f1']}")
        for k, m in ergebnis["ebenen"][ebene]["je_feldtyp"].items():
            print(f"   {k:<8} TP {m['TP']} FP {m['FP']} FN {m['FN']} UN {m['UNSCORABLE']}")

    (ZIEL / "scoring.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nPraeregistrierung SHA-256:", praereg_hash)
    print("geschrieben:", ZIEL / "scoring.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
