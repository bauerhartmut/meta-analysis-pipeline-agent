"""Stufe 9: Conflict Resolution (Auftrag §13).

Widerspruechliche Kandidaten werden **nicht** nach Reihenfolge, nicht nach
Modellwahrscheinlichkeit und nicht nach Naehe zu irgendeinem Referenzwert
aufgeloest. Es gibt genau zwei dokumentierte automatische Entscheidungen:

1. **Identische Werte** mehrerer Belege werden zusammengefuehrt; die
   Beleg-IDs bleiben alle erhalten (``IDENTICAL``).
2. **Ein Kandidat ist verifiziert, die anderen sind widerlegt** — dann traegt
   der verifizierte (``*_REJECTED``-Regel unten). Das ist keine Mehrheit,
   sondern ein Beleg.

Alles andere bleibt ``CONFLICTING_EVIDENCE`` oder ``AMBIGUOUS`` mit
dokumentierter Ursache:

* ``PARSER_DIFFERENCE`` - unterschiedliche Parserquelle (Markdown vs. JATS)
* ``TIMEPOINT_DIFFERENCE`` - Kandidaten tragen verschiedene Zeitpunkte
* ``STATISTIC_DIFFERENCE`` - Mean/Median, SD/SE, Prozent/Anzahl
* ``POPULATION_DIFFERENCE`` - unterschiedliche Population im Zeilenschild
* ``SUPPLEMENT`` / ``ERRATUM`` - nur wenn die Quelle es ausdruecklich sagt
* ``UNKNOWN`` - wenn keine Ursache belegt ist (der ehrliche Fall)

Der Konflikt wird gespeichert, nicht geglaettet. Ein ``CONFLICTING_EVIDENCE``
geht nie in einen Pool.
"""

from __future__ import annotations

from dataclasses import dataclass, field as dcfield
from typing import Dict, List, Optional, Sequence, Tuple

from .evidence_index import EvidenceIndex
from .schema import (
    Candidate,
    CandidateState,
    ConflictCause,
    VerificationOutcome,
    VerificationResult,
)

# Nur diese Ursachen rechtfertigen eine automatische Entscheidung.
AUTO_RESOLVED = (ConflictCause.IDENTICAL,)


@dataclass
class ConflictResolution:
    field: str
    arm: str
    state: CandidateState
    value: Optional[float] = None
    cause: ConflictCause = ConflictCause.UNKNOWN
    evidence_ids: List[str] = dcfield(default_factory=list)
    candidate_id: str = ""
    reasons: List[str] = dcfield(default_factory=list)
    competing: List[Dict[str, object]] = dcfield(default_factory=list)

    def to_dict(self) -> Dict[str, object]:
        return {
            "field": self.field,
            "arm": self.arm,
            "state": self.state.value,
            "value": self.value,
            "cause": self.cause.value,
            "evidence_ids": self.evidence_ids,
            "candidate_id": self.candidate_id,
            "reasons": self.reasons,
            "competing": self.competing,
        }


def resolve(
    field_name: str,
    arm: str,
    candidates: Sequence[Candidate],
    verifications: Sequence[VerificationResult],
    index: EvidenceIndex,
) -> ConflictResolution:
    """Feldweise Entscheidung aus Kandidaten und ihren Pruefbefunden."""
    usable = [c for c in candidates if c.value is not None]
    if not usable:
        return ConflictResolution(
            field=field_name, arm=arm, state=CandidateState.NOT_FOUND,
            reasons=["kein_kandidat"],
        )

    outcome_by_candidate = {v.candidate_id: v.outcome for v in verifications}
    verified = [
        c for c in usable
        if outcome_by_candidate.get(c.candidate_id) is VerificationOutcome.VERIFIED
    ]
    disputed = [
        c for c in usable
        if outcome_by_candidate.get(c.candidate_id) is VerificationOutcome.DISPUTED
    ]
    rejected = [
        c for c in usable
        if outcome_by_candidate.get(c.candidate_id) is VerificationOutcome.REJECTED
    ]

    pool = verified or [c for c in usable if c not in rejected]
    if not pool:
        return ConflictResolution(
            field=field_name, arm=arm, state=CandidateState.INSUFFICIENT_EVIDENCE,
            reasons=["alle_kandidaten_widerlegt"],
            competing=[_entry(c) for c in usable],
        )

    values = {round(c.value, 6) for c in pool if c.value is not None}
    if len(values) == 1:
        chosen = pool[0]
        evidence_ids: List[str] = []
        for candidate in pool:
            for evidence_id in candidate.evidence_ids:
                if evidence_id not in evidence_ids:
                    evidence_ids.append(evidence_id)
        cause = ConflictCause.IDENTICAL if len(pool) > 1 else ConflictCause.UNKNOWN
        return ConflictResolution(
            field=field_name, arm=arm, state=CandidateState.FOUND,
            value=chosen.value, cause=cause, evidence_ids=evidence_ids,
            candidate_id=chosen.candidate_id,
            reasons=["ein_belegter_wert"] if len(pool) == 1 else ["identische_werte_zusammengefuehrt"],
            competing=[_entry(c) for c in usable] if len(usable) > 1 else [],
        )

    if disputed:
        return ConflictResolution(
            field=field_name, arm=arm, state=CandidateState.CONFLICTING_EVIDENCE,
            cause=_cause(disputed, index), reasons=["belegstellen_widersprechen"],
            competing=[_entry(c) for c in usable],
            evidence_ids=_evidence(disputed),
        )

    if len(verified) > 1:
        return ConflictResolution(
            field=field_name, arm=arm, state=CandidateState.CONFLICTING_EVIDENCE,
            cause=_cause(verified, index), reasons=["mehrere_verifizierte_werte"],
            competing=[_entry(c) for c in usable],
            evidence_ids=_evidence(verified),
        )

    return ConflictResolution(
        field=field_name, arm=arm, state=CandidateState.AMBIGUOUS,
        cause=_cause(pool, index), reasons=["mehrdeutige_kandidaten"],
        competing=[_entry(c) for c in usable],
        evidence_ids=_evidence(pool),
    )


def resolve_all(
    candidates: Sequence[Candidate],
    verifications: Sequence[VerificationResult],
    index: EvidenceIndex,
) -> List[ConflictResolution]:
    grouped: Dict[Tuple[str, str], List[Candidate]] = {}
    for candidate in candidates:
        if candidate.value is None:
            continue
        grouped.setdefault((candidate.field, candidate.arm), []).append(candidate)
    keys = set(grouped)
    # Fehlende Felder bleiben sichtbar.
    for candidate in candidates:
        if candidate.value is None:
            keys.add((candidate.field, candidate.arm))
    return [
        resolve(field_name, arm, grouped.get((field_name, arm), []), verifications, index)
        for field_name, arm in sorted(keys)
    ]


def _cause(candidates: Sequence[Candidate], index: EvidenceIndex) -> ConflictCause:
    """Ursache nur, wenn sie belegbar ist; sonst ``UNKNOWN``."""
    sources = set()
    timepoints = set()
    statistics = set()
    populations = set()
    for candidate in candidates:
        timepoints.add((candidate.timepoint or "").lower())
        statistics.add(candidate.statistic or "")
        for evidence_id in candidate.evidence_ids:
            unit = index.get(evidence_id)
            if unit is None:
                continue
            sources.add(unit.parser_source)
            populations.add((unit.row_label or "").lower())
    if len(sources) > 1:
        return ConflictCause.PARSER_DIFFERENCE
    if len(timepoints - {""}) > 1:
        return ConflictCause.TIMEPOINT_DIFFERENCE
    if len({s for s in statistics if s}) > 1:
        return ConflictCause.STATISTIC_DIFFERENCE
    if len({p for p in populations if p}) > 1:
        return ConflictCause.POPULATION_DIFFERENCE
    return ConflictCause.UNKNOWN


def _evidence(candidates: Sequence[Candidate]) -> List[str]:
    out: List[str] = []
    for candidate in candidates:
        for evidence_id in candidate.evidence_ids:
            if evidence_id not in out:
                out.append(evidence_id)
    return out


def _entry(candidate: Candidate) -> Dict[str, object]:
    return {
        "candidate_id": candidate.candidate_id,
        "value": candidate.value,
        "statistic": candidate.statistic,
        "timepoint": candidate.timepoint,
        "evidence_ids": list(candidate.evidence_ids),
    }
