"""Gold-unabhaengige Metriken der Zuordnung (Auftrag P2).

Gemessen wird nur, was ohne Referenzwerte messbar ist: Abdeckung,
Mehrdeutigkeitsanteil, Verteilung der Belegarten und die **Unikat-Pruefung**
(zeigt eine Signatur auf mehrere verschiedene Zahlen, ist die Bindung nicht
eindeutig und damit ein Kandidat fuer Ueberbindung).
"""

from __future__ import annotations

from collections import Counter, defaultdict


def metriken(zuordnungen: list[dict]) -> dict:
    n = len(zuordnungen)
    if not n:
        return {"zuordnungen": 0}

    status = Counter(z["status"] for z in zuordnungen)
    signaturen: dict[tuple, set[float]] = defaultdict(set)
    for z in zuordnungen:
        if z["status"] != "bound":
            continue
        schluessel = (z["dokument"], z["tabelle_id"], z["arm"], z["outcome"],
                      z["zeitpunkt"], z["statistik"])
        signaturen[schluessel].add(z["zahl"])
    eindeutig = sum(1 for werte in signaturen.values() if len(werte) == 1)

    begruendungen = Counter()
    for z in zuordnungen:
        if z["status"] != "bound":
            begruendungen[z["begruendung"].split(";")[0][:70]] += 1

    return {
        "zuordnungen": n,
        "status": dict(status),
        "abdeckung": round(status.get("bound", 0) / n, 4),
        "mehrdeutigkeitsanteil": round(status.get("ambiguous", 0) / n, 4),
        "ohne_zuordnung": round(status.get("unbound", 0) / n, 4),
        "invalid_anteil": round(status.get("invalid", 0) / n, 4),
        "orientierung": dict(Counter(z["orientierung"] for z in zuordnungen)),
        "arm": dict(Counter(z["arm"] for z in zuordnungen)),
        "arm_status": dict(Counter(z["arm_status"] for z in zuordnungen)),
        "outcome_status": dict(Counter(z["outcome_status"] for z in zuordnungen)),
        "zeitpunkt": dict(Counter(z["zeitpunkt"] for z in zuordnungen)),
        "zeitpunkt_status": dict(Counter(z["zeitpunkt_status"] for z in zuordnungen)),
        "statistik": dict(Counter(z["statistik"] for z in zuordnungen)),
        "zeitpunkt_offen_anteil": round(
            sum(1 for z in zuordnungen if z["zeitpunkt_offen"]) / n, 4),
        "signaturen": len(signaturen),
        "signaturen_eindeutig": eindeutig,
        "unikat_quote": round(eindeutig / len(signaturen), 4) if signaturen else 0.0,
        "begruendungen": dict(begruendungen.most_common(20)),
        "belege_je_zuordnung": round(
            sum(len(z["belege"]) for z in zuordnungen) / n, 2),
    }
