"""Kandidatenmodell und ID-Vergabe (v4, Phase 3).

Ein Kandidat ist eine **Hypothese mit Herkunft**, kein Ergebnis. Er traegt den
Wert, die Belegstellen und null bis mehrere semantische Hypothesen. Erst Phase 4
entscheidet, welche Hypothese gilt; Phase 3 sammelt.

IDs sind global eindeutig: ``{document_id}|{generation_path}|{nr:05d}`` mit
einem Zaehler je Dokument und Pfad. Doppelte IDs brechen ab, bevor eine Metrik
entsteht.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import asdict, dataclass, field as dcfield
from typing import Any, Dict, List, Optional


class DuplicateCandidateId(RuntimeError):
    """Zwei Kandidaten mit derselben ID - harter Fehler, keine Ueberschreibung."""


@dataclass
class SemanticHypothesis:
    """Eine moegliche Zuordnung; mehrere duerfen gleichzeitig bestehen."""

    field: str = ""
    arm: str = ""
    timepoint: str = ""
    statistic: str = ""
    population: str = ""
    rule: str = ""
    source_refs: List[str] = dcfield(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class Candidate:
    candidate_id: str
    document_id: str
    record_id: str
    value_raw: str
    value_normalized: float
    generation_path: str
    generation_paths: List[str] = dcfield(default_factory=list)
    source_refs: List[str] = dcfield(default_factory=list)
    unit_raw: str = ""
    context: Dict[str, str] = dcfield(default_factory=dict)
    hypotheses: List[SemanticHypothesis] = dcfield(default_factory=list)
    status: str = "unresolved"
    note: str = ""

    @property
    def kind(self) -> str:
        return f"{self.context.get('header', '')} {self.context.get('row_label', '')}"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "candidate_id": self.candidate_id,
            "document_id": self.document_id,
            "record_id": self.record_id,
            "value_raw": self.value_raw,
            "value_normalized": self.value_normalized,
            "generation_path": self.generation_path,
            "generation_paths": list(self.generation_paths or [self.generation_path]),
            "source_refs": list(self.source_refs),
            "unit_raw": self.unit_raw,
            "context": dict(self.context),
            "hypotheses": [hypothesis.to_dict() for hypothesis in self.hypotheses],
            "status": self.status,
            "note": self.note,
        }


class CandidateFactory:
    """Vergibt deterministische, je Dokument und Pfad eindeutige IDs."""

    def __init__(self, document_id: str, record_id: str) -> None:
        self.document_id = document_id
        self.record_id = record_id
        self._counters: Counter = Counter()

    def make(
        self,
        path: str,
        value_raw: str,
        value: float,
        *,
        source_refs: List[str],
        context: Optional[Dict[str, str]] = None,
        hypotheses: Optional[List[SemanticHypothesis]] = None,
        unit_raw: str = "",
        status: str = "unresolved",
        note: str = "",
    ) -> Candidate:
        self._counters[path] += 1
        candidate_id = f"{self.document_id}|{path}|{self._counters[path]:05d}"
        return Candidate(
            candidate_id=candidate_id,
            document_id=self.document_id,
            record_id=self.record_id,
            value_raw=value_raw,
            value_normalized=value,
            generation_path=path,
            generation_paths=[path],
            source_refs=list(source_refs),
            unit_raw=unit_raw,
            context=dict(context or {}),
            hypotheses=list(hypotheses or []),
            status=status,
            note=note,
        )


def assert_unique_candidate_ids(candidates: List[Candidate]) -> None:
    seen: Dict[str, str] = {}
    for candidate in candidates:
        if candidate.candidate_id in seen:
            raise DuplicateCandidateId(
                f"doppelte candidate_id: {candidate.candidate_id} "
                f"({seen[candidate.candidate_id]} / {candidate.generation_path})"
            )
        seen[candidate.candidate_id] = candidate.generation_path
