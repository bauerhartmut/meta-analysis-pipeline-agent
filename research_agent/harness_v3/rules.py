"""Stufe 8: Deterministic Validation (Auftrag §11).

Regelbasiert, unabhaengig vom Sprachmodell, mit IDs und Schweregraden:

* ``HARD_ERROR`` - strukturell unmoeglich (Ereignisse > Gruppe, negative
  Streuung, IQR als SD, kein Beleg).
* ``WARNING`` - meldet einen Verdacht, der die Zelle nicht unbrauchbar macht
  (Dublette, identischer Wert in Mean und SD).
* ``REVIEW`` - semantischer Verdacht (Prozentwert im Mittelwertfeld,
  Ereigniszahl als Prozent), muss menschlich gesichtet werden.

Zwei Regeln des v2-Filters (``konsistenzfilter_20261121``) sind portiert,
aber **goldfrei**: sie rechnen mit den Kandidaten desselben Records, nicht mit
Goldzellen. Fehlt die Bezugsgroesse, feuert die Regel nicht — sie raet nicht.
Genau deshalb ist v3-Variante B nicht identisch mit dem v2-Filter; der
Unterschied wird in ``docs/harness_v3/BENCHMARK.md`` gemessen und benannt.

Aktivierung: ``RuleSet.inactive()`` (Standard, nichts produktiv),
``RuleSet.hard()`` (nur HARD_ERROR), ``RuleSet.all()`` (Messtand). Ein Filter
wird nie ohne dokumentierte Messung produktiv geschaltet.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Sequence, Set

from .evidence_index import EvidenceIndex
from .schema import (
    FIELD_KIND,
    Candidate,
    CandidateState,
    Finding,
    RuleSpec,
    Severity,
)
from .semantic import is_non_endpoint_row

RULES: Dict[str, RuleSpec] = {
    "H3-EVT-001": RuleSpec(
        rule_id="H3-EVT-001",
        description="Ereigniszahl groesser als die Gruppengroesse desselben Arms",
        severity=Severity.HARD_ERROR,
        inputs=("events", "group_size"),
        decision="Zelle als HARD_ERROR verwerfen",
        rationale=(
            "Ereignisse koennen eine Gruppe nicht uebersteigen. Die Regel feuert "
            "nur, wenn beide Werte aus demselben Record belegt sind; fehlt die "
            "Gruppengroesse, bleibt sie still."
        ),
    ),
    "H3-SD-002": RuleSpec(
        rule_id="H3-SD-002",
        description="Wert steht als Klammer hinter Median/IQR und wird als SD gefuehrt",
        severity=Severity.HARD_ERROR,
        inputs=("sd", "dokumenttext"),
        decision="Zelle als HARD_ERROR verwerfen",
        rationale=(
            "IQR ist keine Standardabweichung. Der Nachweis ist rein strukturell: "
            "die Zahl steht in Klammern hinter 'median'/'IQR' in derselben "
            "Tabellenzeile."
        ),
    ),
    "H3-NEG-003": RuleSpec(
        rule_id="H3-NEG-003",
        description="Negative Streuung, negative Ereigniszahl oder negative Gruppengroesse",
        severity=Severity.HARD_ERROR,
        inputs=("value", "field"),
        decision="Zelle als HARD_ERROR verwerfen",
        rationale=(
            "Nur diese drei Groessen sind nichtnegativ. Ein Mittelwert DARF negativ "
            "sein (Change from baseline); gemessen am v2-Lauf haette eine Regel ueber "
            "alle Felder 45 korrekte Goldzellen entfernt."
        ),
    ),
    "H3-PRV-004": RuleSpec(
        rule_id="H3-PRV-004",
        description="Zelle ohne Belegstelle",
        severity=Severity.HARD_ERROR,
        inputs=("evidence_ids",),
        decision="Zelle nicht ausgeben (INSUFFICIENT_EVIDENCE)",
        rationale="Ohne Beleg ist die Zelle nicht nachpruefbar (Auftrag §9).",
    ),
    "H3-DUP-005": RuleSpec(
        rule_id="H3-DUP-005",
        description="Mehrere Zellen mit demselben Feld und Arm im selben Record",
        severity=Severity.WARNING,
        inputs=("field", "arm"),
        decision="Warnung; Auswahl bleibt Konfliktaufloesung",
        rationale="Eine Dublette ist entweder ein zweiter Armwert oder ein Fehler.",
    ),
    "H3-PCT-006": RuleSpec(
        rule_id="H3-PCT-006",
        description="Mittelwert entspricht 100*Ereignisse/Gruppengroesse (Prozent als Anzahl)",
        severity=Severity.REVIEW,
        inputs=("mean", "events", "group_size"),
        decision="Verdacht, Zelle bleibt im Pool nur nach Sichtung",
        rationale=(
            "Ein Prozentwert im Mittelwertfeld ist bei binaeren Endpunkten "
            "zulaessig; deshalb Verdacht, keine Widerlegung."
        ),
    ),
    "H3-CNT-007": RuleSpec(
        rule_id="H3-CNT-007",
        description="Mittelwert entspricht exakt der Ereigniszahl desselben Arms",
        severity=Severity.REVIEW,
        inputs=("mean", "events"),
        decision="Verdacht, Zelle bleibt im Pool nur nach Sichtung",
        rationale="Eine Zahl als Mittelwert statt als Anzahl ist ein Zuordnungsfehler.",
    ),
    "H3-COPY-008": RuleSpec(
        rule_id="H3-COPY-008",
        description="Streuung ist exakt gleich dem Mittelwert desselben Arms",
        severity=Severity.REVIEW,
        inputs=("mean", "sd"),
        decision="Verdacht auf Zellkopie, Sichtung",
        rationale="Mean und SD koennen gleich sein; in der Praxis ist es meist eine Kopie.",
    ),
    "H3-ROW-009": RuleSpec(
        rule_id="H3-ROW-009",
        description="Zeile beschreibt eine Baseline-Eigenschaft (Alter, Geschlecht, BMI)",
        severity=Severity.REVIEW,
        inputs=("row_label", "endpoint"),
        decision="Sichtung; Zelle bleibt als Kandidat",
        rationale="Demografie ist nicht der Endpunkt, kann aber ein Subgruppenwert sein.",
    ),
    "H3-TP-010": RuleSpec(
        rule_id="H3-TP-010",
        description="Behaupteter Zeitpunkt steht nicht in Kopf, Zeile oder Caption",
        severity=Severity.REVIEW,
        inputs=("timepoint", "header"),
        decision="Sichtung",
        rationale="Ein Zeitpunkt ohne Belegstelle ist eine Annahme, keine Extraktion.",
    ),
}

IQR_SD_WINDOW = 160


@dataclass
class RuleSet:
    """Aktivierte Regeln. Standard: keine (produktiv nichts filtern)."""

    enabled: Set[str] = field(default_factory=set)

    @classmethod
    def inactive(cls) -> "RuleSet":
        return cls(enabled=set())

    @classmethod
    def hard(cls) -> "RuleSet":
        return cls(enabled={rid for rid, spec in RULES.items()
                            if spec.severity is Severity.HARD_ERROR})

    @classmethod
    def all(cls) -> "RuleSet":
        return cls(enabled=set(RULES))

    @classmethod
    def only(cls, *rule_ids: str) -> "RuleSet":
        """Genau diese Regeln. Als Klassenmethode aufrufbar: ``RuleSet.only(...)``."""
        unknown = set(rule_ids) - set(RULES)
        if unknown:
            raise ValueError(f"unbekannte Regel(n): {sorted(unknown)}")
        return cls(enabled=set(rule_ids))

    def active(self, rule_id: str) -> bool:
        return rule_id in self.enabled


def validate_candidates(
    candidates: Sequence[Candidate],
    index: EvidenceIndex,
    rule_set: Optional[RuleSet] = None,
) -> List[Finding]:
    """Alle aktiven Regeln ueber alle Kandidaten eines Records."""
    rules = rule_set or RuleSet.inactive()
    findings: List[Finding] = []
    by_key: Dict[tuple, List[Candidate]] = {}
    for candidate in candidates:
        if candidate.state is CandidateState.NOT_FOUND:
            continue
        by_key.setdefault((candidate.field, candidate.arm), []).append(candidate)

    for (field_name, arm), group in by_key.items():
        kind = FIELD_KIND.get(field_name, "")
        if rules.active("H3-EVT-001") and kind == "events":
            capacity = _group_size(group, by_key, arm)
            for candidate in group:
                if capacity is not None and candidate.value is not None and candidate.value > capacity + 1e-6:
                    findings.append(
                        _finding("H3-EVT-001", f"Ereignisse {candidate.value:g} > Gruppe {capacity:g}",
                                 candidate)
                    )
        if rules.active("H3-SD-002") and kind == "sd":
            for candidate in group:
                if candidate.value is not None and _iqr_as_sd(candidate, index):
                    findings.append(
                        _finding("H3-SD-002", "Wert steht als IQR hinter einem Median", candidate)
                    )
        for candidate in group:
            if (rules.active("H3-NEG-003") and candidate.value is not None
                    and candidate.value < 0 and kind in ("group_size", "events", "sd")):
                findings.append(
                    _finding("H3-NEG-003", f"negativer Wert {candidate.value:g} im Feld {field_name}",
                             candidate)
                )
        if rules.active("H3-PRV-004"):
            for candidate in group:
                if candidate.value is not None and not candidate.evidence_ids:
                    findings.append(_finding("H3-PRV-004", "keine Belegstelle", candidate))
        if rules.active("H3-DUP-005") and len(group) > 1:
            for candidate in group:
                findings.append(
                    _finding("H3-DUP-005", f"{len(group)} Zellen fuer {field_name}/{arm}", candidate)
                )
        if rules.active("H3-PCT-006") and kind == "mean":
            events = _value_of(by_key, f"{arm}_events", arm)
            capacity = _group_size(group, by_key, arm)
            if events and capacity:
                expected = 100.0 * events / capacity
                for candidate in group:
                    if candidate.value is not None and abs(candidate.value - expected) <= 0.6:
                        findings.append(
                            _finding("H3-PCT-006",
                                     f"{candidate.value:g} entspricht {expected:.1f}% von {events:g}/{capacity:g}",
                                     candidate)
                        )
        if rules.active("H3-CNT-007") and kind == "mean":
            events = _value_of(by_key, f"{arm}_events", arm)
            if events is not None:
                for candidate in group:
                    if candidate.value is not None and abs(candidate.value - events) <= 1e-6:
                        findings.append(
                            _finding("H3-CNT-007", f"Mittelwert {candidate.value:g} ist die Ereigniszahl",
                                     candidate)
                        )
        if rules.active("H3-COPY-008") and kind in ("mean", "sd"):
            other = f"{arm}_standard_deviation" if kind == "mean" else f"{arm}_mean"
            other_value = _value_of(by_key, other, arm)
            if other_value is not None:
                for candidate in group:
                    if candidate.value is not None and abs(candidate.value - other_value) <= 1e-9:
                        findings.append(
                            _finding("H3-COPY-008", f"{field_name} gleich {other}", candidate)
                        )
        if rules.active("H3-ROW-009") and kind in ("mean", "sd", "events"):
            for candidate in group:
                label = _row_label(candidate, index)
                if is_non_endpoint_row(label):
                    findings.append(
                        _finding("H3-ROW-009", f"Zeilenschild '{label}' ist eine Baseline-Eigenschaft",
                                 candidate)
                    )
        if rules.active("H3-TP-010"):
            for candidate in group:
                if candidate.timepoint and not _timepoint_supported(candidate, index):
                    findings.append(
                        _finding("H3-TP-010", f"Zeitpunkt '{candidate.timepoint}' nicht belegt", candidate)
                    )
    return findings


def apply_rules(
    findings: Iterable[Finding],
    rule_set: RuleSet,
) -> Dict[str, str]:
    """Welche Zelle wird durch welche Regel verworfen?

    Rueckgabe: ``{candidate_id: "HARD_ERROR"}``. Nur HARD_ERROR entzieht eine
    Zelle der Ausgabe; WARNING und REVIEW bleiben sichtbar (Auftrag §11:
    ungewoehnliche Werte sind nicht automatisch falsch).
    """
    blocked: Dict[str, str] = {}
    for finding in findings:
        if finding.severity is Severity.HARD_ERROR and rule_set.active(finding.rule_id):
            blocked[finding.candidate_id] = finding.rule_id
    return blocked


def rule_catalog() -> List[Dict[str, str]]:
    return [
        {
            "rule_id": spec.rule_id,
            "severity": spec.severity.value,
            "description": spec.description,
            "inputs": ", ".join(spec.inputs),
            "decision": spec.decision,
            "rationale": spec.rationale,
        }
        for spec in RULES.values()
    ]


def _finding(rule_id: str, message: str, candidate: Candidate) -> Finding:
    return Finding(
        rule_id=rule_id,
        severity=RULES[rule_id].severity,
        message=message,
        evidence_ids=list(candidate.evidence_ids),
        candidate_id=candidate.candidate_id,
    )


def _value_of(by_key: Dict[tuple, List[Candidate]], field_name: str, arm: str) -> Optional[float]:
    group = by_key.get((field_name, arm)) or []
    values = {round(c.value, 6) for c in group if c.value is not None}
    if len(values) == 1:
        return values.pop()
    return None


def _group_size(
    group: List[Candidate], by_key: Dict[tuple, List[Candidate]], arm: str
) -> Optional[float]:
    own = _value_of(by_key, f"{arm}_group_size", arm)
    if own is not None:
        return own
    # Fallback: eine Gruppengroesse im Zeilenschild derselben Tabelle.
    for candidate in group:
        for evidence_id in candidate.evidence_ids:
            if "_cell_" in evidence_id:
                continue
    return None


def _row_label(candidate: Candidate, index: EvidenceIndex) -> str:
    for evidence_id in candidate.evidence_ids:
        unit = index.get(evidence_id)
        if unit is not None and unit.row_label:
            return unit.row_label
    return ""


def _iqr_as_sd(candidate: Candidate, index: EvidenceIndex) -> bool:
    """Struktureller Nachweis: Zahl in Klammern hinter Median/IQR."""
    value = candidate.value
    if value is None:
        return False
    forms = {f"{value:g}", f"{value:.1f}", f"{value:.2f}"}
    forms |= {form.replace(".", ",") for form in forms}
    text = index.text
    if not text:
        return False
    for form in forms:
        for match in re.finditer(r"\(\s*" + re.escape(form) + r"\s*\)", text):
            around = text[max(0, match.start() - IQR_SD_WINDOW): match.start()].lower()
            if "interquartile" in around or "iqr" in around:
                return True
            if "median" in around and "|" in around:
                return True
    return False


def _timepoint_supported(candidate: Candidate, index: EvidenceIndex) -> bool:
    needle = candidate.timepoint.lower()
    for evidence_id in candidate.evidence_ids:
        unit = index.get(evidence_id)
        if unit is None:
            continue
        haystack = " ".join([unit.header, unit.row_label, unit.text]).lower()
        if needle in haystack:
            return True
        table = index.table_objects.get(unit.table_id)
        if table and needle in (table.caption or "").lower():
            return True
    return False
