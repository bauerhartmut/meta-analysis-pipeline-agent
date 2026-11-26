"""Tests fuer das opt-in --n-explizit-Flag (V2.2-J, Diff 0c).

Ohne Flag: Prompt byte-identisch zu bisher, Versionslabel unveraendert.
Mit Flag: genau der N_EXPLICIT-Satz am Prompt-Ende, eigenes Versionslabel.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

BENCH = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BENCH))

from extended_benchmark import run_extended_extraction as runner  # noqa: E402
from extended_benchmark import versions  # noqa: E402

SATZ = (
    "If the paper states the number of participants per arm (e.g. 'n = 44', "
    "'N=15', '30 CPA and 15 placebo', a table header), report it as group_size "
    "for that arm. Use the number allocated or enrolled per arm, not a smaller "
    "number analysed for one outcome. Do not derive or estimate a group size "
    "that the paper does not state."
)
RECORD = {
    "record_id": "yun2024:1",
    "document": {"split": "test", "path": ""},
    "context": {"intervention": "A", "comparator": "B", "outcome": "C", "outcome_type": "binary"},
    "gold": {"cells": []},
    "timepoint": {"target": "week 24"},
}


def test_satz_ist_woertlich_der_auftragstext() -> None:
    assert runner.N_EXPLIZIT_SATZ == SATZ


def test_prompt_ohne_flag_unveraendert() -> None:
    ohne = runner.build_prompt(RECORD, "Text", limit=1000)
    assert ohne == runner.build_prompt(RECORD, "Text", limit=1000, n_explizit=False)
    assert "report it as group_size for that arm" not in ohne
    assert ohne.endswith("Do not add commentary, markdown or code fences.")


def test_prompt_mit_flag_haengt_genau_den_satz_an() -> None:
    ohne = runner.build_prompt(RECORD, "Text", limit=1000)
    mit = runner.build_prompt(RECORD, "Text", limit=1000, n_explizit=True)
    assert mit == ohne + " " + SATZ
    assert mit.endswith(SATZ)
    assert mit.count(SATZ) == 1


def test_versionslabel() -> None:
    assert runner.bestimme_version(n_explizit=True) == "v2_timepoint_nx"
    assert runner.bestimme_version(n_explizit=True, cache_buster=True) == "v2_timepoint_nx_cb"
    assert runner.bestimme_version() == "v2_timepoint"
    assert runner.bestimme_version(n_explizit=False, cell_timepoint=True, target="week 4") == (
        runner.VERSION_CELL_TIMEPOINT
    )


def test_versionsmodul_kennt_die_fassung() -> None:
    assert versions.normalisiere_version("v2_timepoint_nx_cb") == "v2_timepoint_nx"
    assert "v2_timepoint_nx" in versions.KANONISCH
    assert versions.status_von("v2_timepoint_nx") == "experimentell"
    assert versions.BESCHREIBUNG["v2_timepoint_nx"]


def _zeile(tmp_path: Path, monkeypatch, extra: list[str], run_id: str) -> tuple[str, dict]:
    datei = tmp_path / "rec.jsonl"
    datei.write_text(json.dumps(RECORD) + "\n", encoding="utf-8")
    gesehen: list[str] = []

    def fake_call(model, prompt, key, base, attempts=4, **kwargs):
        gesehen.append(prompt)
        return {
            "http_status": 200, "content": '{"cells": []}', "finish_reason": "stop",
            "completion_tokens": 100, "elapsed_s": 1.0, "error": "",
            "reasoning_chars": 0, "reasoning_tokens": None,
        }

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
    return gesehen[0], json.loads(pfad.read_text(encoding="utf-8").splitlines()[0])


def test_lauf_mit_flag_prompt_und_label(tmp_path: Path, monkeypatch) -> None:
    prompt_ohne, zeile_ohne = _zeile(tmp_path, monkeypatch, [], "j2a")
    prompt_mit, zeile_mit = _zeile(tmp_path, monkeypatch, ["--n-explizit"], "j2b")
    assert prompt_mit == prompt_ohne + " " + SATZ
    assert zeile_mit["prompt_version"] == "v6_target_fallback_nx"
    assert zeile_ohne["prompt_version"] == "v6_target_fallback"
