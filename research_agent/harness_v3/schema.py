"""Harness v3: gemeinsame, typisierte Datenstrukturen.

Ein Modul, eine Wahrheit: Alle Komponenten (Parsing, Index, Retrieval,
Extraktion, Verifikation, Regeln, Konflikte, Graph, Auswertung) sprechen die
hier definierten Typen. Damit ist jede Stufe einzeln testbar und eine
Aenderung der Semantik bleibt an einer Stelle sichtbar.

Bewusste Entscheidungen:

* **Zustaende statt ``null``.** Ein fehlender Wert ist ``NOT_FOUND`` oder
  ``INSUFFICIENT_EVIDENCE``, nie eine 0 und nie ``None`` in der Ausgabe.
* **Original und normalisiert getrennt.** ``raw_value``/``unit_original``
  bleiben woertlich; ``value``/``unit_normalized`` entstehen nur ueber eine
  dokumentierte Regel (``normalization_rule``).
* **Evidenz ist Pflicht.** Jeder Kandidat traegt ``evidence_ids``; ein
  Kandidat ohne Beleg ist kein Ergebnis, sondern ein Prueffall.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field as dcfield
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

# Version der Strukturen und der Regeln. Wird mit jedem Ergebnis gespeichert,
# damit ein Bericht sagen kann, welcher Stand ihn erzeugt hat.
SCHEMA_VERSION = "harness-v3/1"

# Das Zielschema des Yun-Benchmarks. v3 erfindet keine Felder: es ordnet
# genau diese acht Groessen zu und prueft die Zuordnung.
FIELDS: Tuple[str, ...] = (
    "intervention_group_size",
    "intervention_events",
    "intervention_mean",
    "intervention_standard_deviation",
    "comparator_group_size",
    "comparator_events",
    "comparator_mean",
    "comparator_standard_deviation",
)
ARMS: Tuple[str, ...] = ("intervention", "comparator")

# Feld -> Groessenart. Bestimmt, welche Zelle einer Tabellenzeile ueberhaupt
# als Kandidat fuer dieses Feld in Frage kommt.
FIELD_KIND: Dict[str, str] = {
    "intervention_group_size": "group_size",
    "intervention_events": "events",
    "intervention_mean": "mean",
    "intervention_standard_deviation": "sd",
    "comparator_group_size": "group_size",
    "comparator_events": "events",
    "comparator_mean": "mean",
    "comparator_standard_deviation": "sd",
}
KIND_TOKENS: Dict[str, Tuple[str, ...]] = {
    "group_size": ("n", "no.", "number", "patients", "participants", "subjects"),
    "events": ("event", "events", "cases", "n (%)", "no. (%)", "deaths", "responders"),
    "mean": ("mean", "average", "score", "change", "value"),
    "sd": ("sd", "s.d.", "standard deviation", "±", "plus-minus", "iqr",
           "se", "s.e.", "standard error", "95% ci", "ci"),
}


class DocumentStatus(str, Enum):
    RESOLVED = "RESOLVED"
    IDENTITY_UNRESOLVED = "IDENTITY_UNRESOLVED"


class CandidateState(str, Enum):
    FOUND = "FOUND"
    NOT_FOUND = "NOT_FOUND"
    AMBIGUOUS = "AMBIGUOUS"
    CONFLICTING_EVIDENCE = "CONFLICTING_EVIDENCE"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"


class VerificationOutcome(str, Enum):
    VERIFIED = "VERIFIED"
    REJECTED = "REJECTED"
    DISPUTED = "DISPUTED"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"


class Severity(str, Enum):
    HARD_ERROR = "HARD_ERROR"
    WARNING = "WARNING"
    REVIEW = "REVIEW"


class ConflictCause(str, Enum):
    IDENTICAL = "IDENTICAL"
    PARSER_DIFFERENCE = "PARSER_DIFFERENCE"
    POPULATION_DIFFERENCE = "POPULATION_DIFFERENCE"
    TIMEPOINT_DIFFERENCE = "TIMEPOINT_DIFFERENCE"
    STATISTIC_DIFFERENCE = "STATISTIC_DIFFERENCE"
    ERRATUM = "ERRATUM"
    SUPPLEMENT = "SUPPLEMENT"
    UNKNOWN = "UNKNOWN"


class UnitKind(str, Enum):
    TABLE = "table"
    TABLE_ROW = "table_row"
    TABLE_CELL = "table_cell"
    TABLE_HEADER = "table_header"
    FOOTNOTE = "footnote"
    SECTION = "section"
    PARAGRAPH = "paragraph"
    CAPTION = "caption"


class DifficultyClass(str, Enum):
    EASY = "einfach"
    MEDIUM = "mittel"
    HARD = "schwierig"
    CONFLICT = "konfliktfall"
    UNRESOLVABLE = "nicht_loesbar"


class ErrorClass(str, Enum):
    """Die Fehlerklassen des Auftrags §15, unveraendert benannt."""

    WERT_IM_DOKUMENT = "wert_im_dokument"
    SCHLUESSEL_OHNE_GOLD = "schluessel_ohne_gold"
    WERT_ANDERER_RECORD = "wert_anderer_record"
    WERT_ANDERER_SCHLUESSEL = "wert_anderer_schluessel"
    SKALIERUNG = "skalierung"
    DUBLETTE = "dublette"
    FEHLENDE_EVIDENZ = "fehlende_evidenz"
    FALSCHER_ARM = "falscher_arm"
    FALSCHER_ZEITPUNKT = "falscher_zeitpunkt"
    FALSCHE_STATISTIK = "falsche_statistik"
    FALSCHE_POPULATION = "falsche_population"
    UNBEKANNT = "unbekannt"


@dataclass
class DocumentRef:
    """Ein Dokument, wie es die Ingestion identifiziert hat."""

    document_id: str
    path: str = ""
    doi: str = ""
    pmid: str = ""
    pmcid: str = ""
    file_hash: str = ""
    version: str = ""
    source: str = ""
    record_ids: List[str] = dcfield(default_factory=list)
    supplements: List[str] = dcfield(default_factory=list)
    status: DocumentStatus = DocumentStatus.RESOLVED
    unresolved_reason: str = ""

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data["status"] = self.status.value
        return data


@dataclass
class Section:
    """Ein Abschnitt mit woertlichem Textbereich im Dokument."""

    section_id: str
    heading: str
    start: int
    end: int
    text: str


@dataclass
class Footnote:
    footnote_id: str
    marker: str
    text: str
    start: int
    end: int


@dataclass
class TableCell:
    """Eine Tabellenzelle mit Position, ohne Interpretation."""

    text: str
    row: int
    col: int
    row_group: str = ""
    colspan: int = 1
    rowspan: int = 1
    start: int = -1
    end: int = -1


@dataclass
class Table:
    """Eine Tabelle als eigenstaendiges Objekt (Auftrag §5)."""

    table_id: str
    label: str = ""
    caption: str = ""
    header: List[str] = dcfield(default_factory=list)
    header_rows: List[List[str]] = dcfield(default_factory=list)
    rows: List[List[TableCell]] = dcfield(default_factory=list)
    footnotes: List[Footnote] = dcfield(default_factory=list)
    start: int = -1
    end: int = -1
    parser_source: str = "markdown"
    page: Optional[int] = None
    caption_id: str = ""

    def data_rows(self) -> List[List[TableCell]]:
        """Zeilen mit mindestens einer Zahl; Kopfzeilen sind bereits entfernt."""
        return [row for row in self.rows if any(_has_number(c.text) for c in row)]


@dataclass
class ParsedDocument:
    document_id: str
    text: str
    sections: List[Section] = dcfield(default_factory=list)
    tables: List[Table] = dcfield(default_factory=list)
    parser_source: str = "markdown"


@dataclass
class EvidenceUnit:
    """Eine indexierbare Quelleinheit mit eindeutiger ID."""

    evidence_id: str
    document_id: str
    kind: UnitKind
    text: str
    start: int
    end: int
    section: str = ""
    table_id: str = ""
    row: Optional[int] = None
    col: Optional[int] = None
    header: str = ""
    row_label: str = ""
    footnotes: List[str] = dcfield(default_factory=list)
    parser_source: str = "markdown"
    page: Optional[int] = None
    content_hash: str = ""

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data["kind"] = self.kind.value
        return data


@dataclass
class RetrievalQuery:
    """Gold-agnostische Suchanfrage (Auftrag §7).

    Erlaubt sind nur Merkmale des Ziels, niemals ein Goldwert. Der Konstruktor
    prueft das; ein Aufrufer kann keine Zahl als Suchziel einschmuggeln.
    """

    field: str
    arm: str = ""
    population: str = ""
    timepoint: str = ""
    statistic: str = ""
    unit: str = ""
    endpoint: str = ""

    ALLOWED = ("field", "arm", "population", "timepoint", "statistic", "unit",
               "endpoint")

    def __post_init__(self) -> None:
        if self.field not in FIELDS:
            raise ValueError(f"unbekanntes Feld: {self.field!r}")
        if self.arm and self.arm not in ARMS:
            raise ValueError(f"unbekannter Arm: {self.arm!r}")

    def to_dict(self) -> Dict[str, str]:
        return {k: str(getattr(self, k) or "") for k in self.ALLOWED}


@dataclass
class RetrievalHit:
    evidence_id: str
    relevance: float
    reasons: List[str] = dcfield(default_factory=list)
    kind: UnitKind = UnitKind.PARAGRAPH


@dataclass
class Candidate:
    """Ein Kandidatenwert mit Herkunft, ohne Urteil."""

    candidate_id: str
    document_id: str
    record_id: str = ""
    raw_value: str = ""
    value: Optional[float] = None
    field: str = ""
    arm: str = ""
    population: str = ""
    timepoint: str = ""
    endpoint: str = ""
    statistic: str = ""
    unit_original: str = ""
    unit_normalized: str = ""
    normalization_rule: str = ""
    source_type: str = ""
    evidence_ids: List[str] = dcfield(default_factory=list)
    state: CandidateState = CandidateState.FOUND
    note: str = ""

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data["state"] = self.state.value
        return data


@dataclass
class VerificationResult:
    outcome: VerificationOutcome
    candidate_id: str = ""
    reasons: List[str] = dcfield(default_factory=list)
    evidence_ids: List[str] = dcfield(default_factory=list)
    checks: Dict[str, str] = dcfield(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data["outcome"] = self.outcome.value
        return data


@dataclass
class RuleSpec:
    """Eine deterministische Regel mit ID, Schweregrad und Begruendung."""

    rule_id: str
    description: str
    severity: Severity
    inputs: Tuple[str, ...]
    decision: str
    rationale: str


@dataclass
class Finding:
    rule_id: str
    severity: Severity
    message: str
    evidence_ids: List[str] = dcfield(default_factory=list)
    candidate_id: str = ""

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data["severity"] = self.severity.value
        return data


@dataclass
class FinalCell:
    """Was am Ende ausgegeben wird: Wert plus Zustand plus Beleg."""

    field: str
    arm: str
    value: Optional[float]
    raw_value: str = ""
    state: str = CandidateState.FOUND.value
    verification: str = VerificationOutcome.VERIFIED.value
    evidence_ids: List[str] = dcfield(default_factory=list)
    statistic: str = ""
    unit: str = ""
    findings: List[Finding] = dcfield(default_factory=list)
    note: str = ""

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data["findings"] = [f.to_dict() for f in self.findings]
        return data


@dataclass
class RecordResult:
    record_id: str
    document_id: str
    state: str = CandidateState.NOT_FOUND.value
    cells: List[FinalCell] = dcfield(default_factory=list)
    candidates: List[Candidate] = dcfield(default_factory=list)
    verifications: List[VerificationResult] = dcfield(default_factory=list)
    findings: List[Finding] = dcfield(default_factory=list)
    conflicts: List[Dict[str, Any]] = dcfield(default_factory=list)
    difficulty: str = DifficultyClass.EASY.value
    budget: Dict[str, Any] = dcfield(default_factory=dict)
    usage: Dict[str, Any] = dcfield(default_factory=dict)
    graph: Dict[str, Any] = dcfield(default_factory=dict)
    notes: List[str] = dcfield(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "record_id": self.record_id,
            "document_id": self.document_id,
            "state": self.state,
            "cells": [c.to_dict() for c in self.cells],
            "candidates": [c.to_dict() for c in self.candidates],
            "verifications": [v.to_dict() for v in self.verifications],
            "findings": [f.to_dict() for f in self.findings],
            "conflicts": self.conflicts,
            "difficulty": self.difficulty,
            "budget": self.budget,
            "usage": self.usage,
            "graph": self.graph,
            "notes": self.notes,
        }


_NUMBER_CELL = None


def _has_number(text: str) -> bool:
    """Zahl in einer Zelle, ohne Prozent-/Klammerdeko zu interpretieren.

    Bewusst eng: ``12 (5)``, ``3.4``, ``-0.2``, ``46%`` sind Zahlen;
    ``(n = 24)``, ``Clonidine``, ``P value`` nicht. Eine Zelle ``(n = 24)``
    beschreibt eine Spalte und ist damit Kopf, keine Datenzelle.
    """
    global _NUMBER_CELL
    if _NUMBER_CELL is None:
        import re

        _NUMBER_CELL = re.compile(
            r"^\s*(?:[<>~]?\s*-?\d+(?:[.,]\d+)?\s*(?:%|mg|kg|mmhg|cm|ml|"
            r"points?|days?|weeks?|months?|years?)?|\d+(?:\.\d+)?\s*\(\s*"
            r"-?\d+(?:[.,]\d+)?\s*\))\s*$",
            re.I,
        )
    return bool(_NUMBER_CELL.match(text or ""))


def is_numeric_cell(text: str) -> bool:
    """Oeffentliche Form von ``_has_number`` (Tabellenkopf-Erkennung)."""
    return _has_number(text)


def number_value(text: str) -> Optional[float]:
    """Liest die erste Zahl einer Zelle; ``None``, wenn keine Zahl steht.

    Dezimalkomma wird nur akzeptiert, wenn es kein Tausendertrenner ist
    (``1,234`` ist tausend, ``0,72`` ist ein Dezimalbruch).
    """
    import re

    s = (text or "").strip().replace("\u2212", "-")
    match = re.search(r"-?\d[\d.,]*", s)
    if not match:
        return None
    token = match.group(0)
    if re.fullmatch(r"-?\d{1,3}(,\d{3})+", token):
        token = token.replace(",", "")
    elif re.fullmatch(r"-?\d{1,3}(\.\d{3})+", token):
        token = token.replace(".", "")
    else:
        token = token.replace(",", ".")
    try:
        return float(token)
    except ValueError:
        return None
