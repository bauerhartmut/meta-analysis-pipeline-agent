"""Idempotente Verarbeitung, Checkpointing, Wiederaufnahme (Auftrag §19).

Ein Lauf schreibt je Record genau eine Zeile in ein Journal. Ein Neustart
liest das Journal und ueberspringt, was fertig ist. Zwei Regeln:

* **Konfigurationsbindung.** Das Journal traegt einen Fingerabdruck der
  Konfiguration (Version, Regelwerk, Modell, Promptversion). Aendert er sich,
  wird der Lauf nicht stillschweigend fortgesetzt — ``CheckpointMismatch``.
  Sonst mischten sich Ergebnisse zweier Fassungen in einer Datei.
* **Kein stilles Ueberschreiben.** Ein bereits geschriebener Record wird nur
  mit ausdruecklichem ``overwrite=True`` neu verarbeitet; sonst bleibt die
  erste Zeile gueltig und der zweite Lauf meldet ``skipped``.
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Sequence, Tuple


class CheckpointMismatch(RuntimeError):
    """Das Journal gehoert zu einer anderen Konfiguration."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def fingerprint(payload: Dict[str, Any]) -> str:
    text = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


@dataclass
class Checkpoint:
    path: Path
    config: Dict[str, Any]
    overwrite: bool = False

    def __post_init__(self) -> None:
        self.path = Path(self.path)
        self.fingerprint = fingerprint(self.config)
        self._done: Dict[str, Dict[str, Any]] = {}
        self._load()

    def _load(self) -> None:
        if not self.path.exists():
            return
        for line in self.path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if row.get("kind") == "header":
                if row.get("fingerprint") != self.fingerprint:
                    raise CheckpointMismatch(
                        f"{self.path}: Fingerabdruck {row.get('fingerprint')} != "
                        f"{self.fingerprint} — anderer Stand, kein stilles Fortsetzen"
                    )
                continue
            record_id = str(row.get("record_id") or "")
            if record_id:
                self._done[record_id] = row

    def ensure_header(self) -> None:
        if self.path.exists() and self.path.stat().st_size > 0:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps({
                "kind": "header",
                "created": _now(),
                "fingerprint": self.fingerprint,
                "config": self.config,
            }, ensure_ascii=False) + "\n")

    def is_done(self, record_id: str) -> bool:
        return record_id in self._done and not self.overwrite

    def done_ids(self) -> List[str]:
        return sorted(self._done)

    def record(self, record_id: str, result: Dict[str, Any]) -> None:
        """Ergebnis anhaengen; ohne ``overwrite`` bleibt die erste Zeile."""
        if self.is_done(record_id):
            return
        self.ensure_header()
        payload = {
            "kind": "result",
            "record_id": record_id,
            "written": _now(),
            "status": result.get("state", ""),
            "cells": len(result.get("cells") or []),
            "result_hash": hashlib.sha256(
                json.dumps(result, sort_keys=True, ensure_ascii=False).encode("utf-8")
            ).hexdigest()[:16],
        }
        with self.path.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(payload, ensure_ascii=False) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        self._done[record_id] = payload

    def pending(self, records: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
        return [r for r in records if not self.is_done(str(r.get("record_id") or ""))]

    def stats(self) -> Dict[str, Any]:
        return {
            "journal": str(self.path),
            "fingerprint": self.fingerprint,
            "done": len(self._done),
            "overwrite": self.overwrite,
        }


def write_results(results: Sequence[Dict[str, Any]], out_dir: Path | str) -> Tuple[Path, Path]:
    """Schreibt ``results.jsonl`` und ``summary.json`` ohne Ueberschreiben.

    Existiert die Datei bereits, entsteht ein Zeitstempel-Suffix; ein Lauf
    ueberschreibt nie die Ergebnisse eines anderen.
    """
    directory = Path(out_dir)
    directory.mkdir(parents=True, exist_ok=True)
    stem = "results"
    target = directory / f"{stem}.jsonl"
    if target.exists():
        target = directory / f"{stem}-{datetime.now():%Y%m%d-%H%M%S}.jsonl"
    with target.open("w", encoding="utf-8", newline="\n") as handle:
        for result in results:
            handle.write(json.dumps(result, ensure_ascii=False) + "\n")
    summary = {
        "written": _now(),
        "results": str(target),
        "records": len(results),
        "records_with_cells": sum(1 for r in results if r.get("cells")),
    }
    summary_path = directory / "summary.json"
    if summary_path.exists():
        summary_path = directory / f"summary-{datetime.now():%Y%m%d-%H%M%S}.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return target, summary_path
