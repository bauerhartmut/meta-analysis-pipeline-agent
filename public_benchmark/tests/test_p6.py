"""Tests fuer P6: Zeilenidentitaet statt Konkurrenzaufloesung.

Testkatalog aus dem Auftrag:

* zwei Zeilen mit identischen Merkmalen -> getrennte Identitaeten
* zwei Outcomes / zwei Messzeitpunkte -> keine Zusammenfuehrung
* Gruppenzeile -> Vererbung nur strukturell belegt
* Konkurrent entfernen -> andere Zeile unveraendert
* fehlende Zeilenidentitaet -> nie geraten
* Wiederholung -> identische Ausgabe
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

BENCH = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BENCH))

from extended_benchmark.xmlkandidaten import kandidaten_aus_tabelle, lade_dokument  # noqa: E402
from extended_benchmark.zuordnung import (  # noqa: E402
    baue_graph,
    entdopple,
    ordne,
    zeilenkontext,
)


def _tabelle(tmp_path: Path, tabelle: str, caption: str = ""):
    xml = ("<article><body><sec><title>Results</title><table-wrap id=\"t1\">"
           f"<label>Table 1</label><caption><p>{caption}</p></caption>{tabelle}"
           "</table-wrap></sec></body></article>")
    p = tmp_path / "PMC1.xml"
    p.write_text(xml, encoding="utf-8")
    dok = lade_dokument(p)
    t = dok.tabellen[0]
    return t, baue_graph(t), kandidaten_aus_tabelle(t)


def _kand(kandidaten, zeile: int, spalte: int, zahl: float):
    treffer = [k for k in kandidaten
               if k.zeile == zeile and k.spalte == spalte and k.zahl == zahl]
    assert treffer, f"kein Kandidat Z{zeile} S{spalte} = {zahl}"
    return treffer[0]


ARM = ["Intervention", "Control"]
ROLLEN = {"intervention": "intervention", "control": "comparator"}


def _zeilen(tmp_path: Path, tabelle: str, caption: str = ""):
    t, g, kand = _tabelle(tmp_path, tabelle, caption)
    return g, kand


def test_zwei_zeilen_gleicher_merkmale_bleiben_getrennt(tmp_path: Path) -> None:
    """Gleiches Label, gleicher Arm, verschiedene Zahlen - zwei Zeilen."""
    g, kand = _zeilen(tmp_path,
                      "<table><thead><tr><th>Outcome</th><th>Intervention mean</th>"
                      "<th>Control mean</th></tr></thead><tbody>"
                      "<tr><td>Body mass index</td><td>12.4</td><td>13.1</td></tr>"
                      "<tr><td>Body mass index</td><td>13.1</td><td>14.2</td></tr>"
                      "</tbody></table>", caption="Body mass index")
    a = ordne(_kand(kand, 1, 1, 12.4), g, ARM, ROLLEN, "Body mass index")
    b = ordne(_kand(kand, 2, 1, 13.1), g, ARM, ROLLEN, "Body mass index")
    assert a.zeilenidentitaet and b.zeilenidentitaet
    assert a.zeilenidentitaet != b.zeilenidentitaet

    alt = [ordne(_kand(kand, 1, 1, 12.4), g, ARM, ROLLEN, "Body mass index"),
           ordne(_kand(kand, 2, 1, 13.1), g, ARM, ROLLEN, "Body mass index")]
    entdopple(alt, zeilenidentitaet=False)
    assert [z.status for z in alt] == ["ambiguous", "ambiguous"]  # P2-Stand

    neu = [ordne(_kand(kand, 1, 1, 12.4), g, ARM, ROLLEN, "Body mass index"),
           ordne(_kand(kand, 2, 1, 13.1), g, ARM, ROLLEN, "Body mass index")]
    entdopple(neu)
    assert [z.status for z in neu] == ["bound", "bound"]


def test_zwei_outcomes_werden_nicht_zusammengefuehrt(tmp_path: Path) -> None:
    g, kand = _zeilen(tmp_path,
                      "<table><thead><tr><th>Outcome</th><th>Intervention mean</th>"
                      "<th>Control mean</th></tr></thead><tbody>"
                      "<tr><td>Body mass index</td><td>12.4</td><td>13.1</td></tr>"
                      "<tr><td>Waist circumference</td><td>12.4</td><td>13.1</td></tr>"
                      "</tbody></table>", caption="Study outcomes")
    a = ordne(_kand(kand, 1, 1, 12.4), g, ARM, ROLLEN, "Body mass index")
    b = ordne(_kand(kand, 2, 1, 12.4), g, ARM, ROLLEN, "Waist circumference")
    entdopple([a, b])
    assert a.status == "bound" and b.status == "bound"
    assert a.zeilenidentitaet != b.zeilenidentitaet


def test_zwei_zeitpunkte_werden_nicht_zusammengefuehrt(tmp_path: Path) -> None:
    g, kand = _zeilen(tmp_path,
                      "<table><thead><tr><th>Outcome</th><th>Intervention mean</th>"
                      "<th>Control mean</th></tr></thead><tbody>"
                      "<tr><td colspan=\"3\">4-month follow-up</td></tr>"
                      "<tr><td>Body mass index</td><td>12.4</td><td>13.1</td></tr>"
                      "<tr><td colspan=\"3\">8-month follow-up</td></tr>"
                      "<tr><td>Body mass index</td><td>14.0</td><td>15.0</td></tr>"
                      "</tbody></table>", caption="Body mass index")
    a = ordne(_kand(kand, 2, 1, 12.4), g, ARM, ROLLEN, "Body mass index")
    b = ordne(_kand(kand, 4, 1, 14.0), g, ARM, ROLLEN, "Body mass index")
    entdopple([a, b])
    assert a.zeilenidentitaet != b.zeilenidentitaet
    assert a.gruppe == "4-month follow-up"
    assert b.gruppe == "8-month follow-up"


def test_gruppenzeile_nur_strukturell_belegt(tmp_path: Path) -> None:
    """Einzelzellzeile vor den Daten -> Vererbung; sonst keine."""
    g, kand = _zeilen(tmp_path,
                      "<table><thead><tr><th>Outcome</th><th>Intervention mean</th>"
                      "<th>Control mean</th></tr></thead><tbody>"
                      "<tr><td colspan=\"3\">4-month follow-up</td></tr>"
                      "<tr><td>Body mass index</td><td>12.4</td><td>13.1</td></tr>"
                      "<tr><td>Waist circumference</td><td>7.0</td><td>8.0</td></tr>"
                      "</tbody></table>")
    kontext = zeilenkontext(_kand(kand, 2, 1, 12.4), g)
    assert kontext.gruppe == "4-month follow-up"
    assert kontext.belegt

    g2, kand2 = _zeilen(tmp_path,
                        "<table><thead><tr><th>Outcome</th><th>Intervention mean</th>"
                        "<th>Control mean</th></tr></thead><tbody>"
                        "<tr><td>Body mass index</td><td>12.4</td><td>13.1</td></tr>"
                        "</tbody></table>")
    assert zeilenkontext(_kand(kand2, 1, 1, 12.4), g2).gruppe == ""


def test_konkurrent_entfernen_aendert_andere_zeile_nicht(tmp_path: Path) -> None:
    """P6c: dieselbe Zeile, einmal mit und einmal ohne fremde Zeile."""
    g, kand = _zeilen(tmp_path,
                      "<table><thead><tr><th>Outcome</th><th>Intervention mean</th>"
                      "<th>Control mean</th></tr></thead><tbody>"
                      "<tr><td>Body mass index</td><td>12.4</td><td>13.1</td></tr>"
                      "<tr><td>Body mass index</td><td>13.1</td><td>14.2</td></tr>"
                      "</tbody></table>", caption="Body mass index")
    mit = [ordne(_kand(kand, 1, 1, 12.4), g, ARM, ROLLEN, "Body mass index"),
           ordne(_kand(kand, 2, 1, 13.1), g, ARM, ROLLEN, "Body mass index")]
    entdopple(mit)
    ohne = [ordne(_kand(kand, 1, 1, 12.4), g, ARM, ROLLEN, "Body mass index")]
    entdopple(ohne)
    assert mit[0].status == ohne[0].status == "bound"
    assert mit[0].zeilenidentitaet == ohne[0].zeilenidentitaet
    assert mit[0].begruendung == ohne[0].begruendung


def test_fehlende_zeilenidentitaet_faellt_auf_p2_schluessel_zurueck(
        tmp_path: Path) -> None:
    """Ohne belegte Zeile wird keine Zeile behauptet: groeberer Schluessel."""
    g, kand = _zeilen(tmp_path,
                      "<table><thead><tr><th>Outcome</th><th>Intervention mean</th>"
                      "<th>Control mean</th></tr></thead><tbody>"
                      "<tr><td>Body mass index</td><td>12.4</td><td>13.1</td></tr>"
                      "</tbody></table>", caption="Body mass index")
    z = ordne(_kand(kand, 1, 1, 12.4), g, ARM, ROLLEN, "Body mass index")
    assert z.zeilenidentitaet and z.zeile_belegt
    z.zeile_belegt = False
    z.zeilenidentitaet = ""
    entdopple([z])
    # P2-Verhalten bleibt erhalten, aber die Zuordnung behauptet keine Zeile.
    assert z.status == "bound"
    assert z.zeilenidentitaet == ""


def test_wiederholter_lauf_ist_identisch(tmp_path: Path) -> None:
    g, kand = _zeilen(tmp_path,
                      "<table><thead><tr><th>Outcome</th><th>Intervention mean</th>"
                      "<th>Control mean</th></tr></thead><tbody>"
                      "<tr><td>Body mass index</td><td>12.4</td><td>13.1</td></tr>"
                      "</tbody></table>", caption="Body mass index")

    def lauf() -> str:
        z = ordne(_kand(kand, 1, 1, 12.4), g, ARM, ROLLEN, "Body mass index")
        entdopple([z])
        return json.dumps(z.als_dict(), ensure_ascii=False, sort_keys=True)

    assert lauf() == lauf()


def test_signatur_ohne_zeile_bleibt_grob(tmp_path: Path) -> None:
    """Zwei Zeilen ohne belegte Identitaet kollidieren weiterhin (fail-closed)."""
    g, kand = _zeilen(tmp_path,
                      "<table><thead><tr><th>Outcome</th><th>Intervention mean</th>"
                      "<th>Control mean</th></tr></thead><tbody>"
                      "<tr><td>Body mass index</td><td>12.4</td><td>13.1</td></tr>"
                      "<tr><td>Body mass index</td><td>13.1</td><td>14.2</td></tr>"
                      "</tbody></table>", caption="Body mass index")
    a = ordne(_kand(kand, 1, 1, 12.4), g, ARM, ROLLEN, "Body mass index")
    b = ordne(_kand(kand, 2, 1, 13.1), g, ARM, ROLLEN, "Body mass index")
    for z in (a, b):
        z.zeile_belegt = False
        z.zeilenidentitaet = ""
    entdopple([a, b])
    assert {a.status, b.status} == {"ambiguous"}
