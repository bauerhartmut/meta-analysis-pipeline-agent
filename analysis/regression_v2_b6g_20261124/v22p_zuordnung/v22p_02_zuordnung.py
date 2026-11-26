"""P2-Schritt 2: strukturelle Zuordnung ausfuehren (ohne Referenzwerte).

Bildet fuer jedes der 28 Dokumente mit Zellen aus O je Record die Zuordnung:
Arm (Kopf oder Zeilenlabel), Outcome (Label, Kopf, Caption, Abschnitt,
Fussnote), Zeitpunkt und Kennzahl. Ausgabe je Kandidat eine Zeile.

Ausgabe: public_benchmark/extended_benchmark/runs/v22p_02_zuordnung.jsonl
"""
from __future__ import annotations
import json
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
XML = REPO / "public_benchmark/raw_data/yun_volltexte_20261121/xml"
VOLL = REPO / "public_benchmark/extended_benchmark/runs/v22p_02_zuordnung.jsonl"
sys.path.insert(0, str(REPO / "public_benchmark"))

from extended_benchmark.xmlkandidaten import kandidaten_aus_tabelle, lade_dokument  # noqa: E402
from extended_benchmark.zuordnung import baue_graph, entdopple, ordne  # noqa: E402


def main() -> int:
    kontext = json.loads((OUT / "v22p_02_kontext.json").read_text(encoding="utf-8"))
    dokumente = set(kontext["dokumente_mit_zellen"])
    je_dokument: dict[str, list[dict]] = {}
    for k in kontext["kontext"]:
        if k["dokument"] in dokumente:
            je_dokument.setdefault(k["dokument"], []).append(k)

    VOLL.parent.mkdir(parents=True, exist_ok=True)
    zahl = 0
    status = Counter()
    with VOLL.open("w", encoding="utf-8") as fh:
        for dok_id in sorted(je_dokument):
            pfad = XML / f"{dok_id}.xml"
            if not pfad.exists():
                continue
            dokument = lade_dokument(pfad)
            tabellen = [(t, baue_graph(t), kandidaten_aus_tabelle(t)) for t in dokument.tabellen]
            # Erst alle Zuordnungen eines Dokuments sammeln, dann konkurrierende
            # Werte derselben Signatur als mehrdeutig markieren (entdopple).
            sammlung = []
            for record in je_dokument[dok_id]:
                arm_namen = [record["intervention"], record["comparator"]]
                rollen = {
                    (record["intervention"] or "").lower(): "intervention",
                    (record["comparator"] or "").lower(): "comparator",
                }
                for _tab, graph, kandidaten in tabellen:
                    for kandidat in kandidaten:
                        sammlung.append((record["record_id"],
                                         ordne(kandidat, graph, arm_namen, rollen,
                                               record["outcome"])))
            entdopple([z for _, z in sammlung])
            for record_id, z in sammlung:
                daten = z.als_dict()
                daten["record_id"] = record_id
                fh.write(json.dumps(daten, ensure_ascii=False) + "\n")
                status[z.status] += 1
                zahl += 1
    print(json.dumps({"zuordnungen": zahl, "status": dict(status)}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
