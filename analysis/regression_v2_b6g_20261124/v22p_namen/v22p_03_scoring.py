"""P3-Scoring: einzige Stelle mit Referenzwerten.

Die 20 SE-Anker bleiben Regressionstest (Recheneingabe, erwartete Kennzahl ``se``).
Die 15 XML-Treffer bleiben getrennte Pruefmenge. Ausgabe `v22p_03_scoring.json`.
"""
from __future__ import annotations
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
XML = REPO / "public_benchmark/raw_data/yun_volltexte_20261121/xml"
KONTEXT = REPO / "analysis/regression_v2_b6g_20261124/v22p_zuordnung/v22p_02_kontext.json"
AUFLOESUNG = OUT / "v22p_03_aufloesung.json"
ZELLEN = REPO / "analysis/regression_v2_b6g_20261124/v22o_ableitbarkeit/v22o_b_berechenbarkeit.json"
XMLABGLEICH = REPO / "analysis/regression_v2_b6g_20261124/v22o_ableitbarkeit/v22o_a_quellverlust.json"
sys.path.insert(0, str(REPO / "public_benchmark"))

from extended_benchmark.xmlkandidaten import kandidaten_aus_tabelle, lade_dokument  # noqa: E402
from extended_benchmark.zuordnung import baue_graph, entdopple, ordne  # noqa: E402
from extended_benchmark.evaluation import treffermenge  # noqa: E402


def _alias_index() -> dict[tuple[str, str, str], str]:
    daten = json.loads(AUFLOESUNG.read_text(encoding="utf-8"))
    return {(z["dokument"], z["rolle"], z["register"].lower()): z["tabellenname"]
            for z in daten["zuordnungen"] if z["status"] == "bound"}


def main() -> int:
    kontext = json.loads(KONTEXT.read_text(encoding="utf-8"))
    alias = _alias_index()
    je_dokument: dict[str, list[dict]] = {}
    for r in kontext["kontext"]:
        je_dokument.setdefault(r["dokument"], []).append(r)

    zuordnungen: list[dict] = []
    for dok_id in sorted(je_dokument):
        pfad = XML / f"{dok_id}.xml"
        if not pfad.exists():
            continue
        dokument = lade_dokument(pfad)
        tabellen = [(baue_graph(t), kandidaten_aus_tabelle(t)) for t in dokument.tabellen]
        for record in je_dokument[dok_id]:
            arm_namen = [record["intervention"], record["comparator"]]
            rollen = {(record["intervention"] or "").lower(): "intervention",
                      (record["comparator"] or "").lower(): "comparator"}
            outcome = record["outcome"]
            for feld, name in (("intervention", record["intervention"]),
                               ("comparator", record["comparator"])):
                ziel = alias.get((dok_id, feld, (name or "").lower()))
                if ziel:
                    arm_namen.append(ziel)
                    rollen[ziel.lower()] = feld
            ziel = alias.get((dok_id, "outcome", (outcome or "").lower()))
            if ziel:
                outcome = ziel
            sammlung = []
            for graph, kandidaten in tabellen:
                for kandidat in kandidaten:
                    sammlung.append(ordne(kandidat, graph, arm_namen, rollen, outcome))
            entdopple(sammlung)
            for z in sammlung:
                daten = z.als_dict()
                daten["record_id"] = record["record_id"]
                zuordnungen.append(daten)

    zellen = json.loads(ZELLEN.read_text(encoding="utf-8"))["zeilen"]
    xml = {(z["record_id"], z["field"], z["arm"]): z
           for z in json.loads(XMLABGLEICH.read_text(encoding="utf-8"))["zeilen"]}
    paar = re.compile(r"(-?\d+(?:[.,]\d+)?)\s*[±(]\s*\(?\s*(-?\d+(?:[.,]\d+)?)")

    anker = []
    for z in zellen:
        if z["status"] != "derived":
            continue
        m = paar.search(z["fundstelle"].split(" | ")[-1])
        if m:
            anker.append(dict(z, pruefwert=float(m.group(2).replace(",", ".")),
                              erwartete_kennzahl="se"))
    treffer = [z for z in zellen
               if xml.get((z["record_id"], z["field"], z["arm"]), {}).get("im_xml")
               and not xml.get((z["record_id"], z["field"], z["arm"]), {}).get("im_markdown")]

    ergebnis = {
        "zweck": "P3-Scoring mit aufgeloesten Namen; Referenzwerte nur hier",
        "zuordnungen": len(zuordnungen),
        "anker_20": treffermenge(zuordnungen, anker),
        "treffer_15": treffermenge(zuordnungen, treffer),
    }
    (OUT / "v22p_03_scoring.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    for name in ("anker_20", "treffer_15"):
        m = ergebnis[name]
        print(name, json.dumps({k: v for k, v in m.items() if k != "zeilen"}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
