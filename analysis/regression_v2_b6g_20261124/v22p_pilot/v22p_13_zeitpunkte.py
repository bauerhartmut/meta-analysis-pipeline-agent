"""Zeitpunktherkun fuer die 20 Anker (reine Diagnose, read-only).

Drei Ebenen getrennt:

    quelldokument   Zeitlabels in der Tabelle des Dokuments
    record          Feld ``timepoint`` im Benchmark-Record (Annotation)
    gold            Zeitpunkt im Goldstandard

Es wird nichts zugeordnet, kein Schema geaendert, kein Modell aufgerufen.

Ausgabe: v22p_13_zeitpunkte.json
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
DIAGNOSE = OUT / "v22p_11_armdiagnose.json"
RECORDS = REPO / "public_benchmark/extended_benchmark/records/yun.jsonl"
XML = REPO / "public_benchmark/raw_data/yun_volltexte_20261121/xml"
sys.path.insert(0, str(REPO / "public_benchmark"))

from extended_benchmark.xmlkandidaten import lade_dokument  # noqa: E402
from extended_benchmark.zuordnung import baue_graph  # noqa: E402

ZEIT = re.compile(
    r"(baseline|\bpre\b|\bpost\b|post[\s-]?test|pre[\s-]?test|follow[\s-]?up|end of (study|treatment|intervention)"
    r"|\b\d+[\s-]*(day|week|month|year)s?\b"
    r"|\b(day|week|month|year)[\s-]*\d+\b"
    r"|\b(one|two|three|four|six|eight|twelve)[\s-]*(day|week|month|year)s?\b)",
    re.IGNORECASE,
)


def _norm(text: str) -> str:
    return " ".join((text or "").lower().split())


def _zeitlabels(dokument, tabelle_id: str) -> list[str]:
    for tabelle in dokument.tabellen:
        if tabelle.tabelle_id != tabelle_id:
            continue
        gesehen: list[str] = []
        kandidaten: list[str] = []
        graph = baue_graph(tabelle)
        for spalte in range(tabelle.spalten_anzahl):
            kandidaten.extend(t for t in tabelle.header_kette(spalte) if t)
        kandidaten.extend(graph.gruppe_je_zeile.values())
        kandidaten.extend(
            graph.label_je_zeile.get(z, "") for z in tabelle.datenzeilen)
        for text in kandidaten:
            if text and ZEIT.search(text) and text not in gesehen:
                gesehen.append(" ".join(text.split()))
        return gesehen
    return []


def _caption_zeit(dokument, tabelle_id: str) -> tuple[bool, str]:
    for tabelle in dokument.tabellen:
        if tabelle.tabelle_id == tabelle_id:
            caption = " ".join((tabelle.caption or "").split())
            return (bool(ZEIT.search(caption)), caption[:160])
    return (False, "")


def main() -> int:
    diagnose = json.loads(DIAGNOSE.read_text(encoding="utf-8"))
    records = {}
    for zeile in RECORDS.read_text(encoding="utf-8").splitlines():
        if zeile.strip():
            r = json.loads(zeile)
            records[r["record_id"]] = r

    dokumente = {}
    zeilen = []
    for f in diagnose["faelle"]:
        rid = f["record_id"]
        record = records.get(rid, {})
        dok_id = (record.get("document") or {}).get("id", "")
        if dok_id and dok_id not in dokumente:
            pfad = XML / f"{dok_id}.xml"
            dokumente[dok_id] = lade_dokument(pfad) if pfad.exists() else None
        dok = dokumente.get(dok_id)
        zeitpunkte = _zeitlabels(dok, f["tabelle"]) if dok else []
        caption_hat_zeit, caption = _caption_zeit(dok, f["tabelle"]) if dok else (False, "")

        tp = record.get("timepoint") or {}
        ziel_record = str(tp.get("target") or "").strip()
        gold = record.get("gold") or {}
        gold_zeit = any("time" in str(k).lower() for k in gold)

        eindeutig = "nein"
        if ziel_record and len(zeitpunkte) == 1:
            eindeutig = "ja" if _norm(ziel_record) == _norm(zeitpunkte[0]) else "nein"
        elif ziel_record and len(zeitpunkte) > 1:
            eindeutig = "nein"

        zeilen.append({
            "record_id": rid,
            "arm": f["arm"],
            "tabelle": f["tabelle"],
            "dokument": dok_id,
            "zielzeitpunkt_record": ziel_record or None,
            "zielzeitpunkt_gold": None if not gold_zeit else "vorhanden",
            "zeitpunkte_tabelle": zeitpunkte,
            "zeitpunkt_in_caption": caption_hat_zeit,
            "caption": caption,
            "anzahl_tabellenzeitpunkte": len(zeitpunkte),
            "mehrere_follow_ups": len(zeitpunkte) > 1,
            "eindeutig_zuordenbar": eindeutig,
        })

    ergebnis = {
        "zweck": "Zeitpunktherkun der 20 Anker, read-only",
        "hinweis": "keine Zuordnung, kein Schemaeingriff, kein Modellaufruf",
        "faelle": len(zeilen),
        "record_mit_zielzeitpunkt": sum(1 for z in zeilen if z["zielzeitpunkt_record"]),
        "gold_mit_zeitpunkt": sum(1 for z in zeilen if z["zielzeitpunkt_gold"]),
        "mehrere_follow_ups": sum(1 for z in zeilen if z["mehrere_follow_ups"]),
        "ohne_tabellenzeitpunkt": sum(1 for z in zeilen if not z["zeitpunkte_tabelle"]),
        "davon_caption_mit_zeit": sum(
            1 for z in zeilen
            if not z["zeitpunkte_tabelle"] and z["zeitpunkt_in_caption"]),
        "eindeutig_zuordenbar": sum(1 for z in zeilen if z["eindeutig_zuordenbar"] == "ja"),
        "einzelfaelle": zeilen,
    }
    (OUT / "v22p_13_zeitpunkte.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in ergebnis.items() if k != "einzelfaelle"},
                     ensure_ascii=False, indent=1))
    for z in zeilen:
        print(f"  {z['record_id']:12} {z['arm']:12} {z['tabelle']:16} "
              f"record={str(z['zielzeitpunkt_record'])[:12]:12} "
              f"n={z['anzahl_tabellenzeitpunkte']} cap={z['zeitpunkt_in_caption']} "
              f"{z['zeitpunkte_tabelle'][:3]} "
              f"eindeutig={z['eindeutig_zuordenbar']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
