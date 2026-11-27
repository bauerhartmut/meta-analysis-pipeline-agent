#!/usr/bin/env python3
"""Vergleicht Roh-XML, Harness-Dokumenttext und Harness-Tabellenparser.

Drei Stufen, gleiche Quelle:

1. **Roh-XML** — ``table-wrap``-Blöcke und Goldwerte im Originaltext.
2. **Harness-Dokumenttext** — ``coverage.manager._xml_to_text``, also der Text,
   der in den Prompt ``v2_timepoint`` geht (Tabellen als Pipe-Zeilen).
3. **Harness-Tabellenparser** — ``harness_v3.parsing.parse_jats``: Tabellen,
   Köpfe, Zellen.

Ausgabe: ``parser_diff.json``. Kein Modellaufruf.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
REPO = BENCH.parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(HERE))

from research_agent.coverage.manager import _xml_to_text  # noqa: E402
from research_agent.harness_v3.parsing import parse_jats  # noqa: E402
from suche_kandidaten import value_variants  # noqa: E402

TESTSET = HERE / "testset_ctgov_5.jsonl"
OUT = HERE / "parser_diff.json"
PROMPT_LIMIT = 45000


def main() -> int:
    records = [
        json.loads(line)
        for line in TESTSET.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    out: dict[str, Any] = {"records": {}, "gesamt": {}}
    summen = {
        "tabellen_wrap": 0, "tabellen_wrap_mit_table": 0, "tabellen_parser": 0, "pipe_zeilen": 0,
        "goldzellen": 0, "gold_im_roh_xml": 0, "gold_im_harness_text": 0,
        "gold_im_prompt_fenster": 0, "gold_in_parser_zelle": 0,
        "tabellen_ohne_kopf": 0,
    }
    for record in records:
        nct = record["record_id"]
        xml_text = (REPO / record["document"]["xml_path"]).read_text(encoding="utf-8", errors="replace")
        text = (REPO / record["document"]["path"]).read_text(encoding="utf-8", errors="replace")
        parsed = parse_jats(xml_text, record["document"]["id"])
        pipe = [line for line in text.splitlines() if line.strip().startswith("|")]
        zelltexte = [
            cell.text.strip()
            for table in parsed.tables for row in table.rows for cell in row
            if cell.text.strip()
        ]
        fenster = text[:PROMPT_LIMIT]
        gold = []
        for cell in record["gold"]["cells"]:
            variants = value_variants(float(cell["value"]))
            gold.append({
                "field": cell["field"],
                "value": cell["value"],
                "im_roh_xml": any(v in xml_text for v in variants),
                "im_harness_text": any(v in text for v in variants),
                "im_prompt_fenster": any(v in fenster for v in variants),
                "in_parser_zelle": any(any(v == z.strip() or v in z for z in zelltexte) for v in variants),
            })
        wraps = re.findall(r"<table-wrap\b[\s\S]*?</table-wrap>", xml_text)
        eintrag = {
            "pmcid": record["document"]["id"],
            "outcome_typ": record["context"]["outcome_type"],
            "text_chars": len(text),
            "abgeschnitten": len(text) > PROMPT_LIMIT,
            "tabellen_wrap": len(wraps),
            "tabellen_wrap_mit_table": sum(1 for w in wraps if re.search(r"<table[ >]", w)),
            "tabellen_parser": len(parsed.tables),
            "tabellen_ohne_kopf": sum(1 for t in parsed.tables if not any(t.header)),
            "pipe_zeilen": len(pipe),
            "goldzellen": len(gold),
            "gold_im_roh_xml": sum(1 for g in gold if g["im_roh_xml"]),
            "gold_im_harness_text": sum(1 for g in gold if g["im_harness_text"]),
            "gold_im_prompt_fenster": sum(1 for g in gold if g["im_prompt_fenster"]),
            "gold_in_parser_zelle": sum(1 for g in gold if g["in_parser_zelle"]),
            "gold": gold,
        }
        out["records"][nct] = eintrag
        for key in summen:
            if key in eintrag:
                summen[key] += eintrag[key]
    out["gesamt"] = summen
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summen, ensure_ascii=False))
    for nct, eintrag in out["records"].items():
        print(
            f"{nct} {eintrag['pmcid']}: table-wrap {eintrag['tabellen_wrap']} "
            f"(mit <table> {eintrag['tabellen_wrap_mit_table']}) -> "
            f"Parser {eintrag['tabellen_parser']} (ohne Kopf {eintrag['tabellen_ohne_kopf']}), "
            f"Gold roh {eintrag['gold_im_roh_xml']}/{eintrag['goldzellen']}, "
            f"Text {eintrag['gold_im_harness_text']}, Fenster {eintrag['gold_im_prompt_fenster']}, "
            f"Parserzelle {eintrag['gold_in_parser_zelle']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
