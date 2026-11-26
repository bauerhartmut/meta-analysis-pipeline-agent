"""P4b/P4c: priorisiertes Audit und Klassifikation.

Reihenfolge: PMC4319071, PMC5976949, dann alle uebrigen Records. Je Record genau
ein Status mit Begruendung und Quellenfundstelle. Read-only.
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
XML = REPO / "public_benchmark/raw_data/yun_volltexte_20261121/xml"
KONTEXT = REPO / "analysis/regression_v2_b6g_20261124/v22p_zuordnung/v22p_02_kontext.json"
P2_JSONL = REPO / "public_benchmark/extended_benchmark/runs/v22p_02_zuordnung.jsonl"
sys.path.insert(0, str(REPO / "public_benchmark"))

from extended_benchmark.xmlkandidaten import lade_dokument  # noqa: E402
from extended_benchmark.zuordnung import baue_graph, erfasse_tabelle, klassifiziere  # noqa: E402
from extended_benchmark.zuordnung.kontext_audit import RANG, prioritaet  # noqa: E402

PRIORITAET = ("PMC4319071", "PMC5976949")


def main() -> int:
    kontext = json.loads(KONTEXT.read_text(encoding="utf-8"))
    mit_zellen = set(kontext["dokumente_mit_zellen"])
    p2_ids: set[str] = set()
    with P2_JSONL.open(encoding="utf-8") as fh:
        for zeile in fh:
            p2_ids.add(json.loads(zeile)["record_id"])
    records = [r for r in kontext["kontext"]
               if r["dokument"] in mit_zellen or r["dokument"] in PRIORITAET]

    je_dokument: dict[str, list[dict]] = {}
    for r in records:
        je_dokument.setdefault(r["dokument"], []).append(r)

    befunde = []
    for dok_id in sorted(je_dokument):
        pfad = XML / f"{dok_id}.xml"
        if not pfad.exists():
            continue
        dokument = lade_dokument(pfad)
        tabellen = [erfasse_tabelle(baue_graph(t)) for t in dokument.tabellen]
        for record in je_dokument[dok_id]:
            befund = klassifiziere(record, tabellen)
            daten = befund.als_dict()
            daten["in_p2"] = record["record_id"] in p2_ids
            daten["prioritaet"] = dok_id in PRIORITAET
            befunde.append(daten)

    befunde.sort(key=lambda b: (prioritaet_rang(b), b["record_id"]))
    ergebnis = {
        "zweck": "P4b/P4c: Audit je Record, genau ein Status",
        "reihenfolge": "PMC4319071, PMC5976949, dann uebrige Records",
        "records": len(befunde),
        "davon_in_p2": sum(1 for b in befunde if b["in_p2"]),
        "status": {},
        "befunde": befunde,
    }
    from collections import Counter
    ergebnis["status"] = dict(Counter(b["status"] for b in befunde))
    (OUT / "v22p_04_klassifikation.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")

    for b in befunde[:10]:
        print(f"{b['dokument']:12} {b['record_id']:14} {b['status']:22} {b['begruendung'][:90]}")
    print(json.dumps(ergebnis["status"], ensure_ascii=False, indent=1))
    return 0


def prioritaet_rang(befund: dict) -> int:
    return {"PMC4319071": 0, "PMC5976949": 1}.get(befund["dokument"], 2)


if __name__ == "__main__":
    raise SystemExit(main())
