"""Tests fuer den Gatekeeper (scripts/50_gatekeeper.py)."""

from __future__ import annotations

import importlib.util
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
SPEZ = importlib.util.spec_from_file_location("gate50", SCRIPTS / "50_gatekeeper.py")
G = importlib.util.module_from_spec(SPEZ)
SPEZ.loader.exec_module(G)

TABELLEN = [{
    "index": 0, "id": "T2", "label": "Table 2",
    "caption": "Primary outcome at week 12",
    "zellen": [{"zeile": 1, "spalte": 1, "text": "\u22124.2 (1.1)"},
               {"zeile": 1, "spalte": 2, "text": "120"}],
}]


def _zelle(**kw):
    basis = {"value": -4.2, "source_table_id": "T2", "row_label": "Drug A",
             "col_label": "Week 12 > Mean (SD)", "verbatim_quote": "\u22124.2 (1.1)"}
    basis.update(kw)
    return basis


def test_baseline_und_demografie_werden_erkannt():
    assert G.ist_baseline("Baseline demographic and clinical characteristics")
    assert G.ist_baseline("Caucasian, n (%)")
    assert G.ist_baseline("BMI (kg/m2)")
    assert not G.ist_baseline("Primary outcome at week 12")
    # „Change from baseline" ist ein Outcome, keine Baseline-Zeile.
    assert not G.ist_baseline("Change from baseline")
    assert not G.ist_baseline("Adjusted change from baseline at week 12")
    assert G.ist_baseline("Baseline characteristics of participants")


def test_gatekeeper_behaelt_belegte_zelle():
    ok, grund = G.pruefe_herkunft(_zelle(), TABELLEN)
    assert ok and grund == ""


def test_gatekeeper_verwirft_ohne_quote_und_bei_falscher_tabelle():
    assert G.pruefe_herkunft(_zelle(verbatim_quote=""), TABELLEN)[0] is False
    assert "nicht im Dokument" in G.pruefe_herkunft(_zelle(source_table_id="T9"), TABELLEN)[1]


def test_gatekeeper_verwirft_zahl_die_nicht_im_zitat_steht():
    ok, grund = G.pruefe_herkunft(_zelle(value=999.0), TABELLEN)
    assert ok is False and "Zahl" in grund


def test_gatekeeper_verwirft_baseline_zeile():
    ok, grund = G.pruefe_herkunft(_zelle(row_label="BMI (kg/m2)"), TABELLEN)
    assert ok is False and "Baseline" in grund


def test_vorzeichen_kommt_aus_der_quelle():
    assert G.vorzeichen_aus_quelle("\u22124.2 (1.1)", -4.2) == -4.2
    assert G.vorzeichen_aus_quelle("\u22124.2 (1.1)", 4.2) == -4.2
    assert G.vorzeichen_aus_quelle("4.2 (1.1)", -4.2) == 4.2
    assert G.vorzeichen_aus_quelle("nichts", 4.2) is None
