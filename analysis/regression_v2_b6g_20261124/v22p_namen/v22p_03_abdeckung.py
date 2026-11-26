"""P3-Vergleich: Aenderung der Abdeckung gegenueber P2.

Rechnet die P2-Zuordnung zweimal: einmal mit den rohen Registernamen (P2) und
einmal mit den in P3 aufgeloesten Tabellennamen als Alias (P3). Nur gebundene
Aufloesungen werden als Alias verwendet. Ausgabe `v22p_03_abdeckung.json`.
"""
from __future__ import annotations
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
XML = REPO / "public_benchmark/raw_data/yun_volltexte_20261121/xml"
KONTEXT = REPO / "analysis/regression_v2_b6g_20261124/v22p_zuordnung/v22p_02_kontext.json"
AUFLOESUNG = OUT / "v22p_03_aufloesung.json"
sys.path.insert(0, str(REPO / "public_benchmark"))

from extended_benchmark.xmlkandidaten import kandidaten_aus_tabelle, lade_dokument  # noqa: E402
from extended_benchmark.zuordnung import baue_graph, entdopple, ordne  # noqa: E402
from extended_benchmark.evaluation import metriken  # noqa: E402


def _alias_index() -> dict[tuple[str, str, str], str]:
    daten = json.loads(AUFLOESUNG.read_text(encoding="utf-8"))
    index = {}
    for z in daten["zuordnungen"]:
        if z["status"] != "bound":
            continue
        index[(z["dokument"], z["rolle"], z["register"].lower())] = z["tabellenname"]
    return index


def main() -> int:
    kontext = json.loads(KONTEXT.read_text(encoding="utf-8"))
    dokumente = set(json.loads(
        (REPO / "analysis/regression_v2_b6g_20261124/v22p_zuordnung/v22p_02_kontext.json")
        .read_text(encoding="utf-8"))["dokumente_mit_zellen"])
    je_dokument: dict[str, list[dict]] = defaultdict(list)
    for r in kontext["kontext"]:
        if r["dokument"] in dokumente:
            je_dokument[r["dokument"]].append(r)
    alias = _alias_index()

    ergebnisse = {}
    for variante in ("p2", "p3"):
        alle: list[dict] = []
        for dok_id in sorted(je_dokument):
            pfad = XML / f"{dok_id}.xml"
            if not pfad.exists():
                continue
            dokument = lade_dokument(pfad)
            tabellen = [(baue_graph(t), kandidaten_aus_tabelle(t)) for t in dokument.tabellen]
            sammlung_dokument = []
            for record in je_dokument[dok_id]:
                arm_namen = [record["intervention"], record["comparator"]]
                rollen = {
                    (record["intervention"] or "").lower(): "intervention",
                    (record["comparator"] or "").lower(): "comparator",
                }
                outcome = record["outcome"]
                if variante == "p3":
                    for feld, name in (("intervention", record["intervention"]),
                                       ("comparator", record["comparator"])):
                        ziel = alias.get((dok_id, feld, (name or "").lower()))
                        if ziel:
                            arm_namen.append(ziel)
                            rollen[ziel.lower()] = feld
                    ziel = alias.get((dok_id, "outcome", (outcome or "").lower()))
                    if ziel:
                        outcome = ziel
                for graph, kandidaten in tabellen:
                    for kandidat in kandidaten:
                        sammlung_dokument.append((record["record_id"],
                                                  ordne(kandidat, graph, arm_namen,
                                                        rollen, outcome)))
            entdopple([z for _, z in sammlung_dokument])
            for record_id, z in sammlung_dokument:
                daten = z.als_dict()
                daten["record_id"] = record_id
                alle.append(daten)
        ergebnisse[variante] = metriken(alle)

    p2, p3 = ergebnisse["p2"], ergebnisse["p3"]
    vergleich = {
        "zweck": "P2 vs P3: gleiche Regeln, P3 mit aufgeloesten Namen als Alias",
        "p2": {k: p2[k] for k in ("status", "abdeckung", "mehrdeutigkeitsanteil",
                                  "ohne_zuordnung", "signaturen", "signaturen_eindeutig")},
        "p3": {k: p3[k] for k in ("status", "abdeckung", "mehrdeutigkeitsanteil",
                                  "ohne_zuordnung", "signaturen", "signaturen_eindeutig")},
        "delta": {
            "gebunden": p3["status"].get("bound", 0) - p2["status"].get("bound", 0),
            "abdeckung": round(p3["abdeckung"] - p2["abdeckung"], 4),
            "unbound": p3["status"].get("unbound", 0) - p2["status"].get("unbound", 0),
        },
        "arm_verteilung_p3": p3["arm"],
        "arm_status_p3": p3["arm_status"],
        "begruendungen_p3": dict(list(p3["begruendungen"].items())[:10]),
    }
    (OUT / "v22p_03_abdeckung.json").write_text(
        json.dumps(vergleich, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: vergleich[k] for k in ("p2", "p3", "delta", "arm_verteilung_p3")},
                     ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
