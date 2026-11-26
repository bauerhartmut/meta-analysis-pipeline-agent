"""Tests fuer --session-tag (V2.2-K): fester Tag statt Zufall je Lauf.

Ohne Flag bleibt der Tag zufaellig, damit sich das Verhalten nicht aendert.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

BENCH = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BENCH))

from extended_benchmark import run_extended_extraction as runner  # noqa: E402

RECORD = {
    "record_id": "yun2024:1",
    "document": {"split": "test", "path": ""},
    "context": {"intervention": "A", "comparator": "B", "outcome": "C", "outcome_type": "binary"},
    "gold": {"cells": []},
    "timepoint": {"target": "week 24"},
}


def _lauf(tmp_path: Path, monkeypatch, extra: list[str], run_id: str) -> str:
    datei = tmp_path / "rec.jsonl"
    datei.write_text(json.dumps(RECORD) + "\n", encoding="utf-8")

    def fake_call(model, prompt, key, base, attempts=4, **kwargs):
        return {"http_status": 200, "content": '{"cells": []}', "finish_reason": "stop",
                "completion_tokens": 1, "elapsed_s": 1.0, "error": "",
                "reasoning_chars": 0, "reasoning_tokens": None}

    monkeypatch.setattr(runner, "call", fake_call)
    monkeypatch.setattr(runner, "HERE", tmp_path)
    monkeypatch.setattr(
        runner, "get_config",
        lambda: type("Cfg", (), {"tudagpt_api_key": "test", "tudagpt_api_base": "http://x"})(),
    )
    monkeypatch.setattr(
        sys, "argv",
        ["runner", "--records", str(datei), "--split", "test", "--models", "glm",
         "--run-id", run_id, "--target-fallback", *extra],
    )
    assert runner.main() == 0
    return runner.SESSION_TAG


def test_fester_tag_wird_gesetzt(tmp_path: Path, monkeypatch) -> None:
    assert _lauf(tmp_path, monkeypatch, ["--cache-buster", "--session-tag", "v22k20261126"], "t1") == (
        "v22k20261126"
    )


def test_ohne_tag_weiter_zufaellig(tmp_path: Path, monkeypatch) -> None:
    tag = _lauf(tmp_path, monkeypatch, ["--cache-buster"], "t2")
    assert re.fullmatch(r"[0-9a-f]{12}", tag)
