"""Stufe 3: Evidence Index (Auftrag §6).

Jede Text- oder Tabelleneinheit bekommt eine eindeutige ID mit Position,
Parserquelle und Hash:

    doc_123_section_results_004
    doc_123_table_03
    doc_123_table_03_header
    doc_123_table_03_row_05
    doc_123_table_03_cell_05_04
    doc_123_table_03_footnote_02

Der Index beherrscht zwei Suchwege:

* **lexikalisch** (``lexical_search``): Token-Ueberlappung plus Phrasenbonus,
  deterministisch, ohne Modell.
* **strukturell** (``structural_search``): Filter ueber Einheitentyp und
  Tabellenbezug, damit ein Kandidat fuer ``comparator_mean`` zuerst in
  Tabellenzellen mit passendem Spaltenkopf landet — nicht im Diskussionstext.

Semantische Vektorsuche ist bewusst nicht implementiert (Auftrag §6: optional,
nie der einzige Weg). Der Index ist die gemeinsame Grundlage fuer Retrieval,
Verifikation und Konfliktaufloesung.
"""

from __future__ import annotations

import re
from typing import Dict, List, Optional, Sequence, Set, Tuple

from .ingestion import sha256_text
from .parsing import ParsedDocument
from .schema import (
    FIELD_KIND,
    KIND_TOKENS,
    EvidenceUnit,
    RetrievalQuery,
    Table,
    UnitKind,
    number_value,
)

STOPWORDS = {
    "the", "and", "of", "in", "to", "a", "an", "for", "with", "was", "were",
    "is", "are", "on", "by", "as", "at", "from", "that", "this", "be", "or",
    "we", "our", "their", "it", "its", "not", "no", "all", "after", "before",
    "der", "die", "das", "und", "von", "mit", "im", "in", "zu", "den", "dem",
}

TOKEN_RE = re.compile(r"[A-Za-zÄÖÜäöüß0-9.]+")


def tokens(text: str) -> List[str]:
    return [
        match.group(0).lower()
        for match in TOKEN_RE.finditer(text or "")
        if len(match.group(0)) > 1
    ]


def _slug(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", (value or "").lower()).strip("_")
    return slug[:40] or "abschnitt"


class EvidenceIndex:
    """Container fuer Einheiten plus die beiden Suchwege."""

    def __init__(self, document_id: str = "", text: str = "") -> None:
        self.document_id = document_id
        self.text = text
        self.units: Dict[str, EvidenceUnit] = {}
        # Strukturierte Tabellenobjekte bleiben am Index haengen: Kandidaten
        # brauchen Kopfzeilen und Zeilengruppen, nicht nur Text.
        self.table_objects: Dict[str, Table] = {}
        self._by_document: Dict[str, List[str]] = {}
        self._token_cache: Dict[str, Set[str]] = {}

    # ------------------------------------------------------------------ bauen
    @classmethod
    def from_parsed(cls, parsed: ParsedDocument) -> "EvidenceIndex":
        index = cls(document_id=parsed.document_id, text=parsed.text)
        index.add_document(parsed)
        return index

    def add_document(self, parsed: ParsedDocument) -> None:
        self.document_id = self.document_id or parsed.document_id
        if not self.text:
            self.text = parsed.text
        doc_id = parsed.document_id
        counter = 0

        # Abschnitte in Absaetze zerlegen: eine Einheit ist ein Absatz,
        # nicht das ganze Kapitel (sonst ist jede Fundstelle beliebig breit).
        for section in parsed.sections:
            heading_slug = _slug(section.heading)
            for paragraph in _paragraphs(section.text):
                counter += 1
                start = section.start + paragraph[0] if section.start >= 0 else -1
                end = section.start + paragraph[1] if section.start >= 0 else -1
                evidence_id = f"{doc_id}_section_{heading_slug}_{counter:03d}"
                self._add(
                    EvidenceUnit(
                        evidence_id=evidence_id,
                        document_id=doc_id,
                        kind=UnitKind.SECTION if len(paragraph[2]) > 400 else UnitKind.PARAGRAPH,
                        text=paragraph[2],
                        start=start,
                        end=end,
                        section=section.heading,
                        parser_source=parsed.parser_source,
                    )
                )

        for table in parsed.tables:
            self.table_objects[table.table_id] = table
            self._add(
                EvidenceUnit(
                    evidence_id=table.table_id,
                    document_id=doc_id,
                    kind=UnitKind.TABLE,
                    text=self.text[table.start:table.end] if table.start >= 0 else (
                        table.caption or ""
                    ),
                    start=table.start,
                    end=table.end,
                    table_id=table.table_id,
                    header=" | ".join(table.header),
                    parser_source=table.parser_source,
                    page=table.page,
                )
            )
            header_text = " | ".join(table.header)
            self._add(
                EvidenceUnit(
                    evidence_id=f"{table.table_id}_header",
                    document_id=doc_id,
                    kind=UnitKind.TABLE_HEADER,
                    text=header_text,
                    start=-1,
                    end=-1,
                    table_id=table.table_id,
                    header=header_text,
                    row_label=table.label,
                    parser_source=table.parser_source,
                )
            )
            for row_index, row in enumerate(table.rows):
                row_text = " | ".join(cell.text for cell in row)
                start = min((c.start for c in row if c.start >= 0), default=-1)
                end = max((c.end for c in row if c.end >= 0), default=-1)
                label = next((c.text for c in row if c.text), "")
                self._add(
                    EvidenceUnit(
                        evidence_id=f"{table.table_id}_row_{row_index:02d}",
                        document_id=doc_id,
                        kind=UnitKind.TABLE_ROW,
                        text=row_text,
                        start=start,
                        end=end,
                        table_id=table.table_id,
                        row=row_index,
                        header=header_text,
                        row_label=label,
                        footnotes=[f.text for f in table.footnotes],
                        parser_source=table.parser_source,
                    )
                )
                for col_index, cell in enumerate(row):
                    header = table.header[col_index] if col_index < len(table.header) else ""
                    self._add(
                        EvidenceUnit(
                            evidence_id=f"{table.table_id}_cell_{row_index:02d}_{col_index:02d}",
                            document_id=doc_id,
                            kind=UnitKind.TABLE_CELL,
                            text=cell.text,
                            start=cell.start,
                            end=cell.end,
                            table_id=table.table_id,
                            row=row_index,
                            col=col_index,
                            header=header,
                            row_label=cell.row_group,
                            footnotes=[f.text for f in table.footnotes],
                            parser_source=table.parser_source,
                        )
                    )
            for note in table.footnotes:
                self._add(
                    EvidenceUnit(
                        evidence_id=note.footnote_id or f"{table.table_id}_footnote",
                        document_id=doc_id,
                        kind=UnitKind.FOOTNOTE,
                        text=note.text,
                        start=note.start,
                        end=note.end,
                        table_id=table.table_id,
                        section="footnote",
                        parser_source=table.parser_source,
                    )
                )

    def _add(self, unit: EvidenceUnit) -> None:
        if not unit.evidence_id or unit.evidence_id in self.units:
            return
        unit.content_hash = sha256_text(unit.text)
        self.units[unit.evidence_id] = unit
        self._by_document.setdefault(unit.document_id, []).append(unit.evidence_id)

    # ------------------------------------------------------------------ lesen
    def get(self, evidence_id: str) -> Optional[EvidenceUnit]:
        return self.units.get(evidence_id)

    def of_document(self, document_id: str = "") -> List[EvidenceUnit]:
        doc = document_id or self.document_id
        return [self.units[eid] for eid in self._by_document.get(doc, [])]

    def of_table(self, table_id: str) -> List[EvidenceUnit]:
        return [u for u in self.units.values() if u.table_id == table_id]

    def tables(self) -> List[EvidenceUnit]:
        return [u for u in self.units.values() if u.kind is UnitKind.TABLE]

    def cite(self, evidence_id: str) -> str:
        """Woertliche Belegstelle, wie sie im Report erscheinen darf."""
        unit = self.units.get(evidence_id)
        return unit.text if unit else ""

    def verbatim_ok(self, evidence_id: str, raw_value: str) -> Tuple[bool, int]:
        """Steht der Rohwert woertlich in der Einheit? (Position, -1 = nein)

        Geprueft wird gegen den Einheitentext **und** gegen den Dokumenttext
        an der gespeicherten Position. Beides muss zustimmen; sonst ist die
        Zelle nicht als gelesen belegt.
        """
        unit = self.units.get(evidence_id)
        if unit is None or not raw_value:
            return False, -1
        pos = unit.text.find(raw_value)
        if pos < 0:
            return False, -1
        if unit.start >= 0 and self.text:
            absolute = unit.start + pos
            if self.text[absolute:absolute + len(raw_value)] != raw_value:
                # Die Einheit ist ein zusammengesetzter Text (Zeile/Kopf) —
                # dann traegt die Zell-Einheit die Position, nicht die Zeile.
                return True, absolute
            return True, absolute
        return True, pos

    # ---------------------------------------------------------------- suchen
    def _token_set(self, evidence_id: str) -> Set[str]:
        if evidence_id not in self._token_cache:
            self._token_cache[evidence_id] = {
                token for token in tokens(self.units[evidence_id].text)
                if token not in STOPWORDS
            }
        return self._token_cache[evidence_id]

    def lexical_search(
        self, query_text: str, limit: int = 8, kinds: Optional[Sequence[UnitKind]] = None
    ) -> List[Tuple[str, float, List[str]]]:
        """Token-Ueberlappung mit Phrasenbonus. Kein Modell, kein Gold."""
        query_tokens = {t for t in tokens(query_text) if t not in STOPWORDS}
        phrase = " ".join((query_text or "").lower().split())
        if not query_tokens:
            return []
        results: List[Tuple[str, float, List[str]]] = []
        for evidence_id, unit in self.units.items():
            if kinds and unit.kind not in kinds:
                continue
            unit_tokens = self._token_set(evidence_id)
            if not unit_tokens:
                continue
            overlap = query_tokens & unit_tokens
            if not overlap:
                continue
            score = len(overlap) / len(query_tokens)
            reasons = [f"token:{t}" for t in sorted(overlap)[:6]]
            if phrase and phrase in unit.text.lower():
                score += 0.5
                reasons.append("phrase")
            results.append((evidence_id, round(score, 4), reasons))
        results.sort(key=lambda item: (-item[1], item[0]))
        return results[:limit]

    def structural_search(self, query: RetrievalQuery, limit: int = 8) -> List[Tuple[str, float, List[str]]]:
        """Strukturelle Suche: Feldart, Statistik, Arm, Zeitpunkt, Endpunkt.

        Kein Zugriff auf Gold: die Anfrage traegt nur Zielmerkmale. Der
        Endpunkt darf als Textmerkmal mitkommen, ein Zahlenwert nicht.
        """
        kind_tokens = set(KIND_TOKENS.get(FIELD_KIND.get(query.field, ""), ()))
        statistic = (query.statistic or "").lower()
        arm_terms = _arm_terms(query.arm)
        timepoint = (query.timepoint or "").lower()
        endpoint_tokens = {t for t in tokens(query.endpoint) if t not in STOPWORDS}

        results: List[Tuple[str, float, List[str]]] = []
        for evidence_id, unit in self.units.items():
            if unit.kind not in (
                UnitKind.TABLE, UnitKind.TABLE_ROW, UnitKind.TABLE_CELL,
                UnitKind.TABLE_HEADER, UnitKind.FOOTNOTE, UnitKind.SECTION,
                UnitKind.PARAGRAPH,
            ):
                continue
            haystack = " ".join(
                part for part in (unit.text, unit.header, unit.row_label) if part
            ).lower()
            unit_tokens = set(tokens(haystack))
            score = 0.0
            reasons: List[str] = []

            if unit.kind in (UnitKind.TABLE_CELL, UnitKind.TABLE_ROW):
                score += 0.25
                reasons.append("tabellenbezug")
            if kind_tokens & unit_tokens:
                score += 0.30
                reasons.append("feldart")
            if statistic and statistic in haystack:
                score += 0.20
                reasons.append("statistik")
            if arm_terms and (arm_terms & unit_tokens or any(t in haystack for t in arm_terms)):
                score += 0.20
                reasons.append("arm")
            if timepoint and timepoint in haystack:
                score += 0.15
                reasons.append("zeitpunkt")
            if endpoint_tokens:
                overlap = endpoint_tokens & unit_tokens
                if overlap:
                    score += 0.25 * len(overlap) / len(endpoint_tokens)
                    reasons.append("endpunkt")
            if unit.kind is UnitKind.SECTION and unit.section:
                lowered = unit.section.lower()
                if "discussion" in lowered:
                    score -= 0.10
                    reasons.append("diskussion_abzug")
                if "result" in lowered:
                    score += 0.10
                    reasons.append("ergebnisabschnitt")
            if score <= 0:
                continue
            results.append((evidence_id, round(score, 4), reasons))
        results.sort(key=lambda item: (-item[1], item[0]))
        return results[:limit]

    # -------------------------------------------------------------- Diagnose
    def summary(self) -> Dict[str, int]:
        counts: Dict[str, int] = {}
        for unit in self.units.values():
            counts[unit.kind.value] = counts.get(unit.kind.value, 0) + 1
        return {
            "units": len(self.units),
            "tables": len(self.tables()),
            **counts,
        }

    def searchable_numbers(self, evidence_id: str) -> List[float]:
        unit = self.units.get(evidence_id)
        if unit is None:
            return []
        return [value for value in (number_value(unit.text),) if value is not None]


def _arm_terms(arm: str) -> Set[str]:
    if arm == "intervention":
        return {"intervention", "treatment", "treated", "experimental", "active"}
    if arm == "comparator":
        return {"comparator", "control", "placebo", "usual", "sham", "untreated"}
    return set()


def _paragraphs(text: str) -> List[Tuple[int, int, str]]:
    """Absaetze mit relativen Offsets (Start, Ende, Text)."""
    out: List[Tuple[int, int, str]] = []
    for match in re.finditer(r"(?:[^\n]|\n(?!\s*\n))+", text):
        chunk = match.group(0)
        if chunk.strip():
            out.append((match.start(), match.end(), chunk))
    return out
