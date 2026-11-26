"""Tests fuer das opt-in --fallback-length-low (V2.2-K, Phase 0a).

Ausgewaehlt werden nur Zeilen mit fehlerklasse length_ohne_ergebnis ohne Zellen;
Zeilen mit Zellen werden nie ersetzt. Ohne Flag bleibt alles wie bisher.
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


def _zeile(rid: str, *, fehlerklasse: str = "", zellen: list | None = None) -> dict:
    return {
        "record_id": rid, "model": "glm", "http_status": 200, "finish_reason": "length" if fehlerklasse else "stop",
        "fehlerklasse": fehlerklasse, "predicted": {"cells": zellen or []},
    }


def _quelle(tmp_path: Path) -> Path:
    p = tmp_path / "alt.jsonl"
    p.write_text("\n".join(json.dumps(z) for z in [
        _zeile("yun2024:1", fehlerklasse="length_ohne_ergebnis"),
        # Length-Zeile, aber mit Zellen: darf nicht ersetzt werden.
        _zeile("yun2024:2", fehlerklasse="length_ohne_ergebnis",
               zellen=[{"field": "intervention_group_size", "arm": "intervention", "value": 40}]),
        _zeile("yun2024:3"),
        _zeile("yun2024:4", fehlerklasse="json_kaputt"),
        _zeile("yun2024:5", fehlerklasse="length_ohne_ergebnis"),
        # Spaetere Zeile desselben Records mit Zellen hebt die Auswahl auf.
        _zeile("yun2024:5", zellen=[{"field": "intervention_mean", "arm": "intervention", "value": 1.0}]),
    ]) + "\n", encoding="utf-8")
    return p


def test_auswahl_nur_length_ohne_zellen(tmp_path: Path) -> None:
    ids = runner.length_zeilen(_quelle(tmp_path))
    assert ids == ["yun2024:1"]


def test_dry_run_listet_genau_die_auswahl(tmp_path: Path, monkeypatch, capsys) -> None:
    datei = tmp_path / "rec.jsonl"
    datei.write_text("\n".join(json.dumps(_record(n)) for n in range(1, 6)) + "\n", encoding="utf-8")
    monkeypatch.setattr(runner, "HERE", tmp_path)
    monkeypatch.setattr(
        sys, "argv",
        ["runner", "--records", str(datei), "--split", "test", "--models", "glm",
         "--run-id", "k0", "--fallback-length-low", "--length-quelle", str(_quelle(tmp_path)), "--dry-run"],
    )
    assert runner.main() == 0
    aus = capsys.readouterr().out
    assert "FALLBACK-LENGTH-LOW: 1 Zeilen" in aus
    assert "1 Records, 1 offene Auftraege" in aus
    assert "yun2024:1" in aus and "yun2024:5" not in aus


def test_aufruf_mit_low_und_provenienz(tmp_path: Path, monkeypatch) -> None:
    datei = tmp_path / "rec.jsonl"
    datei.write_text("\n".join(json.dumps(_record(n)) for n in range(1, 6)) + "\n", encoding="utf-8")
    gesehen: list[dict] = []

    def fake_call(model, prompt, key, base, attempts=4, **kwargs):
        gesehen.append({"prompt": prompt, "effort": kwargs.get("reasoning_effort")})
        return {"http_status": 200, "content": '{"cells": []}', "finish_reason": "stop",
                "completion_tokens": 10, "elapsed_s": 1.0, "error": "",
                "reasoning_chars": 5, "reasoning_tokens": 2}

    monkeypatch.setattr(runner, "call", fake_call)
    monkeypatch.setattr(runner, "HERE", tmp_path)
    monkeypatch.setattr(
        runner, "get_config",
        lambda: type("Cfg", (), {"tudagpt_api_key": "test", "tudagpt_api_base": "http://x"})(),
    )
    monkeypatch.setattr(
        sys, "argv",
        ["runner", "--records", str(datei), "--split", "test", "--models", "glm", "--run-id", "k1",
         "--target-fallback", "--fallback-length-low", "--length-quelle", str(_quelle(tmp_path)),
         "--speichere-reasoning"],
    )
    assert runner.main() == 0
    assert len(gesehen) == 1
    assert gesehen[0]["effort"] == "low"
    zeile = json.loads((tmp_path / "runs" / "k1" / "predictions.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert zeile["record_id"] == "yun2024:1"
    assert zeile["provenienz"]["reasoning_effort"] == "low"
    assert zeile["provenienz"]["auswahl"].startswith("fehlerklasse=length_ohne_ergebnis")
    assert zeile["provenienz"]["quelle"] == "fallback_length_low"
    assert zeile["gateway_params"]["reasoning_effort"] == "low"
