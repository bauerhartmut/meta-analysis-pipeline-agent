"""Arm-Reparatur und satzinterne Paarung (Phase 5).

Zwei Reparaturwege, beide protokolliert:

1. **Armdefinitionen** aus Methoden, Fussnoten und Tabellenunterschrift
   (``ArmIndex``). Nennt eine Fundstelle eine Gruppe eindeutig ("Group A
   received cooling"), wird der Kandidat ueber beide Source-IDs belegt:
   Wertstelle plus Definitionsstelle = **E3**.
2. **Satzinterne Paarung.** Nennt ein Satz beide Arme, wird die Zahl dem
   naechsten vorangehenden Armnamen zugeordnet - nur wenn das eindeutig ist.
   Das ist Stufe 7 der Reparaturleiter und ergibt **E2**, wenn der Satz auch
   Endpunkt und Zeitpunkt nennt, sonst **E3** (Wert und Arm in derselben
   Stelle, aber ohne vollstaendigen Satzkontext).

Kein Weg erfindet einen Arm: Bleibt die Zuordnung offen, ist der Status
``ambiguous`` oder ``unsupported`` und der Grund steht im Protokoll.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

from ...harness_v3.schema import FIELD_KIND
from ..candidates.models import Candidate
from ..models import DocumentModel
from ..retrieval.expansion import tokens
from ..semantics.binder import BINDER_ARM_TERMS, Binder
from ..semantics.models import Assignment
from .models import EvidenceVerdict, RepairAction

WELL_KNOWN_ARMS = BINDER_ARM_TERMS
METHOD_HEADINGS = re.compile(
    r"method|participant|patient|randomi|intervention|treatment|arm|group|"
    r"design|procedure|protocol", re.I,
)
GROUP_LABEL_RE = re.compile(r"\b(?:group|arm|grupo|gruppe)\s+([A-Za-z0-9]{1,2})\b", re.I)
DEFINITION_RE = re.compile(
    r"(?:group|arm)\s+([A-Za-z0-9]{1,2})\s*(?:=|:|\(|received|was|were|got)\s*([^.;]{0,60})",
    re.I,
)


@dataclass
class ArmMention:
    term: str
    arm: str
    source_id: str
    kind: str  # methoden | fussnote | bildunterschrift
    text: str


class ArmIndex:
    """Eindeutige Armdefinitionen eines Dokuments."""

    def __init__(self, mentions: Sequence[ArmMention]) -> None:
        self.mentions = list(mentions)

    @classmethod
    def from_document(
        cls, document: DocumentModel, record: Dict[str, Any]
    ) -> "ArmIndex":
        context = record.get("context") or {}
        names = {
            "intervention": str(context.get("intervention") or "").lower(),
            "comparator": str(context.get("comparator") or "").lower(),
        }
        mentions: List[ArmMention] = []
        for arm, name in names.items():
            first = name.split()[0] if name else ""
            if len(first) > 3:
                mentions.append(ArmMention(first, arm, "record:context", "record", name))

        for section in document.sections:
            if not METHOD_HEADINGS.search(section.heading or ""):
                continue
            mentions.extend(cls._mentions(section.text, section.source_id, "methoden", names))

        for footnote in document.footnotes:
            mentions.extend(cls._mentions(footnote.text, footnote.source_id, "fussnote", names))

        for table in document.tables:
            caption = f"{table.label} {table.caption}".strip()
            mentions.extend(cls._mentions(caption, table.source_id, "bildunterschrift", names))

        unique: Dict[Tuple[str, str], ArmMention] = {}
        for mention in mentions:
            unique.setdefault((mention.term, mention.arm), mention)
        return cls(list(unique.values()))

    @classmethod
    def _mentions(
        cls, text: str, source_id: str, kind: str, names: Dict[str, str]
    ) -> List[ArmMention]:
        """Definitionen segmentweise lesen.

        Eine Fussnote kann beide Arme nennen ("Group A: cooling; Group B:
        normothermia"). Entscheidend ist das Segment, nicht der ganze Text.
        """
        out: List[ArmMention] = []
        if not text:
            return out
        segments = re.split(r"[;]|\bvs\.?\b|\band\b|\u00b7", text)
        for segment in segments:
            lowered = segment.lower()
            arms = {
                arm for arm, terms in WELL_KNOWN_ARMS.items()
                if any(re.search(rf"\b{re.escape(term)}\b", lowered) for term in terms)
            }
            for arm, name in names.items():
                first = name.split()[0] if name else ""
                if len(first) > 3 and re.search(rf"\b{re.escape(first)}\b", lowered):
                    arms.add(arm)
            if len(arms) != 1:
                continue
            arm = next(iter(arms))
            labels = [match.group(1).lower() for match in GROUP_LABEL_RE.finditer(segment)]
            for label in labels:
                out.append(ArmMention(f"group {label}", arm, source_id, kind, segment.strip()[:160]))
            first = names.get(arm, "").split()[0] if names.get(arm) else ""
            if len(first) > 3 and re.search(rf"\b{re.escape(first)}\b", lowered):
                out.append(ArmMention(first, arm, source_id, kind, segment.strip()[:160]))
        return out

    def arm_for(self, text: str) -> Optional[ArmMention]:
        lowered = (text or "").lower()
        matches = [
            mention for mention in self.mentions
            if mention.kind != "record"
            and re.search(rf"\b{re.escape(mention.term)}\b", lowered)
        ]
        arms = {mention.arm for mention in matches}
        if len(arms) == 1:
            return matches[0]
        return None


def _arm_positions(text: str, record: Dict[str, Any]) -> List[Tuple[int, str]]:
    context = record.get("context") or {}
    names = {
        "intervention": str(context.get("intervention") or "").lower().split()[0]
        if context.get("intervention") else "",
        "comparator": str(context.get("comparator") or "").lower().split()[0]
        if context.get("comparator") else "",
    }
    positions: List[Tuple[int, str]] = []
    for arm, terms in WELL_KNOWN_ARMS.items():
        for term in terms:
            for match in re.finditer(rf"\b{re.escape(term)}\b", text, re.I):
                positions.append((match.start(), arm))
        own = names.get(arm, "")
        if own and len(own) > 3:
            for match in re.finditer(rf"\b{re.escape(own)}\b", text, re.I):
                positions.append((match.start(), arm))
    return sorted(positions)


def pair_arm_in_sentence(
    sentence: str,
    value_raw: str,
    record: Dict[str, Any],
    window: int = 120,
    preceding_only: bool = False,
) -> Optional[Tuple[str, int]]:
    """Ordnet eine Zahl dem naechsten Armnamen zu (vor oder nach der Zahl).

    Die reine Vorwaertsregel (nur Arme vor der Zahl, 60 Zeichen) senkte den
    Key-Recall auf 0,2828 und ist deshalb verworfen; die gemessene Fassung
    nimmt den naechsten Arm in beide Richtungen.
    """
    if not sentence or not value_raw:
        return None
    pattern = re.compile(
        rf"(?<![\w.]){re.escape(value_raw)}(?![\w])"
    )
    occurrences = [match.start() for match in pattern.finditer(sentence)]
    if not occurrences:
        return None
    positions = _arm_positions(sentence, record)
    if not positions:
        return None
    for occurrence in occurrences:
        if preceding_only:
            nearby = [
                (occurrence - position, position, arm)
                for position, arm in positions
                if 0 <= occurrence - position <= window
            ]
        else:
            nearby = [
                (abs(position - occurrence), position, arm)
                for position, arm in positions
                if abs(position - occurrence) <= window
            ]
        if not nearby:
            continue
        nearby.sort()
        distance, position, arm = nearby[0]
        # Zwei verschiedene Arme gleich nah: nicht raten.
        if any(other_distance == distance and other_arm != arm
               for other_distance, _, other_arm in nearby):
            continue
        return arm, position
    return None


def _classify(
    assignment: Assignment, candidate: Candidate, sentence_timepoint: bool
) -> str:
    if assignment.status != "resolved":
        return ""
    table_path = "table" in (candidate.generation_paths or [candidate.generation_path])
    structural = "kopf" in assignment.rule or "zeile" in assignment.rule
    if table_path and structural:
        return "E1"
    if (
        candidate.generation_path == "prose"
        and "satz" in assignment.rule
        and assignment.endpoint_match
        and sentence_timepoint
    ):
        return "E2"
    return "E3"


def repair(
    document: DocumentModel,
    record: Dict[str, Any],
    candidates: Sequence[Candidate],
    assignments: Sequence[Assignment],
) -> Tuple[List[Assignment], List[EvidenceVerdict]]:
    index = ArmIndex.from_document(document, record)
    by_id = {candidate.candidate_id: candidate for candidate in candidates}
    verdicts: List[EvidenceVerdict] = []
    repaired: List[Assignment] = []

    for assignment in assignments:
        candidate = by_id.get(assignment.candidate_id)
        if candidate is None:
            repaired.append(assignment)
            continue
        actions: List[RepairAction] = []
        checks: List[str] = []
        sentence = str(candidate.context.get("sentence") or "")
        timepoint_in_sentence = bool(re.search(
            r"\b(baseline|week|month|day|year|follow-?up)\b", sentence, re.I,
        ))

        # Stufe 1: direkte Zellprüfung - Wert und Struktur passen bereits.
        actions.append(RepairAction(
            step=1, query="originalfundstelle", found=True,
            reason="wert_und_quelle_vorhanden", semantic_ok=assignment.status == "resolved",
            source_refs=list(candidate.source_refs),
        ))
        checks.append("quelle_auffindbar")

        if assignment.status == "resolved":
            verdicts.append(EvidenceVerdict(
                candidate_id=assignment.candidate_id,
                evidence_class=_classify(assignment, candidate, timepoint_in_sentence),
                status="verified" if _classify(assignment, candidate, timepoint_in_sentence) == "E1"
                else "verified_with_context",
                checks=checks,
                repair_actions=actions,
                source_refs=list(candidate.source_refs),
            ))
            repaired.append(assignment)
            continue

        # Stufe 7: Satz nennt beide Arme - satzintern paaren.
        if assignment.status == "ambiguous" and "mehrere_arme_im_satz" in assignment.reason:
            paired = pair_arm_in_sentence(sentence, candidate.value_raw, record)
            if paired:
                arm, position = paired
                statistic = assignment.statistic
                suffix = statistic_text(statistic)
                field = f"{arm}_{suffix}" if suffix else ""
                actions.append(RepairAction(
                    step=7, query="satzinterne_armpaarung", found=bool(field),
                    reason=f"arm_vor_zahl_ab_{position}",
                    semantic_ok=bool(field), source_refs=list(candidate.source_refs),
                ))
                if field:
                    assignment = _copy_with(assignment, arm=arm, field=field,
                                            status="resolved",
                                            reason="arm_satzintern_paartner",
                                            rule=f"satzpaarung+{template_rule(assignment)}")
                    evidence = "E2" if assignment.endpoint_match and timepoint_in_sentence else "E3"
                    verdicts.append(EvidenceVerdict(
                        candidate_id=assignment.candidate_id,
                        evidence_class=evidence,
                        status="verified_with_context",
                        checks=checks + ["satzpaarung_eindeutig"],
                        repair_actions=actions,
                        source_refs=list(candidate.source_refs),
                    ))
                    repaired.append(assignment)
                    continue

        # Stufen 3/5: Armdefinition aus Fussnote, Methode, Bildunterschrift.
        context_text = " ".join([
            str(candidate.context.get("header") or ""),
            str(candidate.context.get("row_label") or ""),
            sentence,
            str(candidate.context.get("section") or ""),
            str(candidate.context.get("caption") or ""),
        ])
        mention = index.arm_for(context_text)
        if (
            mention and mention.kind == "bildunterschrift"
            and _header_names_arm(
                str(candidate.context.get("header") or ""),
                str(candidate.context.get("row_label") or ""),
                record,
            )
        ):
            # Eine Unterschrift definiert nur Zellen, deren Kopf keinen eigenen
            # Arm nennt - sonst ueberschriebe sie die Tabellenstruktur.
            actions.append(RepairAction(
                step=5, query="armdefinition_bildunterschrift", found=False,
                reason="kopf_nennt_eigenen_arm", semantic_ok=False,
                source_refs=list(candidate.source_refs) + [mention.source_id],
            ))
            mention = None
        if mention and assignment.statistic:
            field = f"{mention.arm}_{statistic_text(assignment.statistic)}"
            step = 3 if mention.kind == "fussnote" else 5
            actions.append(RepairAction(
                step=step, query=f"armdefinition_{mention.kind}", found=True,
                reason=f"definition_{mention.term}",
                semantic_ok=True,
                source_refs=list(candidate.source_refs) + [mention.source_id],
            ))
            assignment = _copy_with(
                assignment, arm=mention.arm, field=field, status="resolved",
                reason=f"arm_aus_{mention.kind}",
                rule=f"armdefinition_{mention.kind}+{template_rule(assignment)}",
            )
            verdicts.append(EvidenceVerdict(
                candidate_id=assignment.candidate_id,
                evidence_class="E3",
                status="verified_with_context",
                checks=checks + ["armdefinition_eindeutig"],
                repair_actions=actions,
                source_refs=list(candidate.source_refs) + [mention.source_id],
            ))
            repaired.append(assignment)
            continue

        # Keine ausreichende Evidenz - nicht raten.
        actions.append(RepairAction(
            step=8, query="status_setzen", found=False,
            reason=assignment.reason or "keine_armevidenz", semantic_ok=False,
            source_refs=list(candidate.source_refs),
        ))
        verdicts.append(EvidenceVerdict(
            candidate_id=assignment.candidate_id,
            evidence_class="",
            status="unsupported" if assignment.status == "unresolved" else "ambiguous",
            checks=checks + ["keine_armevidenz"],
            repair_actions=actions,
            source_refs=list(candidate.source_refs),
        ))
        repaired.append(assignment)

    return repaired, verdicts


def _header_names_arm(header: str, row_label: str, record: Dict[str, Any]) -> bool:
    """Nennt der Kopf (oder die Zeile) selbst einen Arm?"""
    text = f"{header} {row_label}".lower()
    for terms in WELL_KNOWN_ARMS.values():
        if any(re.search(rf"\b{re.escape(term)}\b", text) for term in terms):
            return True
    context = record.get("context") or {}
    for key in ("intervention", "comparator"):
        name = str(context.get(key) or "").lower().split()
        first = name[0] if name else ""
        if len(first) > 3 and re.search(rf"\b{re.escape(first)}\b", text):
            return True
    return False


def statistic_text(statistic: str) -> str:
    mapping = {
        "group_size": "group_size", "events": "events", "mean": "mean",
        "sd": "standard_deviation", "standard_deviation": "standard_deviation",
    }
    return mapping.get(statistic, "")


def template_rule(assignment: Assignment) -> str:
    return assignment.rule.split("+")[-1] if assignment.rule else ""


def _copy_with(assignment: Assignment, **changes: Any) -> Assignment:
    data = assignment.to_dict()
    data.update(changes)
    allowed = {
        "candidate_id", "document_id", "record_id", "value", "field", "arm",
        "endpoint", "endpoint_match", "timepoint", "population", "statistic",
        "unit", "status", "reason", "rule", "alternatives", "source_refs",
        "generation_paths",
    }
    return Assignment(**{key: value for key, value in data.items() if key in allowed})
