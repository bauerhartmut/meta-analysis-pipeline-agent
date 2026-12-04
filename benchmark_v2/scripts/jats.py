"""JATS-XML-Parser fuer PMC-Volltexte.

Die Tabellen werden als Zellraster mit rowspan/colspan rekonstruiert. Das ist
bewusst konservativ: Zelltexte bleiben Text, es wird keine Spaltenbedeutung
geraten. Fuer den Goldabgleich zaehlen nur Zahlen, die in derselben
Tabellenzeile gedruckt stehen.
"""

from __future__ import annotations

import re
from typing import Any

from lxml import etree

from common import norm_label, number_tokens


def localname(tag: Any) -> str:
    if not isinstance(tag, str):
        return ""
    if "}" in tag:
        return tag.rsplit("}", 1)[1]
    return tag


def text_of(el: Any) -> str:
    return re.sub(r"\s+", " ", "".join(el.itertext())).strip()


def parse_jats(data: bytes) -> dict[str, Any]:
    parser = etree.XMLParser(recover=True, resolve_entities=False, no_network=True, huge_tree=True)
    root = etree.fromstring(data, parser=parser)
    if root is None:
        raise ValueError("JATS-XML nicht parsebar")

    def first_text(name: str) -> str:
        for el in root.iter():
            if localname(el.tag) == name:
                value = text_of(el)
                if value:
                    return value
        return ""

    title = ""
    for el in root.iter():
        if localname(el.tag) == "article-title":
            title = text_of(el)
            if title:
                break

    year = ""
    for el in root.iter():
        if localname(el.tag) == "pub-date":
            for child in el.iter():
                if localname(child.tag) == "year" and text_of(child):
                    year = text_of(child)
                    break
            if year:
                break

    supplements: list[dict[str, str]] = []
    for el in root.iter():
        if localname(el.tag) != "supplementary-material":
            continue
        href = el.get("{http://www.w3.org/1999/xlink}href") or ""
        label = ""
        caption = ""
        for child in el.iter():
            name = localname(child.tag)
            if name == "label" and not label:
                label = text_of(child)
            elif name == "caption" and not caption:
                caption = text_of(child)
        supplements.append({"label": label, "caption": caption, "href": href})

    n_figures = 0
    for el in root.iter():
        if localname(el.tag) == "fig":
            n_figures += 1

    doi = ""
    for el in root.iter():
        if localname(el.tag) == "article-id" and el.get("pub-id-type") == "doi":
            doi = text_of(el)
            break

    pmid = ""
    for el in root.iter():
        if localname(el.tag) == "article-id" and el.get("pub-id-type") == "pmid":
            pmid = text_of(el)
            break

    license_text = ""
    license_href = ""
    license_type = ""
    for el in root.iter():
        if localname(el.tag) != "license":
            continue
        license_text = text_of(el)
        license_href = el.get("{http://www.w3.org/1999/xlink}href") or ""
        license_type = el.get("license-type") or ""
        break

    section_titles: list[str] = []
    for sec in root.iter():
        if localname(sec.tag) != "sec":
            continue
        for child in sec:
            if localname(child.tag) == "title":
                value = text_of(child)
                if value and value not in section_titles:
                    section_titles.append(value)

    paragraphs: list[str] = []
    for el in root.iter():
        if localname(el.tag) == "body":
            for p in el.iter():
                if localname(p.tag) == "p":
                    value = text_of(p)
                    if len(value) >= 2:
                        paragraphs.append(value)
            break

    tables: list[dict[str, Any]] = []
    for tw in root.iter():
        if localname(tw.tag) != "table-wrap":
            continue
        table = None
        for el in tw.iter():
            if localname(el.tag) == "table":
                table = el
                break
        if table is None:
            continue
        label = ""
        caption = ""
        for el in tw.iter():
            name = localname(el.tag)
            if name == "label" and not label:
                label = text_of(el)
            elif name == "caption" and not caption:
                caption = text_of(el)
        rows = build_grid(table)
        if not rows:
            continue
        tables.append(
            {
                "index": len(tables),
                "label": label,
                "caption": caption,
                "rows": rows,
                "text": " ".join([label, caption] + [c for row in rows for c in row["cells"]]),
            }
        )

    return {
        "title": title,
        "year": year,
        "supplements": supplements,
        "n_figures": n_figures,
        "section_titles": section_titles,
        "doi": doi,
        "pmid": pmid,
        "journal": first_text("journal-title"),
        "license_text": license_text,
        "license_href": license_href,
        "license_type": license_type,
        "paragraphs": paragraphs,
        "tables": tables,
    }


def build_grid(table: Any) -> list[dict[str, Any]]:
    """Rekonstruiert Zeilen mit Zellen; rowspan/colspan werden respektiert."""
    trs = [el for el in table.iter() if localname(el.tag) == "tr"]
    occupied: dict[tuple[int, int], str] = {}
    rows: list[dict[str, Any]] = []
    for r, tr in enumerate(trs):
        row_cells: list[dict[str, Any]] = []
        col = 0
        for cell in tr:
            if localname(cell.tag) not in ("td", "th"):
                continue
            while (r, col) in occupied:
                col += 1
            text = text_of(cell)
            try:
                rowspan = max(1, min(50, int(cell.get("rowspan") or 1)))
            except ValueError:
                rowspan = 1
            try:
                colspan = max(1, min(50, int(cell.get("colspan") or 1)))
            except ValueError:
                colspan = 1
            for dr in range(rowspan):
                for dc in range(colspan):
                    occupied[(r + dr, col + dc)] = text
            row_cells.append({"col": col, "text": text, "rowspan": rowspan, "colspan": colspan})
            col += colspan
        cells = [c["text"] for c in row_cells]
        cell_tokens = [number_tokens(value) for value in cells]
        tokens: list[tuple[str, str]] = [tok for group in cell_tokens for tok in group]
        rows.append(
            {
                "row": r,
                "cells": cells,
                "cell_tokens": cell_tokens,
                "cols": [c["col"] for c in row_cells],
                "colspans": [c["colspan"] for c in row_cells],
                "tokens": tokens,
                "text": " | ".join(cells),
            }
        )
    return rows


def classify_license(jats: dict[str, Any]) -> str:
    haystack = " ".join(
        [jats.get("license_text", ""), jats.get("license_href", ""), jats.get("license_type", "")]
    ).lower()
    if "creativecommons.org" in haystack or re.search(r"\bcc[ -]?by\b", haystack):
        return "cc"
    if "text mining" in haystack or "textmining" in haystack:
        return "pmc_text_mining"
    return "unknown"


def table_label(jats: dict[str, Any], index: int) -> str:
    tables = jats.get("tables", [])
    if 0 <= index < len(tables):
        return tables[index].get("label", "")
    return ""


def arm_labels_in_table(table: dict[str, Any], labels: list[str]) -> list[bool]:
    table_text = norm_label(table.get("text", ""))
    return [bool(norm_label(label)) and norm_label(label) in table_text for label in labels]
