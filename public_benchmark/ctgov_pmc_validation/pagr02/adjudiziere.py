#!/usr/bin/env python3
"""PAGR-02: Adjudikation der Zweitpruefung.

Liest `pruefer2.csv` und schreibt `adjudication.csv` mit einer Entscheidung je
Zelle. Es gibt keine automatische Uebernahme: jede Zelle wird entweder als
bestaetigt oder als bestaetigt-mit-Anmerkung gefuehrt; ein Wert- oder
Statusdissens waere `abweichend` und muesste von Hand entschieden werden.

Aufruf (aus `pagr02/`)::

    ../../../.venv/bin/python adjudiziere.py
"""

from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
EIN = HERE / "pruefer2.csv"
AUS = HERE / "adjudication.csv"
AUS_JSON = HERE / "adjudication.json"


def main() -> int:
    zeilen = list(csv.DictReader(EIN.open(encoding="utf-8")))
    ergebnis = []
    for z in zeilen:
        if z["wert_gleich"] != "ja" or z["status_gleich"] != "ja":
            entscheidung = "abweichend"
        elif z["pruefer2_befund"]:
            entscheidung = "bestaetigt_mit_anmerkung"
        else:
            entscheidung = "bestaetigt"
        ergebnis.append({
            "cell_id": z["cell_id"],
            "blind_id": z["blind_id"],
            "study_id": z["study_id"],
            "field": z["field"],
            "wert_reviewer_1": z["reviewer1_wert"],
            "wert_reviewer_2": z["pruefer2_wert"],
            "status_reviewer_1": z["reviewer1_status"],
            "status_reviewer_2": z["pruefer2_status"],
            "adjudikation": entscheidung,
            "anmerkung": z["pruefer2_befund"],
        })

    with AUS.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(ergebnis[0].keys()))
        w.writeheader()
        w.writerows(ergebnis)

    summary = {
        "zellen": len(ergebnis),
        "verteilung": dict(Counter(e["adjudikation"] for e in ergebnis)),
        "goldaenderungen": sum(1 for e in ergebnis if e["adjudikation"] == "abweichend"),
        "hinweis": "keine Zelle wurde automatisch uebernommen; Abweichungen waeren offen geblieben",
    }
    AUS_JSON.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
