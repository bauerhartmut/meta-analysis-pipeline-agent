"""Tests fuer den PDF-Eingabepfad (scripts/pdf_eingabe.py)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS.parent.parent))
sys.path.insert(0, str(SCRIPTS.parent.parent / "public_benchmark"))
sys.path.insert(0, str(SCRIPTS))


def _modul(name: str, datei: str):
    spez = importlib.util.spec_from_file_location(name, SCRIPTS / datei)
    mod = importlib.util.module_from_spec(spez)
    spez.loader.exec_module(mod)
    return mod


P = _modul("pdfeingabe", "pdf_eingabe.py")
EV = _modul("evidenz_unter_test", "evidenz.py")

TEXT = "\n".join([
    "TITLE: Test study",
    "ABSTRACT: A short abstract.",
    "[Table 1.] Baseline characteristics of the study population",
    "Characteristic | Drug A (N = 40) | Placebo (N = 41)",
    "Age — yr | 36±11 | 36±10",
    "Body Size",
    "Height (cm) | 156 (9) | 158 (7)",
    "[Table 2] Outcomes at week 12",
    " | Drug A | Placebo | p value",
    "Change in HbA1c, % (n) | 10.5 (6) | 0 (0) | 0.03",
    "Results were consistent across sites.",
])

RECORD = {
    "record_id": "bmv2:pdf",
    "provenance": {"study_id": "NCT00000002"},
    "document": {"id": "PMC9", "path": ""},
    "context": {"outcome": "Change in HbA1c at week 12", "outcome_type": "continuous",
                "intervention": "Drug A", "comparator": "Placebo"},
    "timepoint": {"target": "Week 12"},
    "gold": {"cells": [{"field": "intervention_mean", "arm": "intervention", "value": 10.5}]},
}


def test_zwei_tabellen_mit_ids_und_captions():
    tabellen = P.tabellen_aus_text(TEXT)
    assert [t["id"] for t in tabellen] == ["Table 1", "Table 2"]
    assert tabellen[0]["caption"].startswith("Baseline characteristics")
    assert tabellen[1]["caption"] == "Outcomes at week 12"


def test_spaltenpfade_und_zeilenlabels():
    t = P.tabellen_aus_text(TEXT)[0]
    assert t["spalten"] == 3
    assert t["spaltenpfade"][0] == "Characteristic"  # Kopf nennt die Labelspalte
    assert t["spaltenpfade"][1] == "Drug A (N = 40)"
    labels = {z["label"]: z["label_quelle"] for z in t["zeilen"]}
    assert labels["Age — yr"] == "spalte1"
    assert labels["Height (cm)"] == "spalte1"
    assert labels["Body Size"] == "sektion"


def test_leere_kopfzelle_bleibt_leerer_spaltenpfad():
    # PMC4300953 druckt ` | Varenicline(n=57) | Placebo(n=55)`: die erste
    # Kopfzelle ist leer, das Markdown nennt sie `Spalte 1` (wie bei JATS).
    t = P.tabellen_aus_text("[Table 1] X\n | Drug A | Placebo\nAge | 36 | 37")[0]
    assert t["spaltenpfade"][0] == ""
    assert t["markdown"].splitlines()[0] == "| Spalte 1 | Drug A | Placebo |"


def test_werte_mit_plusminus_und_klammer_tragen_label():
    # `36±11` und `10.5 (6)` sind keine reinen Zahlen; die JATS-Regel wuerde
    # hier jedes Zeilenlabel verlieren.
    tabellen = P.tabellen_aus_text(TEXT)
    labels = [z["label"] for t in tabellen for z in t["zeilen"]]
    assert "Age — yr" in labels and "Change in HbA1c, % (n)" in labels


def test_markdown_hat_kopf_und_werte():
    markdown = P.tabellen_aus_text(TEXT)[1]["markdown"]
    assert "Drug A" in markdown and "10.5 (6)" in markdown
    assert markdown.splitlines()[0].startswith("| ") and "---" in markdown.splitlines()[1]


def test_prosa_beendet_den_block():
    t = P.tabellen_aus_text(TEXT)[1]
    texte = " ".join(x for zeile in t["raster"] for x in zeile)
    assert "Results were consistent" not in texte


def test_maskierung_entfernt_tabellenzeilen():
    tabellen = P.tabellen_aus_text(TEXT)
    maskiert = P.maskiere(TEXT, tabellen)
    assert "10.5 (6)" not in maskiert
    assert "Results were consistent across sites." in maskiert
    assert "TITLE: Test study" in maskiert


def test_caption_schreibweisen_werden_erkannt():
    for kopf in ("[Table 3]", "[Table 3.]", "[TABLE 3.]", "[Table 3:]", "[Tab. 3]"):
        text = f"{kopf} Irgendwas\nA | B\n1 | 2"
        tabellen = P.tabellen_aus_text(text)
        assert [t["id"] for t in tabellen] == ["Table 3"], kopf


def test_kopfzeile_mit_zahlen_wird_koerperzeile():
    # PMC3606881, Table 2: die colspan-Gruppen fehlen im Text, die Zellenzahl
    # der zweiten Zeile passt nicht zum Kopf -> Koerperzeile, kein Spaltenpfad.
    t = P.tabellen_aus_text("\n".join([
        "[Table 2] Changes in Parameters",
        " | Placebo | Epoetin Alfa | p",
        "n | Baseline | n | Change at 3 months | n | Change at 6 months",
        "Hemoglobin (mg/dL) | 28 | 10.4 (0.9) | 26 | +0.7 (1.0) | 22 | 0.5 (1.0)",
    ]))[0]
    assert t["kopf_zeilen"] == 1
    assert t["spaltenpfade"][1] == "Placebo"
    # Die Zeile bleibt vollstaendig im Raster sichtbar, traegt aber kein Label:
    # sie ist weder Datenzeile noch Spaltenpfad.
    assert "Change at 3 months" in t["markdown"]
    assert t["raster"][1][:2] == ["n", "Baseline"]
    assert t["zeilen"][0]["label"] == ""


def test_gatekeeper_akzeptiert_pdf_tabellen_id():
    t = P.tabellen_aus_text(TEXT)[1]
    zelle = {"field": "intervention_mean", "arm": "intervention", "value": 10.5,
             "timepoint": "", "source_table_id": "Table 2",
             "row_label": "Change in HbA1c, % (n)",
             "col_label": "Drug A", "verbatim_quote": "10.5 (6)"}
    ok, grund, wert = EV.pruefe(zelle, [t])
    assert ok and not grund and wert == 10.5


def test_gatekeeper_akzeptiert_gedruckte_schreibweise():
    t = P.tabellen_aus_text(TEXT)[0]  # gedruckt als "[Table 1.]"
    zelle = {"field": "comparator_mean", "arm": "comparator", "value": 158,
             "timepoint": "", "source_table_id": "Table 1",
             "row_label": "Height (cm)", "col_label": "Placebo (N = 41)",
             "verbatim_quote": "158 (7)"}
    assert EV.pruefe(zelle, [t])[0]
    assert EV.pruefe(dict(zelle, source_table_id="TABLE 1."), [t])[0]


def test_gatekeeper_lehnt_fremde_tabelle_ab():
    t = P.tabellen_aus_text(TEXT)[0]
    zelle = {"field": "comparator_mean", "arm": "comparator", "value": 158,
             "timepoint": "", "source_table_id": "Table 7",
             "row_label": "Height (cm)", "col_label": "Placebo (N = 41)",
             "verbatim_quote": "158 (7)"}
    ok, grund, _ = EV.pruefe(zelle, [t])
    assert not ok and grund == "Tabelle nicht im Dokument"


def test_gatekeeper_akzeptiert_beleg_als_text():
    zelle = {"field": "intervention_mean", "arm": "intervention", "value": 10.5,
             "timepoint": "", "source_table_id": "text", "row_label": "",
             "col_label": "", "verbatim_quote": "HbA1c fell 10.5 points"}
    ok, grund, wert = EV.pruefe(zelle, [])
    assert ok and not grund and wert == 10.5


def test_eingabe_hat_kopf_ziel_felder_und_tabellen():
    eingabe = P.baue_eingabe(RECORD, TEXT, budget=14000)
    assert eingabe["text"].startswith("STUDIE: NCT00000002")
    assert "ZIEL-FELDER" in eingabe["text"] and "intervention_mean" in eingabe["text"]
    assert "(id Table 2)" in eingabe["text"] and "10.5 (6)" in eingabe["text"]
    assert eingabe["tabellen_geparst"] == 2
    assert eingabe["zeichen"] <= 14000


def test_reserve_kennt_die_blocktitel():
    # Die Reserve bildet Zeichen ab, die `jats_eingabe` selbst einsetzt. Aendert
    # sich dort ein Titel, faellt es hier auf und nicht erst im Budget.
    import inspect
    quelle = inspect.getsource(P.JE.baue_eingabe)
    assert P.TITEL_TABELLEN.strip() in quelle
    assert P.TITEL_ABSAETZE.strip() in quelle


def test_budget_haelt_auch_mit_vielen_absaetzen():
    saetze = "\n".join(f"Change in HbA1c week 12 Drug A results line {i} " + "x" * 300
                       for i in range(40))
    eingabe = P.baue_eingabe(RECORD, TEXT + "\n" + saetze, budget=6000)
    assert eingabe["zeichen"] <= 6000


def test_absaetze_enthalten_keine_tabellenzeilen():
    treffer = "Change in HbA1c week 12 Drug A " + "x" * 80
    text = TEXT + "\n" + treffer
    eingabe = P.baue_eingabe(RECORD, text, budget=20000)
    absatzteil = eingabe["text"].split("RELEVANTE ABSAETZE:")[-1]
    assert treffer in absatzteil
    assert "10.5 (6)" not in absatzteil
