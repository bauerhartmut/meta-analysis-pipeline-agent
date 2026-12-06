"""Tests fuer Belegpflicht-Parser und Gatekeeper (scripts/evidenz.py)."""

from __future__ import annotations

import importlib.util
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
SPEZ = importlib.util.spec_from_file_location("evidenz", SCRIPTS / "evidenz.py")
EV = importlib.util.module_from_spec(SPEZ)
SPEZ.loader.exec_module(EV)

TABELLEN = [{
    "index": 0, "id": "T2", "label": "Table 2", "caption": "Change from baseline at week 12",
    "zellen": [{"zeile": 1, "spalte": 1, "text": "\u22124.2 (1.1)"},
               {"zeile": 2, "spalte": 1, "text": "41"}],
}]


def _antwort(**zelle):
    basis = {"field": "intervention_mean", "arm": "intervention", "value": -4.2,
             "source_table_id": "T2", "row_label": "Drug A",
             "col_label": "Week 12 > Mean (SD)", "verbatim_quote": "\u22124.2 (1.1)"}
    basis.update(zelle)
    return '{"timepoint": "12", "cells": [' + __import__("json").dumps(basis) + "]}"


def test_parser_behaelt_die_herkunft():
    zellen, fehler = EV.parse_zellen(_antwort())
    assert fehler == "" and len(zellen) == 1
    assert zellen[0]["source_table_id"] == "T2"
    assert EV.hat_herkunft(zellen[0])


def test_parser_verwirft_unbekannte_felder_und_armen():
    inhalt = '{"cells": [{"field": "erfunden", "arm": "intervention", "value": 1},' \
             ' {"field": "intervention_mean", "arm": "x", "value": 1}]}'
    zellen, fehler = EV.parse_zellen(inhalt)
    assert zellen == [] and fehler == "keine_verwertbaren_zellen"


def test_gatekeeper_behaelt_belegte_zelle_und_korrigiert_vorzeichen():
    zelle = {"field": "intervention_mean", "arm": "intervention", "value": 4.2,
             "source_table_id": "T2", "row_label": "Drug A", "col_label": "Week 12",
             "verbatim_quote": "\u22124.2 (1.1)"}
    ok, grund, wert = EV.pruefe(zelle, TABELLEN)
    assert ok and grund == "" and wert == -4.2


def test_gatekeeper_verwirft_ohne_quote_und_falsche_tabelle():
    fehlt = {"field": "intervention_mean", "arm": "intervention", "value": -4.2,
             "source_table_id": "T2", "row_label": "Drug A", "col_label": "",
             "verbatim_quote": ""}
    assert EV.pruefe(fehlt, TABELLEN)[:2] == (False, "kein verbatim_quote")
    fremd = dict(fehlt, source_table_id="T9", verbatim_quote="\u22124.2 (1.1)")
    assert EV.pruefe(fremd, TABELLEN)[1] == "Tabelle nicht im Dokument"


def test_gatekeeper_blockt_baseline_standardmaessig_nicht():
    """Gruppen-N aus Table 1 darf nicht verschwinden (Lerneffekt aus Schritt 50)."""
    zelle = {"field": "intervention_group_size", "arm": "intervention", "value": 41,
             "source_table_id": "T2", "row_label": "Caucasian, n (%)",
             "col_label": "Drug A", "verbatim_quote": "41"}
    ok, grund, wert = EV.pruefe(zelle, TABELLEN)
    assert ok and wert == 41
    ok_diag, grund_diag, _ = EV.pruefe(zelle, TABELLEN, baseline_pruefen=True)
    assert ok_diag is False and "Baseline" in grund_diag


def test_gatekeeper_akzeptiert_textzelle_mit_zitat():
    zelle = {"field": "comparator_mean", "arm": "comparator", "value": 41,
             "source_table_id": "text", "row_label": "", "col_label": "",
             "verbatim_quote": "the placebo group had 41 participants"}
    ok, grund, wert = EV.pruefe(zelle, [])
    assert ok and wert == 41
