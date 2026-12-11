"""Gespeicherte Modellantworten als gepruefte Vorschlaege (synthetisch, ohne Netz)."""

import json

from research_agent.meta import review_modell, review_pruefung

PICO = {"intervention": "Dexmedetomidine", "comparison": "Placebo",
        "outcome": "Postoperative delirium (POD)"}
TEXT = ("Table 2 Outcomes\n"
        "| Outcome | Dexmedetomidine (n=174) | Placebo (n=174) | P |\n"
        "| Postoperative delirium, n (%) | 32 (18.4) | 57 (32.8) | 0.002 |\n"
        "| Hypotension, n (%) | 57 (32.8) | 32 (18.4) | 0.01 |\n")


def _antwort(*zellen):
    felder = ("intervention_events", "intervention_group_size",
              "comparator_events", "comparator_group_size")
    return {"model": "gwdg/glm-5.3", "answer": {"cells": [
        {"field": f, "raw_value": r} for f, r in zip(felder, zellen) if r is not None]}}


def test_vorschlag_nur_mit_eindeutiger_zeile_und_vier_werten():
    antwort = _antwort("32 (18.4)", "174", "57 (32.8)", "174")
    # Dieselben Zahlen stehen auch in der Hypotonie-Zeile: ohne PICO offen.
    assert "nicht eindeutig" in review_modell.vorschlag(TEXT, antwort)["notiz"]
    v = review_modell.vorschlag(TEXT, antwort, PICO)["vorschlag"]
    assert (v["e1"], v["n1"], v["e2"], v["n2"]) == (32, 174, 57, 174)
    assert TEXT[v["start"]:v["ende"]].startswith("| Postoperative delirium")
    befunde = review_pruefung.pruefe_zeile(TEXT, v["start"], v, PICO, v["quote"])["befunde"]
    assert not befunde


def test_unvollstaendig_oder_nicht_in_tabelle_gibt_nur_notiz():
    halb = review_modell.vorschlag(TEXT, _antwort("32 (18.4)", "174", None, None))
    assert "vorschlag" not in halb and "unvollständig" in halb["notiz"]
    fremd = review_modell.vorschlag(TEXT, _antwort("289", "2686", "426", "2750"))
    assert "vorschlag" not in fremd and "nicht so in einer Tabelle" in fremd["notiz"]
    leer = review_modell.vorschlag(TEXT, {"model": "m", "answer": {"cells": []}})
    assert "keine Zahlen" in leer["notiz"]


def test_lade_antworten_aus_harness_mappe(tmp_path):
    mappe = tmp_path / "harness_x"
    mappe.mkdir()
    zeile = dict(_antwort("1", "2", "3", "4"), document_id="PMC1")
    (mappe / "answers.jsonl").write_text(json.dumps(zeile) + "\n", encoding="utf-8")
    geladen = review_modell.lade_antworten(tmp_path)
    assert geladen["PMC1"]["datei"].startswith("harness_x")


def test_lose_rollen_zusammengeschrieben_und_abgekuerzt():
    assert review_pruefung._rolle_lose("PlaceboGroup", PICO) == "k"
    assert review_pruefung._rolle_lose("DexmedetomidineGroup", PICO) == "i"
    assert review_pruefung._rolle_lose("DEX Group", PICO) == "i"
    assert review_pruefung._rolle_lose("Control Group", PICO) == ""
    text = ("| Variable | DEX Group (n = 35) | Control Group (n = 35) | P |\n"
            "| Postoperative delirium, n (%) | 5 (14.3) | 13 (37.1) | 0.03 |\n")
    start = text.index("| Postoperative")
    werte = {"e1": 5, "n1": 35, "e2": 13, "n2": 35}
    codes = [b["code"] for b in review_pruefung.pruefe_zeile(
        text, start, werte, PICO, text[start:].splitlines()[0])["befunde"]]
    assert "intervention" not in codes
