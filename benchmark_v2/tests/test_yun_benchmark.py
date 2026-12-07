"""Tests fuer die bereinigte Yun-Menge, das Routing und die Arm-Zuordnung."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def _lade(name: str, datei: str):
    spez = importlib.util.spec_from_file_location(name, SCRIPTS / datei)
    modul = importlib.util.module_from_spec(spez)
    spez.loader.exec_module(modul)
    return modul


C = _lade("clean65", "65_yun_clean_set.py")
L = _lade("lauf66", "66_yun_lauf.py")
W = _lade("auswertung67", "67_yun_auswertung.py")


def test_manifest_ist_88_records_und_enthaelt_keine_ausgeschlossene_id():
    """Die committete Datei muss der Generator erzeugen; 95 - 7 = 88."""
    bericht = C.baue()
    datei = json.loads(C.ZIEL.read_text(encoding="utf-8"))
    assert datei == bericht
    assert bericht["verbleibend"] == 88
    assert bericht["ausgeschlossen_anzahl"] == 7
    assert bericht["verbleibend_je_eingabe"] == {"jats_xml": 66, "pdf": 22}
    assert bericht["gold_zellen"] == 336
    assert bericht["zellen_ausgeschlossen"] == []
    ids = {z["record_id"] for z in bericht["records"]}
    assert not ids & {e["record_id"] for e in bericht["ausgeschlossen"]}
    assert all(bericht["pruefungen"].values())


def test_route_teilt_95_in_73_xml_und_22_pdf():
    records = C.lade_records()
    xml = {p.stem for p in C.XML_CACHE.glob("*.xml")}
    assert sum(1 for r in records if L.route(r, xml) == "jats_xml") == 73
    assert sum(1 for r in records if L.route(r, xml) == "pdf") == 22
    for rec in records:
        assert L.route(rec, xml) == C.route(rec, xml)


def test_n_quelle_unterscheidet_spaltenkopf_und_zeilenklammer():
    """Spaltenkopf `(n = 230)` ist nicht die analysierte Population `(209)`."""
    tabelle = {
        "kopf_zeilen": 1, "koerper_start": 1,
        "spaltenpfade": ["Event", "Duloxetine (n = 230)", "Placebo (n = 226)"],
        "raster": [["Event", "Duloxetine (n = 230)", "Placebo (n = 226)"],
                   ["Week 14 (209)", "1", "2"],
                   ["Week 14 (200)", "3", "4"]],
    }
    kopf, klammer = W.n_quellen([tabelle])
    assert 230 in kopf and 226 in kopf
    assert 209 in klammer and 200 in klammer
    assert W.quelle_von(230, kopf, klammer) == "spaltenkopf"
    assert W.quelle_von(209, kopf, klammer) == "zeile"
    assert W.quelle_von(999, kopf, klammer) == "sonst"


def test_paarvertauschung_erkennt_kompletten_tausch():
    je = {"r": {
        "gold": [
            {"field": "intervention_group_size", "arm": "intervention", "value": 41.0},
            {"field": "comparator_group_size", "arm": "comparator", "value": 40.0},
        ],
        "gold_klasse": ["daneben", "daneben"],
        "pred": [
            {"field": "intervention_group_size", "arm": "intervention", "value": 40.0},
            {"field": "comparator_group_size", "arm": "comparator", "value": 41.0},
        ],
        "fp_liste": [],
    }}
    t = W.vertauschungen(je)
    assert t["paarvertauschungen_anzahl"] == 1
    assert t["paarvertauschungen"][0]["basis"] == "group_size"
    assert t["halbe_vertauschungen_anzahl"] == 0
    # Beide behaltenen Zellen tragen den Wert des anderen Arms.
    assert t["zellvertauschungen_anzahl"] == 2
    assert {e["feld"] for e in t["zellvertauschungen"]} == {
        "intervention_group_size", "comparator_group_size"}


def test_halbe_vertauschung_wird_nicht_als_paar_gezaehlt():
    je = {"r": {
        "gold": [
            {"field": "intervention_group_size", "arm": "intervention", "value": 41.0},
            {"field": "comparator_group_size", "arm": "comparator", "value": 40.0},
        ],
        "gold_klasse": ["daneben", "richtig"],
        "pred": [
            {"field": "intervention_group_size", "arm": "intervention", "value": 40.0},
            {"field": "comparator_group_size", "arm": "comparator", "value": 40.0},
        ],
        "fp_liste": [],
    }}
    t = W.vertauschungen(je)
    assert t["paarvertauschungen_anzahl"] == 0
    assert t["halbe_vertauschungen_anzahl"] == 1
    # Genau eine Zelle traegt den Wert des anderen Arms: 40 = Gold comparator.
    assert t["zellvertauschungen_anzahl"] == 1
    assert t["zellvertauschungen"][0]["feld"] == "intervention_group_size"
    assert t["zellvertauschungen"][0]["gold_anderer_arm"] == 40.0
