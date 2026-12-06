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


def test_ergebnisabsatz_mit_armgroesse_schlaegt_verweis():
    verweis = ("HbA1c results are shown in Table 2 for Drug A and Placebo at week 12. " + "v" * 40)
    ergebnis = ("HbA1c fell by 1.2 points with Drug A and 0.3 with Placebo; "
                "112 patients were randomized, n = 57 per arm at week 12. " + "e" * 40)
    assert E.absatz_punkte(ergebnis, E.begriffe(RECORD)) > E.absatz_punkte(verweis, E.begriffe(RECORD))


def test_baseline_tabelle_geht_vor_outcome_tabelle_ins_budget():
    baseline = _tabelle(0, "Baseline characteristics (n = 41)", "Table 1", ["Age", "Sex"])
    outcome = _tabelle(1, "HbA1c at week 12", "Table 2", ["Drug A", "Placebo"])
    gewaehlt, _aus = E.waehle_tabellen([outcome, baseline], E.begriffe(RECORD), budget=10_000)
    assert [t["index"] for t in gewaehlt] == [0, 1]  # beide, aber Baseline zuerst geprueft
    knapp, _a = E.waehle_tabellen([outcome, baseline], E.begriffe(RECORD),
                                  budget=len(E.JT.als_text(outcome)) + 10)
    assert [t["index"] for t in knapp] == [0], "Baseline verdraengt die Outcome-Tabelle nicht"


def test_zu_grosse_baseline_tabelle_wird_benannt_statt_verschluckt():
    gross = _tabelle(0, "GRADE profile baseline (n = 75)", "Table 1", ["Zeile"])
    gross["markdown"] = "| Zeile | Wert |\n" * 1200  # rund 18 000 Zeichen
    klein = _tabelle(1, "HbA1c at week 12", "Table 2", ["Drug A"])
    eingabe = E.baue_eingabe(RECORD, [gross, klein], "", budget=3000)
    assert 1 in eingabe["tabellen"]
    assert any(a["index"] == 0 and a.get("baseline") for a in eingabe["tabellen_ausgelassen"])
    assert eingabe["zeichen"] <= 3000
