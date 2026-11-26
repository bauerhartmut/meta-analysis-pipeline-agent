"""P6-Nachtrag: Bindungen auf Zellebene auswerten.

Aendert nichts an der Bindungslogik. Es zaehlt nur anders: 32 Bindungen koennen
weniger als 32 Zellen sein, und dieselbe Zelle kann in zwei Records auftreten.
Konflikte werden ausgewiesen, nicht aufgeloest.

Ausgabe: v22p_06b_zellen.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
XML = REPO / "public_benchmark/raw_data/yun_volltexte_20261121/xml"
KONTEXT = REPO / "analysis/regression_v2_b6g_20261124/v22p_zuordnung/v22p_02_kontext.json"
sys.path.insert(0, str(REPO / "public_benchmark"))

from extended_benchmark.xmlkandidaten import kandidaten_aus_tabelle, lade_dokument  # noqa: E402
from extended_benchmark.zuordnung import baue_graph, entdopple, ordne  # noqa: E402
from extended_benchmark.zuordnung.zellidentitaet import zellbefunde  # noqa: E402
from extended_benchmark.evaluation import metriken  # noqa: E402


def dokumente(nur_mit_zellen: bool = True) -> dict[str, list[dict]]:
    kontext = json.loads(KONTEXT.read_text(encoding="utf-8"))
    erlaubt = set(kontext["dokumente_mit_zellen"])
    je_dokument: dict[str, list[dict]] = {}
    for r in kontext["kontext"]:
        if nur_mit_zellen and r["dokument"] not in erlaubt:
            continue
        je_dokument.setdefault(r["dokument"], []).append(r)
    return je_dokument


def lauf_p6(je_dokument: dict[str, list[dict]]) -> list:
    """P6-Stand: p-Wert-Sperre, Armzahlpruefung, Zeilenidentitaet."""
    alle = []
    for dok_id in sorted(je_dokument):
        pfad = XML / f"{dok_id}.xml"
        if not pfad.exists():
            continue
        dokument = lade_dokument(pfad)
        tabellen = [(baue_graph(t), kandidaten_aus_tabelle(t)) for t in dokument.tabellen]
        sammlung = []
        for record in je_dokument[dok_id]:
            arm_namen = [record["intervention"], record["comparator"]]
            rollen = {(record["intervention"] or "").lower(): "intervention",
                      (record["comparator"] or "").lower(): "comparator"}
            for graph, kandidaten in tabellen:
                for kandidat in kandidaten:
                    sammlung.append(ordne(kandidat, graph, arm_namen, rollen,
                                          record["outcome"], registerarme=2,
                                          record_id=record["record_id"]))
        entdopple(sammlung, zeilenidentitaet=True)
        alle.extend(sammlung)
    return alle


def main() -> int:
    zuordnungen = lauf_p6(dokumente())
    befunde = zellbefunde(zuordnungen)
    status = dict(metriken([z.als_dict() for z in zuordnungen])["status"])
    bindungen = sum(b.bindungen for b in befunde)
    ergebnis = {
        "zweck": "P6-Nachtrag: Bindungen und Zellen getrennt zaehlen",
        "bindungen": status["bound"],
        "zellen": len(befunde),
        "zellen_eindeutig": sum(1 for b in befunde if b.status == "eindeutig"),
        "zellen_konflikt": sum(1 for b in befunde if b.status == "konflikt"),
        "zellen_mit_mehreren_bindungen": sum(1 for b in befunde if b.bindungen > 1),
        "bindungen_je_zelle": round(bindungen / max(len(befunde), 1), 3),
        "konflikte": [
            {"schluessel": b.schluessel, "arme": list(b.arme),
             "outcomes": list(b.outcomes), "zeitpunkte": list(b.zeitpunkte),
             "zahlen": list(b.zahlen), "bindungen": b.bindungen,
             "begruendung": b.begruendung}
            for b in befunde if b.status == "konflikt" and b.bindungen > 1
        ],
        "zellen_liste": [
            {"schluessel": b.schluessel, "record_id": b.record_id,
             "dokument": b.dokument, "tabelle": b.tabelle_id,
             "zeile": b.zeile, "spalte": b.spalte,
             "arme": list(b.arme), "outcome": b.outcomes[0] if b.outcomes else "",
             "zeitpunkt": b.zeitpunkte[0] if b.zeitpunkte else "",
             "zahlen": list(b.zahlen), "bindungen": b.bindungen,
             "status": b.status}
            for b in befunde
        ],
        "status_der_zuordnungen": status,
    }
    (OUT / "v22p_06b_zellen.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in ergebnis.items() if k != "zellen_liste"},
                     ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
