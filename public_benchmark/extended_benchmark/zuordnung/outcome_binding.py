"""Outcome-Zuordnung (Auftrag P2).

Das Outcome steht nicht nur im Spaltenkopf: es kann im Zeilenlabel, in der
Tabellenunterschrift, im Abschnittstitel oder in einer Fussnote stehen. Alle
Quellen werden geprueft, die beste gewinnt, Gleichstand wird mehrdeutig.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .evidence_graph import Beleg, Graph

STOPP = {
    "the", "and", "with", "from", "for", "after", "during", "between", "versus", "vs",
    "der", "die", "das", "und", "bei", "von", "mit", "level", "levels", "score",
    "scores", "total", "value", "values", "change", "changes", "mean", "gruppen",
}
MIN_TOKEN = 4


@dataclass
class OutcomeBindung:
    outcome: str
    status: str  # bound | ambiguous | unbound
    belege: list[Beleg] = field(default_factory=list)
    treffer: int = 0
    begruendung: str = ""


def _tokens(text: str) -> list[str]:
    roh = re.findall(r"[a-zA-ZäöüÄÖÜß]{4,}", (text or "").lower())
    return [t for t in roh if t not in STOPP]


def _treffer(tokens: list[str], quelle: str) -> int:
    klein = (quelle or "").lower()
    return sum(1 for t in tokens if t in klein)


def binde_outcome(graph: Graph, zeile: int, spalte: int, outcome_text: str) -> OutcomeBindung:
    tokens = _tokens(outcome_text)
    if not tokens:
        return OutcomeBindung("", "unbound", [], 0, "kein Outcome im Kontext")

    quellen: list[tuple[str, str, Beleg | None]] = []
    label = graph.label(zeile)
    if label:
        quellen.append(("zeilenlabel", label, Beleg("zeilenlabel", label, zeile=zeile,
                                                   detail=f"Zeilenlabel {zeile}")))
    gruppe = graph.gruppe(zeile)
    if gruppe and gruppe != label:
        quellen.append(("gruppenzeile", gruppe, Beleg("gruppenzeile", gruppe, zeile=zeile,
                                                    detail=f"Gruppenzeile ueber {zeile}")))
    kopf = " | ".join(graph.kopf(spalte))
    if kopf:
        quellen.append(("kopf", kopf, Beleg("kopf", kopf, spalte=spalte,
                                            detail=f"Spaltenkopf {spalte}")))
    if graph.caption:
        quellen.append(("caption", graph.caption, Beleg("caption", graph.caption,
                                                       detail="Tabellenunterschrift")))
    if graph.abschnitt:
        quellen.append(("abschnitt", graph.abschnitt, Beleg("abschnitt", graph.abschnitt,
                                                            detail="Abschnittstitel")))
    for note in graph.fussnoten:
        quellen.append(("fussnote", note, Beleg("fussnote", note, detail="Fussnote")))

    bewertet = [(art, text, beleg, _treffer(tokens, text)) for art, text, beleg in quellen]
    beste = max((t for *_, t in bewertet), default=0)
    if beste == 0:
        return OutcomeBindung("", "unbound", [], 0,
                              f"kein Outcome-Token aus {tokens[:4]} in Label, Kopf, Caption oder Fussnote")

    spitze = [(art, text, beleg) for art, text, beleg, t in bewertet if t == beste]
    if len({text for _, text, _ in spitze}) > 1:
        return OutcomeBindung(
            outcome_text, "ambiguous", [b for _, _, b in spitze if b], beste,
            f"{len(spitze)} Quellen gleich gut ({', '.join(a for a, _, _ in spitze)})",
        )
    art, text, beleg = spitze[0]
    eindeutig = beste >= 2 or (beste == 1 and len(tokens) == 1 and len(tokens[0]) >= 6)
    if not eindeutig:
        return OutcomeBindung(
            outcome_text, "unbound", [beleg] if beleg else [], beste,
            f"nur {beste} Token-Treffer in {art}; zu schwach fuer eine Bindung",
        )
    return OutcomeBindung(outcome_text, "bound", [beleg] if beleg else [], beste,
                          f"{beste} Token-Treffer in {art}")
