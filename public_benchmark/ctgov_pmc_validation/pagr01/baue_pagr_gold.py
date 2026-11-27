#!/usr/bin/env python3
"""PAGR-01: paper-anchored Gold aus den lokal eingefrorenen Volltexten bauen.

Der Builder schreibt **nichts** in den bestehenden Benchmark. Er liest

* ``../pool_kandidaten.jsonl`` (Registerzellen, Arme, Outcome, Zeitpunkt),
* ``../stichprobe.json`` (die 23 Studien),
* ``../documents/<PMCID>.md`` (eingefrorene Volltexte),
* ``../solvability_audit.csv`` (nur zum Vergleich: alter Status je Zelle),
* ``pagr_zellen.json`` (manuelle Entscheidungen mit Beleg),

und erzeugt:

* ``pagr_gold.csv``    — nur Zellen mit paper-verifiziertem Wert (R1/R2),
* ``pagr_audit.csv``   — alle 130 Zellen mit PAGR-Status und Beleg,
* ``records_pagr.jsonl`` — Gold im Record-Format des Scorers,
* ``pagr_summary.json`` — Zaehlungen fuer Bericht und Vergleich.

Harte Pruefungen (Abbruch mit Fehlercode, wenn verletzt):

1. Jede Zelle der Stichprobe hat eine Entscheidung.
2. Kein Feld in ``pagr_zellen.json``, das nicht im Register-Gold vorkommt.
3. Jede R1/R2-Zelle hat einen Wert, eine gedruckte Form und eine Belegstelle.
4. Die Belegstelle steht wortgleich im Volltext (Whitespace normalisiert).
5. Die gedruckte Zahl steht in der Belegstelle.
6. ``paper_value`` entspricht der gedruckten Zahl; ``decimals`` passt dazu.

Damit ist ausgeschlossen, dass ein Goldwert ohne Textbeleg entsteht.

Aufruf::

    python baue_pagr_gold.py
"""

from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
DOCS = BASE / "documents"
KANDIDATEN = BASE / "pool_kandidaten.jsonl"
STICHPROBE = BASE / "stichprobe.json"
ALT_AUDIT = BASE / "solvability_audit.csv"
SPEC = HERE / "pagr_zellen.json"

GOLD_CSV = HERE / "pagr_gold.csv"
AUDIT_CSV = HERE / "pagr_audit.csv"
RECORDS = HERE / "records_pagr.jsonl"
SUMMARY = HERE / "pagr_summary.json"

LOESBAR = {"R1", "R2"}

GOLD_FELDER = [
    "study_id", "pmcid", "cell_id", "outcome", "field", "arm",
    "intervention_arm", "comparator_arm", "timepoint_ctgov", "timepoint_paper",
    "population_paper", "unit", "register_value", "paper_value", "printed",
    "printed_decimals", "relation", "vorzeichen_rekonstruiert", "solvability_status",
    "source_type", "source_location", "beleg", "zuordnung",
]
AUDIT_FELDER = GOLD_FELDER + ["grund", "beleg_vollstaendig", "reviewer_1", "reviewer_2", "adjudication"]


MINUS = {"\u2212": "-", "\u2013": "-", "\u2014": "-", "\u2010": "-", "\u2011": "-", "\u2012": "-"}


def normalisiere(text: str) -> str:
    """Whitespace vereinheitlichen; typografische Minuszeichen auf '-' abbilden."""
    for zeichen, ersatz in MINUS.items():
        text = text.replace(zeichen, ersatz)
    text = text.replace("\u00a0", " ").replace("\u2009", " ").replace("\u202f", " ")
    return re.sub(r"\s+", " ", text).strip()


def beleg_form(text: str) -> str:
    """Vergleichsform fuer Tabellenbelege.

    Der Renderer setzt vor jedes Zeilenende ein Leerzeichen (``|0.03 (0.04) |``).
    Fuer den wortgleichen Vergleich werden Leerzeichen direkt an Trennstrichen
    entfernt; der Inhalt der Zellen bleibt unveraendert.
    """
    return re.sub(r"\s*\|\s*", "|", normalisiere(text))


def dokument(pmcid: str) -> str:
    return beleg_form((DOCS / f"{pmcid}.md").read_text(encoding="utf-8", errors="replace"))


def zahl_in_beleg(printed: str, beleg: str) -> bool:
    varianten = {printed, printed.replace(".", ","), printed.replace(",", ".")}
    ziel = beleg_form(beleg)
    return any(v in ziel for v in varianten)


def main() -> int:
    spec = json.loads(SPEC.read_text(encoding="utf-8"))
    kandidaten = {
        json.loads(line)["nct"]: json.loads(line)
        for line in KANDIDATEN.read_text(encoding="utf-8").splitlines() if line.strip()
    }
    gezogen = [e["nct"] for e in json.loads(STICHPROBE.read_text(encoding="utf-8"))["studien"]]
    alt_status = {
        row["cell_id"]: row["solvability_status"]
        for row in csv.DictReader(ALT_AUDIT.open(encoding="utf-8", newline=""))
    }

    fehler: list[str] = []
    gold_zeilen: list[dict[str, Any]] = []
    audit_zeilen: list[dict[str, Any]] = []
    records: list[dict[str, Any]] = []
    je_studie: dict[str, dict[str, int]] = {}

    for nct in gezogen:
        eintrag = kandidaten[nct]
        outcome = eintrag["outcome"]
        pmcid = eintrag["pmcid"]
        studien_spec = spec.get(nct)
        if studien_spec is None:
            fehler.append(f"{nct}: keine Entscheidung in pagr_zellen.json")
            continue
        text = dokument(pmcid)
        register_felder = {c["field"] for c in outcome["gold"]}
        unbekannt = set(studien_spec.get("zellen", {})) - register_felder
        if unbekannt:
            fehler.append(f"{nct}: Felder ohne Register-Pendant: {sorted(unbekannt)}")

        zellen_gold = []
        zaehler = je_studie.setdefault(nct, {})
        for index, cell in enumerate(outcome["gold"], start=1):
            feld = cell["field"]
            cell_id = f"{nct}:{index}"
            entscheidung = studien_spec.get("zellen", {}).get(feld) or studien_spec["default"]
            status = entscheidung["status"]
            zaehler[status] = zaehler.get(status, 0) + 1

            zeile: dict[str, Any] = {
                "study_id": nct,
                "pmcid": pmcid,
                "cell_id": cell_id,
                "outcome": outcome["outcome"],
                "field": feld,
                "arm": cell["arm"],
                "intervention_arm": outcome["arm_titel"][0],
                "comparator_arm": outcome["arm_titel"][1],
                "timepoint_ctgov": outcome["time_frame"],
                "register_value": cell["value"],
                "solvability_status": status,
                "grund": entscheidung.get("grund", ""),
                "reviewer_1": "codebuff-agent (Einzelpruefung, Reviewer 1)",
                "reviewer_2": "",
                "adjudication": "",
            }

            if status in LOESBAR:
                for pflicht in ("paper_value", "printed", "decimals", "source_type", "source_location", "beleg", "zuordnung", "unit", "population", "timepoint"):
                    if pflicht not in entscheidung:
                        fehler.append(f"{cell_id} ({feld}): Pflichtfeld '{pflicht}' fehlt")
                printed = str(entscheidung.get("printed", ""))
                beleg = beleg_form(str(entscheidung.get("beleg", "")))
                if not beleg:
                    fehler.append(f"{cell_id}: leere Belegstelle")
                elif beleg not in text:
                    fehler.append(f"{cell_id}: Belegstelle nicht wortgleich im Volltext")
                if printed and not zahl_in_beleg(printed, beleg):
                    fehler.append(f"{cell_id}: gedruckte Zahl {printed} fehlt in der Belegstelle")
                wert = float(entscheidung["paper_value"])
                dezimalen = int(entscheidung["decimals"])
                vergleich = abs(wert) if entscheidung.get("vorzeichen_rekonstruiert") else wert
                if abs(round(vergleich, dezimalen) - float(printed.replace(",", "."))) > 1e-9:
                    fehler.append(f"{cell_id}: paper_value {wert} passt nicht zur gedruckten Form {printed}")

                zeile.update({
                    "timepoint_paper": entscheidung["timepoint"],
                    "population_paper": entscheidung["population"],
                    "unit": entscheidung["unit"],
                    "paper_value": entscheidung["paper_value"],
                    "printed": printed,
                    "printed_decimals": dezimalen,
                    "relation": entscheidung.get("relation", ""),
                    "vorzeichen_rekonstruiert": "ja" if entscheidung.get("vorzeichen_rekonstruiert") else "nein",
                    "source_type": entscheidung["source_type"],
                    "source_location": entscheidung["source_location"],
                    "beleg": str(entscheidung["beleg"]),
                    "zuordnung": entscheidung["zuordnung"],
                })
                vollstaendig = all(str(zeile.get(k, "")).strip() for k in (
                    "unit", "timepoint_paper", "population_paper", "source_type",
                    "source_location", "beleg", "zuordnung", "printed",
                ))
                zeile["beleg_vollstaendig"] = "ja" if vollstaendig else "nein"
                zeile["alt_status"] = alt_status.get(cell_id, "")
                gold_zeilen.append(zeile)
                zellen_gold.append({
                    "field": feld,
                    "arm": cell["arm"],
                    "value": entscheidung["paper_value"],
                    "solvability": status,
                    "printed": printed,
                    "decimals": dezimalen,
                })
            else:
                zeile.update({
                    "timepoint_paper": "",
                    "population_paper": "",
                    "unit": outcome["unit"],
                    "paper_value": "",
                    "printed": "",
                    "printed_decimals": "",
                    "relation": "",
                    "vorzeichen_rekonstruiert": "",
                    "source_type": entscheidung.get("source_type", ""),
                    "source_location": entscheidung.get("source_location", ""),
                    "beleg": entscheidung.get("beleg", ""),
                    "zuordnung": "",
                    "beleg_vollstaendig": "nein",
                    "alt_status": alt_status.get(cell_id, ""),
                })
            audit_zeilen.append(zeile)

        if zellen_gold:
            doc_pfad = DOCS / f"{pmcid}.md"
            records.append({
                "record_id": f"ctgov:{nct}",
                "dataset": "ctgov_pmc_validation_pagr01",
                "task": "numeric_extraction",
                "document": {
                    "id": pmcid,
                    "kind": "jats_results_markdown",
                    "path": str(doc_pfad.relative_to(BASE.parent.parent)).replace("\\", "/"),
                    "split": "validation",
                    "text_chars": len(text),
                },
                "context": {
                    "intervention": outcome["arm_titel"][0],
                    "comparator": outcome["arm_titel"][1],
                    "outcome": outcome["outcome"],
                    "outcome_type": "binary" if outcome["param_type"] == "COUNT_OF_PARTICIPANTS" else "continuous",
                },
                "gold": {"cells": zellen_gold, "label": None, "spans": []},
                "timepoint": {"target": outcome["time_frame"], "quelle": "ctgov_outcome_timeframe"},
                "provenance": {
                    "nct": nct,
                    "pmcid": pmcid,
                    "pmid": eintrag["pmid"],
                    "population_ctgov": outcome["population"],
                    "param_type": outcome["param_type"],
                    "arm_typen": outcome["arm_typen"],
                    "befund": studien_spec.get("befund", ""),
                },
            })

    if fehler:
        print("ABBRUCH — Integritaetspruefung fehlgeschlagen:", file=sys.stderr)
        for eintrag in fehler:
            print("  -", eintrag, file=sys.stderr)
        return 1

    with GOLD_CSV.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=GOLD_FELDER, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(gold_zeilen)
    with AUDIT_CSV.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=AUDIT_FELDER, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(audit_zeilen)
    RECORDS.write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records), encoding="utf-8"
    )

    status_gesamt: dict[str, int] = {}
    for zeile in audit_zeilen:
        status_gesamt[zeile["solvability_status"]] = status_gesamt.get(zeile["solvability_status"], 0) + 1
    relationen: dict[str, int] = {}
    for zeile in gold_zeilen:
        relationen[zeile["relation"]] = relationen.get(zeile["relation"], 0) + 1
    neu_loesbar = [
        z for z in gold_zeilen if z["alt_status"] not in LOESBAR
    ]
    weiterhin = [
        z for z in audit_zeilen
        if z["solvability_status"] not in LOESBAR and z["alt_status"] in LOESBAR
    ]
    vollstaendig = sum(1 for z in gold_zeilen if z["beleg_vollstaendig"] == "ja")

    summary = {
        "version": "PAGR-01",
        "studien_gesamt": len(gezogen),
        "studien_mit_gold": len(records),
        "zellen_gesamt": len(audit_zeilen),
        "zellen_gold": len(gold_zeilen),
        "loesbarkeitsquote": round(len(gold_zeilen) / len(audit_zeilen), 4),
        "status": status_gesamt,
        "relationen": relationen,
        "je_studie": je_studie,
        "neu_loesbar": len(neu_loesbar),
        "neu_loesbar_zellen": [z["cell_id"] for z in neu_loesbar],
        "nicht_mehr_loesbar": len(weiterhin),
        "nicht_mehr_loesbar_zellen": [z["cell_id"] for z in weiterhin],
        "beleg_vollstaendig": vollstaendig,
        "beleg_vollstaendig_anteil": round(vollstaendig / len(gold_zeilen), 4) if gold_zeilen else 0.0,
        "neue_goldzellen_ohne_register_pendant": 0,
    }
    SUMMARY.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"Studien {summary['studien_gesamt']} | mit Gold {summary['studien_mit_gold']} | Zellen {summary['zellen_gesamt']}")
    print(f"Gold {len(gold_zeilen)} ({summary['loesbarkeitsquote']:.1%}) | Status {json.dumps(status_gesamt, sort_keys=True)}")
    print(f"Relationen {json.dumps(relationen, sort_keys=True)} | Belege vollstaendig {vollstaendig}/{len(gold_zeilen)}")
    print(f"Neu loesbar {len(neu_loesbar)} | nicht mehr loesbar {len(weiterhin)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
