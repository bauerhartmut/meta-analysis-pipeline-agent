"""Tests fuer das opt-in --speichere-reasoning-Flag (V2.2-J, Diff 0b).

Ohne Flag: Payload byte-identisch, kein reasoning_text in Antwort oder Zeile.
Mit Flag: genau ein Zusatzfeld in der Zeile, Payload unveraendert.
"""

from __future__ import annotations

import io
import json
import sys
from pathlib import Path

BENCH = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BENCH))

from extended_benchmark import run_extended_extraction as runner  # noqa: E402

MODELL = {"id": "gwdg/glm-5.3", "max_tokens": 32000}
DENKTEXT = "Ich pruefe die Tabelle und finde keine Gruppengroesse."
RECORD = {
    "record_id": "yun2024:1",
    "document": {"split": "test", "path": ""},
    "context": {"intervention": "A", "comparator": "B", "outcome": "C", "outcome_type": "binary"},
    "gold": {"cells": []},
    "timepoint": {"target": "week 24"},
}


class _Antwort:
    status = 200
    headers: dict = {}

    def __init__(self, body: bytes) -> None:
        self._body = body

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> "_Antwort":
        return self

    def __exit__(self, *args) -> None:
        return None


def _fake_urlopen(gesehen: list[dict]):
    body = {
        "choices": [
            {
                "message": {"content": '{"cells": []}', "reasoning_content": DENKTEXT},
                "finish_reason": "stop",
            }
        ],
        "usage": {"completion_tokens": 100, "reasoning_tokens": 12},
    }

    def urlopen(request, timeout=None):
        gesehen.append(json.loads(request.data.decode("utf-8")))
        return _Antwort(json.dumps(body).encode("utf-8"))

    return urlopen


def test_ohne_flag_kein_feld_und_payload_identisch(monkeypatch) -> None:
    monkeypatch.setattr(runner.token_zaehler, "zaehle", lambda *a, **k: None)
    gesehen: list[dict] = []
    monkeypatch.setattr(runner.urllib.request, "urlopen", _fake_urlopen(gesehen))
    ohne = runner._call_once(MODELL, "Prompt", "key", "http://x")
    mit = runner._call_once(MODELL, "Prompt", "key", "http://x", speichere_reasoning=True)
    assert "reasoning_text" not in ohne
    assert mit["reasoning_text"] == DENKTEXT
    assert ohne["reasoning_chars"] == len(DENKTEXT)
    # Der Request ist in beiden Faellen byte-identisch.
    assert json.dumps(gesehen[0], sort_keys=True) == json.dumps(gesehen[1], sort_keys=True)
    assert "speichere_reasoning" not in json.dumps(gesehen[1])


def _auftrag(tmp_path: Path, monkeypatch, extra: list[str], run_id: str) -> dict:
    datei = tmp_path / "rec.jsonl"
    datei.write_text(json.dumps(RECORD) + "\n", encoding="utf-8")

    def fake_call(model, prompt, key, base, attempts=4, **kwargs):
        antwort = {
            "http_status": 200, "content": '{"cells": []}', "finish_reason": "stop",
            "completion_tokens": 100, "elapsed_s": 1.0, "error": "",
            "reasoning_chars": len(DENKTEXT), "reasoning_tokens": 12,
        }
        if kwargs.get("speichere_reasoning"):
            antwort["reasoning_text"] = DENKTEXT
        return antwort

    monkeypatch.setattr(runner, "call", fake_call)
    monkeypatch.setattr(runner, "HERE", tmp_path)
    monkeypatch.setattr(
        runner, "get_config",
        lambda: type("Cfg", (), {"tudagpt_api_key": "test", "tudagpt_api_base": "http://x"})(),
    )
    monkeypatch.setattr(
        sys, "argv",
        ["runner", "--records", str(datei), "--split", "test", "--ids", "yun2024:1",
         "--models", "glm", "--run-id", run_id, "--target-fallback",
         "--wiederaufnahme-versuche", "0", *extra],
    )
    assert runner.main() == 0
    pfad = tmp_path / "runs" / run_id / "predictions.jsonl"
    return json.loads(pfad.read_text(encoding="utf-8").splitlines()[0])


def test_zeile_traegt_feld_nur_mit_flag(tmp_path: Path, monkeypatch) -> None:
    ohne = _auftrag(tmp_path, monkeypatch, [], "j1a")
    mit = _auftrag(tmp_path, monkeypatch, ["--speichere-reasoning"], "j1b")
    assert "reasoning_text" not in ohne
    assert mit["reasoning_text"] == DENKTEXT
    assert ohne["content_chars"] == mit["content_chars"] == len('{"cells": []}')
