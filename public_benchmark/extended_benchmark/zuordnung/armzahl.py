"""Armzahl als Strukturmerkmal (Auftrag P5b).

Verglichen wird die Zahl der Tabellenarme **derselben Kopfstufe** mit der Zahl
der Registerarme. Nicht gezaehlt werden:

* andere Kopfstufen (sonst wuerden Messzeitpunkte und Untergruppen mitzaehlen),
* Kennzahlspalten (Mean, SD, n, CI),
* Strukturwoerter (Outcome, Characteristic, Variable).

Eine Abweichung erzeugt **keine** neue Armzuordnung. Sie ist ein Befund und
fuehrt in der Zuordnung zu ``unbound`` mit Begruendung (fail-closed).
"""

from __future__ import annotations

from dataclasses import dataclass

from .evidence_graph import Graph
from .spaltenfilter import ist_kennzahlspalte

STRUKTURWORTE = {
    "outcome", "outcomes", "characteristic", "characteristics", "variable",
    "variables", "parameter", "parameters", "item", "items", "measure",
    "measures", "endpoint", "endpoints", "factor", "factors", "time point",
    "subgroup", "subgroups", "category", "categories", "domain", "scale",
    "assessment", "questionnaire", "group comparison", "comparison",
}


@dataclass(frozen=True)
class ArmzahlBefund:
    """Ergebnis der Armzahlpruefung fuer eine Spalte."""

    status: str  # ok | abweichung | nicht_pruefbar
    tabelle_arme: tuple[str, ...] = ()
    register_arme: int = 0
    stufe: int | None = None
    begruendung: str = ""

    @property
    def abweichung(self) -> bool:
        return self.status == "abweichung"

    def als_dict(self) -> dict:
        return {"status": self.status, "tabelle_arme": list(self.tabelle_arme),
                "register_arme": self.register_arme, "stufe": self.stufe,
                "begruendung": self.begruendung}


def _sauber(text: str) -> str:
    return " ".join((text or "").lower().split())


def stufe_im_kopf(graph: Graph, spalte: int, name: str) -> int | None:
    """Index der Kopfstufe, in der dieser Armname steht."""
    for stufe, text in enumerate(graph.kopf(spalte)):
        if name and name.lower() in (text or "").lower():
            return stufe
    return None


def _arme_der_stufe(graph: Graph, stufe: int, kettenlaenge: int) -> list[str]:
    """Distinkte Armnamen derselben Kopfstufe (ohne Kennzahl- und Strukturwoerter)."""
    namen: list[str] = []
    for spalte, kette in sorted(graph.kopf_je_spalte.items()):
        if len(kette) != kettenlaenge or stufe >= len(kette):
            continue
        text = (kette[stufe] or "").strip()
        if not text or _sauber(text) in STRUKTURWORTE:
            continue
        if ist_kennzahlspalte(text):
            continue
        if text not in namen:
            namen.append(text)
    return namen


def pruefe_armzahl(
    graph: Graph,
    spalte: int,
    name: str,
    registerarme: int,
) -> ArmzahlBefund:
    """Armzahl derselben Kopfstufe gegen die Zahl der Registerarme pruefen."""
    if registerarme < 2:
        return ArmzahlBefund("nicht_pruefbar", register_arme=registerarme,
                             begruendung="weniger als zwei Registerarme")
    stufe = stufe_im_kopf(graph, spalte, name)
    if stufe is None:
        return ArmzahlBefund("nicht_pruefbar", register_arme=registerarme,
                             begruendung="Armname nicht im Spaltenkopf")
    kette = graph.kopf(spalte)
    arme = _arme_der_stufe(graph, stufe, len(kette))
    if len(arme) <= registerarme:
        return ArmzahlBefund("ok", tuple(arme), registerarme, stufe,
                             f"{len(arme)} Tabellenarme gegen {registerarme} Registerarme")
    return ArmzahlBefund(
        "abweichung", tuple(arme), registerarme, stufe,
        f"Armzahl-Abweichung: {len(arme)} Tabellenarme in Kopfstufe {stufe} "
        f"gegen {registerarme} Registerarme ({', '.join(arme[:4])})",
    )
