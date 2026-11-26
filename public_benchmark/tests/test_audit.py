"""Tests fuer das Registerkontext-Audit (Auftrag P4).

Alle fuenf Statuswerte, Rollenvertauschung, unabhaengige Erfassung von Register
und Tabelle, Zeitpunkt-Herkunft und die Prioritaetsreihenfolge.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

BENCH = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BENCH))

from extended_benchmark.xmlkandidaten import lade_dokument  # noqa: E402
from extended_benchmark.zuordnung import baue_graph  # noqa: E402
from extended_benchmark.zuordnung.kontext_audit import (  # noqa: E402
    klassifiziere,
    erfasse_register,
    erfasse_tabelle,
    inventar,
    prioritaet,
)

MODUL = BENCH / "extended_benchmark" / "zuordnung" / "kontext_audit.py"


def _tabellen(tmp_path: Path, *tabellen: str, captions: tuple[str, ...] = ()):
    teile = []
    for i, tabelle in enumerate(tabellen):
        caption = captions[i] if i < len(captions) else ""
        teile.append(f'<table-wrap id="t{i + 1}"><label>Table {i + 1}</label>'
                     f"<caption><p>{caption}</p></caption>{tabelle}</table-wrap>")
    xml = f"<article><body><sec><title>Results</title>{''.join(teile)}</sec></body></article>"
    p = tmp_path / "PMC1.xml"
    p.write_text(xml, encoding="utf-8")
    dok = lade_dokument(p)
    return [erfasse_tabelle(baue_graph(t)) for t in dok.tabellen]


def _record(intervention: str, comparator: str, outcome: str = "") -> dict:
    return {"record_id": "yun:1", "dokument": "PMC1", "intervention": intervention,
            "comparator": comparator, "outcome": outcome}


ARME = ("<table><thead><tr><th>Outcome</th><th>Intervention</th><th>Control</th>"
        "</tr></thead><tbody><tr><td>Body mass index</td><td>12.4</td><td>15.2</td>"
        "</tr></tbody></table>")


# --------------------------------------------------------------------------
# P4a Erfassung
# --------------------------------------------------------------------------


def test_register_und_tabelle_getrennt_erfasst(tmp_path: Path) -> None:
    tabellen = _tabellen(tmp_path, ARME, captions=("Body mass index",))
    register = erfasse_register(_record("Intervention", "Control", "Body mass index"))
    assert register["intervention"] == "Intervention" and register["quelle"].startswith("record:")
    armtexte = {k.text for k in tabellen[0]["armkandidaten"]}
    assert {"Intervention", "Control"} <= armtexte
    assert tabellen[0]["caption"] == "Body mass index"


def test_inventar_traegt_fundstellen(tmp_path: Path) -> None:
    tabellen = _tabellen(tmp_path, ARME, captions=("Body mass index",))
    daten = inventar(_record("Intervention", "Control", "Body mass index"), tabellen)
    assert daten["register"]["comparator"] == "Control"
    assert daten["tabellen"][0]["armkandidaten"][0]["fundstelle"].startswith("PMC1/t1")


def test_zeitpunkte_nur_aus_der_tabelle(tmp_path: Path) -> None:
    tabelle = ("<table><thead><tr><th>Arm</th><th>Mean</th></tr></thead><tbody>"
               "<tr><td>4-month follow-up</td><td></td></tr>"
               "<tr><td>Intervention</td><td>12.4</td></tr>"
               "<tr><td>Control</td><td>15.2</td></tr></tbody></table>")
    tabellen = _tabellen(tmp_path, tabelle)
    befund = klassifiziere(_record("Intervention", "Control"), tabellen)
    assert "4-month follow-up" in befund.zeitpunkte_tabelle
    assert "keinen Zeitpunkt" in befund.zeitpunkte_register


# --------------------------------------------------------------------------
# P4c Klassifikation: alle fuenf Statuswerte
# --------------------------------------------------------------------------


def test_consistent(tmp_path: Path) -> None:
    befund = klassifiziere(_record("Intervention", "Control"), _tabellen(tmp_path, ARME))
    assert befund.arm.status == "consistent"
    assert "identische Normalform" in befund.arm.begruendung


def test_naming_difference(tmp_path: Path) -> None:
    tabelle = ("<table><thead><tr><th>Arm</th><th>Mean</th></tr></thead><tbody>"
               "<tr><td>RTE</td><td>12.4</td></tr>"
               "<tr><td>Placebo</td><td>15.2</td></tr></tbody></table>")
    befund = klassifiziere(_record("Ready-to-eat cereal", "Placebo"),
                           _tabellen(tmp_path, tabelle))
    assert befund.arm.status == "naming_difference"


def test_structural_difference(tmp_path: Path) -> None:
    """Register nennt zwei Arme, die Tabelle nur einen davon."""
    tabelle = ("<table><thead><tr><th>Arm</th><th>Mean</th></tr></thead><tbody>"
               "<tr><td>Control</td><td>15.2</td></tr></tbody></table>")
    befund = klassifiziere(_record("Intensive counselling programme", "Control"),
                           _tabellen(tmp_path, tabelle))
    assert befund.arm.status == "structural_difference"
    assert "ohne Tabellenanker" in befund.arm.begruendung


def test_conflicting_verschmelzung(tmp_path: Path) -> None:
    befund = klassifiziere(_record("Control group", "Control"), _tabellen(tmp_path, ARME))
    assert befund.arm.status == "conflicting"
    assert befund.arm.vertauschung == "verschmelzung"


def test_conflicting_rollen_vertauscht(tmp_path: Path) -> None:
    befund = klassifiziere(_record("Placebo", "Intervention"), _tabellen(tmp_path, ARME))
    assert befund.arm.status == "conflicting"
    assert befund.arm.vertauschung == "rollen_vertauscht"


def test_conflicting_identische_arme(tmp_path: Path) -> None:
    befund = klassifiziere(_record("Control", "control"), _tabellen(tmp_path, ARME))
    assert befund.arm.status == "conflicting"
    assert befund.arm.vertauschung == "identische_arme"


def test_insufficient_evidence_ohne_signal(tmp_path: Path) -> None:
    befund = klassifiziere(_record("Structured psychotherapy", "Enhanced usual care"),
                           _tabellen(tmp_path, ARME))
    assert befund.arm.status == "insufficient_evidence"
    assert "starkes Signal" in befund.arm.begruendung


def test_arm_entscheidet_ueber_den_gesamtstatus(tmp_path: Path) -> None:
    """Arm belegt, Outcome nicht: der Armbefund bleibt sichtbar."""
    tabellen = _tabellen(tmp_path, ARME, captions=("Body mass index",))
    befund = klassifiziere(_record("Intervention", "Control", "Hair cortisol"), tabellen)
    assert befund.arm.status == "consistent"
    assert befund.outcome.status == "insufficient_evidence"
    assert befund.status == "consistent"
    assert befund.arm.kontrolle_im_register is True


# --------------------------------------------------------------------------
# P4b Reihenfolge und Grenzen
# --------------------------------------------------------------------------


def test_prioritaet_nennt_die_beiden_dokumente_zuerst(tmp_path: Path) -> None:
    a = klassifiziere(_record("Intervention", "Control"), _tabellen(tmp_path, ARME))
    b = klassifiziere({**_record("Intervention", "Control"), "dokument": "PMC4319071"},
                      _tabellen(tmp_path, ARME))
    c = klassifiziere({**_record("Intervention", "Control"), "dokument": "PMC5976949"},
                      _tabellen(tmp_path, ARME))
    assert prioritaet(b)[0] == 0 and prioritaet(c)[0] == 1 and prioritaet(a)[0] == 2


def test_auditmodul_bleibt_read_only() -> None:
    """Kein Schreibzugriff, kein Gold, kein Netz im Auditmodul."""
    text = MODUL.read_text(encoding="utf-8").lower()
    for verboten in ("write_text", "open(", "requests", "urllib", "gold_value", "subprocess"):
        assert verboten not in text, f"Auditmodul enthaelt {verboten}"


def test_weitere_arme_derselben_kopfstufe_sind_strukturell(tmp_path: Path) -> None:
    """Drearmige Tabelle, zwei Registerarme: die Armzahl ist eine Strukturfrage."""
    tabelle = ("<table><thead><tr><th>Outcome</th><th>ACCF group</th>"
               "<th>ACVC group</th><th>ACVC-HA group</th></tr></thead><tbody>"
               "<tr><td>Blood loss (ml)</td><td>12.4</td><td>13.1</td><td>14.2</td>"
               "</tr></tbody></table>")
    befund = klassifiziere(
        _record("ACVC-HA - artificial cervical vertebra complex with HA biocoating",
                "ACVC group"), _tabellen(tmp_path, tabelle))
    assert befund.arm.status == "structural_difference"
    assert "weiteren Arm" in befund.arm.begruendung
