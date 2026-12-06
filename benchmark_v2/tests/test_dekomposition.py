"""Tests fuer die Dekomposition (scripts/56_dekomposition.py)."""

from __future__ import annotations

import importlib.util
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
SPEZ = importlib.util.spec_from_file_location("deko56", SCRIPTS / "56_dekomposition.py")
D = importlib.util.module_from_spec(SPEZ)
SPEZ.loader.exec_module(D)

RECORD = {
    "record_id": "r1",
    "document": {"id": "PMC1", "path": ""},
    "provenance": {"study_id": "NCT1"},
    "context": {"outcome": "Hair loss", "outcome_type": "binary",
                "intervention": "Drug", "comparator": "Placebo"},
    "timepoint": {"target": "Week 48"},
    "gold": {"cells": [
        {"field": "intervention_group_size", "arm": "intervention", "value": 38.0},
        {"field": "comparator_group_size", "arm": "comparator", "value": 40.0},
    ]},
}

TABELLE = {
    "index": 0, "id": "T2", "label": "Table 2", "caption": "Hair loss at week 48",
    "fussnoten": [], "kopf_zeilen": 1, "spalten": 3,
    "spaltenpfade": ["Adverse event", "Teriflunomide 14 mg + GA > 48 week (n = 41)",
                     "Placebo + GA > 48 week (n = 40)"],
    "raster": [["Adverse event", "Teriflunomide 14 mg + GA > 48 week (n = 41)",
                "Placebo + GA > 48 week (n = 40)"],
               ["Hair loss", "7 (17.5)", "1 (2.5)"]],
    "zellen": [{"zeile": 1, "spalte": 1, "text": "7 (17.5)"},
               {"zeile": 1, "spalte": 2, "text": "1 (2.5)"}],
    "zeilen": [{"index": 1, "label": "Hair loss", "label_quelle": "spalte1",
                "label_spalten": 1, "werte": ["Hair loss", "7 (17.5)", "1 (2.5)"]}],
    "markdown": "| Adverse event | ... |",
    "zellzahlen": 4,
}


def test_bloecke_baut_einen_block_je_tabelle_plus_textblock():
    bloecke = D.bloecke(RECORD, {"PMC1": [TABELLE]}, {})
    kennungen = [b["kennung"] for b in bloecke]
    assert "t0" in kennungen
    assert bloecke[0]["tabelle"]["id"] == "T2"
    # Der Textblock kommt immer dazu; ohne Fliesstext im Testrecord aber nicht.
    assert kennungen == ["t0"] or kennungen[-1] == "text"


def test_prompt_enthaelt_felder_regeln_beleg_und_die_tabelle():
    block = D.bloecke(RECORD, {"PMC1": [TABELLE]}, {})[0]
    prompt = D.prompt_fuer(RECORD, block)
    assert "ZIEL-FELDER (2)" in prompt
    assert "Completeness" in prompt and "abstain" in prompt
    assert "verbatim_quote" in prompt
    assert "id T2" in prompt
    assert "group size" in prompt.lower()


def test_ohne_tabelle_entsteht_ein_textblock(monkeypatch):
    monkeypatch.setattr(D, "text_von", lambda rec, cache: "Hair loss was 7 versus 1. " * 4)
    bloecke = D.bloecke(RECORD, {"PMC1": []}, {})
    assert len(bloecke) == 1 and bloecke[0]["kennung"] == "text"


def test_felder_ohne_tabelle_nennt_fehlende_felder():
    # Die Tabelle druckt Zahlen zur Outcome-Zeile: nichts fehlt.
    assert D.felder_ohne_tabelle(RECORD, [TABELLE]) == []
    # Ohne Tabelle fehlt jedes Ziel-Feld.
    assert D.felder_ohne_tabelle(RECORD, []) == [
        "intervention_group_size", "comparator_group_size"]


def test_textblock_waehlt_absaetze_nach_begriffstreffern():
    text = ("Hair loss was reported in 7 patients on teriflunomide and 1 on placebo. "
            * 3 + "\n\n" + "Unrelated administrative text without any results. " * 3)
    block = D.textblock(RECORD, text)
    assert block["kennung"] == "text" and block["tabelle"] is None
    assert "Hair loss" in block["text"]
    assert "administrative" not in block["text"]


def test_textblock_prompt_nennt_text_als_quelle():
    block = {"kennung": "text", "tabelle": None, "text": "Hair loss was 7 versus 1."}
    prompt = D.prompt_fuer(RECORD, block)
    assert "ERGEBNIS-ABSCHNITTE" in prompt
    assert '"source_table_id": "text"' in prompt


def test_filtere_antwort_wendet_auftrag_und_gatekeeper_an():
    inhalt = (
        '{"cells": ['
        '{"field": "intervention_group_size", "arm": "intervention", "value": 41,'
        ' "source_table_id": "T2", "row_label": "Hair loss",'
        ' "col_label": "Teriflunomide 14 mg + GA > 48 week (n = 41)",'
        ' "verbatim_quote": "7 (17.5)"},'
        '{"field": "intervention_mean", "arm": "intervention", "value": 7,'
        ' "source_table_id": "T2", "row_label": "Hair loss",'
        ' "col_label": "Teriflunomide 14 mg + GA > 48 week (n = 41)",'
        ' "verbatim_quote": "7 (17.5)"}]}'
    )
    ergebnis = D.filtere_antwort(inhalt, RECORD, [TABELLE])
    felder = [z["field"] for z in ergebnis["zellen"]]
    assert felder == ["intervention_group_size"]
    assert ergebnis["ausserhalb_auftrag"] == 1
    assert ergebnis["gatekeeper"] == {"behalten": 1}
    assert ergebnis["ziel_felder"] == ["intervention_group_size", "comparator_group_size"]
