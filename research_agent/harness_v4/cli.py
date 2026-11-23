"""Kommandozeile fuer Harness v4 (Phase 1).

    python -m research_agent.harness_v4.cli inspect --document <pfad> --id PMC123

Schreibt das Dokumentmodell als JSON und zeigt die Strukturpruefung. Kein
Modellaufruf, kein Goldzugriff.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from .document import build_document


def cmd_inspect(args: argparse.Namespace) -> int:
    path = Path(args.document)
    if not path.exists():
        print(f"Dokument fehlt: {path}", file=sys.stderr)
        return 2
    text = path.read_text(encoding="utf-8", errors="replace")
    document = build_document(
        text,
        args.id or path.stem,
        parser_source=args.parser,
        path=str(path),
        title=path.stem,
    )
    report = {"structure": document.structure_report(), "verify": document.verify()}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if args.out:
        out_dir = Path(args.out)
        out_dir.mkdir(parents=True, exist_ok=True)
        target = out_dir / f"{document.document_id.replace(':', '_')}.json"
        target.write_text(
            json.dumps(document.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(f"geschrieben: {target}")
    return 0 if report["verify"]["ok"] else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Harness v4 (Struktur und Provenienz)")
    sub = parser.add_subparsers(dest="command", required=True)
    inspect = sub.add_parser("inspect", help="Dokumentmodell bauen und pruefen")
    inspect.add_argument("--document", required=True)
    inspect.add_argument("--id", default="")
    inspect.add_argument("--parser", choices=("markdown", "jats"), default="markdown")
    inspect.add_argument("--out", default=None)
    inspect.set_defaults(func=cmd_inspect)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
