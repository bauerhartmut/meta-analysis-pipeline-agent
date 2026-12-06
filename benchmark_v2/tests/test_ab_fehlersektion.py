"""Tests fuer die Fehlersektion (scripts/54_ab_fehlersektion.py).

Geprueft werden die Stellen, an denen die Sektion raten koennte, wenn sie
falsch waere: Spaltenzuordnung bei gleichen Kopftexten, Zahl im Spaltenkopf,
Zahlenwort/Negation und die Erkennung des typografischen Minus.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
SPEZ = importlib.util.spec_from_file_location("fehlersektion54", SCRIPTS / "54_ab_fehlersektion.py")
M = importlib.util.module_from_spec(SPEZ)
SPEZ.loader.exec_module(M)

# Zwei Spalten mit identischem Wortlaut, getrennt nur durch Zeitpunkt und n --
# der Fall aus Table 2 (PMC5433345).
TABELLE = {
    "index": 0, "id": "T2", "label": "Table 2",
    "caption": "Adverse events at week 24 and week 48",
    "kopf_zeilen": 1, "spalten": 7,
    "spaltenpfade": [
        "Adverse event",
        "Teriflunomide 14 mg + GA > 24 week (n = 40)",
        "Teriflunomide 14 mg + GA > 48 week (n = 41)",
        "Teriflunomide 7 mg + GA > 48 week (n = 42)",
        "Placebo + GA > 48 week (n = 40)",
    ],
    "raster": [["Adverse event", "Teriflunomide 14 mg + GA > 24 week (n = 40)",
                "Teriflunomide 14 mg + GA > 48 week (n = 41)",
                "Teriflunomide 7 mg + GA > 48 week (n = 42)",
                "Placebo + GA > 48 week (n = 40)"]],
    "zellen": [{"zeile": 1, "spalte": 2, "text": "2 (4.9)"}],
    "zeilen": [{"index": 1, "label": "Any serious adverse event", "label_quelle": "spalte1",
                "werte": ["Any serious adverse event", "4 (10.0)", "2 (4.9)", "3 (7.1)", "6 (15.0)"]}],
}


def _zelle(**felder) -> dict:
    basis = {"field": "intervention_group_size", "arm": "intervention", "value": 41.0,
             "source_table_id": "T2", "row_label": "Any serious adverse event",
             "col_label": "Teriflunomide 14 mg + GA > 48 week (n = 41)",
             "verbatim_quote": "2 (4.9)"}
    basis.update(felder)
    return basis


def test_zahlen_kennt_typografisches_minus():
    """Ohne U+2212 im Muster entsteht die falsche Klasse `vorzeichen_abweichend`."""
    assert M.zahlen("−0.063 (0.039)") == [-0.063, 0.039]
    assert 0.063 not in M.zahlen("−0.063 (0.039)")


def test_spalte_zu_label_trennt_gleiche_kopftexte_ueber_die_zahlen():
    assert M.spalte_zu_label(TABELLE, "Teriflunomide 14 mg + GA > 48 week (n = 41)") == 2
    assert M.spalte_zu_label(TABELLE, "Placebo + GA > 48 week (n = 40)") == 4


def test_spalte_zu_label_steht_ab_wenn_mehrere_passen():
    """Ohne Zeitpunkt im Label passen zwei Spalten; dann wird nicht geraten."""
    assert M.spalte_zu_label(TABELLE, "Teriflunomide 14 mg + GA") is None


def test_wert_im_spaltenkopf_findet_gruppengroesse():
    assert "n = 41" in M.wert_im_spaltenkopf(TABELLE, _zelle())


def test_gatekeeper_strikt_verwirft_spaltenkopf_zelle_stufe1_behaelt_sie():
    assert M.gatekeeper_variante(_zelle(), [TABELLE], 0)[:2] == (False, "Zahl steht nicht im Zitat")
    ok, grund, wert = M.gatekeeper_variante(_zelle(), [TABELLE], 1)
    assert ok and grund == "" and wert == 41.0


def test_gatekeeper_behaelt_zellwert_wenn_zitat_ihn_traegt():
    zelle = _zelle(field="intervention_events", value=2.0)
    assert M.gatekeeper_variante(zelle, [TABELLE], 0)[0]


def test_gatekeeper_akzeptiert_zahlenwort_und_negation_in_textzellen():
    null = _zelle(field="intervention_events", value=0.0, source_table_id="text",
                  verbatim_quote="there were no mirabegron-related SAEs")
    zwei = _zelle(field="comparator_events", value=2.0, source_table_id="text",
                  verbatim_quote="only two (both in the placebo group) were considered")
    assert M.gatekeeper_variante(zwei, [], 0)[0] is False
    assert M.gatekeeper_variante(zwei, [], 2)[0]
    assert M.gatekeeper_variante(null, [], 2)[0]


def test_fp_klasse_nennt_feldsatz_konflikt_wenn_das_feld_im_gold_fehlt():
    gold = [{"field": "intervention_group_size", "arm": "intervention", "value": 41.0}]
    zelle = _zelle(field="intervention_mean", value=-0.063,
                   row_label="LS mean change from baseline (SE)",
                   verbatim_quote="")
    rec = {"context": {"outcome": "Cerebral Magnetic Resonance Imaging"}}
    klasse, _beleg = M.fp_klasse_neu(zelle, gold, [TABELLE], rec)
    assert klasse == "feld_nicht_im_gold_anderes_outcome"


def test_fp_klasse_nennt_n_aus_dem_spaltenkopf():
    gold = [{"field": "intervention_group_size", "arm": "intervention", "value": 38.0}]
    klasse, beleg = M.fp_klasse_neu(_zelle(), gold, [TABELLE], {"context": {}})
    assert klasse == "n_aus_spaltenkopf"
    assert "n = 41" in beleg["wert_im_spaltenkopf"]
