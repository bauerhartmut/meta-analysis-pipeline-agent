"""Regressionstest: outcome_filter_minimal hinter explizitem Flag (Opt-in).

Default aus = keine Aenderung. Flag an = nur mean-bei-binary entfernt,
events bleiben, unknown fail-closed, pruefe() unveraendert.
"""

from __future__ import annotations

import sys
from pathlib import Path

BENCH = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BENCH))

from extended_benchmark.yun_full import validator as v  # noqa: E402


def rec(typ: str) -> dict:
    return {"record_id": "t:1", "context": {"outcome_type": typ}}


def test_default_aus_entfernt_nichts() -> None:
    zellen = [{"field": "intervention_mean", "value": 1.0}]
    kept, removed = v.wende_outcome_filter_an(rec("binary"), zellen, aktiv=False)
    assert kept == zellen and removed == []


def test_flag_an_entfernt_nur_mean_bei_binary() -> None:
    zellen = [
        {"field": "intervention_mean", "value": 1.0},
        {"field": "intervention_group_size", "value": 10.0},
        {"field": "comparator_events", "value": 2.0},
    ]
    kept, removed = v.wende_outcome_filter_an(rec("binary"), zellen, aktiv=True)
    assert [c["field"] for c in kept] == ["intervention_group_size", "comparator_events"]
    assert [c["field"] for c in removed] == ["intervention_mean"]


def test_flag_an_behaelt_events_bei_continuous() -> None:
    zellen = [{"field": "comparator_events", "value": 20.0}]
    kept, removed = v.wende_outcome_filter_an(rec("continuous"), zellen, aktiv=True)
    assert kept == zellen and removed == []


def test_flag_an_fail_closed_bei_unknown() -> None:
    zellen = [{"field": "intervention_mean", "value": 1.0}]
    kept, removed = v.wende_outcome_filter_an(rec(""), zellen, aktiv=True)
    assert kept == zellen and removed == []


def test_pruefe_unveraendert() -> None:
    # events-bei-continuous wird weiter nur gewarnt, nicht entfernt.
    w = v.pruefe(rec("continuous"), [{"field": "comparator_events", "value": 2.0}])
    assert any(x["regel"] == "ereignisse_bei_kontinuierlich" for x in w)
