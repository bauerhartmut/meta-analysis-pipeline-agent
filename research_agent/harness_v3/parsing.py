"""Stufe 2: Document Parsing (Auftrag §5).

Der v2-Lauf hat das Dokument als einen Textblock in einen Prompt gegeben.
Hier wird es in strukturierte Einheiten zerlegt, ohne den Wortlaut zu
veraendern: Abschnitte, Tabellen (Kopfzeilen, Zeilen, Zellen, Fussnoten),
Bildunterschriften bleiben getrennte Objekte.

Zwei Parserwege, ein Schema:

* ``parse_markdown`` liest den vorhandenen Yun-Volltextkorpus
  (``public_benchmark/raw_data/yun_volltexte_20261121/markdown_v2``):
  Pipe-Tabellen, ``**Table 1.**``-Captions, Fussnotenzeilen.
* ``parse_jats`` liest JATS/PMC-XML mit ``table-wrap``/``tr``/``td``,
  ``colspan``/``rowspan`` und ``table-wrap-foot``.

Behandelte Faelle aus Auftrag §5:

* mehrzeilige und verschachtelte Kopfzeilen (Kopfzeilen sind alle
  Pipe-Zeilen vor der ersten Datenzeile; je Spalte werden sie mit ``/``
  verbunden, damit ``Eastern Europe`` und ``(n = 24)`` zusammen sichtbar
  bleiben),
* zusammengefuehrte Zellen (leere erste Zelle -> ``row_group`` der
  vorangehenden Zeile),
* mehrseitige Tabellen (``Table 2 (continued)`` wird an die vorige Tabelle
  mit gleichem Label angehaengt),
* Fussnoten (Marker ``a``, ``*``, ``†`` bzw. Definitionszeilen nach der
  Tabelle) werden der Tabelle zugeordnet, nicht dem Fliesstext.

Positionen sind Zeichenoffsets im Dokumenttext. Eine Zelle, die keiner
woertlichen Stelle zugeordnet werden kann, bekommt ``start = -1`` — sie wird
damit als nicht verifizierbar markiert, nicht erfunden.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import List, Optional, Tuple

from .schema import (
    Footnote,
    ParsedDocument,
    Section,
    Table,
    TableCell,
    is_numeric_cell,
)

CAPTION_RE = re.compile(
    r"^\s*(?:\*\*)?\s*(?:(?:supplementary|supplemental|additional|online)\s+)?"
    r"(?:table|tab\.)\s*(?P<label>S?\d+[a-z]?)\s*[.:)]?\s*(?:\*\*)?\s*(?P<rest>.*)$",
    re.I,
)
PIPE_ROW_RE = re.compile(r"^\s*\|.*\|\s*$")
SEPARATOR_RE = re.compile(r"^\s*\|(?:\s*:?-{2,}:?\s*\|)+\s*$")
HEADING_RE = re.compile(r"^(#{1,6})\s+(?P<title>\S.*)$")
BOLD_HEADING_RE = re.compile(r"^\s*\*\*(?P<title>[A-Z][^*]{2,60})\*\*\s*$")
FOOTNOTE_MARKERS = "*†‡§¶#"
FOOTNOTE_WORDS = (
    "values are", "data are", "mean", "median", "sd", "se", "iqr", "ci",
    "n =", "n=", "plus-minus", "±", "abbreviation", "significance",
)
CONTINUED_RE = re.compile(r"\b(?:continued|cont\.|fortsetzung)\b", re.I)


def _line_offsets(text: str) -> List[int]:
    offsets = [0]
    for match in re.finditer(r"\n", text):
        offsets.append(match.end())
    return offsets


def _split_row(line: str) -> List[str]:
    """Zerlegt eine Pipe-Zeile; fuehrende und schliessende Pipe fallen weg."""
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    return [cell.strip() for cell in stripped.split("|")]


def _cell_offsets(line: str, line_start: int, cells: List[str]) -> List[Tuple[int, int]]:
    """Woertliche Position jeder Zelle innerhalb der Zeile.

    Gesucht wird ab dem Ende der vorigen Zelle; findet sich der Text nicht
    (etwa weil er im Dokument anders escaped ist), bleibt ``(-1, -1)``.
    """
    out: List[Tuple[int, int]] = []
    cursor = 0
    for cell in cells:
        if not cell:
            out.append((-1, -1))
            continue
        pos = line.find(cell, cursor)
        if pos < 0:
            out.append((-1, -1))
            continue
        out.append((line_start + pos, line_start + pos + len(cell)))
        cursor = pos + len(cell)
    return out


def _is_dash_row(line: str) -> bool:
    """Trennzeile ``|---|---|``, auch wenn die erste Zelle leer bleibt."""
    values = [cell for cell in _split_row(line) if cell]
    return bool(values) and all(re.fullmatch(r":?-{2,}:?", cell) for cell in values)


def _is_header_row(cells: List[str]) -> bool:
    """Kopfzeile: keine Zahl und alle Wertspalten benannt.

    ``(n = 24)`` ist eine Spaltenangabe und bleibt damit Kopf; ``8 (33)`` ist
    eine Datenzelle. Eine Zeile wie ``| Gender |  |  |`` ist **keine**
    Kopfzeile, sondern eine Gruppenbeschriftung mit leerer Wertespalte — sie
    wuerde sonst den Tabellenkopf verlaengern.
    """
    if not cells:
        return False
    values = [cell for cell in cells[1:] if cell]
    if not values or len(values) < len(cells) - 1:
        return False
    return not any(is_numeric_cell(cell) for cell in cells)


def _join_header(header_rows: List[List[str]], col: int) -> str:
    parts: List[str] = []
    for row in header_rows:
        if col < len(row) and row[col]:
            text = row[col]
            if text not in parts:
                parts.append(text)
    return " / ".join(parts)


def _footnote_marker(line: str) -> str:
    stripped = line.strip().lstrip("*_ ")
    if stripped[:1] in FOOTNOTE_MARKERS:
        return stripped[0]
    match = re.match(r"^([a-z]|[ivx]{1,4})\s*[).]\s", stripped)
    if match:
        return match.group(1)
    return ""


def _is_footnote_line(line: str) -> bool:
    stripped = line.strip()
    if not stripped or len(stripped) > 500:
        return False
    marker = _footnote_marker(stripped)
    lowered = stripped.lower()
    if marker and len(stripped) > 3:
        return True
    return any(word in lowered for word in FOOTNOTE_WORDS) and "|" not in stripped


def parse_markdown(text: str, document_id: str) -> ParsedDocument:
    """Zerlegt den Markdown-Volltext in Abschnitte und Tabellen."""
    lines = text.split("\n")
    offsets = _line_offsets(text)
    tables: List[Table] = []
    sections: List[Section] = []
    paragraph_marks: List[Tuple[str, int, int]] = []

    index = 0
    current_heading = ""
    current_section_start = 0
    table_counter = 0

    def close_section(end_line: int) -> None:
        nonlocal current_section_start
        start = offsets[current_section_start] if current_section_start < len(offsets) else len(text)
        end = offsets[end_line] if end_line < len(offsets) else len(text)
        if end > start:
            slice_text = text[start:end]
            if slice_text.strip():
                sections.append(
                    Section(
                        section_id=f"{document_id}_section_{len(sections):03d}",
                        heading=current_heading,
                        start=start,
                        end=end,
                        text=slice_text,
                    )
                )

    while index < len(lines):
        line = lines[index]

        heading = HEADING_RE.match(line) or BOLD_HEADING_RE.match(line)
        if heading:
            close_section(index)
            current_heading = heading.group("title").strip()
            current_section_start = index
            index += 1
            continue

        caption_match = CAPTION_RE.match(line)
        is_pipe = bool(PIPE_ROW_RE.match(line)) and not SEPARATOR_RE.match(line)
        if caption_match or is_pipe:
            label = ""
            caption = ""
            block_start_line = index
            if caption_match:
                label = caption_match.group("label")
                caption = (caption_match.group("rest") or "").strip().rstrip("*").strip()
                # Eine Caption ohne folgende Pipe-Zeile ist Fliesstext
                # ("Table 1 shows ..."); dann kein Tabellenobjekt.
                look = index + 1
                while look < len(lines) and not lines[look].strip():
                    look += 1
                if look >= len(lines) or not PIPE_ROW_RE.match(lines[look]):
                    index += 1
                    continue
                index = look

            row_lines: List[Tuple[int, str]] = []
            while index < len(lines):
                current = lines[index]
                if SEPARATOR_RE.match(current) or _is_dash_row(current):
                    index += 1
                    continue
                if PIPE_ROW_RE.match(current):
                    row_lines.append((index, current))
                    index += 1
                    continue
                if not current.strip():
                    # Eine Leerzeile beendet den Block nur, wenn danach keine
                    # Pipe-Zeile mehr kommt (mehrseitige Tabelle).
                    look = index + 1
                    while look < len(lines) and not lines[look].strip():
                        look += 1
                    if look < len(lines) and PIPE_ROW_RE.match(lines[look]):
                        index = look
                        continue
                break

            if not row_lines:
                continue

            raw_rows = [(_split_row(line_text), line_no, line_text) for line_no, line_text in row_lines]
            header_rows: List[List[str]] = []
            data_rows: List[Tuple[List[str], int, str]] = []
            for cells, line_no, line_text in raw_rows:
                if not data_rows and _is_header_row(cells):
                    header_rows.append(cells)
                else:
                    data_rows.append((cells, line_no, line_text))
            if not header_rows:
                # Keine Kopfzeile erkannt: erste Zeile wird als Kopf gefuehrt,
                # damit Spaltenzuordnung ueberhaupt moeglich ist.
                if raw_rows:
                    header_rows = [raw_rows[0][0]]
                    data_rows = raw_rows[1:]

            footnotes: List[Footnote] = []
            look = index
            while look < len(lines) and len(footnotes) < 10:
                candidate = lines[look]
                if PIPE_ROW_RE.match(candidate) or HEADING_RE.match(candidate):
                    break
                if CAPTION_RE.match(candidate):
                    break
                if not candidate.strip():
                    # Fussnoten stehen direkt unter der Tabelle; nach zwei
                    # Leerzeilen beginnt neuer Fliesstext.
                    if look + 1 < len(lines) and not lines[look + 1].strip():
                        break
                    look += 1
                    continue
                if _is_footnote_line(candidate):
                    stripped = candidate.strip()
                    marker = _footnote_marker(stripped)
                    start = offsets[look] + (len(candidate) - len(candidate.lstrip()))
                    footnotes.append(
                        Footnote(
                            footnote_id="",
                            marker=marker,
                            text=stripped,
                            start=start,
                            end=start + len(stripped),
                        )
                    )
                    look += 1
                    continue
                break
            index = max(index, look)

            table_counter += 1
            table_id = f"{document_id}_table_{table_counter:02d}"
            block_end_line = row_lines[-1][0] + 1
            table_start = offsets[block_start_line]
            table_end = offsets[block_end_line] if block_end_line < len(offsets) else len(text)

            columns = max(len(cells) for cells, _l, _t in raw_rows) if raw_rows else 0
            header = [_join_header(header_rows, col) for col in range(columns)]
            rows: List[List[TableCell]] = []
            row_group = ""
            for row_index, (cells, line_no, line_text) in enumerate(data_rows):
                positions = _cell_offsets(line_text, offsets[line_no], cells)
                if cells and cells[0]:
                    row_group = cells[0]
                built: List[TableCell] = []
                for col in range(columns):
                    cell_text = cells[col] if col < len(cells) else ""
                    start, end = positions[col] if col < len(positions) else (-1, -1)
                    built.append(
                        TableCell(
                            text=cell_text,
                            row=row_index,
                            col=col,
                            row_group=row_group,
                            start=start,
                            end=end,
                        )
                    )
                rows.append(built)

            for number, note in enumerate(footnotes, start=1):
                note.footnote_id = f"{table_id}_footnote_{number:02d}"

            tables.append(
                Table(
                    table_id=table_id,
                    label=label,
                    caption=caption,
                    header=header,
                    header_rows=header_rows,
                    rows=rows,
                    footnotes=footnotes,
                    start=table_start,
                    end=table_end,
                    parser_source="markdown",
                    caption_id=f"{table_id}_caption",
                )
            )
            continue

        index += 1

    close_section(len(lines))
    tables = merge_continued_tables(tables)
    return ParsedDocument(
        document_id=document_id, text=text, sections=sections, tables=tables,
        parser_source="markdown",
    )


def merge_continued_tables(tables: List[Table]) -> List[Table]:
    """Haengt ``Table 2 (continued)`` an die vorige Tabelle mit gleichem Label.

    Nur bei gleichem Label **und** Fortsetzungshinweis; nie ueber Aehnlichkeit
    von Zahlen. Die Fussnoten der Fortsetzung bleiben erhalten.
    """
    merged: List[Table] = []
    for table in tables:
        continued = bool(CONTINUED_RE.search(table.caption or ""))
        previous = merged[-1] if merged else None
        if continued and previous and previous.label == table.label and table.label:
            offset = len(previous.rows)
            for row in table.rows:
                previous.rows.append(
                    [TableCell(text=c.text, row=c.row + offset, col=c.col,
                               row_group=c.row_group, colspan=c.colspan,
                               rowspan=c.rowspan, start=c.start, end=c.end)
                     for c in row]
                )
            previous.footnotes.extend(table.footnotes)
            previous.end = max(previous.end, table.end)
            continue
        merged.append(table)
    return merged


def _tag(element: ET.Element) -> str:
    return element.tag.rsplit("}", 1)[-1]


def _el_text(element: Optional[ET.Element]) -> str:
    if element is None:
        return ""
    return " ".join(" ".join(element.itertext()).split())


def parse_jats(xml_text: str, document_id: str) -> ParsedDocument:
    """Liest JATS/PMC-XML: Abschnitte aus ``sec``, Tabellen aus ``table-wrap``.

    Kaputtes XML ist ein Befund, kein Absturz: dann bleibt die Tabelle leer
    und der Aufrufer sieht am fehlenden Objekt, dass der Pfad nicht trug.
    """
    tables: List[Table] = []
    sections: List[Section] = []
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return ParsedDocument(document_id=document_id, text="", parser_source="jats")

    for counter, wrap in enumerate(root.iter(), start=1):
        if _tag(wrap) != "table-wrap":
            continue
        label = _el_text(next((e for e in wrap.iter() if _tag(e) == "label"), None))
        caption = _el_text(next((e for e in wrap.iter() if _tag(e) == "caption"), None))
        table_el = next((e for e in wrap.iter() if _tag(e) == "table"), None)
        if table_el is None:
            continue
        header_rows: List[List[str]] = []
        rows: List[List[TableCell]] = []
        for row_index, tr in enumerate(e for e in table_el.iter() if _tag(e) == "tr"):
            cells: List[str] = []
            is_header = True
            for td in (e for e in tr if _tag(e) in ("td", "th")):
                cells.append(_el_text(td))
                if _tag(td) == "td" and is_numeric_cell(_el_text(td)):
                    is_header = False
            if is_header and not rows:
                header_rows.append(cells)
                continue
            rows.append(
                [
                    TableCell(
                        text=text,
                        row=len(rows),
                        col=col,
                        row_group=cells[0] if cells else "",
                        colspan=int(
                            (list(e for e in tr if _tag(e) in ("td", "th"))[col].get("colspan") or 1)
                        ) if col < len(cells) else 1,
                        rowspan=int(
                            (list(e for e in tr if _tag(e) in ("td", "th"))[col].get("rowspan") or 1)
                        ) if col < len(cells) else 1,
                    )
                    for col, text in enumerate(cells)
                ]
            )
        if not rows:
            continue
        columns = max(len(row) for row in rows)
        header = [_join_header(header_rows, col) for col in range(columns)]
        footnotes: List[Footnote] = []
        for note_index, foot in enumerate(
            (e for e in wrap.iter() if _tag(e) == "table-wrap-foot"), start=1
        ):
            text = _el_text(foot)
            if text:
                footnotes.append(
                    Footnote(
                        footnote_id=f"{document_id}_table_{counter:02d}_footnote_{note_index:02d}",
                        marker="",
                        text=text,
                        start=-1,
                        end=-1,
                    )
                )
        tables.append(
            Table(
                table_id=f"{document_id}_table_{counter:02d}",
                label=label,
                caption=caption,
                header=header,
                header_rows=header_rows,
                rows=rows,
                footnotes=footnotes,
                parser_source="jats",
                caption_id=f"{document_id}_table_{counter:02d}_caption",
            )
        )

    for counter, sec in enumerate(
        (e for e in root.iter() if _tag(e) == "sec"), start=1
    ):
        title = _el_text(next((e for e in sec if _tag(e) == "title"), None))
        body = " ".join(
            _el_text(p) for p in sec.iter() if _tag(p) == "p"
        )
        if body.strip():
            sections.append(
                Section(
                    section_id=f"{document_id}_section_{counter:03d}",
                    heading=title,
                    start=-1,
                    end=-1,
                    text=body,
                )
            )

    return ParsedDocument(
        document_id=document_id, text=xml_text, sections=sections, tables=tables,
        parser_source="jats",
    )


def parse_document(text: str, document_id: str, parser_source: str = "markdown") -> ParsedDocument:
    if parser_source == "jats":
        return parse_jats(text, document_id)
    return parse_markdown(text, document_id)


def parse_file(path: Path | str, document_id: str = "") -> ParsedDocument:
    source = Path(path)
    text = source.read_text(encoding="utf-8", errors="replace")
    parser = "jats" if source.suffix.lower() in (".xml", ".nxml") else "markdown"
    return parse_document(text, document_id or source.stem, parser_source=parser)
