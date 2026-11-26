"""Tests fuer die Namensaufloesung (Auftrag P3).

Kandidatenerkennung, jedes starke Signal einzeln, schwache Signale ohne
Bindungswirkung, Konfliktbehandlung und Gold-Isolation.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

BENCH = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BENCH))

from extended_benchmark.xmlkandidaten import lade_dokument  # noqa: E402
from extended_benchmark.zuordnung import (  # noqa: E402
    Namenskandidat,
    Namenszuordnung,
    baue_graph,
    loese_auf,
    pruefe_konflikte,
    signale,
    tabellenkandidaten,
    tokenisiere,
)

MODULE = BENCH / "extended_benchmark" / "zuordnung"
NEU = [MODULE / name for name in ("namen.py", "aehnlichkeit.py", "namensaufloesung.py")]


def _kandidat(text: str, spalte: int = 1, quelle: str = "kopf") -> Namenskandidat:
    return Namenskandidat(text=text, quelle=quelle, dokument="PMC1",
                          tabelle_id="t1", spalte=spalte, detail="Test")


def _tabelle(tmp_path: Path, tabelle: str, caption: str = "", fussnote: str = ""):
    xml = ("<article><body><sec><title>Results</title><table-wrap id=\"t1\">"
           f"<label>Table 1</label><caption><p>{caption}</p></caption>{tabelle}"
           f"{fussnote}</table-wrap></sec></body></article>")
    p = tmp_path / "PMC1.xml"
    p.write_text(xml, encoding="utf-8")
    dok = lade_dokument(p)
    t = dok.tabellen[0]
    return t, baue_graph(t)


# --------------------------------------------------------------------------
# P3a Kandidaten
# --------------------------------------------------------------------------


def test_kandidaten_aus_allen_quellen(tmp_path: Path) -> None:
    tabelle = ("<table><thead><tr><th>Time point</th><th>Control group</th>"
               "<th>Ready-to-eat cereal</th></tr></thead><tbody>"
               "<tr><td>Vegetable intake (servings)</td><td></td><td></td></tr>"
               "<tr><td>Mean (SD)</td><td>12.4 (3.1)</td><td>15.2 (4.2)</td></tr>"
               "</tbody><tfoot><tr><td>RTE = ready-to-eat cereal</td></tr></tfoot></table>")
    t, g = _tabelle(tmp_path, tabelle, caption="Body mass index by group")
    kandidaten = tabellenkandidaten(g)
    quellen = {k.quelle for k in kandidaten}
    assert {"kopf", "zeilenlabel", "gruppenzeile", "caption"} <= quellen
    texte = {k.text for k in kandidaten}
    assert "Control group" in texte and "Body mass index by group" in texte
    # Kennzahlzeilen sind keine Namen.
    assert "Mean (SD)" not in texte
    # Jeder Kandidat hat eine Fundstelle.
    assert all(k.fundstelle and k.dokument for k in kandidaten)


def test_kandidat_traegt_fundstelle(tmp_path: Path) -> None:
    tabelle = ("<table><thead><tr><th>Arm</th><th>Mean</th></tr></thead>"
               "<tbody><tr><td>Control</td><td>12.4</td></tr></tbody></table>")
    t, g = _tabelle(tmp_path, tabelle)
    kandidat = [k for k in tabellenkandidaten(g) if k.text == "Control"][0]
    assert kandidat.fundstelle.startswith("PMC1/t1 Z")
    assert kandidat.detail.startswith("Zeile")


# --------------------------------------------------------------------------
# P3b Signale
# --------------------------------------------------------------------------


def test_identische_normalform_bindet() -> None:
    z = loese_auf("Control group", "comparator", "PMC1",
                  [_kandidat("control"), _kandidat("Placebo", spalte=2)])
    assert z.status == "bound"
    assert z.tabellenname == "control"
    assert any(s.art == "normalisiert" for s in z.signale)


def test_rollensynonym_bindet() -> None:
    z = loese_auf("Usual care", "comparator", "PMC1", [_kandidat("control")])
    assert z.status == "bound"
    assert any(s.art == "synonym" for s in z.signale)


def test_abkuerzung_bindet() -> None:
    z = loese_auf("Ready-to-eat cereal", "intervention", "PMC1",
                  [_kandidat("RTE"), _kandidat("Control", spalte=2)])
    assert z.status == "bound"
    assert z.tabellenname == "RTE"
    assert any(s.art == "abkuerzung" for s in z.signale)


def test_querverweis_bindet() -> None:
    z = loese_auf("High-energy snack intake", "outcome", "PMC1",
                  [_kandidat("High-energy snacks (pieces)"), _kandidat("Fruit", spalte=2)])
    assert z.status == "bound"
    assert any(s.art in ("teilmenge", "normalisiert", "querverweis") for s in z.signale)


def test_nur_token_aehnlichkeit_bindet_nicht() -> None:
    z = loese_auf("Vegetable and fruit consumption", "outcome", "PMC1",
                  [_kandidat("Vegetable intake at month 4")])
    assert z.status == "ambiguous"
    assert "Aehnlichkeit allein bindet nicht" in z.bewertung


def test_position_allein_bindet_nicht() -> None:
    z = loese_auf("Individual cognition processes", "intervention", "PMC1",
                  [_kandidat("Plus"), _kandidat("Basic", spalte=2)])
    assert z.status == "unbound"


def test_zwei_starke_kandidaten_werden_mehrdeutig() -> None:
    z = loese_auf("Control", "comparator", "PMC1",
                  [_kandidat("Control"), _kandidat("Usual care", spalte=2)])
    assert z.status == "ambiguous"
    assert "starkem Signal" in z.bewertung


def test_gleicher_name_in_zwei_tabellen_ist_eine_loesung() -> None:
    a = Namenskandidat("Control", "kopf", "PMC1", "t1", spalte=1)
    b = Namenskandidat("Control", "kopf", "PMC1", "t2", spalte=1)
    z = loese_auf("Control", "comparator", "PMC1", [a, b])
    assert z.status == "bound"
    assert len(z.fundstellen) == 2


def test_leerer_registername_ist_unbound() -> None:
    z = loese_auf("", "intervention", "PMC1", [_kandidat("Plus")])
    assert z.status == "unbound"


def test_tokenisierung_entfernt_einheiten() -> None:
    assert tokenisiere("High-energy snack intake") == tokenisiere("High-energy snacks (pieces)")


# --------------------------------------------------------------------------
# P3c Konflikte
# --------------------------------------------------------------------------


def test_zwei_registerarme_auf_einem_tabellennamen_ist_invalid() -> None:
    a = Namenszuordnung("Control", "comparator", "PMC1", "bound", _kandidat("Control"))
    b = Namenszuordnung("Control group", "intervention", "PMC1", "bound",
                        _kandidat("Control", spalte=2, quelle="zeilenlabel"))
    ergebnis = pruefe_konflikte([a, b])
    assert {z.status for z in ergebnis} == {"invalid"}
    assert all("auch fuer" in z.konflikt for z in ergebnis)


def test_ein_registerarm_auf_zwei_tabellennamen_ist_invalid() -> None:
    a = Namenszuordnung("Plus", "intervention", "PMC1", "bound", _kandidat("Plus"))
    b = Namenszuordnung("Plus", "intervention", "PMC1", "bound", _kandidat("Plus (n=40)"))
    ergebnis = pruefe_konflikte([a, b])
    assert {z.status for z in ergebnis} == {"invalid"}
    assert all("zeigt auf" in z.konflikt for z in ergebnis)


def test_konflikt_laesst_eindeutige_bindung_unberuehrt() -> None:
    a = Namenszuordnung("Control", "comparator", "PMC1", "bound", _kandidat("Control"))
    b = Namenszuordnung("Plus", "intervention", "PMC1", "bound", _kandidat("Plus", spalte=2))
    ergebnis = pruefe_konflikte([a, b])
    assert {z.status for z in ergebnis} == {"bound"}


# --------------------------------------------------------------------------
# Grenzen
# --------------------------------------------------------------------------


def test_keine_goldabhaengigkeit_in_den_neuen_modulen() -> None:
    """Die Aufloesung darf keine Referenzwerte kennen."""
    verboten = ("berechenbarkeit", "gold_value", "zellen_liste", "gold.json")
    for pfad in NEU:
        text = pfad.read_text(encoding="utf-8").lower()
        for wort in verboten:
            assert wort not in text, f"{pfad.name} nennt {wort}"


def test_signale_sind_getrennt_benannt() -> None:
    arten = {s.art for s in signale("Control group", "control")}
    assert {"normalisiert"} <= arten
    arten = {s.art for s in signale("RTE", "Ready-to-eat cereal")}
    assert "abkuerzung" in arten


def test_zahlenkonflikt_verhindert_bindung() -> None:
    """Gleiche Woerter, andere Dosis: kein derselbe Arm."""
    z = loese_auf("etoricoxib 90 mg", "intervention", "PMC1",
                  [_kandidat("Etoricoxib 90 mg (120 mg loading dose)")])
    assert z.status == "invalid"
    assert "Zahlenkonflikt" in z.konflikt


def test_dose_ist_kein_armname() -> None:
    z = loese_auf("macitentan dose of 600 mg", "intervention", "PMC1",
                  [_kandidat("Dose (mg)")])
    assert z.status != "bound"
