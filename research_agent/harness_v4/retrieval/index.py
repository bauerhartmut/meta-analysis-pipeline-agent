"""Multi-Channel-Retrieval (Auftrag §4.2).

Fuenf Kanaele, getrennt ausgewertet und vereinigt:

================  ==========================================================
A - Tabellen      Zellen mit Kopfpfad, Zeilenschild, Tabellenbeschriftung
B - Tabellenzeilen  vollstaendige Ergebniszeilen mit Kontext
C - Prosa         Absaetze/Abschnitte mit Zahlen (Results/Methods)
D - Abstract      eigener Kanal, nur wenn ein Abstract-Abschnitt existiert
E - Supplemente   eigene Dokumente; im Yun-Korpus nicht vorhanden -> ``not_available``
================  ==========================================================

Ein Treffer aus einem Kanal verschwindet nicht, weil ein anderer Kanal
dieselbe Stelle ebenfalls trifft: die Vereinigung ist eine Liste, kein Dict
ueber die Source-ID. Innerhalb eines Kanals gewinnt der hoechste Score.

Retrieval entscheidet **nichts** Semantisches. Ein ``ChannelHit`` traegt
Quelle, Kanal, Score, Gruende und Kontext - keinen Arm, kein Feld, keinen
Status. Diese Entscheidung faellt in Phase 4/5.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field as dcfield
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

from ...harness_v3.schema import FIELD_KIND, FIELDS, KIND_TOKENS
from ..models import DocumentModel
from .expansion import QueryPlan, expand_query, stem, tokens

CHANNELS = ("A", "B", "C", "D", "E")
CHANNEL_NAMES = {
    "A": "Tabellenzellen",
    "B": "Tabellenzeilen",
    "C": "Prosa",
    "D": "Abstract",
    "E": "Supplemente",
}
NUMBER_RE = re.compile(r"-?\d+(?:[.,]\d+)?")

ARM_TERMS = {
    "intervention": {"intervention", "treatment", "treated", "experimental",
                     "active", "supplement", "verum"},
    "comparator": {"comparator", "control", "placebo", "usual", "sham",
                   "untreated", "comparison", "standard"},
}


@dataclass
class ChannelHit:
    source_id: str
    channel: str
    score: float
    reasons: List[str] = dcfield(default_factory=list)
    text: str = ""
    header: str = ""
    row_label: str = ""
    context: str = ""

    def to_dict(self) -> Dict[str, object]:
        return {
            "source_id": self.source_id,
            "channel": self.channel,
            "score": self.score,
            "reasons": list(self.reasons),
            "text": self.text[:240],
            "header": self.header[:200],
            "row_label": self.row_label[:200],
            "context": self.context[:240],
        }


@dataclass
class ChannelResult:
    channel: str
    available: bool = True
    reason: str = ""
    hits: List[ChannelHit] = dcfield(default_factory=list)

    def to_dict(self) -> Dict[str, object]:
        return {
            "channel": self.channel,
            "name": CHANNEL_NAMES.get(self.channel, self.channel),
            "available": self.available,
            "reason": self.reason,
            "hits": [hit.to_dict() for hit in self.hits],
        }


@dataclass
class RetrievalUnit:
    source_id: str
    channel: str
    text: str
    header: str = ""
    row_label: str = ""
    context: str = ""
    has_number: bool = False
    tokens: Set[str] = dcfield(default_factory=set)


def _token_set(*parts: str) -> Set[str]:
    out: Set[str] = set()
    for part in parts:
        for token in tokens(part or ""):
            out.add(stem(token))
    return out


def _has_number(text: str) -> bool:
    return bool(NUMBER_RE.search(text or ""))


def _without_tables(document: DocumentModel, text: str, start: int, end: int) -> str:
    """Prosa ohne Tabellenblock.

    Die Abschnitte des v3-Parsers umfassen ganze Zeilenbereiche; eine Tabelle
    steht damit *im* Abschnittstext. Fuer den Prosa-Kanal wird sie durch
    Leerzeichen ersetzt (Laenge bleibt, Offsets bleiben gueltig), sonst waere
    "Prosa-Recall" nur ein zweiter Tabellenkanal.
    """
    if start < 0 or not text:
        return text
    chars = list(text)
    for table in document.tables:
        if table.source_id not in document.sources:
            continue
        source = document.sources[table.source_id]
        if source.char_start < 0:
            continue
        local_start = max(source.char_start, start) - start
        local_end = min(source.char_end, end) - start
        if local_start >= local_end:
            continue
        for index in range(local_start, min(local_end, len(chars))):
            chars[index] = " "
    return "".join(chars)


class DocumentRetrievalIndex:
    """Alle Kanaele eines Dokuments, einmal gebaut."""

    def __init__(self, document: DocumentModel) -> None:
        self.document = document
        self.units: Dict[str, List[RetrievalUnit]] = {channel: [] for channel in CHANNELS}
        self.availability: Dict[str, Tuple[bool, str]] = {
            channel: (True, "") for channel in CHANNELS
        }
        self._build()

    @classmethod
    def from_document(cls, document: DocumentModel) -> "DocumentRetrievalIndex":
        return cls(document)

    # ------------------------------------------------------------------ bauen
    def _build(self) -> None:
        for table in self.document.tables:
            caption = f"{table.label} {table.caption}".strip()
            for row in table.rows:
                row_text = " | ".join(cell.text for cell in row)
                row_labels = " / ".join(
                    part for part in (row[0].row_path if row else []) if part
                )
                self.units["B"].append(RetrievalUnit(
                    source_id=f"{table.table_id}/row:{row[0].row:02d}" if row else table.table_id,
                    channel="B",
                    text=row_text,
                    header=" | ".join(
                        " / ".join(path) for path in table.header_paths
                    ),
                    row_label=row_labels,
                    context=caption,
                    has_number=_has_number(row_text),
                    tokens=_token_set(
                        row_text, row_labels, caption, table.table_id,
                        " ".join(" ".join(path) for path in table.header_paths),
                    ),
                ))
            for cell in table.cells():
                header = " / ".join(cell.header_path)
                row_label = " / ".join(cell.row_path)
                self.units["A"].append(RetrievalUnit(
                    source_id=cell.source_id,
                    channel="A",
                    text=cell.text,
                    header=header,
                    row_label=row_label,
                    context=caption,
                    has_number=_has_number(cell.text),
                    tokens=_token_set(cell.text, header, row_label, caption),
                ))

        for section in self.document.sections:
            heading = section.heading or ""
            prose = _without_tables(
                self.document, section.text, section.char_start, section.char_end
            )
            self.units["C"].append(RetrievalUnit(
                source_id=section.source_id,
                channel="C",
                text=prose,
                header=heading,
                context=heading,
                has_number=_has_number(prose),
                tokens=_token_set(prose, heading),
            ))
            if "abstract" in heading.lower():
                self.units["D"].append(RetrievalUnit(
                    source_id=section.source_id,
                    channel="D",
                    text=prose,
                    header=heading,
                    context=heading,
                    has_number=_has_number(prose),
                    tokens=_token_set(prose, heading),
                ))
        if not self.units["D"]:
            self.availability["D"] = (False, "kein_abstract_abschnitt")

        if self.document.supplements:
            for path in self.document.supplements:
                self.units["E"].append(RetrievalUnit(
                    source_id=f"{self.document.document_id}#supplement:{path}",
                    channel="E",
                    text="",
                    context=path,
                    has_number=False,
                    tokens=set(),
                ))
        else:
            self.availability["E"] = (False, "keine_supplemente_im_korpus")

    # ---------------------------------------------------------------- suchen
    def search(
        self,
        plan: QueryPlan,
        *,
        channel: str,
        arm: str = "",
        kind: str = "",
        limit: int = 8,
        require_number: bool = True,
    ) -> List[ChannelHit]:
        terms = set(plan.terms)
        if not terms:
            return []
        kind_terms = set(KIND_TOKENS.get(kind, ()))
        arm_terms = ARM_TERMS.get(arm, set())
        hits: List[ChannelHit] = []
        for unit in self.units.get(channel, []):
            if require_number and not unit.has_number:
                continue
            overlap = terms & unit.tokens
            if not overlap:
                continue
            score = len(overlap) / len(terms)
            reasons = [f"token:{token}" for token in sorted(overlap)[:5]]
            if plan.phrases and any(phrase in unit.text.lower() for phrase in plan.phrases):
                score += 0.15
                reasons.append("phrase")
            header_tokens = unit.tokens & kind_terms
            if kind_terms and header_tokens:
                # Die Groessenart ist das staerkste Retrieval-Signal: eine
                # Gruppengroesse in einer Mittelwertspalte ist keine Antwort.
                score += 0.5
                reasons.append("feldart")
            if arm_terms and (arm_terms & _token_set(unit.header, unit.row_label)):
                score += 0.3
                reasons.append("arm")
            hits.append(ChannelHit(
                source_id=unit.source_id,
                channel=channel,
                score=round(min(score, 1.0), 4),
                reasons=reasons,
                text=unit.text,
                header=unit.header,
                row_label=unit.row_label,
                context=unit.context,
            ))
        hits.sort(key=lambda hit: (-hit.score, hit.source_id))
        # Innerhalb eines Kanals: eine Quelle einmal.
        seen: Set[str] = set()
        unique: List[ChannelHit] = []
        for hit in hits:
            if hit.source_id in seen:
                continue
            seen.add(hit.source_id)
            unique.append(hit)
            if len(unique) >= limit:
                break
        return unique

    def summary(self) -> Dict[str, object]:
        return {
            "document_id": self.document.document_id,
            "units": {channel: len(units) for channel, units in self.units.items()},
            "availability": {
                channel: {"available": state[0], "reason": state[1]}
                for channel, state in self.availability.items()
            },
        }


def field_query(field: str, arm: str, record_context: Dict[str, object]) -> QueryPlan:
    """Suchplan je Feld - nur Zielmerkmale, kein Wert."""
    kind = FIELD_KIND.get(field, "")
    kind_text = " ".join(KIND_TOKENS.get(kind, ()))
    outcome = str(record_context.get("outcome") or "")
    intervention = str(record_context.get("intervention") or "")
    comparator = str(record_context.get("comparator") or "")
    timepoint = str(record_context.get("timepoint") or "")
    arm_text = intervention if arm == "intervention" else comparator
    return expand_query(outcome, kind_text, arm_text, timepoint, field.replace("_", " "))


def retrieve_field(
    index: DocumentRetrievalIndex,
    field: str,
    arm: str,
    record_context: Dict[str, object],
    *,
    limit: int = 6,
) -> Dict[str, ChannelResult]:
    """Alle Kanaele fuer ein Feld; jeder Kanal behaelt seine Treffer."""
    plan = field_query(field, arm, record_context)
    kind = FIELD_KIND.get(field, "")
    results: Dict[str, ChannelResult] = {}
    for channel in CHANNELS:
        available, reason = index.availability.get(channel, (True, ""))
        if not available:
            results[channel] = ChannelResult(channel=channel, available=False, reason=reason)
            continue
        hits = index.search(
            plan, channel=channel, arm=arm, kind=kind,
            limit=limit, require_number=channel in ("A", "B", "C", "D"),
        )
        results[channel] = ChannelResult(channel=channel, hits=hits)
    return results


def retrieve_record(
    index: DocumentRetrievalIndex,
    record: Dict[str, object],
    *,
    limit: int = 6,
) -> Dict[str, Dict[str, ChannelResult]]:
    """Acht Felder, fuenf Kanaele, kein Urteil."""
    context = dict(record.get("context") or {})
    context["timepoint"] = str((record.get("timepoint") or {}).get("target") or "")
    out: Dict[str, Dict[str, ChannelResult]] = {}
    for field in FIELDS:
        arm = "intervention" if field.startswith("intervention") else "comparator"
        out[field] = retrieve_field(index, field, arm, context, limit=limit)
    return out


def flatten(report: Dict[str, Dict[str, ChannelResult]]) -> List[ChannelHit]:
    hits: List[ChannelHit] = []
    for channels in report.values():
        for result in channels.values():
            hits.extend(result.hits)
    return hits
