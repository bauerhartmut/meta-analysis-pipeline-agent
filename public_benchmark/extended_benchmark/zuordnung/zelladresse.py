"""Zelladresse aus Tabellenorientierung, Record und Modellbeleg (Pilot B).

Uebersetzt eine Modellantwort deterministisch in Tabellenkoordinaten:

* Arme in Zeilen:  Armzeile aus dem Record-Armnamen, Outcome-Spalte aus dem
  Beleg (Kopfkette) oder aus der Modellspalte.
* Arme in Spalten: Armspalte aus dem Record-Armnamen, Outcome-Zeile aus dem
  Beleg (Zeilenlabel) oder aus der Modellzeile.

Der Zeitpunkt wird aus der Tabellenstruktur gelesen: Gruppenzeile ueber der
Zeile oder Zeitsignal in der Kopfkette der Spalte.

Keine Adresse ist ein Ergebnis, kein Fehler: fehlt der Beleg oder der Arm in
der Struktur, bleibt die Liste leer und die Zuordnung wird abgelehnt.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .evidence_graph import Graph
from .orientation import Orientierung

ZEIT_MUSTER = re.compile(
    r"\b(baseline|pre|post|week|weeks|month|months|year|years|follow[- ]?up|"
    r"day|days|endpoint|end\s?point)\b", re.I)


@dataclass(frozen=True)
class ZellAdresse:
    """Eine konkrete Koordinate mit der Herkunft jeder Komponente."""

    zeile: int
    spalte: int
    arm: str
    outcome: str
    zeitpunkt: str
    quelle_arm: str
    quelle_outcome: str
    quelle_zeitpunkt: str

    @property
    def schluessel(self) -> str:
        return f"Z{self.zeile}S{self.spalte}"


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).strip()


def _enthaelt(text: str, muster: str) -> bool:
    a, b = _norm(text), _norm(muster)
    if not a or not b:
        return False
    return a == b or b in a or a in b


def _zeitsegment(text: str) -> str:
    """Nur der zeitliche Teil eines Kopfsegments, ohne Arm und Kennzahl."""
    teil = (text or "").split("|")[-1]
    teil = re.split(r":|\bmean\b|\bsd\b|\bse\b|\bp[- ]?value\b", teil,
                    maxsplit=1, flags=re.I)[0].strip()
    return teil if ZEIT_MUSTER.search(teil) else ""


def beleg_spalten(graph: Graph, beleg: str) -> list[int]:
    """Spalten, deren Kopfkette im Beleg zitiert wird."""
    treffer = []
    for spalte, kette in sorted(graph.kopf_je_spalte.items()):
        if any(len(teil.strip()) > 3 and _norm(teil) in _norm(beleg) for teil in kette):
            treffer.append(spalte)
    return treffer


def beleg_zeilen(graph: Graph, beleg: str) -> list[int]:
    """Zeilen, deren Label im Beleg zitiert wird."""
    return [zeile for zeile in graph.label_je_zeile
            if len(graph.label(zeile).strip()) > 3
            and _norm(graph.label(zeile)) in _norm(beleg)]


def arm_zeilen(graph: Graph, arm_name: str) -> list[int]:
    return [zeile for zeile in graph.label_je_zeile
            if _enthaelt(graph.label(zeile), arm_name)]


def arm_spalten(graph: Graph, arm_name: str) -> list[int]:
    return [spalte for spalte, kette in sorted(graph.kopf_je_spalte.items())
            if any(_enthaelt(teil, arm_name) for teil in kette)]


def zeitpunkt_aus(graph: Graph, zeile: int, spalte: int) -> tuple[str, str]:
    """Zeitpunkt aus Gruppenzeile oder Kopfkette, mit Herkunft."""
    gruppe = (graph.gruppe(zeile) or "").strip()
    if gruppe and ZEIT_MUSTER.search(gruppe):
        return gruppe, "gruppenzeile"
    for teil in reversed(graph.kopf(spalte)):
        zeit = _zeitsegment(teil)
        if zeit:
            return zeit, "kopfkette"
    zelle = graph.label(zeile)
    if zelle and ZEIT_MUSTER.search(zelle):
        return zelle.strip(), "zeilenlabel"
    return "", ""


def adressen(
    graph: Graph,
    orientierung: Orientierung,
    arm_name: str,
    beleg: str,
    modell_zeile: int | None = None,
    modell_spalte: int | None = None,
) -> list[ZellAdresse]:
    """Alle Koordinaten, die Arm, Beleg und Zeitpunkt gemeinsam tragen."""
    arme_in_zeilen = orientierung.art != "arme_in_spalten"

    if arme_in_zeilen:
        zeilen = arm_zeilen(graph, arm_name)
        spalten = beleg_spalten(graph, beleg)
        if not spalten and modell_spalte is not None:
            spalten = [modell_spalte]
        quelle_arm, quelle_outcome = "zeilenlabel", "beleg:kopfkette"
    else:
        spalten = arm_spalten(graph, arm_name)
        zeilen = beleg_zeilen(graph, beleg)
        if not zeilen and modell_zeile is not None:
            zeilen = [modell_zeile]
        quelle_arm, quelle_outcome = "kopfkette", "beleg:zeilenlabel"

    ergebnis: list[ZellAdresse] = []
    for zeile in sorted(set(zeilen)):
        for spalte in sorted(set(spalten)):
            zeitpunkt, quelle_zeit = zeitpunkt_aus(graph, zeile, spalte)
            ergebnis.append(ZellAdresse(
                zeile=zeile, spalte=spalte,
                arm=(graph.label(zeile) if arme_in_zeilen
                     else " | ".join(graph.kopf(spalte))),
                outcome=(beleg.strip() if beleg else
                         (" | ".join(graph.kopf(spalte)) if arme_in_zeilen
                          else graph.label(zeile))),
                zeitpunkt=zeitpunkt,
                quelle_arm=quelle_arm, quelle_outcome=quelle_outcome,
                quelle_zeitpunkt=quelle_zeit))
    return ergebnis
