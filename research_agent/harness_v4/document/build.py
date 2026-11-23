"""Phase 1: Dokument- und Quellenmodell (Auftrag §4.1).

Der Aufbau nutzt den Parser aus v3 (Import, keine Aenderung) und ergaenzt genau
das, was v3 fuer die Fehlerklassen aus Phase 0 fehlt:

* **Spanner-Kopfzeilen.** Eine Zeile wie ``| | Intervention | | | Comparator |``
  ist im Markdown keine Datenzeile, wird vom v3-Parser aber als solche gefuehrt
  (die Zellen dazwischen sind leer). Sie wird hier zur Kopfzeile befoerdert und
  je Spalte nach rechts vererbt.
* **Kopfhierarchie je Zelle.** ``header_path`` nennt alle Ebenen
  (Spannergruppe + Unterkopf), nicht nur den zusammengeklebten String.
* **Stabile Source-IDs.** Sie haengen an Dokument, Tabelle, Zeile, Spalte und
  bleiben ueber zwei Parselaeufe identisch.
* **Tabellenfortsetzungen.** Gleiches Label + ``continued`` wird zusammen-
  gefuehrt, die Segmente bleiben mit Source-IDs erhalten.
* **Fussnotenbindung.** Marker in der Zelle verweisen auf die Fussnote.

Kein Gold, kein Modell, keine Bewertung. Strukturverlust bricht ab.
"""

from __future__ import annotations

import hashlib
import re
from typing import Any, Dict, List, Optional, Tuple

from ...harness_v3.parsing import CONTINUED_RE, parse_jats, parse_markdown
from ...harness_v3.schema import Footnote, Table, TableCell, is_numeric_cell
from ..models import (
    SCHEMA_VERSION,
    CellModel,
    DocumentModel,
    DuplicateSourceId,
    FootnoteModel,
    SectionSpan,
    SourceKind,
    SourceRef,
    StructureLoss,
    TableModel,
)

PARSER_VERSION = "v4-document/1"
MARKER_ONLY = set("*†‡§¶#")


def _slug(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", (value or "").lower()).strip("_")
    return slug[:40] or "abschnitt"


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _promote_spanner_rows(
    header_rows: List[List[str]], rows: List[List[TableCell]], limit: int = 2
) -> Tuple[List[List[str]], List[List[TableCell]]]:
    """Befoerdert fuehrende Text-Zeilen mit Luecken zur Kopfzeile.

    Bedingung: hoechstens zwei Zeilen, mindestens zwei nicht-leere Zellen,
    keine Zahl und mindestens eine leere Zelle (Spanner-Form). Eine Datenzeile
    wie ``| A | 5 | 1.2 |`` hat Zahlen; ``| Gender | | |`` hat nur eine
    nicht-leere Zelle. Beide bleiben Daten bzw. unveraendert.
    """
    header_rows = [list(row) for row in header_rows]
    rows = list(rows)
    promoted = 0
    while rows and promoted < limit:
        texts = [cell.text for cell in rows[0]]
        nonempty = [text for text in texts if text]
        numeric = any(is_numeric_cell(text) for text in texts if text)
        if len(nonempty) >= 2 and not numeric and any(not text for text in texts):
            header_rows.append(texts)
            rows = rows[1:]
            promoted += 1
            continue
        break
    return header_rows, rows


def header_paths(header_rows: List[List[str]], columns: int) -> List[List[str]]:
    """Alle Kopfebenen je Spalte, mit Rechtsvererbung fuer Spanner-Zellen.

    Die Vererbung gilt nur fuer leere Zellen zwischen belegten Zellen derselben
    Zeile; vor der ersten belegten Zelle bleibt die Spalte ohne Ebene. Damit
    wird ``| | Intervention | | | Comparator | | |`` zu
    ``[Intervention, Intervention, Intervention, Comparator, ...]``.
    """
    normalized: List[List[str]] = []
    for row in header_rows:
        cells = [(row[col] if col < len(row) else "") for col in range(columns)]
        carried = ""
        seen = False
        out: List[str] = []
        for text in cells:
            if text:
                carried = text
                seen = True
                out.append(text)
            else:
                out.append(carried if seen else "")
        normalized.append(out)
    paths: List[List[str]] = []
    for col in range(columns):
        parts: List[str] = []
        for row in normalized:
            value = row[col]
            if value and value not in parts:
                parts.append(value)
        paths.append(parts)
    return paths


def _split_repeated_header(
    header_rows: List[List[str]], rows: List[List[TableCell]]
) -> Tuple[List[List[TableCell]], List[Dict[str, Any]]]:
    """Erkennt eine im Datenblock wiederholte Kopfzeile als Segmentgrenze.

    v3 fuehrt ``Table 2 (continued)`` bereits zusammen und verliert dabei die
    Segmentgrenze. Die wiederholte Kopfzeile bleibt als nicht-numerische Zeile
    im Datenblock stehen; sie ist kein Messwert und markiert den Neubeginn.
    """
    if not header_rows or not rows:
        return rows, []
    reference = [text for text in header_rows[-1] if text]
    if not reference:
        return rows, []
    kept: List[List[TableCell]] = []
    segments: List[Dict[str, Any]] = []
    segment_start = 0
    for row in rows:
        texts = [cell.text for cell in row]
        values = [text for text in texts if text]
        repeated = values == reference and not any(
            is_numeric_cell(text) for text in values
        )
        if repeated and kept:
            segments.append({"row_start": segment_start, "rows": len(kept) - segment_start})
            segment_start = len(kept)
            continue
        kept.append(row)
    if segments:
        segments.append({"row_start": segment_start, "rows": len(kept) - segment_start})
        segments = segments[1:]
    return kept, segments


FOOTNOTE_MARK_RE = re.compile(r"^\s*(?P<marker>[*†‡§¶#]|\d{1,2}|[a-z])\s*[).]?\s+(?P<text>\S.*)$")


def _trailing_footnotes(
    text: str, table: Table, limit: int = 800
) -> List[Dict[str, Any]]:
    """Liest Fussnotenzeilen direkt unter der Tabelle.

    v3 verwirft bei ``* Adjusted for age.`` den Marker (er wird vor der
    Pruefung entfernt) und erkennt die Zeile deshalb nicht. Hier wird nur der
    Block unmittelbar nach dem Tabellenende gelesen, hoechstens ``limit``
    Zeichen, und bei zwei Leerzeilen, einer neuen Ueberschrift oder einer
    weiteren Tabelle abgebrochen. Kein Fliesstext wird zur Fussnote.
    """
    if table.end < 0 or not text:
        return []
    tail = text[table.end: table.end + limit]
    notes: List[Dict[str, Any]] = []
    offset = 0
    blanks = 0
    for line in tail.splitlines(keepends=True):
        stripped = line.strip()
        if not stripped:
            blanks += 1
            if blanks >= 2:
                break
            offset += len(line)
            continue
        if stripped.startswith("|") or stripped.startswith("#"):
            break
        if re.match(r"^\s*(?:table|tab\.)\s*S?\d+", stripped, re.I):
            break
        match = FOOTNOTE_MARK_RE.match(line)
        if not match:
            break
        body = match.group("text").strip()
        if len(body) < 6:
            break
        start = table.end + offset + (len(line) - len(line.lstrip()))
        notes.append(Footnote(
            footnote_id="",
            marker=match.group("marker"),
            text=stripped,
            start=start,
            end=start + len(stripped),
        ))
        blanks = 0
        offset += len(line)
    return notes


CONTINUED_CAPTION_RE = re.compile(
    r"^\s*(?:\*\*)?\s*(?:table|tab\.)\s*(?P<label>S?\d+[a-z]?)\s*\(\s*continued\s*\)",
    re.I | re.M,
)


def _caption_boundaries(
    text: str, table: Table, rows: List[List[TableCell]]
) -> List[Dict[str, Any]]:
    """Segmentgrenze aus einer ``(continued)``-Caption innerhalb der Tabelle."""
    if table.start < 0 or not rows or not table.label:
        return []
    span = text[table.start:table.end]
    boundaries: List[int] = []
    for match in CONTINUED_CAPTION_RE.finditer(span):
        if match.group("label").lower() != table.label.lower():
            continue
        position = table.start + match.start()
        for index, row in enumerate(rows):
            start = min((cell.start for cell in row if cell.start >= 0), default=-1)
            if start >= position:
                boundaries.append(index)
                break
    segments: List[Dict[str, Any]] = []
    start = 0
    for boundary in sorted(set(boundaries)):
        if boundary <= start:
            continue
        segments.append({"row_start": start, "rows": boundary - start})
        start = boundary
    if segments:
        segments.append({"row_start": start, "rows": len(rows) - start})
        segments = segments[1:]
    return segments


def _row_path(row: List[TableCell]) -> List[str]:
    group = row[0].row_group if row else ""
    first = next((cell.text for cell in row if cell.text), "")
    path: List[str] = []
    if group:
        path.append(group)
    if first and first != group:
        path.append(first)
    return path[:2]


def _merge_continuations(
    entries: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Fuehrt Fortsetzungen mit gleichem Label zusammen, Segmente bleiben."""
    merged: List[Dict[str, Any]] = []
    for entry in entries:
        table: Table = entry["table"]
        continued = bool(CONTINUED_RE.search(table.caption or ""))
        previous = merged[-1] if merged else None
        if continued and previous and table.label and table.label == previous["table"].label:
            offset = len(previous["rows"])
            previous["rows"].extend(
                [
                    [
                        TableCell(
                            text=cell.text, row=cell.row + offset, col=cell.col,
                            row_group=cell.row_group, colspan=cell.colspan,
                            rowspan=cell.rowspan, start=cell.start, end=cell.end,
                        )
                        for cell in row
                    ]
                    for row in entry["rows"]
                ]
            )
            previous["footnotes"].extend(entry["footnotes"])
            previous["segments"].append({
                "source_table_id": table.table_id,
                "row_start": offset,
                "rows": len(entry["rows"]),
                "page": table.page,
            })
            if entry["header_rows"] and entry["header_rows"] != previous["header_rows"]:
                previous["header_conflict"] = True
            previous["table"].end = max(previous["table"].end, table.end)
            continue
        entry.setdefault("segments", [])
        entry["header_conflict"] = False
        merged.append(entry)
    for position, entry in enumerate(merged):
        if entry["segments"]:
            entry["continued_from"] = merged[position]["table"].table_id if position else ""
        if position + 1 < len(merged) and merged[position + 1]["segments"]:
            entry["continued_in"] = merged[position + 1]["table"].table_id
    return merged


def _register(document: DocumentModel, ref: SourceRef) -> None:
    if ref.source_id in document.sources:
        raise DuplicateSourceId(f"doppelte Source-ID: {ref.source_id}")
    document.sources[ref.source_id] = ref


def build_document(
    text: str,
    document_id: str,
    *,
    parser_source: str = "markdown",
    path: str = "",
    sha256: str = "",
    title: str = "",
    supplements: Optional[List[str]] = None,
) -> DocumentModel:
    """Baut das v4-Dokumentmodell aus dem Text; bricht bei Strukturverlust ab."""
    if parser_source == "jats" or parser_source == "xml":
        parsed = parse_jats(text, document_id)
        parser_source = "jats"
    else:
        parsed = parse_markdown(text, document_id)
        parser_source = "markdown"

    version = f"{PARSER_VERSION}:{parser_source}"
    document = DocumentModel(
        document_id=document_id,
        text=text,
        parser_version=version,
        path=path,
        sha256=sha256 or _sha256(text),
        title=title,
        supplements=list(supplements or []),
        supplements_status="available" if supplements else "not_available",
        schema_version=SCHEMA_VERSION,
    )

    for number, section in enumerate(parsed.sections, start=1):
        section_id = f"{document_id}#section:{_slug(section.heading)}/{number:03d}"
        _register(document, SourceRef(
            source_id=section_id,
            document_id=document_id,
            kind=SourceKind.SECTION,
            locator=f"chars:{section.start}-{section.end}",
            text=section.text,
            char_start=section.start,
            char_end=section.end,
            parser_version=version,
        ))
        document.sections.append(SectionSpan(
            section_id=section_id,
            heading=section.heading,
            text=section.text,
            source_id=section_id,
            char_start=section.start,
            char_end=section.end,
        ))

    entries: List[Dict[str, Any]] = []
    source_cells = 0
    for table in parsed.tables:
        header_rows, rows = _promote_spanner_rows(table.header_rows, table.rows)
        parsed_cells = sum(len(row) for row in rows)
        rows, segments = _split_repeated_header(header_rows, rows)
        segments = _caption_boundaries(text, table, rows) or segments
        source_cells += sum(len(row) for row in rows)
        extra = _trailing_footnotes(text, table)
        entries.append({
            "table": table,
            "header_rows": header_rows,
            "rows": rows,
            "dropped_header_cells": parsed_cells - sum(len(row) for row in rows),
            "footnotes": list(table.footnotes) + extra,
            "segments": [
                {**segment, "kind": "continuation", "source_table_id": table.table_id}
                for segment in segments
            ],
        })
    merged = _merge_continuations(entries)

    model_cells = 0
    for number, entry in enumerate(merged, start=1):
        table: Table = entry["table"]
        table_id = f"{document_id}#table:{number:02d}"
        columns = max(
            [len(row) for row in entry["rows"]]
            + [len(path) for path in entry["header_rows"]]
            + [len(table.header)]
            + [0]
        )
        paths = header_paths(entry["header_rows"], columns)
        _register(document, SourceRef(
            source_id=table_id,
            document_id=document_id,
            kind=SourceKind.TABLE,
            locator=f"chars:{table.start}-{table.end}",
            text=text[table.start:table.end] if table.start >= 0 else (table.caption or ""),
            char_start=table.start,
            char_end=table.end,
            parser_version=version,
        ))
        header_source = f"{table_id}/header"
        _register(document, SourceRef(
            source_id=header_source,
            document_id=document_id,
            kind=SourceKind.TABLE_HEADER,
            locator=f"rows:0-{len(entry['header_rows'])}",
            text=" | ".join(" / ".join(path) for path in paths),
            parser_version=version,
        ))
        # Jede Kopfzelle bekommt eine eigene, aufloesbare Source-ID. Sie traegt
        # Angaben wie "Intervention (N = 40)", die in keiner Datenzelle stehen.
        for header_row_index, header_row in enumerate(entry["header_rows"], start=1):
            for header_col_index, header_text in enumerate(header_row, start=1):
                if not str(header_text).strip():
                    continue
                _register(document, SourceRef(
                    source_id=(
                        f"{table_id}/header:r{header_row_index:02d}"
                        f"c{header_col_index:02d}"
                    ),
                    document_id=document_id,
                    kind=SourceKind.TABLE_HEADER,
                    locator=f"header:r{header_row_index}c{header_col_index}",
                    text=str(header_text),
                    parser_version=version,
                ))

        footnotes: List[FootnoteModel] = []
        for note_number, note in enumerate(entry["footnotes"], start=1):
            footnote_id = f"{table_id}/footnote:{note_number:02d}"
            _register(document, SourceRef(
                source_id=footnote_id,
                document_id=document_id,
                kind=SourceKind.FOOTNOTE,
                locator=f"chars:{note.start}-{note.end}",
                text=note.text,
                char_start=note.start,
                char_end=note.end,
                parser_version=version,
            ))
            footnotes.append(FootnoteModel(
                footnote_id=footnote_id,
                marker=note.marker,
                text=note.text,
                source_id=footnote_id,
                char_start=note.start,
                char_end=note.end,
            ))

        # Segmentgrenzen bekommen eine eigene, aufloesbare Source-ID. Die
        # Zeilenzuordnung bleibt darueber stabil, auch wenn ein Segment durch
        # eine Fortsetzung oder einen wiederholten Kopf beginnt.
        segment_sources: List[Tuple[int, int, str]] = []
        explicit_segments = [
            item for item in entry.get("segments", []) if "row_start" in item
        ]
        coverage: List[Tuple[int, int, str]] = []
        cursor = 0
        for segment in sorted(
            explicit_segments, key=lambda item: int(item.get("row_start") or 0),
        ):
            start = int(segment.get("row_start") or 0)
            if start > cursor:
                coverage.append((cursor, start - cursor, "table"))
            coverage.append((start, int(segment.get("rows") or 0), "continuation"))
            cursor = start + int(segment.get("rows") or 0)
        if cursor < len(entry["rows"]):
            coverage.append((cursor, len(entry["rows"]) - cursor, "table"))
        if not coverage:
            coverage = [(0, len(entry["rows"]), "table")]

        for segment_index, (start, count, segment_kind) in enumerate(coverage, start=1):
            segment_id = f"{table_id}/segment:{segment_index:02d}"
            segment_text = " || ".join(
                " | ".join(cell.text for cell in row)
                for row in entry["rows"][start:start + count]
            )
            _register(document, SourceRef(
                source_id=segment_id,
                document_id=document_id,
                kind=SourceKind.TABLE_SEGMENT,
                locator=f"rows:{start}-{start + count}",
                text=segment_text,
                char_start=-1,
                char_end=-1,
                parser_version=version,
            ))
            segment_sources.append((start, count, segment_id))
            for segment in explicit_segments:
                if (
                    int(segment.get("row_start") or 0) == start
                    and int(segment.get("rows") or 0) == count
                    and not segment.get("segment_id")
                ):
                    segment["segment_id"] = segment_id
                    segment["source_id"] = segment_id

        def segment_for(row_index: int) -> str:
            for start, count, segment_id in segment_sources:
                if start <= row_index < start + count:
                    return segment_id
            return ""

        cells: List[List[CellModel]] = []
        row_sources: List[SourceRef] = []
        for row_index, row in enumerate(entry["rows"]):
            built: List[CellModel] = []
            row_text = " | ".join(cell.text for cell in row)
            row_start = min((cell.start for cell in row if cell.start >= 0), default=-1)
            row_end = max((cell.end for cell in row if cell.end >= 0), default=-1)
            row_source = f"{table_id}/row:{row_index:02d}"
            # Eine Zeile ist ein zusammengesetzter Text (Zellen plus
            # Trennzeichen), keine zusammenhaengende Textstelle. Deshalb keine
            # Offsets: die Woertlichkeit traegt die Zelle, nicht die Zeile.
            _register(document, SourceRef(
                source_id=row_source,
                document_id=document_id,
                kind=SourceKind.TABLE_ROW,
                locator=f"row:{row_index}",
                text=row_text,
                char_start=-1,
                char_end=-1,
                parser_version=version,
            ))
            row_sources.append(document.sources[row_source])
            for col_index in range(columns):
                text_cell = row[col_index].text if col_index < len(row) else ""
                start = row[col_index].start if col_index < len(row) else -1
                end = row[col_index].end if col_index < len(row) else -1
                cell_id = f"{table_id}/row:{row_index:02d}/col:{col_index:02d}"
                linked = [
                    note.footnote_id for note in footnotes
                    if note.marker and note.marker in text_cell
                    and (note.marker in MARKER_ONLY or note.marker.isdigit())
                ]
                _register(document, SourceRef(
                    source_id=cell_id,
                    document_id=document_id,
                    kind=SourceKind.TABLE_CELL,
                    locator=f"row:{row_index}/col:{col_index}",
                    text=text_cell,
                    char_start=start,
                    char_end=end,
                    parser_version=version,
                ))
                built.append(CellModel(
                    cell_id=cell_id,
                    source_id=cell_id,
                    text=text_cell,
                    row=row_index,
                    col=col_index,
                    row_id=row_source,
                    segment_id=segment_for(row_index),
                    header_path=paths[col_index] if col_index < len(paths) else [],
                    row_path=_row_path(row),
                    footnote_ids=linked,
                    char_start=start,
                    char_end=end,
                ))
            cells.append(built)
            model_cells += len(built)

        document.tables.append(TableModel(
            table_id=table_id,
            source_id=table_id,
            label=table.label,
            caption=table.caption,
            header_rows=[list(row) for row in entry["header_rows"]],
            header_paths=paths,
            rows=cells,
            footnotes=footnotes,
            page=table.page,
            continued_from=entry.get("continued_from", ""),
            continued_in=entry.get("continued_in", ""),
            segments=entry.get("segments", []),
            parser_source=table.parser_source,
        ))
        document.footnotes.extend(footnotes)
        if entry.get("header_conflict"):
            document.tables[-1].segments.append({"header_conflict": True})

    if parsed.tables and not document.tables:
        raise StructureLoss(f"{document_id}: Parser lieferte Tabellen, Modell keine")
    if model_cells < source_cells:
        raise StructureLoss(
            f"{document_id}: {model_cells} Zellen gebaut, {source_cells} geparst"
        )
    return document
