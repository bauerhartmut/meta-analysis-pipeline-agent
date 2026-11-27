#!/usr/bin/env python3
"""Erzeugt ``solvability_audit.csv`` aus Pool und Audit-Entscheidungen.

Je Goldzelle eine Zeile. ``status`` kommt aus ``audit_status.json`` (Studien-
Standard oder Feld-Überschreibung). ``reviewer_1`` ist der ausführende
Einzelprüfer; ``reviewer_2`` und ``adjudication`` bleiben leer, weil keine
zweite unabhängige Prüfung möglich war — das ist die dokumentierte
Einschränkung, keine stillschweigende Lücke.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
KANDIDATEN = HERE / "pool_kandidaten.jsonl"
STATUS = HERE / "audit_status.json"
OUT = HERE / "solvability_audit.csv"

FELDER = [
    "study_id", "pmcid", "cell_id", "outcome", "field", "arm",
    "intervention_arm", "comparator_arm", "timepoint", "gold_value",
    "solvability_status", "nur_gerundet", "source_type", "source_location", "beleg",
    "population_match", "timepoint_match",
    "reviewer_1", "reviewer_2", "adjudication", "exclusion_reason",
]


def basis(field: str) -> str:
    for prefix in ("intervention_", "comparator_"):
        if field.startswith(prefix):
            return field[len(prefix):]
    return field


def main() -> int:
    kandidaten = {
        json.loads(line)["nct"]: json.loads(line)
        for line in KANDIDATEN.read_text(encoding="utf-8").splitlines() if line.strip()
    }
    stichprobe = json.loads((HERE / "stichprobe.json").read_text(encoding="utf-8"))
    gezogen = [e["nct"] for e in stichprobe["studien"]]
    kandidaten = {nct: kandidaten[nct] for nct in gezogen if nct in kandidaten}
    status = json.loads(STATUS.read_text(encoding="utf-8"))
    def dok_text(pmcid: str) -> str:
        pfad = HERE / "documents" / f"{pmcid}.md"
        return pfad.read_text(encoding="utf-8", errors="replace") if pfad.exists() else ""

    def nur_gerundet(wert: float, text: str) -> str:
        """Steht der Wert nur in anderer Stellenzahl im Text?"""
        if not text:
            return ""
        exakt = f"{wert:g}"
        if exakt in text or exakt.replace(".", ",") in text:
            return "nein"
        for stellen in (1, 2, 3):
            gerundet = f"{wert:.{stellen}f}".rstrip("0").rstrip(".")
            if gerundet in text or gerundet.replace(".", ",") in text:
                return "ja"
        return "nein"

    zeilen = []
    for nct, eintrag in kandidaten.items():
        text = dok_text(eintrag["pmcid"])
        info = status.get(nct)
        outcome = eintrag["outcome"]
        for index, cell in enumerate(outcome["gold"], start=1):
            feld = cell["field"]
            basis_name = basis(feld)
            if info is None:
                zustand = "NICHT_AUDITIERT"
            else:
                zustand = (info.get("status_je_feld") or {}).get(basis_name) or info.get("status", "NICHT_AUDITIERT")
            zellen_id = f"{nct}:{index}"
            zeilen.append({
                "study_id": nct,
                "pmcid": eintrag["pmcid"],
                "cell_id": zellen_id,
                "outcome": outcome["outcome"],
                "field": feld,
                "arm": cell["arm"],
                "intervention_arm": outcome["arm_titel"][0],
                "comparator_arm": outcome["arm_titel"][1],
                "timepoint": outcome["time_frame"],
                "gold_value": cell["value"],
                "solvability_status": zustand,
                "nur_gerundet": nur_gerundet(float(cell["value"]), text) if not zustand.startswith("R") else "",
                "source_type": (info or {}).get("source_type", ""),
                "source_location": (info or {}).get("source_location", ""),
                "beleg": (info or {}).get("beleg", ""),
                "population_match": (info or {}).get("population_match", ""),
                "timepoint_match": (info or {}).get("timepoint_match", ""),
                "reviewer_1": "codebuff-agent (Einzelpruefung)",
                "reviewer_2": "",
                "adjudication": "",
                "exclusion_reason": "" if zustand.startswith("R") else (info or {}).get("anmerkung", "nicht auditiert"),
            })
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FELDER)
        writer.writeheader()
        writer.writerows(zeilen)
    zaehler: dict[str, int] = {}
    for zeile in zeilen:
        zaehler[zeile["solvability_status"]] = zaehler.get(zeile["solvability_status"], 0) + 1
    print(f"{len(zeilen)} Zellen -> {OUT.name}")
    print(json.dumps(zaehler, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
