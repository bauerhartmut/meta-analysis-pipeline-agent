"""Auftrag P, P0: die 20 Ableitungen aus V2.2-O reproduzieren.

Nimmt die Evidenzzelle aus der gespeicherten Fundstelle, rechnet mit
`derive.leite_ab` nach und vergleicht mit dem gespeicherten Wert.

Grenze: `n` kommt hier noch aus der Goldzeile. Fuer eine Reproduktionspruefung
ist das zulaessig; P1/P2 muessen n aus dem Dokument holen. Kein Gold bei der
Formelwahl, kein Netz.
"""
from __future__ import annotations
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
QUELLE = REPO / "analysis/regression_v2_b6g_20261124/v22o_ableitbarkeit/v22o_b_berechenbarkeit.json"
sys.path.insert(0, str(REPO / "public_benchmark"))

from extended_benchmark.derive import (  # noqa: E402
    Fundstelle, Statistik, Zahl, halbbreite_aus_text, leite_ab,
)

PAAR = re.compile(r"(-?\d+(?:[.,]\d+)?)\s*[±(]\s*\(?\s*(-?\d+(?:[.,]\d+)?)")


def main() -> int:
    daten = json.loads(QUELLE.read_text(encoding="utf-8"))
    abgeleitet = [z for z in daten["zeilen"] if z["status"] == "derived"]

    zeilen = []
    for z in abgeleitet:
        # Fundstelle hat die Form "Label | Zelltext"; der Zelltext traegt die SE.
        zelltext = z["fundstelle"].split(" | ")[-1] if " | " in z["fundstelle"] else ""
        m = PAAR.search(zelltext)
        if not m or z["n_aus_gold"] is None:
            zeilen.append({"record_id": z["record_id"], "field": z["field"],
                           "reproduziert": False, "grund": "Evidenz nicht parsebar"})
            continue
        se = m.group(2)
        fund = Fundstelle(z["dokument_id"], "markdown_tabelle", z["label"], zelltext)
        stat = Statistik(z["arm"], {
            "se": Zahl(float(se.replace(",", ".")), fund, halbbreite_aus_text(se)),
            "n": Zahl(float(z["n_aus_gold"]), fund, 0.5),
        })
        neu = leite_ab("standard_deviation", stat)
        gleich = (neu.status == "derived" and neu.wert is not None
                  and abs(neu.wert - z["wert"]) <= 1e-9 * max(1.0, abs(z["wert"])))
        zeilen.append({
            "record_id": z["record_id"], "split": z["split"], "field": z["field"],
            "arm": z["arm"], "gold": z["gold_value"], "gespeichert": z["wert"],
            "nachgerechnet": neu.wert, "formel_id": neu.formel_id,
            "se": se, "n": z["n_aus_gold"], "evidenz": zelltext[:120],
            "reproduziert": gleich,
            "innerhalb_rundung": (neu.intervall[0] <= float(z["gold_value"]) <= neu.intervall[1])
            if neu.intervall else None,
        })

    ok = sum(1 for z in zeilen if z["reproduziert"])
    innerhalb = sum(1 for z in zeilen if z.get("innerhalb_rundung") is True)
    ergebnis = {
        "zweck": "P0: Ableitungen aus ihrer Evidenz deterministisch nachrechnen",
        "quelle": str(QUELLE.relative_to(REPO)),
        "zellen": len(abgeleitet),
        "reproduziert": ok,
        "innerhalb_rundung": innerhalb,
        "hinweis": "n stammt in P0 aus der Goldzeile; das ist eine Reproduktions-, keine Extraktionspruefung.",
        "zeilen": zeilen,
    }
    (OUT / "v22p_00_reproduktion.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: ergebnis[k] for k in ("zellen", "reproduziert", "innerhalb_rundung")},
                     ensure_ascii=False, indent=1))
    for z in zeilen:
        if not z["reproduziert"]:
            print("  ABWEICHUNG", z)
    return 0 if ok == len(abgeleitet) else 1


if __name__ == "__main__":
    raise SystemExit(main())
