"""Phase 3: recall-first Kandidatengenerierung mit vier Pfaden."""

from .generators import (  # noqa: F401
    AuditReport,
    audit,
    generate_endpoint,
    generate_prose,
    generate_table,
)
from .metrics import candidate_recall  # noqa: F401
from .models import (  # noqa: F401
    Candidate,
    CandidateFactory,
    DuplicateCandidateId,
    SemanticHypothesis,
    assert_unique_candidate_ids,
)
from .union import MergeResult, merge_paths  # noqa: F401

__all__ = [
    "AuditReport",
    "Candidate",
    "CandidateFactory",
    "DuplicateCandidateId",
    "MergeResult",
    "SemanticHypothesis",
    "assert_unique_candidate_ids",
    "audit",
    "candidate_recall",
    "generate_endpoint",
    "generate_prose",
    "generate_table",
    "merge_paths",
]
