"""Tests fuer das opt-in --abbruch-nach-fehler (V2.2-J, Phase 1).

Ohne Flag laeuft alles durch; mit Flag endet der Lauf nach N aufeinanderfolgenden
Verbindungsfehlern ohne weitere Aufrufe und mit Exit 3.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

BENCH = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BENCH))

from extended_benchmark import run_extended_extraction as runner  # noqa: E402


def _record(n: int) -> dict:
    return {
        "record_id": f"yun2024:{n}",
        "document": {"split": "test", "path": ""},
        "context": {"intervention": "A", "comparator": "B", "outcome": "C", "outcome_type": "binary"},
        "gold": {"cells": []},
        "timepoint": {"target": "week 24"},
    }


def _lauf(tmp_path: Path, monkeypatch, extra: list[str], run_id: str) -> tuple[int, int]:
    datei = tmp_path / "rec.jsonl"
    datei.write_text("\n".join(json.dumps(_record(n)) for n in range(1, 7)) + "\n", encoding="utf-8")
    calls: list[str] = []

    def fake_call(model, prompt, key, base, attempts=4, **kwargs):
        calls.append(prompt)
        return {
            "http_status": 0, "content": "", "finish_reason": "", "completion_tokens": None,
            "elapsed_s": 0.0, "error": "URLError: test", "reasoning_chars": 0,
            "reasoning_tokens": None,
        }

    monkeypatch.setattr(runner, "call", fake_call)
    monkeypatch.setattr(runner, "HERE", tmp_path)
    monkeypatch.setattr(
        runner, "get_config",
        lambda: type("Cfg", (), {"tudagpt_api_key": "test", "tudagpt_api_base": "http://x"})(),
    )
    ids = ",".join(f"yun2024:{n}" for n in range(1, 7))
    monkeypatch.setattr(
        sys, "argv",
        ["runner", "--records", str(datei), "--split", "test", "--ids", ids,
         "--models", "glm", "--run-id", run_id, "--target-fallback", "--workers", "1", *extra],
    )
    code = runner.main()
    pfad = tmp_path / "runs" / run_id / "predictions.jsonl"
    zeilen = [l for l in pfad.read_text(encoding="utf-8").splitlines() if l.strip()] if pfad.exists() else []
    return code, len(zeilen)


def test_ohne_flag_kein_abbruch(tmp_path: Path, monkeypatch) -> None:
    code, zeilen = _lauf(tmp_path, monkeypatch, [], "j3a")
    assert code == 0
    assert zeilen == 6


def test_abbruch_nach_drei_fehlern(tmp_path: Path, monkeypatch) -> None:
    code, zeilen = _lauf(tmp_path, monkeypatch, ["--abbruch-nach-fehler", "3"], "j3b")
    assert code == 3
    assert zeilen == 3
