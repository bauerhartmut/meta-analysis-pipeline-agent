"""Tests fuer die strukturierte Eingabe (scripts/jats_eingabe.py)."""

from __future__ import annotations

import importlib.util
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
SPEZ = importlib.util.spec_from_file_location("eingabe", SCRIPTS / "jats_eingabe.py")
E = importlib.util.module_from_spec(SPEZ)
SPEZ.loader.exec_module(E)

RECORD = {
    "record_id": "bmv2:test",
    "provenance": {"study_id": "NCT00000001"},
    "document": {"id": "PMC1", "path": ""},
    "context": {"outcome": "Change in HbA1c", "outcome_type": "continuous",
                "intervention": "Drug A", "comparator": "Placebo"},
    "timepoint": {"target": "Week 12"},
    "gold": {"cells": []},
}


def _tabelle(index, caption, label, zeilen, footnotes=()):
    return {"index": index, "id": f"T{index}", "label": label, "caption": caption,
            "fussnoten": list(footnotes), "zeilen": [{"label": z} for z in zeilen],
            "markdown": "| a | b |"}


def test_begriffe_ohne_stoppwoerter_und_kleingeschrieben():
    begriffe = E.begriffe(RECORD)
    assert "hba1c" in begriffe and "week" not in begriffe and "placebo" in begriffe


def test_absaetze_zerlegt_an_leerzeilen():
    text = "Kurz.\n\n" + "A" * 100 + "\n\n" + "B" * 90
    teile = E.absaetze_zerlegen(text)
    assert len(teile) == 2 and teile[0].startswith("A") and teile[1].startswith("B")


def test_eingabe_hat_kopf_tabellenblock_und_budget():
    tabellen = [_tabelle(0, "Change in HbA1c at week 12", "Table 2",
                         ["Drug A", "Placebo"], footnotes=["Mean (SD)"])]
    eingabe = E.baue_eingabe(RECORD, tabellen, "", budget=4000)
    assert eingabe["text"].startswith("STUDIE: NCT00000001")
    assert "OUTCOME: Change in HbA1c [Typ: continuous]" in eingabe["text"]
    assert "Table 2" in eingabe["text"] and "Mean (SD)" in eingabe["text"]
    assert eingabe["zeichen"] <= 4000 and eingabe["tabellen"] == [0]


def test_budget_laesst_tabellen_aus_und_benennt_sie():
    tabellen = [_tabelle(i, "Change in HbA1c at week 12", f"Table {i}", ["Drug A"])
                for i in range(6)]
    eingabe = E.baue_eingabe(RECORD, tabellen, "", budget=300)
    assert len(eingabe["tabellen"]) >= 1
    assert eingabe["tabellen_ausgelassen"], "ausgelassene Tabellen muessen benannt sein"
    assert len(eingabe["tabellen"]) + len(eingabe["tabellen_ausgelassen"]) == 6


def test_absaetze_werden_nach_begriffstreffern_gewaehlt():
    treffer = "HbA1c week 12 Drug A " + "x" * 80
    blind = "Etwas anderes ohne Bezug " + "y" * 80
    text = f"{blind}\n\n{treffer}"
    eingabe = E.baue_eingabe(RECORD, [], text, budget=4000)
    assert "HbA1c" in eingabe["text"] and "Etwas anderes" not in eingabe["text"]
