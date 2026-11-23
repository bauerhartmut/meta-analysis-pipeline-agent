"""Evidenz und Reparatur (Phase 5).

Jede Reparatur ist eine ``RepairAction`` mit Stufe (1-8), Suchauftrag, Fund,
Source-IDs und semantischem Ergebnis. Ein ``EvidenceVerdict`` sagt, welche
Evidenzklasse den Kandidaten stuetzt (E1 Zelle, E2 Satz, E3 zusammengesetzt)
und welchen Status er danach hat. Ohne Protokoll kein
``verified_with_context``.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field as dcfield
from typing import Any, Dict, List


@dataclass
class RepairAction:
    step: int
    query: str
    found: bool
    reason: str = ""
    semantic_ok: bool = False
    source_refs: List[str] = dcfield(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class EvidenceVerdict:
    candidate_id: str
    evidence_class: str = ""
    status: str = "unsupported"
    checks: List[str] = dcfield(default_factory=list)
    repair_actions: List[RepairAction] = dcfield(default_factory=list)
    source_refs: List[str] = dcfield(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "candidate_id": self.candidate_id,
            "evidence_class": self.evidence_class,
            "status": self.status,
            "checks": list(self.checks),
            "repair_actions": [action.to_dict() for action in self.repair_actions],
            "source_refs": list(self.source_refs),
        }
