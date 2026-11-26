"""Pilot A, Nachtrag: Hat jeder Anker eine Tabelle mit passendem Outcome?

Deterministisch, ohne Modell. Frage: Steht der Ankerwert in einer Tabelle, deren
Struktur (Caption, Abschnitt, Zeilenlabels, Kopfketten) das Record-Outcome
traegt? Die Wortpruefung ist absichtlich grob (Woerter ab vier Zeichen) und
erkennt Abkuerzungen wie IFN-g nicht - genau dort braucht es Semantik.

Ausgabe: v22p_08b_tabellenbezug.json
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
XML = REPO / "public_benchmark/raw_data/yun_volltexte_20261121/xml"
ANKER = REPO / "analysis/regression_v2_b6g_20261124/v22o_ableitbarkeit/v22o_b_berechenbarkeit.json"
KONTEXT = REPO / "analysis/regression_v2_b6g_20261124/v22p_zuordnung/v22p_02_kontext.json"
sys.path.insert(0, str(REPO / "public_benchmark"))

from extended_benchmark.xmlkandidaten import kandidaten_aus_tabelle, lade_dokument  # noqa: E402
from extended_benchmark.zuordnung import baue_graph  # noqa: E402


def _toleranz(text: str) -> float:
    stellen = [len(m) for m in re.findall(r"\d+(?:[.,](\d+))?", text) if m]
    return 0.5 * 10 ** (-max(stellen)) if stellen else 1e-9


def _woerter(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z]{4,}", (text or "").lower())}


def main() -> int:
    kontext = {r["record_id"]: r
               for r in json.loads(KONTEXT.read_text(encoding="utf-8"))["kontext"]}
    faelle = []
    dokumente = {}
    for a in json.loads(ANKER.read_text(encoding="utf-8"))["zeilen"]:
        if a["status"] != "derived":
            continue
        m = re.search(r"\((\d+(?:[.,]\d+)?)\)", a["fundstelle"].split("|")[-1])
        if not m:
            continue
        wert = float(m.group(1).replace(",", "."))
        tol = _toleranz(m.group(1))
        dok_id = a["dokument_id"]
        if dok_id not in dokumente:
            dokumente[dok_id] = lade_dokument(XML / f"{dok_id}.xml")
        dokument = dokumente[dok_id]
        outcome = _woerter(kontext.get(a["record_id"], {}).get("outcome", ""))
        passend, mit_wert = [], []
        for tabelle in dokument.tabellen:
            graph = baue_graph(tabelle)
            struktur = _woerter(" ".join([
                tabelle.caption or "", graph.abschnitt,
                " ".join(graph.label_je_zeile.values()),
                " ".join(" ".join(k) for k in graph.kopf_je_spalte.values())]))
            if len(outcome & struktur) >= max(1, len(outcome) // 2):
                passend.append(tabelle.tabelle_id)
                if any(abs(k.zahl - wert) <= tol + 1e-9
                       for k in kandidaten_aus_tabelle(tabelle)):
                    mit_wert.append(tabelle.tabelle_id)
        faelle.append({"record_id": a["record_id"], "dokument": dok_id,
                       "arm": a["arm"], "field": a["field"], "pruefwert": wert,
                       "outcome": kontext.get(a["record_id"], {}).get("outcome", "")[:60],
                       "passende_tabellen": passend, "mit_wert": mit_wert})

    ergebnis = {
        "zweck": "Anker: Tabelle mit passendem Outcome und vorhandenem Wert",
        "anker": len(faelle),
        "mit_passender_tabelle": sum(1 for f in faelle if f["passende_tabellen"]),
        "davon_wert_vorhanden": sum(1 for f in faelle if f["mit_wert"]),
        "ohne_passende_tabelle": [f["record_id"] for f in faelle
                                  if not f["passende_tabellen"]],
        "grenze": "Wortvergleich ab vier Zeichen; Abkuerzungen (IFN-g, IL-2, "
                  "DPP IV, TNF-a) werden nicht erkannt",
        "faelle": faelle,
    }
    (OUT / "v22p_08b_tabellenbezug.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in ergebnis.items() if k != "faelle"},
                     ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
