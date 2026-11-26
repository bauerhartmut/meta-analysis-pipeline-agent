"""Getrenntes Scoring der Zuordnung (Auftrag P2).

Liest Referenzwerte **nur hier**. Die Zuordnung selbst (Paket ``zuordnung``)
kennt sie nicht - das prueft ein Test.

Gemessen wird:
  - Treffermenge: steht der Goldwert als gebundene Zuordnung mit richtigem Arm
    und richtiger Kennzahl da?
  - Fehlgriffquote: wie oft ist eine gefundene Zahl an die falsche Kennzahl
    oder den falschen Arm gebunden (Ziel: klein, wichtiger als Abdeckung)?
  - Fremdzahl-Kontrolle: konkurrierende Signaturen (Ueberbindung) und
    Rollenfehler in Zellen mit mehreren Zahlen.
"""

from __future__ import annotations

from collections import Counter, defaultdict

FELD_STATISTIK = {
    "intervention_standard_deviation": "sd",
    "comparator_standard_deviation": "sd",
    "intervention_mean": "mean",
    "comparator_mean": "mean",
    "intervention_group_size": "n",
    "comparator_group_size": "n",
    "intervention_events": "events",
    "comparator_events": "events",
}


def _nahe(a: float, b: float) -> bool:
    return abs(a - b) <= 1e-9 * max(1.0, abs(b))


def treffermenge(zuordnungen: list[dict], zellen: list[dict]) -> dict:
    index: dict[str, list[dict]] = defaultdict(list)
    for z in zuordnungen:
        index[z["dokument"]].append(z)

    zeilen = []
    for zelle in zellen:
        try:
            wert = float(zelle.get("pruefwert", zelle["gold_value"]))
        except (TypeError, ValueError, KeyError):
            continue
        arm = zelle["arm"]
        erwartet = zelle.get("erwartete_kennzahl") or FELD_STATISTIK.get(zelle["field"], "")
        kandidaten = [z for z in index.get(zelle["dokument_id"], []) if _nahe(z["zahl"], wert)]
        gebunden = [z for z in kandidaten if z["status"] == "bound"]
        arm_korrekt = any(z["arm"] == arm for z in gebunden)
        stat_korrekt = any(z["arm"] == arm and z["statistik"] == erwartet for z in gebunden)
        zeilen.append({
            "record_id": zelle["record_id"], "split": zelle.get("split", ""),
            "field": zelle["field"], "dokument": zelle["dokument_id"],
            "gold": wert, "erwartete_kennzahl": erwartet, "erwarteter_arm": arm,
            "kandidaten": len(kandidaten), "gebunden": len(gebunden),
            "arm_korrekt": arm_korrekt, "kennzahl_korrekt": stat_korrekt,
            "gefundene_signaturen": sorted({(z["arm"], z["statistik"], z["status"])
                                            for z in kandidaten}),
        })

    gefunden = sum(1 for z in zeilen if z["kandidaten"])
    gebunden = sum(1 for z in zeilen if z["gebunden"])
    arm_ok = sum(1 for z in zeilen if z["arm_korrekt"])
    kennzahl_ok = sum(1 for z in zeilen if z["kennzahl_korrekt"])
    return {
        "zellen": len(zeilen),
        "wert_als_kandidat": gefunden,
        "davon_gebunden": gebunden,
        "arm_korrekt": arm_ok,
        "kennzahl_korrekt": kennzahl_ok,
        "abdeckung_der_zellen": round(kennzahl_ok / len(zeilen), 4) if zeilen else 0.0,
        "fehlgriffquote": round(1 - kennzahl_ok / gebunden, 4) if gebunden else None,
        "zeilen": zeilen,
    }


def fremdzahl_kontrolle(zuordnungen: list[dict]) -> dict:
    signaturen: dict[tuple, set[float]] = defaultdict(set)
    for z in zuordnungen:
        if z["status"] != "bound":
            continue
        signatur = (z["dokument"], z["tabelle_id"], z["arm"], z["outcome"],
                    z["zeitpunkt"], z["statistik"])
        signaturen[signatur].add(z["zahl"])
    konkurrenz = {k: v for k, v in signaturen.items() if len(v) > 1}

    # Rollenkontrolle: in Zellen mit zwei Zahlen muessen zwei verschiedene
    # Kennzahlen stehen; identische Rollen waeren ein Zuordnungsfehler.
    rollen_je_zelle: dict[tuple, list[str]] = defaultdict(list)
    for z in zuordnungen:
        if z["status"] in ("bound", "ambiguous"):
            rollen_je_zelle[(z["dokument"], z["tabelle_id"], z["zeile"], z["spalte"])].append(
                z["statistik"])
    mehrfach = [rollen for rollen in rollen_je_zelle.values() if len(rollen) >= 2]
    doppelt = sum(1 for rollen in mehrfach if len(set(rollen)) < len(rollen))

    return {
        "gebundene_signaturen": len(signaturen),
        "signaturen_mit_konkurrenz": len(konkurrenz),
        "konkurrenz_anteil": round(len(konkurrenz) / len(signaturen), 4) if signaturen else 0.0,
        "beispiele_konkurrenz": [
            {"signatur": list(k), "werte": sorted(v)[:5]} for k, v in list(konkurrenz.items())[:5]
        ],
        "zellen_mit_mehreren_rollen": len(mehrfach),
        "rollen_doppelt": doppelt,
        "zeitpunkt_offen": sum(1 for z in zuordnungen if z.get("zeitpunkt_offen")),
        "status": dict(Counter(z["status"] for z in zuordnungen)),
    }
