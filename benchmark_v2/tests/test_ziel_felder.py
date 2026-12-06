"""Tests fuer den Ziel-Feldsatz (jats_eingabe) und den Vorzeichen-Tokenizer."""

from __future__ import annotations

import importlib.util
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def _lade(name: str, datei: str):
    spez = importlib.util.spec_from_file_location(name, SCRIPTS / datei)
    modul = importlib.util.module_from_spec(spez)
    spez.loader.exec_module(modul)
    return modul


A = _lade("auswertung40", "40_v8_auswertung.py")
E = _lade("eingabe", "jats_eingabe.py")


def _record(felder: list[str], typ: str = "binary") -> dict:
    return {
        "record_id": "r1",
        "document": {"id": "PMC1", "path": ""},
        "provenance": {"study_id": "NCT1"},
        "context": {"outcome": "Hair loss", "outcome_type": typ,
                    "intervention": "Drug", "comparator": "Placebo"},
        "timepoint": {"target": "Week 48"},
        "gold": {"cells": [{"field": f, "arm": "intervention" if f.startswith("intervention") else "comparator",
                            "value": 38.0} for f in felder]},
    }


BINARY = ["intervention_group_size", "intervention_events",
          "comparator_group_size", "comparator_events"]
NUR_N = ["intervention_group_size", "comparator_group_size"]


def test_zahlen_erkennt_typografisches_minus():
    """Der alte Tokenizer las \u22124.2 als 4.2 und erzeugte Schein-Vorzeichenfehler."""
    assert A.zahlen("\u22124.2 (1.1)") == [-4.2, 1.1]
    assert 4.2 not in A.zahlen("\u22124.2 (1.1)")
    assert A.zahlen("\u20130.063") == [-0.063]


def test_ziel_felder_kommen_aus_dem_auftrag_in_fester_reihenfolge():
    assert E.ziel_felder(_record(BINARY)) == BINARY
    assert E.ziel_felder(_record(NUR_N, "continuous")) == NUR_N


def test_ziel_felder_aus_dem_outcome_typ_kennt_keinen_record():
    assert E.ziel_felder(_record(NUR_N, "continuous"), "schema") == [
        "intervention_group_size", "intervention_mean", "intervention_standard_deviation",
        "comparator_group_size", "comparator_mean", "comparator_standard_deviation",
    ]
    assert E.ziel_felder(_record(BINARY, "binary"), "schema") == BINARY


def test_schema_filter_entfernt_zellen_ausserhalb_des_auftrags():
    zellen = [{"field": "intervention_mean", "arm": "intervention", "value": 1.0},
              {"field": "intervention_group_size", "arm": "intervention", "value": 38.0}]
    assert E.nur_ziel_felder(zellen, NUR_N) == [zellen[1]]


def test_kopfzeile_nennt_die_felder_und_keine_werte():
    kopf = E.kopfzeile(_record(NUR_N, "continuous"))
    assert "ZIEL-FELDER (2)" in kopf
    assert "intervention_group_size" in kopf
    assert "38" not in kopf  # Goldwerte bleiben draussen
    assert "kein Mittelwert" in kopf


def test_gatekeeper_akzeptiert_zahl_im_spaltenkopf():
    """Befund aus Schritt 54: die Gruppengroesse steht im Kopf, nicht im Zitat."""
    tabelle = {"index": 0, "id": "T2", "label": "Table 2", "caption": "Adverse events",
               "kopf_zeilen": 1, "spalten": 3,
               "spaltenpfade": ["Adverse event",
                                "Teriflunomide 14 mg + GA > 48 week (n = 41)",
                                "Placebo + GA > 48 week (n = 40)"],
               "raster": [["Adverse event", "Teriflunomide 14 mg + GA > 48 week (n = 41)",
                           "Placebo + GA > 48 week (n = 40)"]],
               "zellen": [{"zeile": 1, "spalte": 1, "text": "2 (4.9)"}],
               "zeilen": [{"index": 1, "label": "Any serious adverse event", "label_quelle": "spalte1",
                           "werte": ["Any serious adverse event", "2 (4.9)", "6 (15.0)"]}]}
    zelle = {"field": "intervention_group_size", "arm": "intervention", "value": 41.0,
             "source_table_id": "T2", "row_label": "Any serious adverse event",
             "col_label": "Teriflunomide 14 mg + GA > 48 week (n = 41)",
             "verbatim_quote": "2 (4.9)"}
    import evidenz as EV
    ok, grund, wert = EV.pruefe(zelle, [tabelle])
    assert ok and grund == "" and wert == 41.0
