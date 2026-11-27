#!/usr/bin/env python3
"""PAGR-01: Blindpruef-Paket fuer eine zweite, unabhaengige Pruefung.

Erzeugt zwei Pruefblaetter, die **keine** Registerwerte, **keine** PAGR-Status
und **keine** Zuordnungsbegruendung des Erstpruefers enthalten:

* ``pruefpaket/pruefblatt_gold.csv``      — 44 Zellen mit behauptetem Paper-Wert
* ``pruefpaket/pruefblatt_nicht_gold.csv`` — 86 Zellen ohne Paper-Wert

Blinde Zell-IDs (``P001``...) verhindern, dass der Zweitpruefer die Reihenfolge
des alten Audits wiedererkennt. Ein Modelllauf hat nicht stattgefunden; es gibt
keine Modellantwort, die gesehen werden koennte.

Aufruf::

    python pagr_pruefpaket.py
"""

from __future__ import annotations

import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAKET = HERE / "pruefpaket"
AUDIT = HERE / "pagr_audit.csv"
GOLD = HERE / "pagr_gold.csv"
LOESBAR = {"R1", "R2"}

GOLD_FELDER = [
    "blind_id", "study_id", "pmcid", "outcome", "field", "intervention_arm",
    "comparator_arm", "timepoint_ctgov", "behaupteter_wert", "gedruckt",
    "einheit", "quelle_typ", "stelle", "beleg",
    "pruefer2_wert_korrekt", "pruefer2_arm_zeitpunkt_korrekt", "pruefer2_status", "pruefer2_anmerkung",
]
NICHT_GOLD_FELDER = [
    "blind_id", "study_id", "pmcid", "outcome", "field", "intervention_arm",
    "comparator_arm", "timepoint_ctgov", "begruendung_erstpruefer",
    "pruefer2_status", "pruefer2_anmerkung",
]


def lies(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def main() -> int:
    PAKET.mkdir(parents=True, exist_ok=True)
    audit = lies(AUDIT)
    gold = {row["cell_id"]: row for row in lies(GOLD)}

    gold_zeilen, nicht_gold_zeilen = [], []
    zaehler_gold = zaehler_nicht = 0
    for zeile in audit:
        cid = zeile["cell_id"]
        if zeile["solvability_status"] in LOESBAR:
            zaehler_gold += 1
            g = gold[cid]
            gold_zeilen.append({
                "blind_id": f"P{zaehler_gold:03d}",
                "study_id": zeile["study_id"],
                "pmcid": zeile["pmcid"],
                "outcome": zeile["outcome"],
                "field": zeile["field"],
                "intervention_arm": zeile["intervention_arm"],
                "comparator_arm": zeile["comparator_arm"],
                "timepoint_ctgov": zeile["timepoint_ctgov"],
                "behaupteter_wert": g["paper_value"],
                "gedruckt": g["printed"],
                "einheit": g["unit"],
                "quelle_typ": g["source_type"],
                "stelle": g["source_location"],
                "beleg": g["beleg"],
                "pruefer2_wert_korrekt": "",
                "pruefer2_arm_zeitpunkt_korrekt": "",
                "pruefer2_status": "",
                "pruefer2_anmerkung": "",
            })
        else:
            zaehler_nicht += 1
            nicht_gold_zeilen.append({
                "blind_id": f"N{zaehler_nicht:03d}",
                "study_id": zeile["study_id"],
                "pmcid": zeile["pmcid"],
                "outcome": zeile["outcome"],
                "field": zeile["field"],
                "intervention_arm": zeile["intervention_arm"],
                "comparator_arm": zeile["comparator_arm"],
                "timepoint_ctgov": zeile["timepoint_ctgov"],
                "begruendung_erstpruefer": zeile["grund"],
                "pruefer2_status": "",
                "pruefer2_anmerkung": "",
            })

    with (PAKET / "pruefblatt_gold.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=GOLD_FELDER)
        writer.writeheader()
        writer.writerows(gold_zeilen)
    with (PAKET / "pruefblatt_nicht_gold.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=NICHT_GOLD_FELDER)
        writer.writeheader()
        writer.writerows(nicht_gold_zeilen)

    anleitung = f"""# Blindpruefung PAGR-01

Dieses Paket enthaelt **keine** Modellantworten (es gab keinen Modellaufruf),
**keine** Registerwerte, **keine** PAGR-Status und **keine**
Zuordnungsbegruendung des Erstpruefers. Ziel ist eine unabhaengige zweite
Pruefung der paper-anchored Goldzellen.

## Dateien

* `pruefblatt_gold.csv` — {len(gold_zeilen)} Zellen mit behauptetem Wert und Belegstelle.
* `pruefblatt_nicht_gold.csv` — {len(nicht_gold_zeilen)} Zellen ohne Paper-Wert mit der Begruendung des Erstpruefers.

## Vorgehen

1. Volltext unter `../documents/<PMCID>.md` oeffnen (eingefrorener Stand).
2. Belegstelle suchen (`beleg`-Spalte; Tabellenzeilen sind Pipe-Zeilen).
3. Pruefen, ob der behauptete Wert an dieser Stelle fuer **diesen Arm** und
   **diesen CT.gov-Zeitpunkt** steht.
4. `pruefer2_wert_korrekt` (ja/nein/unklar) und
   `pruefer2_arm_zeitpunkt_korrekt` (ja/nein/unklar) ausfuellen.
5. `pruefer2_status` mit R1/R2/U1/U2/U3 setzen (Definitionen in
   `../pagr_zellen.json`, Abschnitt `_meta.status_code`).
6. Fuer `pruefblatt_nicht_gold.csv` nur pruefen, ob tatsaechlich kein
   extrahierbarer Wert vorliegt; Status und Anmerkung eintragen.

## Regeln

* Keine Zelle ohne eigene Textpruefung als korrekt markieren.
* Abweichungen nicht durch Numeriknaehe begruenden, sondern durch die Stelle.
* Der Erstpruefer bleibt als Reviewer 1 gekennzeichnet; eine Bestaetigung durch
  Reviewer 2 ist keine Doppelpruefung, wenn Reviewer 2 dieselbe Person ist.

Rueckgabe: ausgefuellte CSV plus kurze Anmerkung. Die Datei
`../pagr_adjudication.py` uebernimmt die Auswertung, sobald die Spalten gefuellt
sind.
"""
    (PAKET / "ANLEITUNG.md").write_text(anleitung, encoding="utf-8")

    print(f"pruefblatt_gold.csv {len(gold_zeilen)} | pruefblatt_nicht_gold.csv {len(nicht_gold_zeilen)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
