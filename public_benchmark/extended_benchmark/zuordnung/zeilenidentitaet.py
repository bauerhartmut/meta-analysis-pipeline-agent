"""Zeilenidentitaet (Auftrag P6a).

Eine Zahl gehoert zu genau einer Tabellenzeile. Diese Zeile ist die Einheit, in
der Arm, Outcome und Zeitpunkt gelten - nicht die Tabelle und nicht die Menge
der gerade vorhandenen Kandidaten.

Der Kontext wird ausschliesslich aus der XML-Struktur gebildet:

* Dokument, Tabelle und Abschnitt benennen die Fundstelle,
* ``zeile`` ist der Zeilenindex im Raster,
* ``label`` ist die Zeilenbeschriftung der Zeile selbst,
* ``gruppe`` ist die Gruppenzeile (Blocktitel, Messzeitpunkt), die ueber der
  Zeile steht - sie wird **nur** vererbt, wenn sie als eigene Einzelzellzeile
  vor der Zeile belegt ist. Nachbarschaft allein genuegt nicht.

Kein Raten: fehlt die Zeile, bleibt der Kontext leer und ``belegt`` ist False.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..xmlkandidaten.kandidaten import Kandidat
from .evidence_graph import Graph


@dataclass(frozen=True)
class ZeilenKontext:
    """Stabile Herkunft einer Zeile."""

    dokument: str
    tabelle_id: str
    abschnitt: str
    zeile: int
    label: str
    gruppe: str
    belegt: bool

    @property
    def identitaet(self) -> str:
        """Signatur der Zeile, unabhaengig von Zahl und Nachbarkandidaten."""
        teile = (self.dokument, self.tabelle_id, self.abschnitt[:60], str(self.zeile))
        return "|".join(teile)


def zeilenkontext(kandidat: Kandidat, graph: Graph) -> ZeilenKontext:
    """Kontext aus Kandidat und Graph; ohne Zeilenindex nicht belegt."""
    zeile = kandidat.zeile
    label = (kandidat.zeilenlabel or graph.label(zeile) or "").strip()
    # Gruppenzeile nur, wenn der Graph sie als strukturelle Einzelzellzeile
    # oberhalb dieser Zeile fuehrt (siehe ``_trenne_gruppen_und_noten``).
    gruppe = (graph.gruppe(zeile) or "").strip()
    if gruppe and gruppe == label:
        gruppe = ""
    belegt = isinstance(zeile, int) and zeile >= 0 and bool(kandidat.tabelle_id)
    return ZeilenKontext(
        dokument=kandidat.dokument,
        tabelle_id=kandidat.tabelle_id,
        abschnitt=kandidat.abschnitt or graph.abschnitt,
        zeile=zeile,
        label=label,
        gruppe=gruppe,
        belegt=belegt,
    )
