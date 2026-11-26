"""Tabellenorientierung (Auftrag P2).

Typ A: Arme in Spalten. Typ B: Arme in Zeilen. Beides muss unterstuetzt
werden, weil die Zuordnung sonst an der halben Tabellenlandschaft scheitert.

Die Orientierung wird **belegt**, nicht geraten: gezaehlt wird, in wie vielen
Kopfzellen und in wie vielen Zeilenlabels ein Armname steht.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .evidence_graph import Beleg, Graph

MIN_NAME = 3


@dataclass
class Orientierung:
    art: str  # arme_in_spalten | arme_in_zeilen | unklar
    status: str  # bound | ambiguous | unbound
    belege: list[Beleg] = field(default_factory=list)
    treffer_kopf: int = 0
    treffer_zeile: int = 0
    doppelt: bool = False
    hinweis: str = ""


def _namen(arm_namen: list[str]) -> list[str]:
    return [n.strip() for n in arm_namen if n and len(n.strip()) >= MIN_NAME]


def _im_text(text: str, namen: list[str]) -> str:
    klein = (text or "").lower()
    for name in namen:
        if name.lower() in klein:
            return name
    return ""


def bestimme_orientierung(graph: Graph, arm_namen: list[str]) -> Orientierung:
    namen = _namen(arm_namen)
    if not namen:
        return Orientierung("unklar", "unbound", hinweis="keine Armnamen im Kontext")

    kopf_belege: list[Beleg] = []
    kopf_spalten: set[int] = set()
    for spalte, kette in graph.kopf_je_spalte.items():
        text = " | ".join(kette)
        if _im_text(text, namen):
            kopf_spalten.add(spalte)
            kopf_belege.append(Beleg("kopf", text, spalte=spalte, detail=f"Spalte {spalte}"))

    label_belege: list[Beleg] = []
    label_zeilen: set[int] = set()
    for zeile, label in graph.label_je_zeile.items():
        if _im_text(label, namen):
            label_zeilen.add(zeile)
            label_belege.append(Beleg("zeilenlabel", label, zeile=zeile, detail=f"Zeile {zeile}"))

    treffer_kopf = len(kopf_spalten)
    treffer_zeile = len(label_zeilen)

    if treffer_kopf and treffer_zeile:
        # Beide Seiten tragen Armnamen (Matrix Arm x Arm): die Spalte benennt den
        # Arm, die Zeile wird als zweiter Faktor mitgefuehrt.
        return Orientierung(
            "arme_in_spalten", "bound", kopf_belege + label_belege, treffer_kopf, treffer_zeile,
            doppelt=True,
            hinweis="Armnamen in Kopf und Zeilenlabels",
        )
    if treffer_kopf >= 1:
        return Orientierung("arme_in_spalten", "bound", kopf_belege, treffer_kopf, 0,
                            "Armname im Spaltenkopf")
    if treffer_zeile >= 1:
        return Orientierung("arme_in_zeilen", "bound", label_belege, 0, treffer_zeile,
                            "Armname im Zeilenlabel")
    return Orientierung("unklar", "unbound", hinweis="kein Armname in Kopf oder Labels")
