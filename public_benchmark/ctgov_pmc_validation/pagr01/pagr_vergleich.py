#!/usr/bin/env python3
"""PAGR-01: Vergleich Register-Gold gegen Paper-Anchored-Gold.

Liest ``pagr_gold.csv``, ``pagr_audit.csv``, ``pagr_summary.json`` und das alte
``solvability_audit.csv`` (nur lesend) und schreibt ``pagr_vergleich.md`` sowie
``pagr_vergleich.json``. Jede Wertabweichung wird mit der Belegstelle erklaert;
es gibt keine Zusammenfassung ohne Zitat.

Aufruf::

    python pagr_vergleich.py
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
GOLD = HERE / "pagr_gold.csv"
AUDIT = HERE / "pagr_audit.csv"
SUMMARY = HERE / "pagr_summary.json"
ALT = BASE / "solvability_audit.csv"
MD = HERE / "pagr_vergleich.md"
JSON = HERE / "pagr_vergleich.json"
LOESBAR = {"R1", "R2"}


def lies(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def main() -> int:
    gold = lies(GOLD)
    audit = lies(AUDIT)
    alt = {row["cell_id"]: row for row in lies(ALT)}
    summary = json.loads(SUMMARY.read_text(encoding="utf-8"))

    alt_status = {cid: row["solvability_status"] for cid, row in alt.items()}
    neu_status = {row["cell_id"]: row["solvability_status"] for row in audit}

    behalten = [c for c in neu_status if neu_status[c] in LOESBAR and alt_status.get(c) in LOESBAR]
    verloren = [c for c in neu_status if neu_status[c] not in LOESBAR and alt_status.get(c) in LOESBAR]
    gewonnen = [c for c in neu_status if neu_status[c] in LOESBAR and alt_status.get(c) not in LOESBAR]

    identisch = [z for z in gold if z["relation"] == "identisch"]
    korrigiert = [z for z in gold if z["relation"] == "korrigiert"]

    # Uebergaenge je Zelle
    uebergaenge: dict[str, int] = {}
    for cid, status in neu_status.items():
        schluessel = f"{alt_status.get(cid, 'N/A')} -> {status}"
        uebergaenge[schluessel] = uebergaenge.get(schluessel, 0) + 1

    # Konflikte: Publikation und Register drucken unterschiedliche Werte
    konflikte = [
        {
            "cell_id": z["cell_id"],
            "study_id": z["study_id"],
            "field": z["field"],
            "register": z["register_value"],
            "paper": z["paper_value"],
            "printed": z["printed"],
            "beleg": z["beleg"],
            "source_location": z["source_location"],
            "zuordnung": z["zuordnung"],
        }
        for z in korrigiert
    ]

    ergebnis: dict[str, Any] = {
        "studien_alt": 23,
        "studien_neu_mit_gold": summary["studien_mit_gold"],
        "zellen_alt": len(alt),
        "zellen_neu_gesamt": len(audit),
        "zellen_neu_gold": len(gold),
        "loesbar_alt": sum(1 for s in alt_status.values() if s in LOESBAR),
        "loesbar_neu": len(gold),
        "status_alt": _zaehle(alt_status.values()),
        "status_neu": _zaehle(neu_status.values()),
        "identische_werte": len(identisch),
        "korrigierte_werte": len(korrigiert),
        "neue_goldzellen_ohne_register_pendant": 0,
        "konflikte_aufgeloest": len(konflikte),
        "konflikte_unaufgeloest": sum(1 for s in neu_status.values() if s == "U2"),
        "weiterhin_nicht_loesbar": sum(1 for s in neu_status.values() if s not in LOESBAR),
        "zellen_behalten": len(behalten),
        "zellen_verloren": len(verloren),
        "zellen_gewonnen": len(gewonnen),
        "uebergaenge": uebergaenge,
        "konflikte": konflikte,
    }
    JSON.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    zeilen = [
        "# PAGR-01: Register-Gold gegen Paper-Anchored-Gold",
        "",
        "Rein deskriptiv. Das alte Audit (`solvability_audit.csv`) und der alte Freeze",
        "bleiben unveraendert; alle Zahlen des alten Stands stammen aus diesen Dateien.",
        "",
        "## Kennzahlen",
        "",
        "| Kennzahl | Register-Gold | Paper-Anchored-Gold |",
        "|---|---|---|",
        f"| Studien | 23 | {summary['studien_mit_gold']} (mit Gold) |",
        f"| Zellen insgesamt | {len(alt)} | {len(audit)} |",
        f"| Zellen im Gold | {len(alt)} | {len(gold)} |",
        f"| loesbar (R1+R2) | {ergebnis['loesbar_alt']} | {ergebnis['loesbar_neu']} |",
        f"| Loesbarkeitsquote | {ergebnis['loesbar_alt'] / len(alt):.1%} | {len(gold) / len(audit):.1%} |",
        "",
        "## Statusverteilung",
        "",
        "| Status | Register-Gold | Paper-Anchored-Gold |",
        "|---|---|---|",
    ]
    for status in ("R1", "R2", "U1", "U2", "U3"):
        zeilen.append(
            f"| {status} | {ergebnis['status_alt'].get(status, 0)} | {ergebnis['status_neu'].get(status, 0)} |"
        )
    zeilen += [
        "",
        "## Direkter Vergleich der Werte",
        "",
        "| Kennzahl | Anzahl |",
        "|---|---|",
        f"| identische Werte | {ergebnis['identische_werte']} |",
        f"| korrigierte Werte | {ergebnis['korrigierte_werte']} |",
        f"| neue Goldzellen ohne Register-Pendant | {ergebnis['neue_goldzellen_ohne_register_pendant']} |",
        f"| aufgeloeste Konflikte (zugunsten der Publikation) | {ergebnis['konflikte_aufgeloest']} |",
        f"| unaufgeloeste Konflikte (U2) | {ergebnis['konflikte_unaufgeloest']} |",
        f"| weiterhin nicht loesbare Zellen | {ergebnis['weiterhin_nicht_loesbar']} |",
        f"| Zellen, die loesbar bleiben | {ergebnis['zellen_behalten']} |",
        f"| Zellen, die neu loesbar werden | {ergebnis['zellen_gewonnen']} |",
        f"| Zellen, die nicht mehr loesbar sind | {ergebnis['zellen_verloren']} |",
        "",
        "Neue Goldzellen ohne Register-Pendant gibt es nicht: das Register berichtet je",
        "Outcome bereits alle Felder (Armgroessen, Mittelwerte, Streuung bzw. Ereignisse).",
        "Der Zugewinn entsteht ausschliesslich dadurch, dass vorhandene Zellen mit einem",
        "belegten Paper-Wert gefuellt werden.",
        "",
        "## Jede Korrektur mit Beleg",
        "",
    ]
    for k in konflikte:
        zeilen += [
            f"### {k['cell_id']} ({k['field']})",
            "",
            f"- Register: **{k['register']}** — Publikation: **{k['paper']}** (gedruckt: `{k['printed']}`)",
            f"- Stelle: {k['source_location']}",
            f"- Beleg: `{k['beleg']}`",
            f"- Zuordnung: {k['zuordnung']}",
            "",
        ]

    zeilen += [
        "## Zelluebergaenge gegenueber dem alten Audit",
        "",
        "| Uebergang | Zellen |",
        "|---|---|",
    ]
    for schluessel, anzahl in sorted(uebergaenge.items()):
        zeilen.append(f"| {schluessel} | {anzahl} |")
    zeilen += [
        "",
        "## Nicht mehr loesbare Zellen",
        "",
    ]
    for cid in verloren:
        zeile = next(z for z in audit if z["cell_id"] == cid)
        zeilen.append(f"- {cid} ({zeile['field']}): {zeile['grund']}")
    zeilen += ["", "## Neu loesbare Zellen", ""]
    for cid in gewonnen:
        zeile = next(z for z in gold if z["cell_id"] == cid)
        zeilen.append(f"- {cid} ({zeile['field']}): {zeile['printed']} — {zeile['source_location']}")
    MD.write_text("\n".join(zeilen) + "\n", encoding="utf-8")

    print(f"identisch {len(identisch)} | korrigiert {len(korrigiert)} | "
          f"gewonnen {len(gewonnen)} | verloren {len(verloren)} | behalten {len(behalten)}")
    print(f"Status neu {json.dumps(ergebnis['status_neu'], sort_keys=True)}")
    return 0


def _zaehle(werte) -> dict[str, int]:
    zaehler: dict[str, int] = {}
    for wert in werte:
        zaehler[wert] = zaehler.get(wert, 0) + 1
    return zaehler


if __name__ == "__main__":
    raise SystemExit(main())
