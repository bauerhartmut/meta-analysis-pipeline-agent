"""P3a-Lauf: Namenskandidaten sammeln und zaehlen.

Liest den P2-Kontext (nur Registerfelder) und die XML-Tabellen der 28 Dokumente.
Schreibt `v22p_03_kandidaten.json` mit Zaehlungen je Quelle und Stichproben.
"""
from __future__ import annotations
import json
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
XML = REPO / "public_benchmark/raw_data/yun_volltexte_20261121/xml"
KONTEXT = REPO / "analysis/regression_v2_b6g_20261124/v22p_zuordnung/v22p_02_kontext.json"
sys.path.insert(0, str(REPO / "public_benchmark"))

from extended_benchmark.xmlkandidaten import lade_dokument  # noqa: E402
from extended_benchmark.zuordnung import baue_graph, registerkandidaten, sammle, tabellenkandidaten  # noqa: E402


def main() -> int:
    kontext = json.loads(KONTEXT.read_text(encoding="utf-8"))
    dokumente = sorted({k["dokument"] for k in kontext["kontext"]})

    je_dokument: dict[str, list[dict]] = {}
    quellen: Counter = Counter()
    pro_tabelle: Counter = Counter()
    beispiele: dict[str, list[str]] = {}
    for dok_id in dokumente:
        pfad = XML / f"{dok_id}.xml"
        if not pfad.exists():
            continue
        dokument = lade_dokument(pfad)
        kandidaten = []
        for tabelle in dokument.tabellen:
            graph = baue_graph(tabelle)
            einer = sammle(tabellenkandidaten(graph))
            kandidaten.extend(einer)
            pro_tabelle[tabelle.tabelle_id] = len(einer)
        eindeutig = sammle(kandidaten)
        register = [k for r in kontext["kontext"] if r["dokument"] == dok_id
                    for k in registerkandidaten(r)]
        beides = sammle(eindeutig + register)
        for k in beides:
            quellen[k.quelle] += 1
            beispiele.setdefault(k.quelle, [])
            if len(beispiele[k.quelle]) < 12 and k.text not in beispiele[k.quelle]:
                beispiele[k.quelle].append(k.text)
        je_dokument[dok_id] = [k.als_dict() for k in beides]

    ergebnis = {
        "zweck": "P3a: Namenskandidaten je Dokument, ohne Zuordnung",
        "dokumente": len(je_dokument),
        "kandidaten": sum(quellen.values()),
        "je_quelle": dict(quellen),
        "tabellen_mit_kandidaten": len(pro_tabelle),
        "kandidaten_je_tabelle_schnitt": round(
            sum(pro_tabelle.values()) / len(pro_tabelle), 1) if pro_tabelle else 0.0,
        "beispiele": beispiele,
        "je_dokument": {d: len(k) for d, k in je_dokument.items()},
    }
    (OUT / "v22p_03_kandidaten.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: ergebnis[k] for k in (
        "dokumente", "kandidaten", "je_quelle", "tabellen_mit_kandidaten",
        "kandidaten_je_tabelle_schnitt")}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
