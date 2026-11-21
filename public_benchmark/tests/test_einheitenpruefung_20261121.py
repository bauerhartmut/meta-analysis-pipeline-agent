"""Tests der festen Einheitenpruefung fuer Ereigniszahlen (21.11.2026).

Geprueft wird die Regel aus `einheitenpruefung_20261121.py`: nur nicht
ganzzahlige Werte im Feld `*_events` werden als Anteil oder Prozent gelesen und
mit der vorhergesagten Gruppengroesse in eine Zaehlung umgerechnet. Ganzzahlige
Zaehlungen und Mittelwerte bleiben unberuehrt; ohne Gruppengroesse oder bei
unpassendem Produkt wird nicht korrigiert. Dazu kommt die Gesamtbilanz des
echten Laufs, damit die Aussage "17 korrigiert, 0 gebrochen" belegt ist.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

HIER = Path(__file__).resolve().parent
BENCH = HIER.parent
ANALYSE = BENCH / "extended_benchmark" / "analysis" / "benchmark_recovery_20261121"
sys.path.insert(0, str(ANALYSE))

from einheitenpruefung_20261121 import lade, messe, pruefe_record  # noqa: E402

ZELLE = lambda feld, arm, wert: {"field": feld, "arm": arm, "value": wert}  # noqa: E731


def zeile(zellen: list[tuple[str, str, float]]) -> dict:
    return {"record_id": "r", "predicted": {"cells": [ZELLE(f, a, w) for f, a, w in zellen]}}


def test_prozent_wird_mit_der_gruppengroesse_zur_anzahl() -> None:
    korrekturen, _ = pruefe_record(zeile([
        ("intervention_group_size", "intervention", 40),
        ("intervention_events", "intervention", 42.5),
    ]))
    assert len(korrekturen) == 1
    k = korrekturen[0]
    assert (k["alt"], k["neu"], k["modus"]) == (42.5, 17.0, "prozent")


def test_anteil_rundet_halbe_einheiten_auf() -> None:
    """0,1 x 6885 = 688,5: kaufmaennisch 689, nicht 688 wie bei round()."""
    korrekturen, _ = pruefe_record(zeile([
        ("comparator_group_size", "comparator", 6885),
        ("comparator_events", "comparator", 0.1),
    ]))
    assert [k["neu"] for k in korrekturen] == [689.0]
    assert korrekturen[0]["modus"] == "anteil"


def test_ganzzahlige_zaehlung_bleibt_unberuehrt() -> None:
    korrekturen, zaehler = pruefe_record(zeile([
        ("intervention_group_size", "intervention", 40),
        ("intervention_events", "intervention", 12),
    ]))
    assert korrekturen == []
    assert zaehler["ganzzahlig_unberuehrt"] == 1
    assert zaehler["nicht_ganzzahlig"] == 0


def test_ohne_gruppengroesse_keine_korrektur() -> None:
    korrekturen, zaehler = pruefe_record(zeile([
        ("intervention_events", "intervention", 65.5),
    ]))
    assert korrekturen == []
    assert zaehler["ohne_gruppengroesse"] == 1


def test_unpassendes_produkt_wird_verworfen() -> None:
    """19,4 % von 10 sind 1,94 - das passt nicht zu einer Zaehlung."""
    korrekturen, zaehler = pruefe_record(zeile([
        ("intervention_group_size", "intervention", 10),
        ("intervention_events", "intervention", 19.4),
    ]))
    assert korrekturen == []
    assert zaehler["produkt_passt_nicht"] == 1


def test_mittelwerte_werden_nicht_angefasst() -> None:
    """Die x100-Skalierung der Mittelwerte ist ohne Einheitenfeld nicht pruefbar."""
    korrekturen, zaehler = pruefe_record(zeile([
        ("intervention_group_size", "intervention", 10),
        ("intervention_mean", "intervention", 82.0),
    ]))
    assert korrekturen == []
    assert zaehler["ereigniszellen"] == 0


def test_gruppengroesse_muss_ganzzahlig_sein() -> None:
    korrekturen, zaehler = pruefe_record(zeile([
        ("intervention_group_size", "intervention", 40.5),
        ("intervention_events", "intervention", 42.5),
    ]))
    assert korrekturen == []
    assert zaehler["ohne_gruppengroesse"] == 1


def test_gesamtbilanz_des_hybridlaufs() -> None:
    """Der gemessene Lauf: 26 Korrekturen, 17 richtig, keine richtige Zelle gebrochen."""
    bericht = ANALYSE / "einheitenpruefung_20261121.json"
    if not bericht.exists():
        pytest.skip("Bericht fehlt")

    daten = json.loads(bericht.read_text(encoding="utf-8"))
    hybrid = daten["vergleich"]["hybrid"]
    assert hybrid["korrekturen"] == 26
    assert hybrid["fp_zu_tp"] == 17
    assert hybrid["richtige_zelle_gebrochen"] == 0
    assert hybrid["bleibt_falsch"] == 2
    assert hybrid["ohne_goldschluessel"] == 1
    assert hybrid["record_ohne_gold"] == 6

    vierzig = daten["zusammensetzung_40"]
    assert (vierzig["gesamt"], vierzig["ereigniszellen"], vierzig["mittel_oder_streuung"]) == (40, 31, 9)
    assert vierzig["von_der_regel_erfasst"] == 24
    assert vierzig["von_der_regel_korrigiert"] == 17


def test_f1_wirkung_ist_klein_aber_positiv() -> None:
    bericht = ANALYSE / "einheitenpruefung_20261121.json"
    if not bericht.exists():
        pytest.skip("Bericht fehlt")

    daten = json.loads(bericht.read_text(encoding="utf-8"))
    ende = daten["f1_wirkung"]["end_to_end"]
    assert ende["vorher"]["f1"] == pytest.approx(0.7661, abs=1e-3)
    assert ende["nachher"]["f1"] == pytest.approx(0.7725, abs=1e-3)
    assert (ende["vorher"]["tp"], ende["nachher"]["tp"]) == (2014, 2031)
    assert (ende["vorher"]["fp"], ende["nachher"]["fp"]) == (471, 454)


def test_regel_ist_reine_funktion_ohne_goldzugriff() -> None:
    """pruefe_record liest nur die Vorhersagezeile, nie das Gold."""
    quelle = (ANALYSE / "einheitenpruefung_20261121.py").read_text(encoding="utf-8")
    kopf, _, rumpf = quelle.partition("def pruefe_record")
    funktion = rumpf.partition("\ndef ")[0]
    assert "gold" not in funktion
    assert "record" not in funktion.replace("record_id", "").replace("pruefe_record", "")
