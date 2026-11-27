#!/usr/bin/env python3
"""Phase 4: Benchmark einfrieren und theoretische Obergrenze messen.

Friert Kandidatenliste, Stichprobe, Audit, Goldzellen, Dokumenttexte und
Scoring-Konfiguration ein und schreibt SHA-256-Hashes.

Die Obergrenze wird **nicht** per Formel behauptet, sondern mit dem
unveränderten Scorer ``evaluate_extended.evaluate_numeric`` (Toleranz 1e-6)
simuliert. Orakelverhalten: alle R1/R2-Zellen exakt beantworten, bei allen
U-Zellen schweigen.

Zwei Varianten:

* ``gold_alle_zellen`` — Gold enthält U-Zellen. Das Orakel kann sie nicht
  treffen (Scoring kennt keine korrekte Enthaltung), also ist Recall < 1.
* ``gold_nur_loesbar`` — Gold enthält nur R1/R2-Zellen; das entspricht der
  Auswertung, die in Phase 6 als "Answerable F1" geführt wird.

Aufruf::

    python freeze.py
"""

from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
REPO = BENCH.parent
PILOT = BENCH / "extended_benchmark" / "ctgov_pmc_pilot_5"
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(BENCH))
sys.path.insert(0, str(BENCH / "extended_benchmark"))
sys.path.insert(0, str(PILOT))

from research_agent.coverage.manager import _xml_to_text  # noqa: E402
from suche_kandidaten import xml_for  # noqa: E402
from evaluate_extended import evaluate_numeric  # noqa: E402

KANDIDATEN = HERE / "pool_kandidaten.jsonl"
STICHPROBE = HERE / "stichprobe.json"
AUDIT = HERE / "solvability_audit.csv"
RECORDS = HERE / "records_validation.jsonl"
DOCS = HERE / "documents"
FREEZE = HERE / "freeze.json"
LOESBAR = {"R1", "R2"}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def lade_audit() -> dict[str, str]:
    import csv

    zustand: dict[str, str] = {}
    with AUDIT.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            zustand[row["cell_id"]] = row["solvability_status"]
    return zustand


def main() -> int:
    stichprobe = json.loads(STICHPROBE.read_text(encoding="utf-8"))
    kandidaten = {
        json.loads(line)["nct"]: json.loads(line)
        for line in KANDIDATEN.read_text(encoding="utf-8").splitlines() if line.strip()
    }
    zustand = lade_audit()
    DOCS.mkdir(parents=True, exist_ok=True)

    records: list[dict[str, Any]] = []
    for eintrag in stichprobe["studien"]:
        nct = eintrag["nct"]
        kandidat = kandidaten[nct]
        outcome = kandidat["outcome"]
        xml_text = xml_for(kandidat["pmcid"])
        text = _xml_to_text(xml_text)
        doc_path = DOCS / f"{kandidat['pmcid']}.md"
        doc_path.write_text(text, encoding="utf-8")
        zellen = []
        for index, cell in enumerate(outcome["gold"], start=1):
            zellen.append({
                **cell,
                "cell_id": f"{nct}:{index}",
                "solvability": zustand.get(f"{nct}:{index}", "NICHT_AUDITIERT"),
            })
        records.append({
            "record_id": f"ctgov:{nct}",
            "dataset": "ctgov_pmc_validation",
            "task": "numeric_extraction",
            "document": {
                "id": kandidat["pmcid"],
                "kind": "jats_results_markdown",
                "path": str(doc_path.relative_to(REPO)).replace("\\", "/"),
                "split": "validation",
                "text_chars": len(text),
                "xml_path": str((PILOT / "xml" / f"{kandidat['pmcid']}.xml").relative_to(REPO)).replace("\\", "/"),
            },
            "context": {
                "intervention": outcome["arm_titel"][0],
                "comparator": outcome["arm_titel"][1],
                "outcome": outcome["outcome"],
                "outcome_type": "binary" if outcome["param_type"] == "COUNT_OF_PARTICIPANTS" else "continuous",
            },
            "gold": {"cells": zellen, "label": None, "spans": []},
            "timepoint": {"target": outcome["time_frame"], "quelle": "ctgov_outcome_timeframe"},
            "provenance": {
                "nct": nct,
                "pmid": kandidat["pmid"],
                "pmcid": kandidat["pmcid"],
                "population": outcome["population"],
                "param_type": outcome["param_type"],
                "arm_typen": outcome["arm_typen"],
                "seed": stichprobe["seed"],
            },
        })
    RECORDS.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records), encoding="utf-8")

    def orakel(gold_filter) -> dict[str, dict[str, Any]]:
        return {
            record["record_id"]: {
                "predicted": {
                    "cells": [
                        {"field": c["field"], "arm": c["arm"], "value": float(c["value"])}
                        for c in record["gold"]["cells"]
                        if gold_filter(c["solvability"])
                    ]
                }
            }
            for record in records
        }

    def gold_gefiltert(record: dict[str, Any], nur_loesbar: bool) -> dict[str, Any]:
        if not nur_loesbar:
            return record
        kopie = json.loads(json.dumps(record))
        kopie["gold"]["cells"] = [c for c in kopie["gold"]["cells"] if c["solvability"] in LOESBAR]
        return kopie

    orakel_vorhersage = orakel(lambda status: status in LOESBAR)
    alle = evaluate_numeric(records, orakel_vorhersage)
    nur_loesbar_records = [gold_gefiltert(record, True) for record in records]
    nur_loesbar = evaluate_numeric(nur_loesbar_records, orakel_vorhersage)

    zaehler: dict[str, int] = {}
    for record in records:
        for cell in record["gold"]["cells"]:
            zaehler[cell["solvability"]] = zaehler.get(cell["solvability"], 0) + 1
    gesamt = sum(zaehler.values())
    loesbar = sum(zaehler.get(status, 0) for status in LOESBAR)

    artefakte = [
        HERE / "architektur.md",
        KANDIDATEN,
        HERE / "pool_alle.jsonl",
        HERE / "pool_meta.json",
        STICHPROBE,
        HERE / "audit_status.json",
        AUDIT,
        RECORDS,
    ] + sorted(DOCS.glob("*.md"))

    freeze = {
        "erstellt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "seed": stichprobe["seed"],
        "scoring": {"funktion": "evaluate_extended.evaluate_numeric", "abs_tol": 1e-6, "rel_tol": 0.0},
        "zellen": {"gesamt": gesamt, "loesbar": loesbar, "anteil_loesbar": round(loesbar / gesamt, 4) if gesamt else 0.0, "nach_status": zaehler},
        "orakel": {
            "gold_alle_zellen": {
                "tp": alle["matched_cells"], "fp": alle["predicted_cells"] - alle["matched_cells"],
                "fn": alle["gold_cells"] - alle["matched_cells"],
                "precision": alle["cell_precision"], "recall": alle["cell_recall"],
                "f1": alle["cell_f1"], "record_exact": alle["record_exact"],
            },
            "gold_nur_loesbar": {
                "tp": nur_loesbar["matched_cells"], "fp": nur_loesbar["predicted_cells"] - nur_loesbar["matched_cells"],
                "fn": nur_loesbar["gold_cells"] - nur_loesbar["matched_cells"],
                "precision": nur_loesbar["cell_precision"], "recall": nur_loesbar["cell_recall"],
                "f1": nur_loesbar["cell_f1"], "record_exact": nur_loesbar["record_exact"],
            },
        },
        "studien": len(records),
        "dateien": {str(path.relative_to(HERE)).replace("\\", "/"): sha256(path) for path in artefakte if path.exists()},
    }
    FREEZE.write_text(json.dumps(freeze, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"Studien {len(records)} | Zellen {gesamt} | lösbar {loesbar} ({freeze['zellen']['anteil_loesbar']:.1%})")
    print(f"Status: {json.dumps(zaehler, ensure_ascii=False, sort_keys=True)}")
    print("Orakel, Gold mit U-Zellen:", json.dumps(freeze["orakel"]["gold_alle_zellen"], ensure_ascii=False))
    print("Orakel, Gold nur lösbar:  ", json.dumps(freeze["orakel"]["gold_nur_loesbar"], ensure_ascii=False))
    print(f"Hashes für {len(freeze['dateien'])} Dateien -> {FREEZE.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
