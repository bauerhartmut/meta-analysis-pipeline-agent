"""P4a: Kontextinventar der Auditmenge.

Erfasst je Record Register und Tabelle **unabhaengig** voneinander, mit
Fundstellen. Read-only: keine Bewertung, kein Schreibzugriff auf Daten.

Auditmenge: 148 Records mit P2-Zuordnungen, zusaetzlich die 36 Records der
28 Dokumente ohne maschinenlesbare Tabellenzahlen und die Records der beiden
Prioritaetsdokumente (PMC4319071, PMC5976949).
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
from extended_benchmark.zuordnung import baue_graph, erfasse_tabelle, inventar  # noqa: E402

PRIORITAET = ("PMC4319071", "PMC5976949")


def auditmenge() -> tuple[list[dict], set[str]]:
    kontext = json.loads(KONTEXT.read_text(encoding="utf-8"))
    mit_zellen = set(kontext["dokumente_mit_zellen"])
    p2_ids: set[str] = set()
    with P2_JSONL.open(encoding="utf-8") as fh:
        for zeile in fh:
            p2_ids.add(json.loads(zeile)["record_id"])
    records = [r for r in kontext["kontext"]
               if r["dokument"] in mit_zellen or r["dokument"] in PRIORITAET]
    return records, p2_ids


def main() -> int:
    records, p2_ids = auditmenge()
    je_dokument: dict[str, list[dict]] = {}
    for r in records:
        je_dokument.setdefault(r["dokument"], []).append(r)

    eintraege = []
    for dok_id in sorted(je_dokument):
        pfad = XML / f"{dok_id}.xml"
        if not pfad.exists():
            continue
        dokument = lade_dokument(pfad)
        tabellen = [erfasse_tabelle(baue_graph(t)) for t in dokument.tabellen]
        for record in je_dokument[dok_id]:
            daten = inventar(record, tabellen)
            daten["in_p2"] = record["record_id"] in p2_ids
            daten["prioritaet"] = dok_id in PRIORITAET
            eintraege.append(daten)

    ergebnis = {
        "zweck": "P4a: Register und Tabelle getrennt erfasst, ohne Bewertung",
        "records": len(eintraege),
        "davon_in_p2": sum(1 for e in eintraege if e["in_p2"]),
        "dokumente": len({e["dokument"] for e in eintraege}),
        "records_mit_tabellenkandidaten": sum(
            1 for e in eintraege if any(t["armkandidaten"] for t in e["tabellen"])),
        "records_ohne_tabellenkandidaten": sum(
            1 for e in eintraege if not any(t["armkandidaten"] for t in e["tabellen"])),
        "prioritaetsdokumente": list(PRIORITAET),
        "eintraege": eintraege,
    }
    (OUT / "v22p_04_inventar.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: ergebnis[k] for k in (
        "records", "davon_in_p2", "dokumente", "records_mit_tabellenkandidaten",
        "records_ohne_tabellenkandidaten")}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
