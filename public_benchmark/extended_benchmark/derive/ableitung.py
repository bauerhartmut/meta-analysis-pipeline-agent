"""Ableitung: welche Formel liefert den fehlenden Wert, und wie sicher.

Regeln (V2.2-O):
  - Eine vorhandene Zelle wird nie ueberschrieben (`status = vorhanden`).
  - Exakte Formeln haben Vorrang vor Schaetzformeln.
  - Liefern mehrere Formeln verschiedene Werte (ausserhalb der Rundung),
    lautet der Status `ambiguous`; dann wird nichts gesetzt.
  - Jede Ableitung traegt ein Intervall aus der Rundung der Eingaben.
"""
from __future__ import annotations

import itertools
import math
from dataclasses import dataclass, field

from .evidenz import Fundstelle, Statistik
from .formeln import FORMELN, Formel, formeln_fuer


@dataclass
class Ableitung:
    ziel: str
    status: str  # vorhanden | derived | ambiguous | not_derivable
    wert: float | None
    intervall: tuple[float, float] | None
    formel_id: str
    eingaben: dict[str, float] = field(default_factory=dict)
    quellen: dict[str, Fundstelle] = field(default_factory=dict)
    begruendung: str = ""
    schaetzung: bool = False


def _intervall(formel: Formel, eingaben: dict[str, float], halb: dict[str, float]):
    """Wertebereich der Formel ueber die Eckpunkte der Eingabe-Rundung."""
    namen = list(formel.bedarf)
    ergebnisse: list[float] = []
    for kombi in itertools.product(*[(eingaben[n] - halb[n], eingaben[n] + halb[n]) for n in namen]):
        try:
            wert = formel.funktion(**dict(zip(namen, kombi)))
        except (ValueError, ZeroDivisionError, OverflowError):
            continue
        if math.isfinite(wert):
            ergebnisse.append(wert)
    if not ergebnisse:
        return None
    return (min(ergebnisse), max(ergebnisse))


# Zielfeld des Schemas -> Schluessel in Statistik.zahlen
ZIEL_KEY = {
    "standard_deviation": "sd",
    "group_size": "n",
    "events": "events",
    "mean": "mean",
}


def leite_ab(ziel: str, stat: Statistik) -> Ableitung:
    """Ableitung fuer ein Zielfeld aus den vorhandenen Zahlen eines Arms."""
    vorhanden_key = ZIEL_KEY.get(ziel, ziel)
    if vorhanden_key in stat.zahlen:
        return Ableitung(
            ziel=ziel, status="vorhanden", wert=stat.zahlen[vorhanden_key].wert, intervall=None,
            formel_id="", begruendung="Zelle ist vorhanden und wird nicht ueberschrieben",
        )

    kandidaten = formeln_fuer(ziel, stat.zahlen)
    if not kandidaten:
        alle = [f for f in FORMELN if f.ziel == ziel]
        fehlend = sorted({k for f in alle for k in f.bedarf} - set(stat.zahlen))
        return Ableitung(
            ziel=ziel, status="not_derivable", wert=None, intervall=None, formel_id="",
            begruendung=f"keine Formel vollstaendig; es fehlt: {', '.join(fehlend) or 'Zielformel'}",
        )

    gerechnet = []
    for formel in kandidaten:
        eingaben = {k: stat.zahlen[k].wert for k in formel.bedarf}
        halb = {k: stat.zahlen[k].halbbreite for k in formel.bedarf}
        wert = formel.funktion(**eingaben)
        gerechnet.append((formel, eingaben, halb, wert, _intervall(formel, eingaben, halb)))

    exakt = [g for g in gerechnet if not g[0].schaetzung]
    auswahl = exakt or gerechnet
    if len(auswahl) == 1:
        formel, eingaben, halb, wert, intervall = auswahl[0]
        return Ableitung(
            ziel=ziel, status="derived", wert=wert, intervall=intervall, formel_id=formel.id,
            eingaben=eingaben, quellen={k: stat.zahlen[k].fundstelle for k in formel.bedarf},
            begruendung=formel.beschreibung, schaetzung=formel.schaetzung,
        )

    werte = [g[3] for g in auswahl]
    streuung = max(werte) - min(werte)
    rundung = max(2 * max(g[2][k] for k in g[0].bedarf) for g in auswahl)
    if streuung <= rundung:
        formel, eingaben, halb, wert, intervall = auswahl[0]
        return Ableitung(
            ziel=ziel, status="derived", wert=sum(werte) / len(werte), intervall=intervall,
            formel_id="+".join(g[0].id for g in auswahl), eingaben=eingaben,
            quellen={k: stat.zahlen[k].fundstelle for k in formel.bedarf},
            begruendung="mehrere Formeln, Ergebnis innerhalb der Eingangsrundung gleich",
            schaetzung=any(g[0].schaetzung for g in auswahl),
        )
    return Ableitung(
        ziel=ziel, status="ambiguous", wert=None, intervall=None,
        formel_id="+".join(g[0].id for g in auswahl),
        begruendung=(
            "mehrere Formeln liefern verschiedene Werte ("
            + ", ".join(f"{g[0].id}={g[3]:.4g}" for g in auswahl) + ")"
        ),
    )


def innerhalb(ableitung: Ableitung, gold: float, zuschlag: float = 0.0) -> bool | None:
    """Liegt Gold im Rundungsintervall der Ableitung?"""
    if ableitung.status != "derived" or ableitung.intervall is None:
        return None
    lo, hi = ableitung.intervall
    return lo - zuschlag <= gold <= hi + zuschlag
