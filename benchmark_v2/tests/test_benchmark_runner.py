"""Tests fuer Record-Bau (10) und Auswertung (12) des Benchmark-v2-Laufs."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

record_bau = importlib.import_module("10_benchmark_records")
auswertung = importlib.import_module("12_evaluate_benchmark")


def zeile(**werte):
    basis = {
        "row_key": "k1",
        "study_id": "NCT00000000",
        "outcome": {"type": "binary", "timepoint": "Week 12"},
        "intervention": {
            "n": 50,
            "value_type": "events",
            "events": 5,
            "mean": None,
            "sd": None,
        },
        "comparator": {
            "n": 48,
            "value_type": "events",
            "events": 9,
            "mean": None,
            "sd": None,
        },
    }
    basis.update(werte)
    return basis


def test_gold_cells_binary_ohne_streuung():
    zellen = record_bau.gold_cells(zeile())
    assert {(z["field"], z["value"]) for z in zellen} == {
        ("intervention_group_size", 50.0),
        ("intervention_events", 5.0),
        ("comparator_group_size", 48.0),
        ("comparator_events", 9.0),
    }


def test_gold_cells_kontinuierlich_mit_sd():
    zellen = record_bau.gold_cells(
        zeile(
            outcome={"type": "continuous", "timepoint": "Week 4"},
            intervention={"n": 20, "mean": 9.7, "sd": 7.3, "value_type": "mean"},
            comparator={"n": 20, "mean": 8.7, "sd": None, "value_type": "mean"},
        )
    )
    felder = {z["field"] for z in zellen}
    assert "intervention_mean" in felder and "intervention_standard_deviation" in felder
    assert "comparator_standard_deviation" not in felder  # Gold hat keine SD, also keine Zelle
    assert len(zellen) == 5


def test_score_exakt_und_fehlerhaft():
    records = [
        {
            "record_id": "a",
            "dataset": "clean_gold",
            "document": {"split": "test"},
            "gold": {"cells": [{"field": "intervention_events", "value": 5}]},
        },
        {
            "record_id": "b",
            "dataset": "clean_gold",
            "document": {"split": "test"},
            "gold": {"cells": [{"field": "comparator_events", "value": 9}]},
        },
    ]
    predictions = {
        "a": {"predicted": {"cells": [{"field": "intervention_events", "value": 5}]}},
        "b": {"predicted": {"cells": [{"field": "comparator_events", "value": 8}]}},
    }
    ergebnis = auswertung.score(records, predictions)
    assert ergebnis["gold_cells"] == 2
    assert ergebnis["matched_cells"] == 1
    assert ergebnis["cell_precision"] == 0.5
    assert ergebnis["cell_recall"] == 0.5
    assert ergebnis["exact_rows"] == 1
    assert ergebnis["row_recall"] == 0.5
    assert ergebnis["cell_coverage"] == 1.0


def test_score_zusatzzeile_verhindert_exaktheit():
    records = [
        {
            "record_id": "a",
            "dataset": "clean_gold",
            "document": {"split": "dev"},
            "gold": {"cells": [{"field": "intervention_mean", "value": 9.7}]},
        }
    ]
    predictions = {
        "a": {
            "predicted": {
                "cells": [
                    {"field": "intervention_mean", "value": 9.7},
                    {"field": "comparator_mean", "value": 8.7},
                ]
            }
        }
    }
    ergebnis = auswertung.score(records, predictions)
    assert ergebnis["matched_cells"] == 1
    assert ergebnis["cell_precision"] == 0.5
    assert ergebnis["exact_rows"] == 0


lauf = importlib.import_module("11_run_benchmark")


def test_wiederholung_zaehlt_den_versuch(monkeypatch):
    """Der Versuch muss in der Zeile stehen, sonst ist 429 nicht von Modellfehler
    zu trennen."""
    aufrufe = {"n": 0}

    def fake(spec, prompt, key, base, timeout=600.0):
        aufrufe["n"] += 1
        if aufrufe["n"] == 1:
            return {"http_status": 429, "content": "", "elapsed_s": 1.0, "finish_reason": ""}
        return {"http_status": 200, "content": "{}", "elapsed_s": 2.0, "finish_reason": "stop"}

    monkeypatch.setattr(lauf, "_call_once", fake)
    monkeypatch.setattr(lauf.time, "sleep", lambda _sekunden: None)

    antwort = lauf.rufe_auf({"id": "test/modell"}, "prompt", "key", "http://x", attempts=3)

    assert antwort["http_status"] == 200
    assert antwort["attempt"] == 2
    assert antwort["elapsed_s"] == 2.0
