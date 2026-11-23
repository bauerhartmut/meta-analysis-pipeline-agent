"""Konfliktaufloesung (Stufe 6).

Je Record und Feld wird **eine** Zelle ausgegeben - oder ausdruecklich keine.
Ein ``Conflict`` belegt, welche Zuordnungen konkurrierten, warum eine gewann
oder warum offen geblieben ist. Es gibt keine stille Auswahl per
Dict-Ueberschreibung.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field as dcfield
from typing import Any, Dict, List


@dataclass
class ResolvedCell:
    record_id: str
    field: str
    status: str  # resolved | conflicting | not_found
    value: float | None = None
    candidate_id: str = ""
    evidence_class: str = ""
    support: int = 0
    reason: str = ""
    timepoint: str = ""
    timepoint_kind: str = ""
    source_refs: List[str] = dcfield(default_factory=list)
    alternatives: List[float] = dcfield(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class Conflict:
    conflict_id: str
    record_id: str
    field: str
    cause: str
    competing: List[Dict[str, Any]] = dcfield(default_factory=list)
    resolved: bool = False
    chosen_candidate_id: str = ""
    reason: str = ""
    source_refs: List[str] = dcfield(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
