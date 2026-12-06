"""Tests fuer die Phase-2-Diagnose (scripts/51_phase2_diagnose.py)."""

from __future__ import annotations

import importlib.util
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
SPEZ = importlib.util.spec_from_file_location("diag51", SCRIPTS / "51_phase2_diagnose.py")
D = importlib.util.module_from_spec(SPEZ)
SPEZ.loader.exec_module(D)


def test_json_kaputt_erkennt_parserfehler():
    assert D.json_kaputt("kein_json")
    assert D.json_kaputt("json_fehler_2")
    assert not D.json_kaputt("")
    assert not D.json_kaputt("keine_zellen")


def test_lade_zeilen_ignoriert_leerzeilen(tmp_path):
    pfad = tmp_path / "x.jsonl"
    pfad.write_text('{"a": 1}\n\n{"a": 2}\n', encoding="utf-8")
    assert [z["a"] for z in D.lade_zeilen(pfad)] == [1, 2]
    assert D.lade_zeilen(tmp_path / "fehlt.jsonl") == []
