"""Semantische Zuordnung eines Kandidaten (Phase 4).

Die Zuordnung ist eine **Entscheidung mit Begruendung**, kein neuer Kandidat:
Sie nennt Feld, Arm, Zeitpunkt, Population, Statistik, Einheit und den
Endpunktbezug und traegt den Status ``resolved``, ``ambiguous`` oder
``unresolved``. Bei ``ambiguous`` bleiben alle moeglichen Felder in
``alternatives`` erhalten - es wird nichts stillschweigend ausgewaehlt.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field as dcfield
from typing import Any, Dict, List


@dataclass
class Assignment:
    candidate_id: str
    document_id: str
    record_id: str
    value: float
    field: str = ""
    arm: str = ""
    endpoint: str = ""
    endpoint_match: bool = False
    outcome_overlap: int = 0
    outcome_terms_count: int = 0
    declared: str = ""
    timepoint: str = ""
    timepoint_kind: str = ""
    population: str = ""
    statistic: str = ""
    unit: str = ""
    status: str = "unresolved"
    reason: str = ""
    rule: str = ""
    alternatives: List[str] = dcfield(default_factory=list)
    source_refs: List[str] = dcfield(default_factory=list)
    generation_paths: List[str] = dcfield(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
