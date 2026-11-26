"""P2-Schritt 4: getrenntes Scoring (liest Referenzwerte).

Drei getrennte Mengen:
  - SE-Anker (20): Recheneingaben, Regressionstest fuer die Zuordnung
  - XML-Treffer (15): Zahlen, die strukturell im XML stehen (Pruefmenge)
  - uebrige 161: nur zur Information, nicht zum Optimieren

Ausgabe: v22p_02_scoring.json
"""
from __future__ import annotations
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
VOLL = REPO / "public_benchmark/extended_benchmark/runs/v22p_02_zuordnung.jsonl"
ZELLEN = REPO / "analysis/regression_v2_b6g_20261124/v22o_ableitbarkeit/v22o_b_berechenbarkeit.json"
XMLABGLEICH = REPO / "analysis/regression_v2_b6g_20261124/v22o_ableitbarkeit/v22o_a_quellverlust.json"
sys.path.insert(0, str(REPO / "public_benchmark"))

from extended_benchmark.evaluation import fremdzahl_kontrolle, treffermenge  # noqa: E402


def main() -> int:
    zuordnungen = [json.loads(z) for z in VOLL.open(encoding="utf-8")]
    zellen = json.loads(ZELLEN.read_text(encoding="utf-8"))["zeilen"]
    xml = {(z["record_id"], z["field"], z["arm"]): z
           for z in json.loads(XMLABGLEICH.read_text(encoding="utf-8"))["zeilen"]}

    # Anker: geprueft wird die Recheneingabe (SE), nicht der abgeleitete SD-Wert.
    paar = re.compile(r"(-?\d+(?:[.,]\d+)?)\s*[±(]\s*\(?\s*(-?\d+(?:[.,]\d+)?)")
    anker = []
    for z in zellen:
        if z["status"] != "derived":
            continue
        m = paar.search(z["fundstelle"].split(" | ")[-1])
        if not m:
            continue
        anker.append(dict(z, pruefwert=float(m.group(2).replace(",", ".")),
                          erwartete_kennzahl="se"))
    treffer = [z for z in zellen
               if xml.get((z["record_id"], z["field"], z["arm"]), {}).get("im_xml")
               and not xml.get((z["record_id"], z["field"], z["arm"]), {}).get("im_markdown")]
    rest = [z for z in zellen if z not in anker and z not in treffer]

    ergebnis = {
        "zweck": "P2-Scoring; Referenzwerte nur hier",
        "zuordnungen": len(zuordnungen),
        "anker_20": treffermenge(zuordnungen, anker),
        "treffer_15": treffermenge(zuordnungen, treffer),
        "uebrige_161": treffermenge(zuordnungen, rest),
        "fremdzahl": fremdzahl_kontrolle(zuordnungen),
    }
    (OUT / "v22p_02_scoring.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    for name in ("anker_20", "treffer_15", "uebrige_161"):
        m = ergebnis[name]
        print(f"\n{name}: {json.dumps({k: v for k, v in m.items() if k != 'zeilen'}, ensure_ascii=False)}")
        for z in m["zeilen"]:
            if z["kandidaten"]:
                print(f"   {z['record_id']:12} {z['field']:30} gold={z['gold']:>10} "
                      f"erwartet={z['erwartete_kennzahl']:8} gebunden={z['gebunden']} "
                      f"arm={z['arm_korrekt']} kennzahl={z['kennzahl_korrekt']} {z['gefundene_signaturen'][:2]}")
    print("\nfremdzahl:", json.dumps({k: v for k, v in ergebnis["fremdzahl"].items()
                                      if k != "beispiele_konkurrenz"}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
