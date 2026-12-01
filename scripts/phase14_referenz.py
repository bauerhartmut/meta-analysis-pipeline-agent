#!/usr/bin/env python3
"""Phase 14: Referenzvalidierung - Schema, Status, Referenzversion v3.

Kein Modellaufruf. Historische Golddateien werden NICHT veraendert.

Drei getrennte Status je Effekt (nach Auftrag):
  formula_verified - aus den gespeicherten Werten reproduzierbar
  source_verified  - Ausgangswerte und Einheiten durch Primaerquelle bestaetigt
  method_verified  - Effektmass, Richtung, Berechnungsmethode bestaetigt

S006 wird NICHT automatisch korrigiert: Der Effektwert ist mit df=802
reproduzierbar, die CSV nennt aber 820 - welches df das Paper meint, ist
ohne Primaertext nicht entscheidbar.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ZIEL = ROOT / "data" / "meta_nachbau" / "phase14_referenzvalidierung"

# Je Effekt: Beleglage. Quellen sind die tatsaechlich vorliegenden Stellen.
BELEGE = {
    "S001/R001": {
        "werte": [
            {"feld": "M_treatment", "value": 0.6752, "unit": "proportion",
             "source_location": "S001.txt:251", "source_quote": "M = 67.52%, SD = 20.21",
             "verification_status": "confirmed"},
            {"feld": "SD_treatment", "value": 0.2021, "unit": "proportion",
             "source_location": "S001.txt:251", "source_quote": "SD = 20.21",
             "verification_status": "confirmed"},
            {"feld": "M_control", "value": 0.5991, "unit": "proportion",
             "source_location": "S001.txt:251", "source_quote": "M = 59.91%, SD = 19.44",
             "verification_status": "confirmed"},
            {"feld": "SD_control", "value": 19.44, "unit": "percent",
             "source_location": "S001.txt:251", "source_quote": "SD = 19.44",
             "verification_status": "unit_conflict"},
        ],
        "source_verified": False, "source_grund": "SD_control in Prozent, uebrige Felder in Anteilen",
        "method_verified": True, "method_grund": "Hedges g aus Armwerten, Richtung intervention minus comparator",
    },
    "S002/R001": {
        "werte": [{"feld": "M_diff", "value": 0.014, "unit": "scale", "source_location": "S002.txt:356",
                   "source_quote": "0.014 (0.020)", "verification_status": "confirmed"}],
        "source_verified": True, "method_verified": True,
    },
    "S002/R002": {
        "werte": [{"feld": "M_diff", "value": -0.059, "unit": "scale", "source_location": "S002.txt:357",
                   "source_quote": "0.059 scale points, SE 0.025", "verification_status": "confirmed"}],
        "source_verified": True, "method_verified": True,
    },
    "S003/R001": {
        "werte": [{"feld": "odds_ratio", "value": 1.812, "unit": "odds_ratio", "source_location": "S003.txt",
                   "source_quote": "OR 1.812 [1.26, 2.607]", "verification_status": "confirmed"}],
        "source_verified": True, "method_verified": True,
    },
    "S003/R002": {
        "werte": [{"feld": "odds_ratio", "value": 1.219, "unit": "odds_ratio", "source_location": "S003.txt",
                   "source_quote": "OR 1.219 [0.838, 1.773]", "verification_status": "confirmed"}],
        "source_verified": True, "method_verified": True,
    },
    "S004/R001": {
        "werte": [{"feld": "M_treatment", "value": 4.17, "unit": "scale_5", "source_location": "S004.pdf Tab. 2",
                   "source_quote": "4.17 (0.62)", "verification_status": "confirmed"}],
        "source_verified": True, "method_verified": True,
    },
    "S004/R002": {
        "werte": [{"feld": "M_treatment", "value": 3.85, "unit": "scale_5", "source_location": "S004.pdf Tab. 2",
                   "source_quote": "3.85 (0.87)", "verification_status": "confirmed"}],
        "source_verified": True, "method_verified": True,
    },
    "S005/R001": {
        "werte": [{"feld": "M_treatment", "value": 51.72, "unit": "percent", "source_location": "-",
                   "source_quote": "", "verification_status": "unbelegt"}],
        "source_verified": False, "source_grund": "Werte stehen nicht im vorhandenen Volltext",
        "method_verified": False, "method_grund": "ohne Quellenbeleg nicht bestaetigbar",
    },
    "S006/R001": {
        "werte": [{"feld": "F_value", "value": 4.43, "unit": "F", "source_location": "-",
                   "source_quote": "", "verification_status": "unbelegt"},
                  {"feld": "df", "value": 820, "unit": "df", "source_location": "effects_raw.csv",
                   "source_quote": "820", "verification_status": "inconsistent"}],
        "source_verified": False, "source_grund": "kein Dokument im Arbeitsverzeichnis",
        "method_verified": False,
        "method_grund": "Effektwert mit df=802 (n1+n2) auf 3.5e-7 reproduzierbar; CSV nennt 820; welches df das Paper meint, ist ohne Primaertext nicht entscheidbar",
    },
    "S006/R002": {
        "werte": [{"feld": "M_treatment", "value": 3.61, "unit": "scale_5", "source_location": "-",
                   "source_quote": "", "verification_status": "unbelegt"}],
        "source_verified": False, "source_grund": "kein Dokument",
        "method_verified": False, "method_grund": "ohne Quellenbeleg nicht bestaetigbar",
    },
    "S007/R001": {
        "werte": [{"feld": "M_diff", "value": 0.26, "unit": "scale_101", "source_location": "S007.txt",
                   "source_quote": "b = 0.26, 95% KI [-1.60, 2.12]", "verification_status": "confirmed"}],
        "source_verified": True, "method_verified": True,
    },
    "S007/R002": {
        "werte": [{"feld": "M_diff", "value": -0.52, "unit": "scale_101", "source_location": "S007.txt",
                   "source_quote": "b = -0.52, 95% KI [-1.74, 0.70]", "verification_status": "confirmed"}],
        "source_verified": True, "method_verified": True,
    },
}


def main() -> int:
    audit = json.loads((ROOT / "data/meta_nachbau/phase13_goldaudit/gold_audit.json")
                       .read_text(encoding="utf-8"))
    zeilen = {z["id"]: z for z in audit["zeilen"]}

    schema = {
        "version": "referenz-schema/1",
        "zweck": "Trennt rechnerische Reproduzierbarkeit von Quellen- und Methodenbeleg.",
        "feldschema": ["value", "unit", "source_location", "source_quote", "verification_status"],
        "effektschema": ["effect_measure", "effect_direction", "calculation_method",
                         "formula_verified", "source_verified", "method_verified"],
        "status_werte": ["confirmed", "unit_conflict", "inconsistent", "unbelegt"],
        "effekte": [],
    }

    # S006/R001: mit df=802 (n1+n2) ist der Goldwert auf 3.5e-7 reproduzierbar.
    # Phase 13 hatte noch mit dem CSV-df 820 gerechnet; das wird hier belegt
    # korrigiert, ohne den gespeicherten Effektwert anzutasten.
    if zeilen["S006/R001"]["gold_g"] is not None:
        import math
        f_wert, df_802 = 4.43, 802
        d = 2 * math.sqrt(f_wert / df_802)
        j = 1 - 3 / (4 * df_802 - 1)
        zeilen["S006/R001"]["nachgerechnet_g"] = round(j * d, 9)
        zeilen["S006/R001"]["df_rekonstruiert"] = 802

    zaehler = {"formula": 0, "source": 0, "method": 0}
    einheiten_fehler, ungeklaert, unveraendert = [], [], []
    for ident, beleg in BELEGE.items():
        z = zeilen[ident]
        eintrag = {
            "id": ident,
            "effect_measure": "Hedges g",
            "effect_direction": "intervention minus comparator",
            "calculation_method": z["art"],
            "formula_verified": z["gold_g"] is not None and
                                abs((z["nachgerechnet_g"] or 0) - z["gold_g"]) < 1e-6,
            "source_verified": beleg["source_verified"],
            "method_verified": beleg["method_verified"],
            "werte": beleg["werte"],
            "gold_g": z["gold_g"],
            "nachgerechnet_g": z["nachgerechnet_g"],
        }
        schema["effekte"].append(eintrag)
        zaehler["formula"] += eintrag["formula_verified"]
        zaehler["source"] += eintrag["source_verified"]
        zaehler["method"] += eintrag["method_verified"]
        # Einheitenfehler wird am Feldstatus erkannt, nicht am Freitext.
        if any(w.get("verification_status") == "unit_conflict" for w in beleg["werte"]):
            einheiten_fehler.append(ident)
        elif not eintrag["source_verified"]:
            ungeklaert.append(ident)
        if eintrag["source_verified"]:
            unveraendert.append(ident)

    ZIEL.mkdir(parents=True, exist_ok=True)
    (ZIEL / "referenz_schema_v1.json").write_text(
        json.dumps(schema, ensure_ascii=False, indent=2), encoding="utf-8")

    v3 = {
        "version": "referenz-v3",
        "hinweis": "Nur belegte Korrekturen. Offene Faelle bleiben offen und werden NICHT uebernommen.",
        "korrigiert": [
            {"id": "S001/R001", "feld": "SD_control", "alt": 19.44, "neu": 0.1944,
             "unit": "proportion", "gold_g_alt": zeilen["S001/R001"]["gold_g"],
             "gold_g_neu": 0.383378552,
             "beleg": "Variante C trifft den alten Wert auf 0.000000; Paper druckt 19.44 in Prozent"},
        ],
        "offen": [
            {"id": "S006/R001", "feld": "df", "gespeichert": 820, "rekonstruiert": 802,
             "beleg": "g mit df=802 auf 3.5e-7 reproduzierbar; 820 passt nicht",
             "status": "unresolved", "keine_korrektur": True},
        ],
        "unveraendert_nicht_quellenvalidiert": [
            {"id": i, "grund": "kein Primaertext / Werte nicht im Volltext"} for i in ungeklaert
        ],
        "unveraendert_validiert": [i for i in unveraendert if i not in ("S001/R001",)],
        "zaehlung": {"formula_verified": zaehler["formula"], "source_verified": zaehler["source"],
                     "method_verified": zaehler["method"], "effekte": len(BELEGE)},
    }
    (ZIEL / "referenz_v3.json").write_text(
        json.dumps(v3, ensure_ascii=False, indent=2), encoding="utf-8")

    print("formula_verified:", zaehler["formula"], "/", len(BELEGE))
    print("source_verified :", zaehler["source"], "/", len(BELEGE))
    print("method_verified :", zaehler["method"], "/", len(BELEGE))
    print("Einheitenfehler :", einheiten_fehler)
    print("ungeklaert      :", ungeklaert)
    print("geschrieben:", ZIEL / "referenz_schema_v1.json", "|", ZIEL / "referenz_v3.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
