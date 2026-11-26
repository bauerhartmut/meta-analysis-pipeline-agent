"""Tests fuer die goldfreie XML-Kandidatenstufe (Auftrag P1).

Acht Strukturfaelle, Gold-Isolation und die Regression der 20 P0-Anker.
Kein Netz, keine Modellaufrufe, keine Referenzwerte in den Modulen.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

BENCH = Path(__file__).resolve().parents[1]
REPO = BENCH.parent
sys.path.insert(0, str(BENCH))

from extended_benchmark.xmlkandidaten import (  # noqa: E402
    kandidaten_aus_dokument,
    kandidaten_aus_tabelle,
    lade_dokument,
    struktur_bericht,
    zahl_wert,
)

MODULE = BENCH / "extended_benchmark" / "xmlkandidaten"


def _dokument(tmp_path: Path, inhalt: str, name: str = "PMC1.xml"):
    p = tmp_path / name
    p.write_text(inhalt, encoding="utf-8")
    return lade_dokument(p)


def _wrap(tabelle: str, label: str = "<label>Table 1</label>", caption: str = "") -> str:
    return (f'<article><body><sec><title>Results</title><table-wrap id="t1">{label}'
            f"<caption><p>{caption}</p></caption>{tabelle}</table-wrap></sec></body></article>")


def test_einzeiliger_kopf(tmp_path: Path) -> None:
    tabelle = ("<table><thead><tr><th>Measure</th><th>Control</th><th>Treatment</th></tr></thead>"
               "<tbody><tr><td>Surgery time</td><td>12±6</td><td>68±11</td></tr></tbody></table>")
    dok = _dokument(tmp_path, _wrap(tabelle))
    assert dok.status == "ok"
    assert len(dok.tabellen) == 1
    t = dok.tabellen[0]
    assert t.header_zeilen == [0]
    assert t.header_kette(2) == ("Treatment",)
    assert t.abschnitt == "Results"
    kand = kandidaten_aus_tabelle(t)
    assert [(k.zahl, k.spalte, k.header_kette) for k in kand][:2] == [
        (12.0, 1, ("Control",)), (6.0, 1, ("Control",))]


def test_mehrzeiliger_kopf(tmp_path: Path) -> None:
    tabelle = ("<table><thead>"
               "<tr><th>Outcome</th><th>Mean</th><th>Mean</th></tr>"
               "<tr><th></th><th>SE</th><th>SD</th></tr>"
               "</thead><tbody><tr><td>Weight</td><td>2.84 (0.13)</td><td>3.10 (1.20)</td></tr></tbody></table>")
    dok = _dokument(tmp_path, _wrap(tabelle))
    t = dok.tabellen[0]
    assert t.header_zeilen == [0, 1]
    assert t.header_kette(1) == ("Mean", "SE")
    assert t.header_kette(2) == ("Mean", "SD")


def test_verbundene_zellen(tmp_path: Path) -> None:
    tabelle = ("<table><thead>"
               '<tr><th rowspan="2">Measure</th><th colspan="2">Groups</th></tr>'
               "<tr><th>Control</th><th>Treatment</th></tr>"
               "</thead><tbody><tr><td>Weight</td><td>12</td><td>13</td></tr></tbody></table>")
    dok = _dokument(tmp_path, _wrap(tabelle))
    t = dok.tabellen[0]
    assert t.header_kette(0) == ("Measure",)
    assert t.header_kette(1) == ("Groups", "Control")
    assert t.header_kette(2) == ("Groups", "Treatment")


def test_fehlender_kopf(tmp_path: Path) -> None:
    tabelle = "<table><tbody><tr><td>12</td><td>13</td></tr></tbody></table>"
    dok = _dokument(tmp_path, "<article><body>" + tabelle + "</body></article>")
    t = dok.tabellen[0]
    assert t.header_zeilen == []
    assert any("ohne Kopfzeile" in w for w in t.warnungen)
    kand = kandidaten_aus_tabelle(t)
    assert kand and all(k.header_kette == () for k in kand)
    assert all(k.konfidenz < 1.0 for k in kand)


def test_verschachtelte_tabelle(tmp_path: Path) -> None:
    innen = "<table><tbody><tr><td>9</td></tr></tbody></table>"
    tabelle = (f"<table><thead><tr><th>A</th><th>B</th></tr></thead>"
               f"<tbody><tr><td>x{innen}</td><td>4</td></tr></tbody></table>")
    dok = _dokument(tmp_path, _wrap(tabelle))
    t = dok.tabellen[0]
    assert any("verschachtelte Tabelle" in w for w in t.warnungen)
    assert t.spalten_anzahl == 2


def test_defektes_xml(tmp_path: Path) -> None:
    kaputt = _wrap("<table><thead><tr><th>A</th></tr></thead><tbody><tr><td>5</td></tr></tbody></table>")
    kaputt = kaputt.replace("</tbody></table>", "</tbody></table")  # Tag nicht geschlossen
    dok = _dokument(tmp_path, kaputt)
    assert dok.status == "warnung"
    assert any("XML defekt" in w for w in dok.warnungen)
    assert len(dok.tabellen) == 1
    assert dok.tabellen[0].status in ("ok", "warnung")


def test_sonderzeichen_und_kodierung(tmp_path: Path) -> None:
    tabelle = ("<table><thead><tr><th>Wert</th></tr></thead>"
               "<tbody><tr><td>12&#177;6</td></tr><tr><td>7&#8211;9</td></tr></tbody></table>")
    dok = _dokument(tmp_path, _wrap(tabelle))
    t = dok.tabellen[0]
    assert t.zelle(1, 0).text == "12±6"
    assert t.zelle(2, 0).text == "7–9"
    # Ersatzzeichen wird als Warnung gefuehrt, nicht stillschweigend geschluckt.
    dok2 = _dokument(tmp_path, _wrap(tabelle.replace("12&#177;6", "12\ufffd6")), "PMC2.xml")
    assert any("Ersatzzeichen" in w for w in dok2.warnungen)


def test_mehrere_kennzahlen_in_einer_zelle(tmp_path: Path) -> None:
    tabelle = ("<table><thead><tr><th>Arm</th><th>Mean (SD)</th><th>n (%)</th></tr></thead>"
               "<tbody><tr><td>Control</td><td>159.12 (69.24)</td><td>1014 (75.17)</td></tr></tbody></table>")
    dok = _dokument(tmp_path, _wrap(tabelle))
    kand = kandidaten_aus_dokument(dok)
    werte = {(k.spalte, k.zahl) for k in kand}
    assert (1, 159.12) in werte and (1, 69.24) in werte
    assert (2, 1014.0) in werte and (2, 75.17) in werte
    assert all(k.hat_statistik_label for k in kand)
    assert all(k.zeilenlabel == "Control" for k in kand)


def test_zeilenlabel_und_spans_in_datenzeilen(tmp_path: Path) -> None:
    tabelle = ("<table><thead><tr><th>Outcome</th><th>Wert</th></tr></thead><tbody>"
               '<tr><td rowspan="2">Score</td><td>1.1</td></tr>'
               "<tr><td>2.2</td></tr></tbody></table>")
    dok = _dokument(tmp_path, _wrap(tabelle))
    t = dok.tabellen[0]
    kand = kandidaten_aus_tabelle(t)
    assert [k.zahl for k in kand] == [1.1, 2.2]
    # Die ueberdeckte Rasterposition traegt den Zelltext, ist aber kein Anker
    # und liefert deshalb keinen eigenen Kandidaten.
    assert t.zelle(1, 0).rowspan == 2  # Anker in der ersten Datenzeile
    ueberdeckt = t.zelle(2, 0)
    assert ueberdeckt is not None and ueberdeckt.text == "Score"
    assert ueberdeckt.zeilenspanne_start is False
    assert (kand[0].zeile, kand[0].spalte) == (1, 1)
    assert (kand[1].zeile, kand[1].spalte) == (2, 1)


def test_zahl_wert_trenner() -> None:
    assert zahl_wert("2,71") == 2.71
    assert zahl_wert("1,234.5") == 1234.5
    assert zahl_wert("1.234,5") == 1234.5
    assert zahl_wert("12") == 12.0
    assert zahl_wert("x") is None


def test_gold_isolation() -> None:
    """Die Extraktionsmodule duerfen keine Referenzwerte und kein Netz kennen."""
    verboten = ("gold", "records/", "requests", "httpx", "urllib")
    for datei in sorted(MODULE.glob("*.py")):
        quelle = datei.read_text(encoding="utf-8").lower()
        for wort in verboten:
            assert wort not in quelle, f"{datei.name} enthaelt {wort!r}"


def test_struktur_bericht_laeuft(tmp_path: Path) -> None:
    tabelle = ("<table><thead><tr><th>A</th><th>B</th></tr></thead>"
               "<tbody><tr><td>x</td><td>3</td></tr></tbody></table>")
    dok = _dokument(tmp_path, _wrap(tabelle))
    bericht = struktur_bericht([dok])
    assert bericht.dokumente == 1
    assert bericht.tabellen == 1
    assert bericht.kandidaten == 1


ANKER = REPO / "analysis/regression_v2_b6g_20261124/v22o_ableitbarkeit/v22o_b_berechenbarkeit.json"


@pytest.mark.skipif(not ANKER.exists(), reason="P0-Ankerdatei nicht vorhanden")
def test_p0_anker_reproduktion() -> None:
    """Regression: die 20 eingefrorenen Ableitungen bleiben nachrechenbar."""
    from extended_benchmark.derive import Fundstelle, Statistik, Zahl, halbbreite_aus_text, leite_ab

    paar = re.compile(r"(-?\d+(?:[.,]\d+)?)\s*[±(]\s*\(?\s*(-?\d+(?:[.,]\d+)?)")
    daten = json.loads(ANKER.read_text(encoding="utf-8"))
    zeilen = [z for z in daten["zeilen"] if z["status"] == "derived"]
    assert len(zeilen) == 20
    for z in zeilen:
        zelltext = z["fundstelle"].split(" | ")[-1]
        m = paar.search(zelltext)
        assert m, z
        se = m.group(2)
        fund = Fundstelle(z["dokument_id"], "markdown_tabelle", z["label"], zelltext)
        stat = Statistik(z["arm"], {
            "se": Zahl(float(se.replace(",", ".")), fund, halbbreite_aus_text(se)),
            "n": Zahl(float(z["n_aus_gold"]), fund, 0.5),
        })
        neu = leite_ab("standard_deviation", stat)
        assert neu.status == "derived"
        assert abs(neu.wert - z["wert"]) <= 1e-9 * max(1.0, abs(z["wert"]))
