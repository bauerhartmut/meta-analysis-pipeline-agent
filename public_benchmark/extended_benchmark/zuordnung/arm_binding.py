"""Armzuordnung (Auftrag P2).

Ein Arm wird nur gebunden, wenn die Tabellenstruktur die Beziehung traegt:
Spaltenkopf bei Typ A, Zeilenlabel bei Typ B. Nachbarschaft allein zaehlt
nicht - steht im eigenen Kopf kein Armname, bleibt der Arm unbekannt.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .evidence_graph import Beleg, Graph
from .orientation import Orientierung

MIN_NAME = 3
UNBEKANNT = "unbekannt"


@dataclass
class ArmBindung:
    arm: str  # intervention | comparator | unbekannt
    status: str  # bound | ambiguous | unbound
    belege: list[Beleg] = field(default_factory=list)
    begruendung: str = ""
    quelle_name: str = ""  # Name, der im Kopf oder Label stand (fuer die Armzahl)


def _rolle(name: str, rollen: dict[str, str]) -> str:
    return rollen.get(name.lower(), UNBEKANNT)


def binde_arm(
    graph: Graph,
    zeile: int,
    spalte: int,
    orientierung: Orientierung,
    rollen: dict[str, str],
) -> ArmBindung:
    namen = [n for n in rollen if n and len(n) >= MIN_NAME]

    if orientierung.status == "unbound":
        return ArmBindung(UNBEKANNT, "unbound", [], "Orientierung nicht bestimmbar")
    if orientierung.art == "arme_in_spalten":
        text = " | ".join(graph.kopf(spalte))
        for name in namen:
            if name.lower() in text.lower():
                beleg = Beleg("kopf", text, spalte=spalte, detail=f"Spaltenkopf {spalte}: {name}")
                # Matrix Arm x Arm: nennt die Zeile einen *anderen* Arm, ist die
                # Zuordnung der Zahl zum Spaltenarm nicht mehr eindeutig.
                label = graph.label(zeile)
                zeilen_arm = next((n for n in namen if n.lower() in label.lower()), "")
                if zeilen_arm and zeilen_arm.lower() != name.lower():
                    return ArmBindung(
                        UNBEKANNT, "ambiguous", [beleg],
                        f"Spalte nennt {name!r}, Zeile {zeilen_arm!r}",
                    )
                zusatz = " (Zeile nennt denselben Arm)" if zeilen_arm else ""
                return ArmBindung(
                    _rolle(name, rollen), "bound", [beleg],
                    f"Armname {name!r} im Spaltenkopf{zusatz}",
                    quelle_name=name,
                )
        return ArmBindung(
            UNBEKANNT, "unbound", [],
            f"Spalte {spalte} traegt keinen Armnamen (Kopf: {text[:80]!r}); "
            "Nachbarschaft allein wird nicht gewertet",
        )

    # Typ B: Arme in Zeilen
    label = graph.label(zeile)
    for name in namen:
        if name.lower() in label.lower():
            return ArmBindung(
                _rolle(name, rollen), "bound",
                [Beleg("zeilenlabel", label, zeile=zeile, detail=f"Zeilenlabel {zeile}: {name}")],
                f"Armname {name!r} im Zeilenlabel",
            )
    return ArmBindung(
        UNBEKANNT, "unbound", [],
        f"Zeilenlabel {label[:80]!r} traegt keinen Armnamen",
    )
