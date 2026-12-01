#!/usr/bin/env python3
"""Phase 23B: Gegenbeispiele gegen die Kandidatenauswahl.

Der Validator kann nur ablehnen, was seine Regeln verletzt. Diese Faelle
pruefen, ob er auch dann richtig entscheidet, wenn ein falscher Kandidat
vollstaendig kohaerent ist - und ob er sich bei zwei plausiblen Saetzen
enthaelt statt zu raten.
"""

from __future__ import annotations

import json
from pathlib import Path

from phase22_kern import (BASIS, STATISTIK, auswaehlen, konstruiere, resolver,
                          validator)

ZIEL = BASIS / "phase23_vergleich"

V = {"id": "B", "zielgroesse": "policy support", "zeitpunkt": "post",
     "treatment": "AI", "control": "Human", "kontrast": "AI vs. Human",
     "zeilenlabel_soll": "Policy Support", "tabelle_soll": "Table 2",
     "methode": "mean_sd",
     "benoetigt": ["M_treatment", "SD_treatment", "n_treatment",
                   "M_control", "SD_control", "n_control"],
     "erlaubte_statistik": ["M", "SD", "n"], "zulaessige_herkunft": ["berichtet"],
     "vollstaendig": True, "fehlende_angaben": []}


def k(feld, wert, spalte, zeile="Policy Support", zeitpunkt="post",
      herkunft="berichtet", einheit="1-5", tabelle="Table 2"):
    return {"id": f"B#{feld}{spalte}{zeile}", "effekt": "B", "feld": feld,
            "statistik": STATISTIK.get(feld, "unbekannt"), "wert": wert,
            "einheit": einheit, "tabelle": tabelle, "zeile": zeile,
            "spalte": spalte, "zeitpunkt": zeitpunkt, "herkunft": herkunft}


def satz(zeile="Policy Support", tabelle="Table 2", **over):
    """Vollstaendiges, in sich kohaerentes mean_sd-Paar."""
    d = {"M_treatment": k("M_treatment", 4.21, "AI M (SD)", zeile, tabelle=tabelle),
         "SD_treatment": k("SD_treatment", 0.51, "AI M (SD)", zeile, tabelle=tabelle),
         "n_treatment": k("n_treatment", 343, "AI M (SD)", zeile, einheit="n",
                          tabelle=tabelle),
         "M_control": k("M_control", 4.17, "Human M (SD)", zeile, tabelle=tabelle),
         "SD_control": k("SD_control", 0.62, "Human M (SD)", zeile, tabelle=tabelle),
         "n_control": k("n_control", 343, "Human M (SD)", zeile, einheit="n",
                        tabelle=tabelle)}
    d.update(over)
    return list(d.values())


def lauf(name, ks, vertrag=V, erwartung="ablehnung", code=None, werte=None):
    res = resolver(ks, vertrag)
    aus = auswaehlen(ks, vertrag, res)
    urteil = validator(ks, vertrag, res, aus)
    effekt = konstruiere(vertrag, urteil, aus)

    if erwartung == "freigabe":
        ok = urteil["freigabe"] and (werte is None or (
            effekt and abs(effekt["wert"] - werte[0]) < 1e-9
            and abs(effekt["se"] - werte[1]) < 1e-9))
        ist = "freigabe"
    else:
        ok = (not urteil["freigabe"]) and (code is None or code in urteil["codes"])
        ist = "ablehnung" if not urteil["freigabe"] else "freigabe"
    return {"fall": name, "erwartet": erwartung, "eingetreten": ist,
            "erwarteter_code": code, "codes": urteil["codes"],
            "bestanden": ok, "effekt": effekt, "resolver": res["status"]}


def main() -> int:
    ZIEL.mkdir(parents=True, exist_ok=True)
    faelle = [
        lauf("B1 richtige Tabelle, falsche Zeile",
             satz(zeile="Transportation"), code="V4_endpunkt_widerspruch"),

        lauf("B2 richtige Zeile, falscher Zeitpunkt",
             satz(M_treatment=k("M_treatment", 4.21, "AI M (SD)", zeitpunkt="pre")),
             code="V5_zeitpunkt_widerspruch"),

        lauf("B3 richtige Arme, falscher Kontrast",
             satz(M_treatment=k("M_treatment", 4.21, "Chatbot vs. Placebo"),
                  SD_treatment=k("SD_treatment", 0.51, "Chatbot vs. Placebo"),
                  n_treatment=k("n_treatment", 343, "Chatbot vs. Placebo", einheit="n")),
             code="V6_arm_widerspruch"),

        lauf("B4 richtige Statistik, falsches Outcome",
             satz(zeile="Behavioral Intention"), code="V4_endpunkt_widerspruch"),

        # Zwei vollstaendige, kohaerente Saetze in denselben Spalten. Die
        # Vertragszeile entscheidet - hier muss freigegeben werden.
        lauf("B5a zwei kohaerente Saetze, Zeile entscheidet",
             satz() + satz(zeile="Transportation"),
             erwartung="freigabe", werte=(0.04, 0.043348)),

        # Zwei vollstaendige Saetze ohne Zeilenlabel: keine Evidenz, also
        # Enthaltung statt Wahl nach Reihenfolge.
        lauf("B5c zwei kohaerente Saetze ohne Zeilenlabel",
             satz(zeile=None) + satz(zeile=None), code="V4_endpunkt_widerspruch"),

        # Zwei vollstaendige Kontrastspalten: der Resolver muss waehlen.
        lauf("B5b zwei kohaerente Kontrastspalten, eine passt",
             [k("M_diff", 0.014, "Chatbot vs. Human", "Scale DVs",
                tabelle="Table A.11"),
              k("SE_diff", 0.020, "Chatbot vs. Human", "Scale DVs",
                tabelle="Table A.11"),
              k("M_diff", 0.125, "Chatbot vs. Placebo", "Scale DVs",
                tabelle="Table A.11"),
              k("SE_diff", 0.016, "Chatbot vs. Placebo", "Scale DVs",
                tabelle="Table A.11")],
             vertrag=dict(V, treatment="Chatbot", control="Human", methode="md_se",
                          benoetigt=["M_diff", "SE_diff"],
                          erlaubte_statistik=["diff", "SE"],
                          zeilenlabel_soll="Scale DVs", tabelle_soll="Table A.11"),
             erwartung="freigabe", werte=(0.014, 0.020)),
    ]

    bestanden = sum(1 for f in faelle if f["bestanden"])
    out = {"phase": "23B", "faelle": len(faelle), "bestanden": bestanden,
           "fehlgeschlagen": len(faelle) - bestanden, "ergebnisse": faelle}
    (ZIEL / "gegenbeispiele.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    for f in faelle:
        print(f"{'OK ' if f['bestanden'] else 'FEHL'} {f['fall']:<48} "
              f"erwartet={f['erwartet']:<9} eingetreten={f['eingetreten']:<9} "
              f"codes={','.join(f['codes']) or '-'}")
    print(f"\n{bestanden}/{len(faelle)} bestanden")
    return 0 if bestanden == len(faelle) else 1


if __name__ == "__main__":
    raise SystemExit(main())
