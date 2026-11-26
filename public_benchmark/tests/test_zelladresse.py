"""Tests fuer die deterministische Zelladresse (Pilot B)."""

from __future__ import annotations

import sys
from pathlib import Path

BENCH = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BENCH))

from extended_benchmark.xmlkandidaten import kandidaten_aus_tabelle, lade_dokument  # noqa: E402
from extended_benchmark.zuordnung import baue_graph  # noqa: E402
from extended_benchmark.zuordnung.orientation import bestimme_orientierung  # noqa: E402
from extended_benchmark.zuordnung.zelladresse import (  # noqa: E402
    adressen,
    arm_spalten,
    arm_zeilen,
    beleg_spalten,
    beleg_zeilen,
    zeitpunkt_aus,
)


def _graph(tmp_path: Path, tabelle: str, caption: str = ""):
    xml = ("<article><body><sec><title>Results</title><table-wrap id=\"t1\">"
           f"<label>Table 1</label><caption><p>{caption}</p></caption>{tabelle}"
           "</table-wrap></sec></body></article>")
    p = tmp_path / "PMC1.xml"
    p.write_text(xml, encoding="utf-8")
    t = lade_dokument(p).tabellen[0]
    return t, baue_graph(t)


ARME_ZEILEN = ("<table><thead><tr><th>Time point</th><th>Fruit (pieces) | Mean (SE)</th>"
               "<th>Snacks (pieces) | Mean (SE)</th></tr></thead><tbody>"
               "<tr><td colspan=\"3\">4-month follow-up</td></tr>"
               "<tr><td>Control</td><td>2.84</td><td>2.84</td></tr>"
               "<tr><td>Basic</td><td>2.50</td><td>2.50</td></tr>"
               "</tbody></table>")


def test_arme_in_zeilen_adresse(tmp_path: Path) -> None:
    t, g = _graph(tmp_path, ARME_ZEILEN, caption="Intake")
    o = bestimme_orientierung(g, ["Control", "Basic"])
    assert arm_zeilen(g, "Control") == [2]
    assert beleg_spalten(g, "Snacks (pieces) | Mean (SE)") == [2]
    adressen_liste = adressen(g, o, "Control", "Snacks (pieces) | Mean (SE)")
    assert [(a.zeile, a.spalte) for a in adressen_liste] == [(2, 2)]
    assert adressen_liste[0].zeitpunkt == "4-month follow-up"
    assert adressen_liste[0].quelle_zeitpunkt == "gruppenzeile"


def test_arme_in_spalten_adresse(tmp_path: Path) -> None:
    tabelle = ("<table><thead><tr><th>Variable</th><th>Placebo (40) | Pre</th>"
               "<th>Placebo (40) | Post</th></tr></thead><tbody>"
               "<tr><td>25(OH)D</td><td>12.4</td><td>13.1</td></tr>"
               "<tr><td>IL-2</td><td>7.0</td><td>8.0</td></tr>"
               "</tbody></table>")
    t, g = _graph(tmp_path, tabelle, caption="Serum levels")
    o = bestimme_orientierung(g, ["Placebo", "Vitamin D"])
    assert arm_spalten(g, "Placebo") == [1, 2]
    assert beleg_zeilen(g, "IL-2") == [2]
    adressen_liste = adressen(g, o, "Placebo", "IL-2")
    assert {(a.zeile, a.spalte) for a in adressen_liste} == {(2, 1), (2, 2)}
    assert {a.zeitpunkt for a in adressen_liste} == {"Pre", "Post"}


def test_ohne_beleg_keine_adresse(tmp_path: Path) -> None:
    t, g = _graph(tmp_path, ARME_ZEILEN, caption="Intake")
    o = bestimme_orientierung(g, ["Control", "Basic"])
    assert adressen(g, o, "Control", "voellig anderer text") == []


def test_arm_nicht_in_tabelle_keine_adresse(tmp_path: Path) -> None:
    t, g = _graph(tmp_path, ARME_ZEILEN, caption="Intake")
    o = bestimme_orientierung(g, ["Control", "Basic"])
    assert arm_zeilen(g, "Individual cognition intervention") == []
    assert adressen(g, o, "Individual cognition intervention",
                    "Fruit (pieces) | Mean (SE)") == []


def test_zeitpunkt_ohne_struktur_leer(tmp_path: Path) -> None:
    tabelle = ("<table><thead><tr><th>Variable</th><th>Control</th></tr></thead>"
               "<tbody><tr><td>25(OH)D</td><td>12.4</td></tr></tbody></table>")
    t, g = _graph(tmp_path, tabelle)
    assert zeitpunkt_aus(g, 1, 1) == ("", "")
