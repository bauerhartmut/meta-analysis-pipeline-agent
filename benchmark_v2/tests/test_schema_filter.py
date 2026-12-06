"""Tests fuer den Schema-Filter je Outcome-Typ (scripts/48_schema_filter.py)."""

from __future__ import annotations

import importlib.util
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
SPEZ = importlib.util.spec_from_file_location("filter48", SCRIPTS / "48_schema_filter.py")
F = importlib.util.module_from_spec(SPEZ)
SPEZ.loader.exec_module(F)


def _z(feld: str, wert: float = 1.0) -> dict:
    return {"field": feld, "arm": "intervention", "value": wert}


def test_binary_laesst_nur_events_und_groesse_durch():
    zellen = [_z("intervention_group_size"), _z("intervention_events"),
              _z("intervention_mean"), _z("intervention_standard_deviation"),
              _z("comparator_mean")]
    behalten, verworfen = F.filtere(zellen, "binary")
    assert [z["field"] for z in behalten] == ["intervention_group_size", "intervention_events"]
    assert [z["field"] for z in verworfen] == [
        "intervention_mean", "intervention_standard_deviation", "comparator_mean"]


def test_continuous_laesst_mean_sd_und_groesse_durch():
    zellen = [_z("comparator_mean"), _z("comparator_standard_deviation"),
              _z("comparator_group_size"), _z("comparator_events")]
    behalten, verworfen = F.filtere(zellen, "continuous")
    assert {z["field"] for z in behalten} == {
        "comparator_mean", "comparator_standard_deviation", "comparator_group_size"}
    assert [z["field"] for z in verworfen] == ["comparator_events"]


def test_unbekannter_typ_wird_nicht_gefiltert():
    zellen = [_z("intervention_mean"), _z("intervention_events")]
    behalten, verworfen = F.filtere(zellen, None)
    assert behalten == zellen and verworfen == []
    assert F.filtere(zellen, "ratio")[1] == []
    assert F.felder_fuer("BINARY") == ("group_size", "events")
    assert F.felder_fuer("") is None


def test_kein_feld_wird_ueber_suffixe_verwechselt():
    """`comparator_events` endet nicht auf `_mean`, `*_group_size` bleibt erlaubt."""
    zellen = [_z("comparator_events"), _z("comparator_group_size")]
    behalten, verworfen = F.filtere(zellen, "continuous")
    assert [z["field"] for z in behalten] == ["comparator_group_size"]
    assert [z["field"] for z in verworfen] == ["comparator_events"]
