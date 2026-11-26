"""Strukturelle Zuordnung (Auftrag P2).

Bindet Zahlenkandidaten ueber Tabellenstruktur an Arm, Outcome und Zeitpunkt.
Kein Referenzwert, keine Netz- oder Modellaufrufe.
"""

from .aehnlichkeit import (
    Signal, gruppengroessensignal, positionssignal, rolle_aus_name, signale, tokenisiere,
)
from .arm_binding import ArmBindung, binde_arm
from .evidence_graph import Beleg, Graph, baue_graph, rolle_an_position, rollen_im_zelltext
from .kontext_audit import (
    AuditBefund, Dimension, erfasse_register, erfasse_tabelle, inventar, klassifiziere,
)
from .namen import Namenskandidat, registerkandidaten, sammle, tabellenkandidaten
from .namensaufloesung import Namenszuordnung, loese_auf, loese_dokument_auf, pruefe_konflikte
from .orientation import Orientierung, bestimme_orientierung
from .outcome_binding import OutcomeBindung, binde_outcome
from .timepoint_binding import ZeitpunktBindung, binde_zeitpunkt
from .validator import BOUND, AMBIGUOUS, UNBOUND, INVALID, Zuordnung, entdopple, ordne, validiere

__all__ = [
    "ArmBindung", "binde_arm", "Beleg", "Graph", "baue_graph", "rolle_an_position",
    "rollen_im_zelltext", "Orientierung", "bestimme_orientierung", "OutcomeBindung",
    "binde_outcome", "ZeitpunktBindung", "binde_zeitpunkt", "BOUND", "AMBIGUOUS",
    "UNBOUND", "INVALID", "Zuordnung", "entdopple", "ordne", "validiere",
    "Signal", "signale", "tokenisiere", "positionssignal", "gruppengroessensignal",
    "Namenskandidat", "tabellenkandidaten", "registerkandidaten", "sammle",
    "Namenszuordnung", "loese_auf", "loese_dokument_auf", "pruefe_konflikte",
    "rolle_aus_name", "AuditBefund", "Dimension", "erfasse_register", "erfasse_tabelle",
    "inventar", "klassifiziere",
]
