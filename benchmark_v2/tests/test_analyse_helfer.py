"""Tests fuer die Helfer der Analyseschritte 46, 47 und 49."""

from __future__ import annotations

import importlib.util
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def _modul(name: str):
    spez = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    modul = importlib.util.module_from_spec(spez)
    spez.loader.exec_module(modul)
    return modul


TAB = _modul("47_goldzellen_in_tabellen")
DET = _modul("49_fehlerursachen_detail")
HOL = _modul("46_jats_xml_holen")


def test_zahlindex_liest_unicode_minus_und_tausenderkomma():
    assert TAB.zahlen("\u22120.063") == [-0.063]
    assert TAB.zahlen("1,508") == [1508.0]
    assert TAB.zahlen("0,063") == [0.063]
    assert TAB.zahlen("4.2 (1.1)") == [4.2, 1.1]
    assert TAB.zahlen("kein Wert") == []


def test_treffer_unterscheidet_vorzeichen():
    assert TAB.trifft(0.063, [0.063]) is True
    assert TAB.trifft(0.063, [-0.063]) is False
    assert TAB.trifft(1508.0, [1508.0]) is True


def test_als_zahl_und_positionen():
    assert DET.als_zahl("\u22122.4") == -2.4
    assert DET.als_zahl("1,508") == 1508.0
    assert DET.als_zahl("abc") is None
    text = "Change from baseline \u22120.063 (0.039) at week 12"
    assert DET.zahl_positionen(text, -0.063) == [text.index("\u22120.063")]


def test_label_im_text_nah_fern_und_leer():
    text = "Teriflunomide 7 mg 41 42 43"
    assert DET.label_im_text(text, 41, "Teriflunomide 7 mg") is True
    assert DET.label_im_text(text, 41, "Placebo") is False
    assert DET.label_im_text(text, 41, "") is None


def test_kandidaten_sind_die_pmcids_mit_xml():
    ids = HOL.kandidaten()
    assert len(ids) == 18
    assert ids == sorted(ids)
    assert all(i.startswith("PMC") for i in ids)
