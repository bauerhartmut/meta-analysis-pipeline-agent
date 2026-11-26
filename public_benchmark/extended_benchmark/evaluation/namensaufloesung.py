"""Kennzahlen der Namensaufloesung (Auftrag P3d) - ohne Referenzwerte.

Gemessen wird ausschliesslich, was aus Register und Tabelle selbst folgt:

* ``arm_anchor_coverage``    - Anteil der Registerarme mit gebundenem Tabellenanker
* ``outcome_anchor_coverage``- Anteil der Records mit gebundenem Outcomeanker
* ``name_resolution_precision`` - Anteil der Bindungen, die ein starkes Signal
  tragen und konfliktfrei sind (ohne Gold die einzige belastbare Naeherung)
* ``false_merge_rate``       - Anteil der Bindungen, die einen Tabellennamen
  mehreren Registerarmen zuweisen (vor der Konfliktbehandlung)
* ``ambiguity_rate``         - Anteil mehrdeutiger Aufloesungen unter den
  gewerteten Faellen (bound + ambiguous + invalid)

Referenzabgleich liegt ausschliesslich in ``evaluation/scoring.py``.
"""

from __future__ import annotations

from collections import Counter, defaultdict


def kennzahlen(zuordnungen: list[dict], records: int = 0) -> dict:
    n = len(zuordnungen)
    if not n:
        return {"zuordnungen": 0}

    status = Counter(z["status"] for z in zuordnungen)
    arme = [z for z in zuordnungen if z["rolle"] in ("intervention", "comparator")]
    outcomes = [z for z in zuordnungen if z["rolle"] == "outcome"]

    def anteil(teil: int, ganzes: int) -> float:
        return round(teil / ganzes, 4) if ganzes else 0.0

    gebunden = [z for z in zuordnungen if z["status"] == "bound"]
    konfliktfrei_stark = [
        z for z in gebunden
        if not z["konflikt"] and any(s["stark"] for s in z["signale"])
    ]

    # Vor der Konfliktbehandlung zaehlen: bound **und** invalid, sonst ist die
    # False-Merge-Rate per Konstruktion null.
    je_tabellenname: dict[str, set[str]] = defaultdict(set)
    for z in zuordnungen:
        if z["status"] in ("bound", "invalid") and z["tabellenname"]:
            je_tabellenname[z["tabellenname"].lower()].add(z["register"].lower())
    verschmelzungen = sum(1 for namen in je_tabellenname.values() if len(namen) > 1)

    gewertet = status.get("bound", 0) + status.get("ambiguous", 0) + status.get("invalid", 0)
    signale = Counter(s["art"] for z in zuordnungen for s in z["signale"])
    starke_signale = Counter(s["art"] for z in zuordnungen for s in z["signale"] if s["stark"])

    return {
        "zuordnungen": n,
        "status": dict(status),
        "arm_anchor_coverage": anteil(
            sum(1 for z in arme if z["status"] == "bound"), len(arme)),
        "outcome_anchor_coverage": anteil(
            sum(1 for z in outcomes if z["status"] == "bound"), len(outcomes)),
        "name_resolution_precision": anteil(len(konfliktfrei_stark), len(gebunden)),
        "false_merge_rate": anteil(verschmelzungen, len(je_tabellenname) or len(gebunden)),
        "ambiguity_rate": anteil(status.get("ambiguous", 0), gewertet),
        "invalid_anteil": anteil(status.get("invalid", 0), gewertet),
        "arme_gebunden": sum(1 for z in arme if z["status"] == "bound"),
        "arme": len(arme),
        "outcomes_gebunden": sum(1 for z in outcomes if z["status"] == "bound"),
        "outcomes": len(outcomes),
        "records_mit_armanker": len({
            z["register"] + "|" + z["dokument"] for z in arme if z["status"] == "bound"}),
        "signale": dict(signale.most_common()),
        "starke_signale": dict(starke_signale.most_common()),
        "bewertungen": dict(Counter(z["bewertung"].split(":")[0][:60]
                                    for z in zuordnungen if z["status"] != "bound").most_common(10)),
    }
