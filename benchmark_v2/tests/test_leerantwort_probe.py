"""Tests fuer den Probelauf zu den leeren HTTP-200-Antworten (scripts/44_leerantwort_probe.py)."""

from __future__ import annotations

import importlib.util
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def _probe():
    spez = importlib.util.spec_from_file_location("probe44", SCRIPTS / "44_leerantwort_probe.py")
    modul = importlib.util.module_from_spec(spez)
    spez.loader.exec_module(modul)
    return modul


P = _probe()


def _m(kennung: str, gruppe: str, variante: str, inhalt: bool) -> dict:
    return {"kennung": kennung, "gruppe": gruppe, "variante": variante, "inhalt": inhalt}


def test_identischer_request_leer_ist_nicht_reproduzierbar():
    befund = P.deute([_m("a|v7", "betroffen", "basis", True)])
    assert befund["paare"]["a|v7"]["urteil"] == "nicht_reproduzierbar"
    assert "kein Eingriff" in befund["empfehlungen"][0]


def test_nur_user_variante_liefert_inhalt_ist_gateway_cache():
    zeilen = [
        _m("a|v8", "betroffen", "basis", False),
        _m("a|v8", "betroffen", "user", True),
        _m("a|v8", "betroffen", "stream", False),
        _m("a|v8", "betroffen", "low", False),
    ]
    befund = P.deute(zeilen)
    assert befund["betroffen"] == {"gateway_cache": 1}
    assert "vergleichbar" in befund["empfehlungen"][0]


def test_nur_low_liefert_inhalt_gefaehrdet_die_armvergleichbarkeit():
    zeilen = [
        _m("a|v8", "betroffen", "basis", False),
        _m("a|v8", "betroffen", "user", False),
        _m("a|v8", "betroffen", "stream", False),
        _m("a|v8", "betroffen", "low", True),
    ]
    befund = P.deute(zeilen)
    assert befund["betroffen"] == {"reasoning_budget": 1}
    assert "Armvergleichbarkeit" in befund["empfehlungen"][0]


def test_alle_varianten_leer_ist_grenze_oder_filter():
    zeilen = [_m("a|v7", "betroffen", v, False) for v in P.VARIANTEN]
    befund = P.deute(zeilen)
    assert befund["betroffen"] == {"eingabegrenze_oder_filter": 1}
    assert "Promptlaenge" in befund["empfehlungen"][0]


def test_leeres_kontrollpaar_erzeugt_warnung():
    zeilen = [_m("a|v7", "betroffen", v, False) for v in P.VARIANTEN]
    zeilen += [_m("b|v7", "kontrolle", "basis", False)]
    befund = P.deute(zeilen)
    assert befund["kontrolle_leer"] == ["b|v7"]
    assert "nicht am Record" in befund["warnungen"][0]
    assert befund["paare"]["b|v7"]["gruppe"] == "kontrolle"


def test_verteilung_ist_deterministisch_und_zieht_je_record_einmal():
    paare = [(f"r{i}", "v7") for i in range(10)] + [(f"r{i}", "v8") for i in range(10)]
    auswahl = P.verteilte_kontrolle(paare, 4)
    assert len(auswahl) == 4
    assert len({record_id for record_id, _ in auswahl}) == 4
    assert auswahl == P.verteilte_kontrolle(list(reversed(paare)), 4)


def test_auswahl_ist_ueber_die_arme_ausgeglichen():
    """Sonst waeren Kontrolle und betroffene Gruppe mit dem Arm konfundiert."""
    paare = [(f"r{i}", "v7") for i in range(5)] + [(f"r{i}", "v8") for i in range(15)]
    auswahl = P.verteile_je_arm(paare, 8)
    assert sum(1 for _, arm in auswahl if arm == "v7") == 4
    assert sum(1 for _, arm in auswahl if arm == "v8") == 4
    kontrolle = P.verteilte_kontrolle(paare, 4)
    assert sum(1 for _, arm in kontrolle if arm == "v7") == 2
    assert sum(1 for _, arm in kontrolle if arm == "v8") == 2
    # Fehlt der gewuenschte Arm, wird der vorhandene genommen, nicht der Record verworfen.
    nur_v7 = P.verteilte_kontrolle([(f"r{i}", "v7") for i in range(6)], 2)
    assert [arm for _, arm in nur_v7] == ["v7", "v7"]
