#!/usr/bin/env python3
"""Phase 23A: Woher stammt jede Anforderung im Vertrag - und ist er blind?

Klassifikation je Anforderung:
  protokoll              aus der Review-Frage bzw. dem Auswertungsverfahren
  quelle                 aus einer unabhaengig verifizierten Quellenbeschreibung
  unbekannt              nicht belegt
  nur_originalpublikation  nur anhand der Originalpublikation klaerbar

Blindcheck: kein Goldwert aus effects_raw.csv darf im Vertrag stehen.
"""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASIS = ROOT / "data" / "meta_nachbau"
ZIEL = BASIS / "phase23_vergleich"
QUELLEN = BASIS / "arxiv_2512.01431" / "primaerstudien"

PROTOKOLL = ["methode", "benoetigt", "erlaubte_statistik", "zulaessige_herkunft"]
QUELLE = ["zielgroesse", "zeitpunkt", "treatment", "control", "kontrast",
          "zeilenlabel_soll", "tabelle_soll"]

GOLD_SPALTEN = ["M_treatment", "SD_treatment", "n_treatment", "M_control",
                "SD_control", "n_control", "M_diff", "SE_diff", "odds_ratio",
                "CI_lower_or", "CI_upper_or", "F_value", "df"]


def main() -> int:
    ZIEL.mkdir(parents=True, exist_ok=True)
    vertraege = json.loads((ZIEL.parent / "phase22_architektur" / "vertraege.json")
                           .read_text(encoding="utf-8"))
    with (BASIS / "arxiv_2512.01431" / "daten" / "effects_raw.csv").open(
            encoding="utf-8", newline="") as f:
        gold = {f"{z['Study_ID']}/{z['Report_ID']}": z
                for z in csv.DictReader(f, delimiter=";") if z.get("Study_ID")}

    ergebnis, gesamt = {}, {"protokoll": 0, "quelle": 0, "unbekannt": 0,
                            "nur_originalpublikation": 0}
    treffer_gesamt = []

    for ident, v in vertraege.items():
        studie = ident.split("/")[0]
        hat_pdf = (QUELLEN / f"{studie}.pdf").exists()
        anf = {}
        for feld in PROTOKOLL:
            anf[feld] = {"herkunft": "protokoll", "wert": v.get(feld)}
        for feld in QUELLE:
            wert = v.get(feld)
            if wert:
                herkunft = "quelle"
            elif not hat_pdf:
                herkunft = "nur_originalpublikation"
            else:
                herkunft = "unbekannt"
            anf[feld] = {"herkunft": herkunft, "wert": wert}

        zaehl = {k: sum(1 for a in anf.values() if a["herkunft"] == k) for k in gesamt}
        for k, n in zaehl.items():
            gesamt[k] += n

        # Blindcheck: Goldwerte duerfen im Vertrag nicht auftauchen.
        text = json.dumps(v, ensure_ascii=False)
        tokens = set()
        for spalte in GOLD_SPALTEN:
            roh = str(gold[ident].get(spalte) or "").strip()
            if not roh:
                continue
            for t in re.findall(r"-?\d+[.,]\d+", roh):
                t = t.replace(",", ".")
                if len(t.replace(".", "").replace("-", "")) >= 3:
                    tokens.add(t)
        treffer = sorted(t for t in tokens if t in text)
        treffer_gesamt += [{"effekt": ident, "wert": t} for t in treffer]

        ergebnis[ident] = {"anforderungen": anf, "zaehlung": zaehl,
                           "blindcheck": {"geprueft": len(tokens), "treffer": treffer},
                           "hat_pdf": hat_pdf,
                           "vertrag_vollstaendig": v.get("vollstaendig")}

    out = {
        "phase": "23A",
        "definition": {"protokoll": "Review-Frage oder Auswertungsverfahren",
                       "quelle": "unabhaengig verifizierte Quellenbeschreibung (Phase 21)",
                       "unbekannt": "nicht belegt, Quelle vorhanden",
                       "nur_originalpublikation": "kein PDF im Bestand; nur am Original klaerbar"},
        "je_effekt": ergebnis,
        "summe": gesamt,
        "blindcheck": {"goldwerte_im_vertrag": treffer_gesamt,
                       "sauber": not treffer_gesamt},
        "hinweis": "Der Blindcheck prueft nur Ziffernfolgen mit mindestens drei "
                   "Stellen; kurze Zahlen wie Tabellennummern sind ausgenommen.",
    }
    (ZIEL / "vertragsprovenienz.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    print("Effekt       protokoll quelle unbekannt nur_original  blind")
    for ident, e in ergebnis.items():
        z = e["zaehlung"]
        print(f"{ident:<12} {z['protokoll']:>9} {z['quelle']:>6} {z['unbekannt']:>9} "
              f"{z['nur_originalpublikation']:>12}  "
              f"{'sauber' if not e['blindcheck']['treffer'] else 'TREFFER'}")
    print("\nSumme:", gesamt)
    print("Goldwerte im Vertrag:", treffer_gesamt or "keine")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
