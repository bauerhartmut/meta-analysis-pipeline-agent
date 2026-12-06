"""Tests fuer die A/B-Auswertung (scripts/53_ab_auswertung.py)."""

from __future__ import annotations

import importlib.util
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
SPEZ = importlib.util.spec_from_file_location("ab53", SCRIPTS / "53_ab_auswertung.py")
AB = importlib.util.module_from_spec(SPEZ)
SPEZ.loader.exec_module(AB)


def test_f1_und_mcnemar_exakt():
    assert AB.f1(0, 0, 0) == 0.0
    assert abs(AB.f1(2, 2, 2) - 0.5) < 1e-12
    assert AB.mcnemar_exakt(0, 0) == 1.0
    assert abs(AB.mcnemar_exakt(1, 6) - 0.125) < 1e-12
    assert AB.mcnemar_exakt(4, 4) == 1.0


def test_bootstrap_ist_reproduzierbar_und_zeigt_richtung():
    je = {
        "a": {"A": {"tp": 5, "fp": 0, "fn": 0}, "B": {"tp": 0, "fp": 0, "fn": 5}},
        "b": {"A": {"tp": 4, "fp": 1, "fn": 1}, "B": {"tp": 1, "fp": 1, "fn": 4}},
    }
    eins = AB.bootstrap_delta(je, runden=200, seed=7)
    zwei = AB.bootstrap_delta(je, runden=200, seed=7)
    assert eins == zwei
    assert eins["delta"] > 0 and eins["ci_unten"] > 0
    assert AB.bootstrap_delta({}, runden=10)["runden"] == 0
