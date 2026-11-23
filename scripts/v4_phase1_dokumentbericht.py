"""Phase 1: Dokumentmodell ueber den ganzen Korpus pruefen.

Baut jedes Dokument aus `yun699_volltext_v2.jsonl`, prueft Source-IDs und
Woertlichkeit und schreibt einen Bericht. Kein Modellaufruf, kein Goldzugriff.

    .venv/bin/python scripts/v4_phase1_dokumentbericht.py
"""

from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from research_agent.harness_v4.document import build_document  # noqa: E402

RECORDS = REPO / "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl"
OUT_DIR = REPO / "data" / "harness_v4" / "phase1"


def main() -> int:
    records = [
        json.loads(line)
        for line in RECORDS.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    documents = {}
    for record in records:
        document = record["document"]
        documents.setdefault(document["id"], document["path"])

    rows = []
    totals = {
        "documents": 0, "ok": 0, "problems": 0, "tables": 0, "cells": 0,
        "multi_level_headers": 0, "continued_tables": 0, "footnotes": 0,
        "cells_without_header": 0,
    }
    for document_id, relative in sorted(documents.items()):
        path = REPO / relative
        if not path.exists():
            rows.append({"document_id": document_id, "status": "fehlt"})
            totals["problems"] += 1
            continue
        model = build_document(
            path.read_text(encoding="utf-8", errors="replace"),
            document_id,
            path=relative,
        )
        report = model.verify()
        structure = model.structure_report()
        cells = [cell for table in model.tables for cell in table.cells()]
        without_header = sum(
            1 for cell in cells if cell.col > 0 and not cell.header_path
        )
        totals["documents"] += 1
        totals["ok"] += int(report["ok"])
        totals["problems"] += int(not report["ok"])
        totals["tables"] += structure["tables"]
        totals["cells"] += structure["cells"]
        totals["multi_level_headers"] += structure["multi_level_headers"]
        totals["continued_tables"] += structure["continued_tables"]
        totals["footnotes"] += structure["footnotes"]
        totals["cells_without_header"] += without_header
        rows.append({
            "document_id": document_id,
            "status": "ok" if report["ok"] else "problem",
            "tables": structure["tables"],
            "cells": structure["cells"],
            "multi_level_headers": structure["multi_level_headers"],
            "continued_tables": structure["continued_tables"],
            "footnotes": structure["footnotes"],
            "cells_without_header": without_header,
            "problems": report["problems"],
        })

    payload = {
        "generated": datetime.now().isoformat(timespec="seconds"),
        "schema_version": "v4-models/1",
        "parser_version": "v4-document/1:markdown",
        "totals": totals,
        "documents": rows,
        "note": (
            "Zellen ohne Kopfpfad sind Spalten vor der ersten belegten "
            "Kopfzelle; sie werden nicht erfunden."
        ),
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "dokumentmodell.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(totals, ensure_ascii=False, indent=2))
    print(f"geschrieben: {OUT_DIR / 'dokumentmodell.json'}")
    return 0 if totals["problems"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
