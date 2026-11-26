"""Tests fuer P5: p-Wert-Spaltenfilter und Armzahlpruefung.

Erfolgskriterien aus dem Auftrag: p-Wert-Spalten werden gesperrt, CI-Spalten
nicht, Armzahl nur auf derselben Kopfstufe, keine neue Armzuordnung, unbekannte
Strukturen fail-closed.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

BENCH = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BENCH))

from extended_benchmark.xmlkandidaten import kandidaten_aus_tabelle, lade_dokument  # noqa: E402
from extended_benchmark.zuordnung import baue_graph, ordne, tabellenkandidaten  # noqa: E402
from extended_benchmark.zuordnung.armzahl import pruefe_armzahl  # noqa: E402
from extended_benchmark.zuordnung.spaltenfilter import (  # noqa: E402
    ist_konfidenzintervall,
    ist_p_wert,
    spaltenart,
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
    return [k for k in kandidaten if k.zeile == zeile and k.spalte == spalte and k.zahl == zahl][0]


# --------------------------------------------------------------------------
# P5a Spaltenfilter
# --------------------------------------------------------------------------


@pytest.mark.parametrize("text", ["p control-GDM1", "p", "P value", "p-value",
                                  "p = 0.04", "p<0.05", "P for trend", "p (group)"])
def test_p_wert_muster(text: str) -> None:
    assert ist_p_wert(text)


@pytest.mark.parametrize("text", ["Protein intake", "PANSS score", "Placebo", "pH value",
                                  "95% CI", "Confidence interval"])
def test_kein_p_wert(text: str) -> None:
    assert not ist_p_wert(text)


def test_ci_wird_erkannt_aber_nicht_gesperrt() -> None:
    assert ist_konfidenzintervall("95% CI")
    assert ist_konfidenzintervall("mean change (95 % confidence interval)")
    assert spaltenart("95% CI") == "konfidenzintervall"
    assert spaltenart("p value") == "p_wert"


def test_zahl_in_p_spalte_wird_nicht_gebunden(tmp_path: Path) -> None:
    tabelle = ("<table><thead><tr><th>Outcome</th><th>Intervention</th>"
               "<th>p control-GDM1</th></tr></thead><tbody>"
               "<tr><td>Body mass index</td><td>12.4</td><td>0.04</td></tr>"
               "</tbody></table>")
    t, g, kand = _tabelle(tmp_path, tabelle, caption="Body mass index")
    z = ordne(_kand(kand, 1, 2, 0.04), g, ["Intervention", "Control"],
              {"intervention": "intervention", "control": "comparator"}, "Body mass index")
    assert z.status == "unbound"
    assert "Vergleichsspalte (p-Wert)" in z.begruendung


def test_zahl_in_ci_spalte_bleibt_bindbar(tmp_path: Path) -> None:
    tabelle = ("<table><thead><tr><th>Outcome</th><th>Intervention (95% CI)</th>"
               "</tr></thead><tbody><tr><td>Body mass index</td><td>12.4</td></tr>"
               "</tbody></table>")
    t, g, kand = _tabelle(tmp_path, tabelle, caption="Body mass index")
    z = ordne(_kand(kand, 1, 1, 12.4), g, ["Intervention", "Control"],
              {"intervention": "intervention", "control": "comparator"}, "Body mass index")
    assert z.status != "unbound" or "Vergleichsspalte" not in z.begruendung


def test_p_spalte_ist_kein_namenskandidat(tmp_path: Path) -> None:
    tabelle = ("<table><thead><tr><th>Outcome</th><th>Intervention</th>"
               "<th>p control-GDM1</th></tr></thead><tbody>"
               "<tr><td>BMI</td><td>12.4</td><td>0.04</td></tr></tbody></table>")
    t, g, _ = _tabelle(tmp_path, tabelle)
    texte = {k.text for k in tabellenkandidaten(g)}
    assert "p control-GDM1" not in texte


# --------------------------------------------------------------------------
# P5b Armzahl
# --------------------------------------------------------------------------


def test_armzahl_abweichung_wird_erkannt(tmp_path: Path) -> None:
    """Drei Armspalten derselben Kopfstufe gegen zwei Registerarme."""
    tabelle = ("<table><thead><tr><th>Outcome</th><th>ACCF group</th>"
               "<th>ACVC group</th><th>ACVC-HA group</th></tr></thead><tbody>"
               "<tr><td>Blood loss (ml)</td><td>12.4</td><td>13.1</td><td>14.2</td>"
               "</tr></tbody></table>")
    t, g, _ = _tabelle(tmp_path, tabelle)
    befund = pruefe_armzahl(g, 3, "ACVC-HA group", 2)
    assert befund.abweichung
    assert len(befund.tabelle_arme) == 3


def test_gleiche_armzahl_ist_ok(tmp_path: Path) -> None:
    tabelle = ("<table><thead><tr><th>Outcome</th><th>Intervention</th>"
               "<th>Control</th></tr></thead><tbody>"
               "<tr><td>Blood loss (ml)</td><td>12.4</td><td>13.1</td></tr>"
               "</tbody></table>")
    t, g, _ = _tabelle(tmp_path, tabelle)
    befund = pruefe_armzahl(g, 1, "Intervention", 2)
    assert befund.status == "ok"


def test_kennzahlspalten_zaehlen_nicht_als_arme(tmp_path: Path) -> None:
    """Mean/SD/CI in derselben Kopfstufe sind keine weiteren Arme."""
    tabelle = ("<table><thead><tr><th>Intervention</th><th>Mean (SD)</th>"
               "<th>95% CI</th></tr></thead><tbody>"
               "<tr><td>12.4</td><td>13.1</td><td>1.0-2.0</td></tr></tbody></table>")
    t, g, _ = _tabelle(tmp_path, tabelle)
    befund = pruefe_armzahl(g, 0, "Intervention", 2)
    assert befund.status == "ok"


def test_armzahl_abweichung_verhindert_bindung(tmp_path: Path) -> None:
    tabelle = ("<table><thead><tr><th>Outcome</th><th>ACCF group</th>"
               "<th>ACVC group</th><th>ACVC-HA group</th></tr></thead><tbody>"
               "<tr><td>Blood loss (ml)</td><td>12.4</td><td>13.1</td><td>14.2</td>"
               "</tr></tbody></table>")
    t, g, kand = _tabelle(tmp_path, tabelle, caption="Blood loss")
    z = ordne(_kand(kand, 1, 3, 14.2), g, ["ACVC-HA group", "ACVC group"],
              {"acvc-ha group": "intervention", "acvc group": "comparator"},
              "Blood loss", registerarme=2)
    assert z.status == "unbound"
    assert "Armzahl-Abweichung" in z.begruendung
    assert z.arm == "intervention"  # keine stille Umschreibung des Arms


def test_ohne_registerarme_wird_nicht_geprueft(tmp_path: Path) -> None:
    tabelle = ("<table><thead><tr><th>Outcome</th><th>ACCF group</th>"
               "<th>ACVC-HA group</th></tr></thead><tbody>"
               "<tr><td>Blood loss (ml)</td><td>12.4</td><td>14.2</td></tr>"
               "</tbody></table>")
    t, g, kand = _tabelle(tmp_path, tabelle, caption="Blood loss")
    z = ordne(_kand(kand, 1, 2, 14.2), g, ["ACVC-HA group", "ACVC group"],
              {"acvc-ha group": "intervention", "acvc group": "comparator"},
              "Blood loss")
    assert "Armzahl" not in z.begruendung


def test_unbekannte_struktur_ist_fail_closed(tmp_path: Path) -> None:
    """Ohne Arm im Kopf bleibt es bei unbound, nicht bei einer Vermutung."""
    tabelle = ("<table><thead><tr><th>Outcome</th><th>Group A</th></tr></thead>"
               "<tbody><tr><td>BMI</td><td>12.4</td></tr></tbody></table>")
    t, g, _ = _tabelle(tmp_path, tabelle)
    befund = pruefe_armzahl(g, 1, "Intervention", 2)
    assert befund.status == "nicht_pruefbar"
