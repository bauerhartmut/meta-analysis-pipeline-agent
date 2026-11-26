"""Referenzwertfreie XML-Tabellen- und Kandidatenstufe (Auftrag P1).

Die Module lesen ausschliesslich XML-Dokumente und liefern Tabellenraster mit
struktureller Herkunft. Keine Referenzwerte, keine Netz- oder Modellaufrufe,
keine Zuordnung zu Arm, Outcome oder Zeitpunkt.
"""

from .kandidaten import (
    Kandidat,
    Strukturbericht,
    kandidaten_aus_dokument,
    kandidaten_aus_tabelle,
    struktur_bericht,
    zahl_wert,
)
from .parser import Dokument, Tabelle, Zelle, lade_dokument

__all__ = [
    "Dokument", "Tabelle", "Zelle", "lade_dokument", "Kandidat", "Strukturbericht",
    "kandidaten_aus_dokument", "kandidaten_aus_tabelle", "struktur_bericht", "zahl_wert",
]
