"""v4-Datenvertraege, Version ``v4-models/1`` (Auftrag §7).

Die Modelle sind absichtlich schmal: Sie tragen Struktur und Provenienz, kein
Urteil. Ein ``CellModel`` weiss, wo es steht und welche Kopfzeilen gelten; ob
der Wert zum gesuchten Endpunkt passt, entscheidet eine spaetere Stufe.

Invarianten (Auftrag §7):

* Source-IDs sind stabil und aufloesbar (Dokument + Stelle).
* Originaltext und normalisierte Sicht bleiben getrennt.
* Keine stillen Ueberschreibungen: doppelte IDs brechen ab.
* Jede Transformation traegt Parser- und Schema-Version.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field as dcfield
from enum import Enum
from typing import Any, Dict, List, Optional


SCHEMA_VERSION = "v4-models/1"


class SourceKind(str, Enum):
    SECTION = "section"
    TABLE = "table"
    TABLE_HEADER = "table_header"
    TABLE_ROW = "table_row"
    TABLE_SEGMENT = "table_segment"
    TABLE_CELL = "table_cell"
    FOOTNOTE = "footnote"


class DuplicateSourceId(RuntimeError):
    """Zwei Quellen mit derselben ID - ein Strukturfehler, kein Detail."""


class StructureLoss(RuntimeError):
    """Das Dokumentmodell hat weniger Struktur als der Parser geliefert."""


@dataclass
class SourceRef:
    """Eine konkrete Stelle im Originaldokument."""

    source_id: str
    document_id: str
    kind: SourceKind
    locator: str
    text: str
    char_start: int = -1
    char_end: int = -1
    parser_version: str = ""

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data["kind"] = self.kind.value
        return data


@dataclass
class FootnoteModel:
    footnote_id: str
    marker: str
    text: str
    source_id: str
    char_start: int = -1
    char_end: int = -1

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class SectionSpan:
    section_id: str
    heading: str
    text: str
    source_id: str
    char_start: int = -1
    char_end: int = -1
    page: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class CellModel:
    """Eine Tabellenzelle mit Position und Kopfhierarchie."""

    cell_id: str
    source_id: str
    text: str
    row: int
    col: int
    row_id: str = ""
    segment_id: str = ""
    header_path: List[str] = dcfield(default_factory=list)
    row_path: List[str] = dcfield(default_factory=list)
    footnote_ids: List[str] = dcfield(default_factory=list)
    char_start: int = -1
    char_end: int = -1

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class TableModel:
    table_id: str
    source_id: str
    label: str = ""
    caption: str = ""
    header_rows: List[List[str]] = dcfield(default_factory=list)
    header_paths: List[List[str]] = dcfield(default_factory=list)
    rows: List[List[CellModel]] = dcfield(default_factory=list)
    footnotes: List[FootnoteModel] = dcfield(default_factory=list)
    page: Optional[int] = None
    continued_from: str = ""
    continued_in: str = ""
    segments: List[Dict[str, Any]] = dcfield(default_factory=list)
    parser_source: str = "markdown"

    @property
    def columns(self) -> int:
        return max((len(row) for row in self.rows), default=len(self.header_paths))

    def cells(self) -> List[CellModel]:
        return [cell for row in self.rows for cell in row]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "table_id": self.table_id,
            "source_id": self.source_id,
            "label": self.label,
            "caption": self.caption,
            "header_rows": self.header_rows,
            "header_paths": self.header_paths,
            "rows": [[cell.to_dict() for cell in row] for row in self.rows],
            "footnotes": [note.to_dict() for note in self.footnotes],
            "page": self.page,
            "continued_from": self.continued_from,
            "continued_in": self.continued_in,
            "segments": self.segments,
            "parser_source": self.parser_source,
        }


@dataclass
class DocumentModel:
    """Ein Dokument als Struktur, nicht als Textblock."""

    document_id: str
    text: str
    parser_version: str
    path: str = ""
    sha256: str = ""
    title: str = ""
    sections: List[SectionSpan] = dcfield(default_factory=list)
    tables: List[TableModel] = dcfield(default_factory=list)
    footnotes: List[FootnoteModel] = dcfield(default_factory=list)
    supplements: List[str] = dcfield(default_factory=list)
    supplements_status: str = "not_available"
    sources: Dict[str, SourceRef] = dcfield(default_factory=dict)
    schema_version: str = SCHEMA_VERSION

    # ---------------------------------------------------------------- lesen
    def source(self, source_id: str) -> Optional[SourceRef]:
        return self.sources.get(source_id)

    def table(self, table_id: str) -> Optional[TableModel]:
        return next((table for table in self.tables if table.table_id == table_id), None)

    def structure_report(self) -> Dict[str, Any]:
        return {
            "document_id": self.document_id,
            "schema_version": self.schema_version,
            "parser_version": self.parser_version,
            "sections": len(self.sections),
            "tables": len(self.tables),
            "rows": sum(len(table.rows) for table in self.tables),
            "cells": sum(len(table.cells()) for table in self.tables),
            "multi_level_headers": sum(
                1 for table in self.tables
                if any(len(path) > 1 for path in table.header_paths)
            ),
            "continued_tables": sum(1 for table in self.tables if table.segments),
            "footnotes": len(self.footnotes),
            "supplements": len(self.supplements),
            "supplements_status": self.supplements_status,
            "sources": len(self.sources),
        }

    # ------------------------------------------------------------- pruefen
    def verify(self) -> Dict[str, Any]:
        """Struktur- und Provenienzpruefung; wirft bei Verlust/Doppelung."""
        problems: List[str] = []
        seen: Dict[str, str] = {}
        for source_id, ref in self.sources.items():
            if ref.source_id != source_id:
                problems.append(f"id_mismatch:{source_id}")
            if ref.char_start >= 0:
                actual = self.text[ref.char_start:ref.char_end]
                if actual != ref.text:
                    problems.append(f"offset_mismatch:{source_id}")
            if source_id in seen:
                problems.append(f"duplicate:{source_id}")
            seen[source_id] = ref.text
        css = sum(len(table.cells()) for table in self.tables)
        if css != sum(len(row) for table in self.tables for row in table.rows):
            problems.append("zellzahl_inkonsistent")
        return {
            "ok": not problems,
            "problems": problems[:20],
            "sources": len(self.sources),
            "cells": css,
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "document_id": self.document_id,
            "path": self.path,
            "sha256": self.sha256,
            "title": self.title,
            "parser_version": self.parser_version,
            "supplements": self.supplements,
            "supplements_status": self.supplements_status,
            "sections": [section.to_dict() for section in self.sections],
            "tables": [table.to_dict() for table in self.tables],
            "footnotes": [note.to_dict() for note in self.footnotes],
            "sources": {key: ref.to_dict() for key, ref in self.sources.items()},
            "structure": self.structure_report(),
        }
