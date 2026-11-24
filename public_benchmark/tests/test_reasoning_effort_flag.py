"""Tests fuer das opt-in --reasoning-effort-Flag (V2.2-C).

Ohne Flag: Payload byte-identisch zu bisher (kein reasoning_effort-Feld),
Prompt unveraendert. Mit Flag: genau ein Zusatzfeld, Prompt unveraendert.
"""

from __future__ import annotations

import json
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
MODELL = {"id": "gwdg/glm-5.3", "max_tokens": 32000}


def _erwarteter_payload() -> dict:
    return {
        "model": "gwdg/glm-5.3",
        "messages": [
            {"role": "system", "content": runner.SYSTEM},
            {"role": "user", "content": "Prompt"},
        ],
        "temperature": 0.0,
        "max_tokens": 32000,
    }


def test_payload_ohne_flag_ist_byte_identisch() -> None:
    payload = runner.baue_payload(MODELL, "Prompt")
    assert "reasoning_effort" not in payload
    assert json.dumps(payload, sort_keys=True) == json.dumps(_erwarteter_payload(), sort_keys=True)


def test_payload_mit_flag_traegt_genau_ein_zusatzfeld() -> None:
    payload = runner.baue_payload(MODELL, "Prompt", "low")
    assert payload["reasoning_effort"] == "low"
    rest = {k: v for k, v in payload.items() if k != "reasoning_effort"}
    assert json.dumps(rest, sort_keys=True) == json.dumps(_erwarteter_payload(), sort_keys=True)


def test_alle_modi_zulaessig() -> None:
    for modus in ("low", "medium", "high"):
        assert runner.baue_payload(MODELL, "Prompt", modus)["reasoning_effort"] == modus


def _auftrag(tmp_path: Path, monkeypatch, extra: list[str], run_id: str) -> tuple[str, dict]:
    datei = tmp_path / "rec.jsonl"
    datei.write_text(json.dumps(RECORD) + "\n", encoding="utf-8")
    gesehen: list[dict] = []

    def fake_call(model, prompt, key, base, attempts=4, **kwargs):
        gesehen.append({"payload": runner.baue_payload(model, prompt, kwargs.get("reasoning_effort")),
                        "prompt": prompt})
        return {
            "http_status": 200, "content": '{"cells": []}', "finish_reason": "stop",
            "completion_tokens": 100, "elapsed_s": 1.0, "error": "",
            "reasoning_chars": 50, "reasoning_tokens": 12,
        }

    monkeypatch.setattr(runner, "call", fake_call)
    monkeypatch.setattr(runner, "HERE", tmp_path)
    monkeypatch.setattr(
        runner, "get_config", lambda: type("Cfg", (), {"tudagpt_api_key": "test", "tudagpt_api_base": "http://x"})()
    )
    monkeypatch.setattr(
        sys, "argv",
        ["runner", "--records", str(datei), "--split", "test", "--ids", "yun2024:1",
         "--models", "glm", "--run-id", run_id, "--target-fallback",
         "--wiederaufnahme-versuche", "0", *extra],
    )
    assert runner.main() == 0
    zeile = json.loads((tmp_path / "runs" / run_id / "predictions.jsonl").read_text(encoding="utf-8").splitlines()[0])
    return gesehen[0]["prompt"], zeile


def test_lauf_ohne_flag_prompt_identisch_und_zeile_ohne_effort(tmp_path: Path, monkeypatch) -> None:
    prompt_ohne, zeile = _auftrag(tmp_path, monkeypatch, [], "t9a")
    # Protokolliert, aber nicht gesetzt: der Request-Payload traegt kein Feld
    # (siehe Payload-Tests oben), hier steht nur der Log-Eintrag auf None.
    assert zeile["gateway_params"]["reasoning_effort"] is None
    assert zeile["reasoning_tokens"] == 12
    assert zeile["reasoning_chars"] == 50
    assert zeile["prompt_version"] == "v6_target_fallback"
    prompt_mit, zeile_mit = _auftrag(tmp_path, monkeypatch, ["--reasoning-effort", "low"], "t9b")
    assert prompt_mit == prompt_ohne
    assert zeile_mit["gateway_params"]["reasoning_effort"] == "low"
    assert zeile_mit["prompt_version"] == "v6_target_fallback"
