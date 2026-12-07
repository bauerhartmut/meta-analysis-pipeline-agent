"""Tests fuer das Yun-699-Set (68) und die V2-Auswertung (71).

Geprueft werden Determinismus und Vollstaendigkeit der 645er-Menge, die
Ausschlussregel und die Trennung von leerer Antwort und technischem Ausfall.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
AUS = ROOT / "audits" / "goldluecken_20261205"


def lade(name: str, datei: str):
    spez = importlib.util.spec_from_file_location(name, SCRIPTS / datei)
    modul = importlib.util.module_from_spec(spez)
    spez.loader.exec_module(modul)
    return modul


S68 = lade("yun68", "68_yun699_clean_set.py")


def test_menge_ist_645_und_deterministisch():
    bericht = S68.baue()
    z = bericht["zaehler"]
    assert z["verbleibend"] == 645
    assert z["ausgeschlossen"] == 54
    assert z["je_grund"] == {"ohne_gold": 31, "ohne_text": 0, "ohne_beleg": 23}
    assert z["goldzellen_verbleibend"] == 2719
    assert z["goldzellen_belegt_verbleibend"] == 2484
    assert bericht["aufrufe"] == 645
    assert len(bericht["records"]) == 645
    assert len(bericht["ausgeschlossen"]) == 54


def test_keine_ausgeschlossene_id_in_der_laufmenge():
    bericht = S68.baue()
    lauf = {r["record_id"] for r in bericht["records"]}
    aus = {a["record_id"] for a in bericht["ausgeschlossen"]}
    assert not (lauf & aus)
    assert len(lauf | aus) == 699


def test_jeder_record_hat_ziel_felder_und_einen_beleg():
    bericht = S68.baue()
    for r in bericht["records"]:
        assert r["ziel_felder"], r["record_id"]
        assert r["gold_belegt"] >= 1, r["record_id"]
        assert r["gold_belegt"] <= r["gold_zellen"], r["record_id"]


def test_ausschlussregel_ist_deterministisch():
    assert S68.ausschlussgrund([], "Text") == "ohne_gold"
    assert S68.ausschlussgrund([{"value": 1.0}], "   ") == "ohne_text"
    assert S68.ausschlussgrund([{"value": 1.5}], "kein Wert hier") == "ohne_beleg"
    assert S68.ausschlussgrund([{"value": 1.5}], "Wert 1.5") == ""


def test_leere_antwort_ist_kein_ausfall():
    s71 = lade("yun71", "71_yun699_v2_auswertung.py")
    rec = {"record_id": "t:1", "document": {"id": "PMC1", "path": ""},
           "context": {"outcome_type": "continuous"},
           "gold": {"cells": [{"field": "intervention_mean",
                                "arm": "intervention", "value": 1.0}]}}
    leer = {"failed": False, "finish_reason": "stop", "predicted": {"cells": []}}
    kaputt = {"failed": True, "finish_reason": "length", "predicted": {"cells": []}}
    treffer = {"failed": False, "predicted": {"cells": [
        {"field": "intervention_mean", "arm": "intervention", "value": 1.0}]}}
    assert not s71.ist_ausfall(leer)
    assert s71.ist_ausfall(kaputt)
    assert s71.bewerte(rec, leer, "mean 1.0")["gold_klasse"] == ["keine_zellen"]
    assert s71.bewerte(rec, kaputt, "mean 1.0")["gold_klasse"] == ["kein_aufruf"]
    assert s71.bewerte(rec, treffer, "mean 1.0")["tp"] == 1


def test_manifest_datei_ist_byte_identisch_zum_neubau():
    if not (AUS / "yun699_clean_set.json").is_file():
        return
    alt = (AUS / "yun699_clean_set.json").read_text(encoding="utf-8")
    neu = json.dumps(S68.baue(), ensure_ascii=False, indent=1) + "\n"
    assert alt == neu
