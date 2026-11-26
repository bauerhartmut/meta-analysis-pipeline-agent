"""Tests fuer die strukturelle Zuordnung (Auftrag P2).

Beide Tabellenorientierungen, Arm nur mit Strukturbeleg, Outcome aus Caption,
Zeitpunkt, Statuswerte, Rollen und Gold-Isolation der Zuordnungsmodule.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

BENCH = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BENCH))

from extended_benchmark.xmlkandidaten import kandidaten_aus_tabelle, lade_dokument  # noqa: E402
from extended_benchmark.zuordnung import (  # noqa: E402
    baue_graph,
    binde_arm,
    binde_outcome,
    binde_zeitpunkt,
    bestimme_orientierung,
    ordne,
    rolle_an_position,
    rollen_im_zelltext,
)
from extended_benchmark.evaluation.gold_independent import metriken  # noqa: E402

MODULE = BENCH / "extended_benchmark" / "zuordnung"


def _tabelle(tmp_path: Path, tabelle: str, caption: str = ""):
    xml = (f"<article><body><sec><title>Results</title>"
           f'<table-wrap id="t1"><label>Table 1</label><caption><p>{caption}</p></caption>'
           f"{tabelle}</table-wrap></sec></body></article>")
    p = tmp_path / "PMC1.xml"
    p.write_text(xml, encoding="utf-8")
    dok = lade_dokument(p)
    t = dok.tabellen[0]
    return t, baue_graph(t), kandidaten_aus_tabelle(t)


def _kand(kandidaten, zeile: int, spalte: int, zahl: float):
    return [k for k in kandidaten if k.zeile == zeile and k.spalte == spalte and k.zahl == zahl][0]


def test_orientierung_arme_in_spalten(tmp_path: Path) -> None:
    tabelle = ("<table><thead><tr><th>Outcome</th><th>Intervention</th><th>Control</th></tr></thead>"
               "<tbody><tr><td>Mean</td><td>12.4</td><td>15.2</td></tr></tbody></table>")
    t, g, _ = _tabelle(tmp_path, tabelle)
    o = bestimme_orientierung(g, ["Intervention", "Control"])
    assert o.art == "arme_in_spalten" and o.status == "bound"
    assert o.treffer_kopf >= 2 and o.treffer_zeile == 0


def test_orientierung_arme_in_zeilen(tmp_path: Path) -> None:
    tabelle = ("<table><thead><tr><th>Arm</th><th>Mean</th><th>SD</th></tr></thead><tbody>"
               "<tr><td>Intervention</td><td>12.4</td><td>3.1</td></tr>"
               "<tr><td>Control</td><td>15.2</td><td>4.2</td></tr></tbody></table>")
    t, g, _ = _tabelle(tmp_path, tabelle)
    o = bestimme_orientierung(g, ["Intervention", "Control"])
    assert o.art == "arme_in_zeilen" and o.status == "bound"


def test_kreuztabelle_arm_x_arm(tmp_path: Path) -> None:
    """Arm im Kopf und Arm im Label: Spalte gilt, Kreuzungen werden mehrdeutig."""
    tabelle = ("<table><thead><tr><th>Arm</th><th>Intervention</th><th>Control</th></tr></thead>"
               "<tbody><tr><td>Intervention</td><td>12.4</td><td>0.04</td></tr>"
               "<tr><td>Control</td><td>0.04</td><td>15.2</td></tr></tbody></table>")
    t, g, kand = _tabelle(tmp_path, tabelle)
    o = bestimme_orientierung(g, ["Intervention", "Control"])
    assert o.art == "arme_in_spalten" and o.doppelt
    rollen = {"intervention": "intervention", "control": "comparator"}
    gleich = ordne(_kand(kand, 1, 1, 12.4), g, ["Intervention", "Control"], rollen, "")
    assert gleich.arm_status == "bound" and gleich.arm == "intervention"
    kreuz = ordne(_kand(kand, 1, 2, 0.04), g, ["Intervention", "Control"], rollen, "")
    assert kreuz.arm_status == "ambiguous"


def test_arm_nicht_aus_nachbarschaft(tmp_path: Path) -> None:
    """Die p-Spalte steht neben den Armen, ist aber kein Arm."""
    tabelle = ("<table><thead><tr><th>Outcome</th><th>Intervention</th><th>Control</th><th>p</th>"
               "</tr></thead><tbody><tr><td>Mean</td><td>12.4</td><td>15.2</td><td>0.04</td></tr>"
               "</tbody></table>")
    t, g, kand = _tabelle(tmp_path, tabelle)
    o = bestimme_orientierung(g, ["Intervention", "Control"])
    p_zelle = _kand(kand, 1, 3, 0.04)
    arm = binde_arm(g, p_zelle.zeile, p_zelle.spalte, o, {"intervention": "intervention",
                                                          "control": "comparator"})
    assert arm.arm == "unbekannt"
    assert arm.status == "unbound"
    assert "keinen armnamen" in arm.begruendung.lower()

    arm_ok = binde_arm(g, 1, 1, o, {"intervention": "intervention", "control": "comparator"})
    assert arm_ok.arm == "intervention" and arm_ok.status == "bound"
    assert arm_ok.belege[0].art == "kopf"


def test_arm_aus_zeilenlabel(tmp_path: Path) -> None:
    tabelle = ("<table><thead><tr><th>Arm</th><th>Mean</th></tr></thead><tbody>"
               "<tr><td>Intervention</td><td>12.4</td></tr>"
               "<tr><td>Control</td><td>15.2</td></tr></tbody></table>")
    t, g, _ = _tabelle(tmp_path, tabelle)
    o = bestimme_orientierung(g, ["Intervention", "Control"])
    arm = binde_arm(g, 2, 1, o, {"intervention": "intervention", "control": "comparator"})
    assert arm.arm == "comparator" and arm.status == "bound"
    assert arm.belege[0].art == "zeilenlabel"


def test_outcome_aus_caption(tmp_path: Path) -> None:
    tabelle = ("<table><thead><tr><th>Arm</th><th>Mean (SD)</th></tr></thead><tbody>"
               "<tr><td>Intervention</td><td>12.4 (3.1)</td></tr></tbody></table>")
    t, g, _ = _tabelle(tmp_path, tabelle, caption="Change in body mass index at 12 months")
    o = binde_outcome(g, 1, 1, "Body mass index")
    assert o.status == "bound"
    assert o.belege[0].art == "caption"


def test_outcome_mehrdeutig(tmp_path: Path) -> None:
    tabelle = ("<table><thead><tr><th>Arm</th><th>Mean</th></tr></thead><tbody>"
               "<tr><td>Intervention</td><td>12.4</td></tr></tbody></table>")
    t, g, _ = _tabelle(tmp_path, tabelle, caption="Body mass index at 12 months")
    g.label_je_zeile[1] = "Body mass index follow-up"
    o = binde_outcome(g, 1, 1, "Body mass index")
    assert o.status == "ambiguous"


def test_zeitpunkt(tmp_path: Path) -> None:
    tabelle = ("<table><thead><tr><th>Arm</th><th>Mean</th></tr></thead><tbody>"
               "<tr><td>Intervention</td><td>12.4</td></tr>"
               "<tr><td>Baseline</td><td>11.9</td></tr></tbody></table>")
    t, g, _ = _tabelle(tmp_path, tabelle)
    z1 = binde_zeitpunkt(g, 1, 1)
    assert z1.zeitpunkt == "offen" and z1.status == "unbound"
    z2 = binde_zeitpunkt(g, 2, 1)
    assert z2.zeitpunkt == "baseline" and z2.status == "bound"


def test_validierung_gebunden(tmp_path: Path) -> None:
    tabelle = ("<table><thead><tr><th>Arm</th><th>Mean (SD)</th></tr></thead><tbody>"
               "<tr><td>Intervention</td><td>12.4 (3.1)</td></tr>"
               "<tr><td>Control</td><td>15.2 (4.2)</td></tr></tbody></table>")
    t, g, kand = _tabelle(tmp_path, tabelle, caption="Body mass index at 12 months")
    z = ordne(_kand(kand, 1, 1, 12.4), g, ["Intervention", "Control"],
              {"intervention": "intervention", "control": "comparator"}, "Body mass index")
    assert z.status == "bound"
    assert (z.arm, z.statistik, z.outcome, z.zeitpunkt) == (
        "intervention", "mean", "Body mass index", "follow_up")
    assert z.belege and all(b.art for b in z.belege)


def test_invalid_streuung_als_n(tmp_path: Path) -> None:
    tabelle = ("<table><thead><tr><th>Arm</th><th>n</th></tr></thead><tbody>"
               "<tr><td>Intervention</td><td>12±6</td></tr></tbody></table>")
    t, g, kand = _tabelle(tmp_path, tabelle, caption="Body mass index")
    z = ordne(_kand(kand, 1, 1, 12.0), g, ["Intervention", "Control"],
              {"intervention": "intervention", "control": "comparator"}, "Body mass index")
    assert z.status == "invalid"


def test_zeile_nicht_identifiziert(tmp_path: Path) -> None:
    """Outcome nur in der Caption: alle Zeilen der Tabelle sind gleich plausibel."""
    tabelle = ("<table><thead><tr><th>Outcome</th><th>Intervention (mean)</th>"
               "<th>Control (mean)</th></tr></thead><tbody>"
               "<tr><td>Diarrhea</td><td>0.077</td><td>0.12</td></tr>"
               "<tr><td>Anemia</td><td>0.21</td><td>0.25</td></tr></tbody></table>")
    t, g, kand = _tabelle(tmp_path, tabelle, caption="Anemia prevalence by group")
    z = ordne(_kand(kand, 1, 1, 0.077), g, ["Intervention", "Control"],
              {"intervention": "intervention", "control": "comparator"}, "Anemia")
    assert z.status == "ambiguous"
    assert "Zeile nicht identifiziert" in z.begruendung


def test_gruppenzeile_wird_vererbt(tmp_path: Path) -> None:
    """Eine Einzelzellzeile ueber den Daten gilt fuer die folgenden Zeilen."""
    tabelle = ("<table><thead><tr><th>Time point</th><th>Control mean</th>"
               "<th>Plus mean</th></tr></thead><tbody>"
               "<tr><td>4-month follow-up</td><td></td><td></td></tr>"
               "<tr><td>Control</td><td>12.4</td><td></td></tr>"
               "<tr><td>Plus</td><td></td><td>13.1</td></tr></tbody></table>")
    t, g, kand = _tabelle(tmp_path, tabelle, caption="Body mass index by group")
    assert g.gruppe(2) == "4-month follow-up"
    z = ordne(_kand(kand, 2, 1, 12.4), g, ["Plus", "Control"],
              {"plus": "intervention", "control": "comparator"}, "Body mass index")
    assert z.zeitpunkt == "follow_up"
    assert z.status == "bound", z.begruendung


def test_outcome_im_label_identifiziert_zeile(tmp_path: Path) -> None:
    tabelle = ("<table><thead><tr><th>Outcome</th><th>Intervention (mean)</th>"
               "<th>Control (mean)</th></tr></thead><tbody>"
               "<tr><td>Anemia</td><td>0.21</td><td>0.25</td></tr></tbody></table>")
    t, g, kand = _tabelle(tmp_path, tabelle, caption="Outcome prevalence")
    z = ordne(_kand(kand, 1, 1, 0.21), g, ["Intervention", "Control"],
              {"intervention": "intervention", "control": "comparator"}, "Anemia")
    assert z.status == "bound"


def test_zeitpunkt_im_label_identifiziert_zeile(tmp_path: Path) -> None:
    tabelle = ("<table><thead><tr><th>Month</th><th>Intervention (mean)</th>"
               "<th>Control (mean)</th></tr></thead><tbody>"
               "<tr><td>Baseline</td><td>11.9</td><td>12.1</td></tr>"
               "<tr><td>12 months</td><td>12.4</td><td>12.8</td></tr></tbody></table>")
    t, g, kand = _tabelle(tmp_path, tabelle, caption="Body mass index by group")
    z = ordne(_kand(kand, 2, 1, 12.4), g, ["Intervention", "Control"],
              {"intervention": "intervention", "control": "comparator"}, "Body mass index")
    assert z.status == "bound"
    assert z.zeitpunkt == "follow_up"


def test_klammer_mit_n_im_kopf_ist_keine_stichprobe() -> None:
    rollen = rollen_im_zelltext("20.3 (14.8)", ("Period 1 2004 to 2006 (n = 743)",))
    assert [r for _, r in rollen] == ["unbekannt", "unbekannt"]


def test_rollen() -> None:
    assert rollen_im_zelltext("12.4 (3.1)", ("Mean (SD)",)) == [("12.4", "mean"), ("3.1", "sd")]
    assert rollen_im_zelltext("12±6", ("Mean",))[0] == ("12", "mean")
    assert rollen_im_zelltext("44", ("n",)) == [("44", "n")]
    assert rollen_im_zelltext("34.2%", ("Anything",)) == [("34.2", "percent")]
    assert rolle_an_position("12.4 (3.1)", ("Mean (SD)",), 6) == ("3.1", "sd")


def test_gold_isolation_zuordnung() -> None:
    verboten = ("gold", "records/", "requests", "httpx", "urllib")
    for datei in sorted(MODULE.glob("*.py")):
        quelle = datei.read_text(encoding="utf-8").lower()
        for wort in verboten:
            assert wort not in quelle, f"{datei.name} enthaelt {wort!r}"


def test_metriken_smoke() -> None:
    zeilen = [
        {"status": "bound", "dokument": "PMC1", "tabelle_id": "t1", "arm": "intervention",
         "outcome": "BMI", "zeitpunkt": "baseline", "statistik": "mean", "zahl": 12.4,
         "orientierung": "arme_in_zeilen", "arm_status": "bound", "outcome_status": "bound",
         "zeitpunkt": "baseline", "zeitpunkt_status": "bound", "zeitpunkt_offen": False,
         "begruendung": "ok", "belege": [1, 2]},
        {"status": "ambiguous", "dokument": "PMC1", "tabelle_id": "t1", "arm": "unbekannt",
         "outcome": "BMI", "zeitpunkt": "offen", "statistik": "sd", "zahl": 3.1,
         "orientierung": "arme_in_zeilen", "arm_status": "ambiguous", "outcome_status": "bound",
         "zeitpunkt": "offen", "zeitpunkt_status": "unbound", "zeitpunkt_offen": True,
         "begruendung": "mehrdeutig", "belege": [1]},
    ]
    m = metriken(zeilen)
    assert m["zuordnungen"] == 2
    assert m["abdeckung"] == 0.5
    assert m["mehrdeutigkeitsanteil"] == 0.5
    assert m["unikat_quote"] == 1.0
