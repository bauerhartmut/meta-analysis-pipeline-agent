"""Auswertung der Zuordnung (Auftrag P2).

``gold_independent`` misst ohne Referenzwerte (Abdeckung, Mehrdeutigkeit,
Unikat-Pruefung). ``scoring`` liest Referenzwerte und darf nur getrennt laufen.
"""

from .gold_independent import metriken
from .namensaufloesung import kennzahlen
from .scoring import fremdzahl_kontrolle, treffermenge

__all__ = ["metriken", "kennzahlen", "treffermenge", "fremdzahl_kontrolle"]
