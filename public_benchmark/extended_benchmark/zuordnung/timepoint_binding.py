"""Zeitpunkt-Zuordnung (Auftrag P2).

Zeitpunkte stehen selten im Spaltenkopf. Geprueft werden Zeilenlabel, Kopf,
Caption und Abschnitt; die naechste Quelle gewinnt. Ohne Treffer bleibt der
Zeitpunkt ``offen`` - das ist ein regulaerer Zustand, keine Luecke, die
gefuellt werden darf.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .evidence_graph import Beleg, Graph

MUSTER = {
    "baseline": re.compile(
        r"\bbaseline\b|\bpre[- ]?(treatment|intervention|operative)\b|\bbefore\b|"
        r"\baufnahme\b|\binitial\b|\bpre\b|\bt0\b", re.I),
    "follow_up": re.compile(
        r"\bfollow[- ]?up\b|\b\d+\s*(day|week|wk|month|mo|year|yr)s?\b|"
        r"\b(fu\d+|t[1-9]\d*|m[1-9]\d*)\b", re.I),
    "endpunkt": re.compile(
        r"\bend(point)?\b|\bfinal\b|\bpost\b|\bafter\b|\bdischarge\b|\bende\b", re.I),
}

OFFEN = "offen"


@dataclass
class ZeitpunktBindung:
    zeitpunkt: str  # baseline | follow_up | endpunkt | offen
    status: str  # bound | ambiguous | unbound
    belege: list[Beleg] = field(default_factory=list)
    begruendung: str = ""


def _kategorien(text: str) -> set[str]:
    return {name for name, muster in MUSTER.items() if muster.search(text or "")}


def binde_zeitpunkt(graph: Graph, zeile: int, spalte: int) -> ZeitpunktBindung:
    quellen = [
        ("zeilenlabel", graph.label(zeile), Beleg("zeilenlabel", graph.label(zeile),
                                                  zeile=zeile, detail=f"Zeilenlabel {zeile}")),
        ("gruppenzeile", graph.gruppe(zeile), Beleg("gruppenzeile", graph.gruppe(zeile),
                                                    zeile=zeile, detail=f"Gruppenzeile ueber {zeile}")),
        ("kopf", " | ".join(graph.kopf(spalte)), Beleg("kopf", " | ".join(graph.kopf(spalte)),
                                                     spalte=spalte, detail=f"Spaltenkopf {spalte}")),
        ("caption", graph.caption, Beleg("caption", graph.caption, detail="Tabellenunterschrift")),
        ("abschnitt", graph.abschnitt, Beleg("abschnitt", graph.abschnitt,
                                             detail="Abschnittstitel")),
    ]
    for art, text, beleg in quellen:
        if not text:
            continue
        treffer = _kategorien(text)
        if len(treffer) == 1:
            zeitpunkt = next(iter(treffer))
            return ZeitpunktBindung(zeitpunkt, "bound", [beleg],
                                    f"Zeitpunkt {zeitpunkt!r} in {art}: {text[:80]!r}")
        if len(treffer) > 1:
            return ZeitpunktBindung(OFFEN, "ambiguous", [beleg],
                                    f"mehrere Zeitpunkte in {art}: {sorted(treffer)}")
    return ZeitpunktBindung(OFFEN, "unbound", [], "kein Zeitpunkt in Label, Kopf, Caption oder Abschnitt")
