"""Auftrag P1: numerische Kandidaten aus allen XML-Dokumenten (referenzwertfrei).

Liest ausschliesslich `public_benchmark/raw_data/yun_volltexte_20261121/xml`.
Kennt keine Record-Datei und keine Referenzwerte; die Zuordnung zur
Zellenliste passiert erst im getrennten Scoring (`v22p_01_pruefset.py`).

Ausgaben:
  - public_benchmark/extended_benchmark/runs/v22p_01_kandidaten.jsonl (voll, gitignoriert)
  - v22p_01_struktur.json (Metriken, kompakt)
  - v22p_01_kandidaten_stichprobe.json (400 Kandidaten, Seed)
"""
from __future__ import annotations
import json
import random
import sys
from collections import Counter
from dataclasses import asdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
XML = REPO / "public_benchmark/raw_data/yun_volltexte_20261121/xml"
VOLL = REPO / "public_benchmark/extended_benchmark/runs/v22p_01_kandidaten.jsonl"
SEED = 20261126
STICHPROBE = 400
sys.path.insert(0, str(REPO / "public_benchmark"))

from extended_benchmark.xmlkandidaten import (  # noqa: E402
    kandidaten_aus_dokument, lade_dokument, struktur_bericht,
)


def main() -> int:
    pfade = sorted(XML.glob("*.xml"))
    dokumente = [lade_dokument(p) for p in pfade]
    kandidaten = []
    for dok in dokumente:
        kandidaten.extend(kandidaten_aus_dokument(dok))

    VOLL.parent.mkdir(parents=True, exist_ok=True)
    with VOLL.open("w", encoding="utf-8") as fh:
        for k in kandidaten:
            fh.write(json.dumps(k.als_dict(), ensure_ascii=False) + "\n")

    bericht = struktur_bericht(dokumente)
    tabellen = bericht.tabellen
    metriken = {
        "dokumente_verarbeitet": len(dokumente),
        "dokumente_mit_warnung": bericht.dokumente_mit_warnung,
        "tabellen_erkannt": tabellen,
        "tabellen_ok": bericht.tabellen_ok,
        "tabellen_warnung": bericht.tabellen_warnung,
        "tabellen_defekt": bericht.tabellen_defekt,
        "tabellen_ohne_header": bericht.tabellen_ohne_header,
        "tabellen_mit_spanne": bericht.tabellen_mit_spanne,
        "tabellen_nur_grafik": bericht.tabellen_nur_grafik,
        "rasterzellen": bericht.cellen,
        "kandidaten": bericht.kandidaten,
        "kandidaten_mit_headerkette": bericht.kandidaten_mit_headerkette,
        "kandidaten_mit_statistik_label": bericht.kandidaten_mit_statistik_label,
        "header_accuracy": round(bericht.kandidaten_mit_headerkette / bericht.kandidaten, 4)
        if bericht.kandidaten else 0.0,
        "strukturelle_integritaet": round(bericht.tabellen_ok / tabellen, 4) if tabellen else 0.0,
        "parsing_fehlerrate_dokumente": round(bericht.dokumente_mit_warnung / len(dokumente), 4)
        if dokumente else 0.0,
        "parsing_fehlerrate_tabellen": round(bericht.tabellen_defekt / tabellen, 4) if tabellen else 0.0,
        "warnungen": dict(sorted(bericht.warnungen.items(), key=lambda kv: -kv[1])),
        "kandidaten_je_tabelle": round(bericht.kandidaten / tabellen, 1) if tabellen else 0.0,
        "vollstaendige_datei": str(VOLL.relative_to(REPO)),
        "status_je_tabelle": dict(Counter(t.status for d in dokumente for t in d.tabellen)),
        "je_dokument": bericht.je_dokument,
    }
    (OUT / "v22p_01_struktur.json").write_text(
        json.dumps(metriken, ensure_ascii=False, indent=2), encoding="utf-8")

    rng = random.Random(SEED)
    probe = rng.sample(kandidaten, min(STICHPROBE, len(kandidaten))) if kandidaten else []
    (OUT / "v22p_01_kandidaten_stichprobe.json").write_text(json.dumps(
        {"seed": SEED, "kandidaten": len(kandidaten), "stichprobe": STICHPROBE,
         "zeilen": [k.als_dict() for k in probe]}, ensure_ascii=False, indent=2), encoding="utf-8")

    kurz = {k: metriken[k] for k in (
        "dokumente_verarbeitet", "tabellen_erkannt", "tabellen_ok", "tabellen_warnung",
        "tabellen_defekt", "kandidaten", "header_accuracy", "strukturelle_integritaet",
        "parsing_fehlerrate_dokumente")}
    print(json.dumps(kurz, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
