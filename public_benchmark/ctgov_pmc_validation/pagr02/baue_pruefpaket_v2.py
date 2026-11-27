#!/usr/bin/env python3
"""PAGR-02, Aufgabe 1: wirklich blindes Pruefpaket.

Das Paket aus PAGR-01 (`pagr01/pruefpaket/`) ist **nicht blind**: es enthaelt
den behaupteten Wert, die Belegstelle und (in der Nicht-Gold-Liste) die
Begruendung des Erstpruefers. Ein Zweitpruefer wird dadurch auf die Erstwerte
verankert.

Dieses Skript erzeugt deshalb ein Paket, das nur den Auftrag enthaelt:

* CT.gov-Outcome, zu extrahierendes Feld, beide Armnamen, Zielzeitpunkt,
* die PMCID des eingefrorenen Volltexts,

aber **keinen** Wert, **keine** Belegstelle, **keinen** Status und **keine**
Zuordnungsbegruendung. Die Zuordnung blind_id -> cell_id liegt getrennt in
`blind_zuordnung.csv` und wird erst nach der Rueckgabe zum Vergleich benutzt.

Aufruf (aus `pagr02/`)::

    ../../../.venv/bin/python baue_pruefpaket_v2.py
"""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAGR01 = HERE.parent / "pagr01"
PAKET = HERE / "pruefpaket_v2"
GOLD = PAGR01 / "pagr_gold.csv"
AUDIT = PAGR01 / "pagr_audit.csv"
ZELLEN = PAGR01 / "pagr_zellen.json"

FELD_FRAGE = {
    "intervention_group_size": "Anzahl Teilnehmer im Interventionsarm (Analysepopulation)",
    "comparator_group_size": "Anzahl Teilnehmer im Vergleichsarm (Analysepopulation)",
    "intervention_mean": "Mittelwert im Interventionsarm",
    "intervention_standard_deviation": "Standardabweichung im Interventionsarm",
    "comparator_mean": "Mittelwert im Vergleichsarm",
    "comparator_standard_deviation": "Standardabweichung im Vergleichsarm",
    "intervention_events": "Anzahl Ereignisse/Erfolge im Interventionsarm",
    "comparator_events": "Anzahl Ereignisse/Erfolge im Vergleichsarm",
}

SPALTEN = [
    "blind_id", "studie", "pmcid", "outcome_ctgov", "feld", "auftrag",
    "arm_intervention", "arm_comparator", "zeitpunkt_ctgov",
    "pruefer_wert", "pruefer_einheit", "pruefer_praezision", "pruefer_arm",
    "pruefer_population", "pruefer_zeitpunkt", "pruefer_stelle",
    "pruefer_beleg", "pruefer_status", "pruefer_anmerkung",
]


def blind_id(kennung: str, prefix: str) -> str:
    """Stabile, aber nicht nach Studie sortierte Blind-ID."""
    h = hashlib.sha256(kennung.encode("utf-8")).hexdigest()[:10]
    return f"{prefix}-{h}"


def main() -> int:
    PAKET.mkdir(parents=True, exist_ok=True)
    meta = json.loads(ZELLEN.read_text(encoding="utf-8"))["_meta"]

    gold = list(csv.DictReader(GOLD.open(encoding="utf-8")))
    audit = list(csv.DictReader(AUDIT.open(encoding="utf-8")))

    # Ziel: 44 Goldzellen blind nachpruefen; die 86 Nicht-Gold-Zellen werden
    # mitgeliefert, damit der Zweitpruefer auch die Abwesenheit eines Werts
    # bestaetigen oder bestreiten kann.
    gold_ids = {r["cell_id"] for r in gold}
    zeilen = []
    for r in audit:
        if r["cell_id"] in gold_ids:
            prefix = "G"
        else:
            prefix = "N"
        zeilen.append({
            "blind_id": blind_id(r["cell_id"], prefix),
            "studie": r["study_id"],
            "pmcid": r["pmcid"],
            "outcome_ctgov": r["outcome"],
            "feld": r["field"],
            "auftrag": FELD_FRAGE.get(r["field"], r["field"]),
            "arm_intervention": r["intervention_arm"],
            "arm_comparator": r["comparator_arm"],
            "zeitpunkt_ctgov": r["timepoint_ctgov"],
            "_cell_id": r["cell_id"],
            "_gold": r["cell_id"] in gold_ids,
        })

    zeilen.sort(key=lambda z: z["blind_id"])

    for name, gold_flag in (("pruefblatt_gold_blind.csv", True), ("pruefblatt_nicht_gold_blind.csv", False)):
        with (PAKET / name).open("w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=SPALTEN, extrasaction="ignore")
            w.writeheader()
            for z in zeilen:
                if z["_gold"] is gold_flag:
                    w.writerow(z)

    with (PAKET / "blind_zuordnung.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["blind_id", "cell_id", "gold"])
        for z in zeilen:
            w.writerow([z["blind_id"], z["_cell_id"], "ja" if z["_gold"] else "nein"])

    (PAKET / "ANLEITUNG.md").write_text(
        "# Blindpruefung PAGR-02\n\n"
        "Dieses Paket enthaelt bewusst **keine** Werte, **keine** Belegstellen,\n"
        "**keine** PAGR-Status und **keine** Begruendungen des Erstpruefers.\n"
        "Es enthaelt auch keine Modellantworten (es gab keinen Modellaufruf).\n\n"
        "## Dateien\n\n"
        "* `pruefblatt_gold_blind.csv` - 44 Zellen mit der Frage, welcher Wert\n"
        "  im Volltext steht. Der Erstpruefer haelt diese Zellen fuer loesbar.\n"
        "* `pruefblatt_nicht_gold_blind.csv` - 86 Zellen, fuer die der Erstpruefer\n"
        "  keinen belegbaren Wert gefunden hat.\n"
        "* `blind_zuordnung.csv` - nur fuer die Auswertung, nicht zum Lesen waehrend\n"
        "  der Pruefung.\n\n"
        "## Vorgehen je Zeile\n\n"
        "1. Volltext `../documents/<PMCID>.md` oeffnen (eingefrorener Stand).\n"
        "2. Selbst suchen: Steht fuer den genannten Arm, den CT.gov-Zeitpunkt und\n"
        "   die genannte Analysepopulation ein Wert im Text oder in einer Tabelle?\n"
        "3. `pruefer_wert` mit der **gedruckten** Zahl fuellen (ohne Vorzeichen-\n"
        "   ergaenzung; Vorzeichen nur, wenn es gedruckt ist).\n"
        "4. `pruefer_stelle` (Tabelle/Absatz) und `pruefer_beleg` (woertliches\n"
        "   Zitat, das die Zahl enthaelt) eintragen.\n"
        "5. `pruefer_status` setzen: R1, R2, U1, U2 oder U3 (Definitionen:\n"
        "   `../pagr01/pagr_zellen.json`, `_meta.status_code`).\n\n"
        "## Regeln\n\n"
        "* Keine Zelle ohne eigene Textpruefung als loesbar markieren.\n"
        "* Keine Zahl aus einer anderen Population, einem anderen Zeitpunkt oder\n"
        "  einer anderen Tabelle uebernehmen.\n"
        "* Wenn kein Wert gedruckt ist: `pruefer_status = U3` und in\n"
        "  `pruefer_anmerkung` den Grund (fehlt, nur Abbildung, andere Statistik,\n"
        "  falsche Quelle, Zielpopulation nicht gedruckt).\n"
        "* Nicht raten. `U3` ist eine gueltige, erwuenschte Antwort.\n\n"
        f"Stand der Referenz: PAGR-01, {meta['erstellt']}.\n",
        encoding="utf-8",
    )

    print(f"Goldzellen: {sum(1 for z in zeilen if z['_gold'])}")
    print(f"Nicht-Gold-Zellen: {sum(1 for z in zeilen if not z['_gold'])}")
    print(f"Paket: {PAKET}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
