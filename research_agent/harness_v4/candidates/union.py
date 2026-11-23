"""Vereinigung der Kandidatenpfade (Auftrag §4.3).

Regel: **exakte Dubletten** werden zusammengefuehrt (gleiche Belegstelle,
gleicher Wert, gleiche Hypothesen) und behalten beide Pfade in
``generation_paths``. Alles andere bleibt getrennt - gleiche Stelle mit
anderem Wert, anderer Hypothese oder anderer Herkunft wird nie ueberschrieben
und nie verworfen. IDs bleiben eindeutig; ein Duplikat bricht ab.
"""

from __future__ import annotations

from dataclasses import dataclass, field as dcfield
from typing import Any, Dict, Iterable, List, Sequence, Tuple

from .models import Candidate, assert_unique_candidate_ids

PATHS = ("table", "prose", "endpoint")


def _hypothesis_key(candidate: Candidate) -> Tuple[Tuple[str, str, str], ...]:
    return tuple(sorted(
        (hypothesis.field, hypothesis.arm, hypothesis.timepoint)
        for hypothesis in candidate.hypotheses
    ))


def _merge_key(candidate: Candidate) -> Tuple[Any, ...]:
    return (
        candidate.document_id,
        tuple(sorted(candidate.source_refs)),
        round(candidate.value_normalized, 6),
        _hypothesis_key(candidate),
    )


@dataclass
class MergeResult:
    candidates: List[Candidate] = dcfield(default_factory=list)
    merged: int = 0
    per_path: Dict[str, int] = dcfield(default_factory=dict)
    ambiguous_sources: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "candidates": len(self.candidates),
            "merged_duplicates": self.merged,
            "per_path": dict(self.per_path),
            "ambiguous_sources": self.ambiguous_sources,
        }


def merge_paths(paths: Dict[str, Sequence[Candidate]]) -> MergeResult:
    result = MergeResult()
    by_key: Dict[Tuple[Any, ...], Candidate] = {}
    by_source: Dict[Tuple[str, ...], List[Candidate]] = {}

    for path in PATHS:
        candidates = list(paths.get(path, []))
        result.per_path[path] = len(candidates)
        for candidate in candidates:
            key = _merge_key(candidate)
            existing = by_key.get(key)
            if existing is not None:
                for name in candidate.generation_paths or [candidate.generation_path]:
                    if name not in existing.generation_paths:
                        existing.generation_paths.append(name)
                for ref in candidate.source_refs:
                    if ref not in existing.source_refs:
                        existing.source_refs.append(ref)
                result.merged += 1
                continue
            source_key = (candidate.document_id, tuple(sorted(candidate.source_refs)))
            # Gleiche Stelle, anderer Wert oder andere Hypothese: getrennt
            # lassen, nie ueberschreiben.
            by_source.setdefault(source_key, []).append(candidate)
            by_key[key] = candidate
            result.candidates.append(candidate)

    result.ambiguous_sources = sum(
        1 for candidates in by_source.values() if len(candidates) > 1
    )
    assert_unique_candidate_ids(result.candidates)
    return result
