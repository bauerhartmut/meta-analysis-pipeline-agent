"""Tests fuer den hybriden Betrieb: Statuskette, Freigabe, Oberflaeche."""

from __future__ import annotations

import asyncio
import json
import urllib.error
import urllib.parse
import urllib.request

import pytest

from research_agent.database import Database
from research_agent.meta import review
from research_agent.meta.orchestrator import (
    _korrekturen, _wende_freigaben, run_autonomous_meta_analysis,
)


@pytest.fixture()
def db(tmp_path):
    return Database(str(tmp_path / "lauf.db"))


def test_oberflaeche_startet_ohne_zwischenstand_nicht(tmp_path):
    # Ohne `berichte/review.json` gibt es nichts zu pruefen: der Startbefehl
    # endet mit Hinweis und Code 2, statt eine leere Seite zu zeigen.
    from research_agent.meta import review_ui

    assert review_ui.main([str(tmp_path)]) == 2


def test_oberflaeche_zeigt_zeilen_und_abstinenz():
    from research_agent.meta import review_ui

    html_seite = review_ui.seite({
        "lauf": "Prueflauf", "status": "awaiting_human_review",
        "pico": {"intervention": "Esketamin", "comparison": "Placebo"},
        "zeilen": [{"row_id": "r1", "pmcid": "PMC1", "events": 2,
                    "n_treatment": 25, "events_control": 14, "n_control": 25,
                    "quote": "Uebelkeit 2 14", "ausschnitt": "Tabelle\nUebelkeit 2 14",
                    "verifikation": "ok", "vergleich_gate": "ok"}],
        "abstinenz": [{"source_id": "PMC2", "grund": "keine Tabellenzeile"}],
    })
    assert "Prueflauf" in html_seite
    assert "2/25" in html_seite and "14/25" in html_seite
    assert "<mark>Uebelkeit 2 14</mark>" in html_seite
    assert "keine Tabellenzeile" in html_seite


def test_statuskette_in_der_lauf_db(db):
    lauf = "Frage"
    assert review.aktueller_status(db, lauf) == ""
    review.setze_status(db, lauf, review.STATUS_LAEUFT, "Start")
    review.setze_status(db, lauf, review.STATUS_WARTET, "Pause")
    review.setze_status(db, lauf, review.STATUS_FREIGEGEBEN, "Klick")
    review.setze_status(db, lauf, review.STATUS_FERTIG, "3 Zeilen")
    assert review.aktueller_status(db, lauf) == review.STATUS_FERTIG
    verlauf = [e["status"] for e in review.status_verlauf(db, lauf)]
    assert verlauf == [review.STATUS_LAEUFT, review.STATUS_WARTET,
                       review.STATUS_FREIGEGEBEN, review.STATUS_FERTIG]


def test_unbekannter_status_wird_abgelehnt(db):
    with pytest.raises(ValueError):
        review.setze_status(db, "Frage", "irgendwas")


def test_status_ist_je_lauf_getrennt(db):
    review.setze_status(db, "A", review.STATUS_WARTET)
    review.setze_status(db, "B", review.STATUS_FERTIG)
    assert review.aktueller_status(db, "A") == review.STATUS_WARTET
    assert review.aktueller_status(db, "B") == review.STATUS_FERTIG


def test_entscheidung_letzte_zeile_gewinnt(db):
    review.speichere_entscheidung(db, "Frage", "r1", review.ABGELEHNT, "erst")
    review.speichere_entscheidung(db, "Frage", "r1", review.FREIGEGEBEN, "dann")
    entscheidungen = review.lade_entscheidungen(db, "Frage")
    assert entscheidungen["r1"]["entscheidung"] == review.FREIGEGEBEN
    assert entscheidungen["r1"]["notiz"] == "dann"


def test_unbekannte_entscheidung_wird_abgelehnt(db):
    with pytest.raises(ValueError):
        review.speichere_entscheidung(db, "Frage", "r1", "vielleicht")


def test_offene_zeile_verlaesst_den_pool():
    zeilen = [{"row_id": "r1", "source_id": "pmc:1"},
              {"row_id": "r2", "source_id": "pmc:2"}]
    behalten, weg = _wende_freigaben(
        zeilen, {"r1": {"entscheidung": review.FREIGEGEBEN}}, "hybrid")
    assert [z["row_id"] for z in behalten] == ["r1"]
    assert behalten[0]["freigabe"] == "mensch"
    assert [z["row_id"] for z in weg] == ["r2"]
    assert weg[0]["reason"] == "nicht menschlich freigegeben"


def test_abgelehnte_zeile_traegt_den_grund():
    zeilen = [{"row_id": "r1", "source_id": "pmc:1"}]
    behalten, weg = _wende_freigaben(
        zeilen, {"r1": {"entscheidung": review.ABGELEHNT}}, "hybrid")
    assert behalten == []
    assert weg[0]["reason"] == "menschlich abgelehnt"


def test_autonom_gibt_alle_zeilen_frei():
    zeilen = [{"row_id": "r1"}, {"row_id": "r2"}]
    behalten, weg = _wende_freigaben(zeilen, None, "autonom")
    assert len(behalten) == 2 and weg == []
    assert {z["freigabe"] for z in behalten} == {"automatisch"}
    # Die Eingabe bleibt unveraendert (kein Seiteneffekt auf den Aufrufer).
    assert "freigabe" not in zeilen[0]


def test_korrekturen_nur_markierte_zeilen():
    zustand = {"zeilen": [
        {"row_id": "r1", "korrigiert": True, "events": 2, "n_treatment": 25,
         "events_control": 14, "n_control": 25, "quote": "2/25 vs 14/25",
         "quote_start": 100, "quote_end": 114},
        {"row_id": "r2", "events": 9, "n_treatment": 40}]}
    korrekturen = _korrekturen(zustand)
    assert set(korrekturen) == {"r1"}
    assert korrekturen["r1"]["events"] == 2
    assert korrekturen["r1"]["quote_start"] == 100


def test_review_json_rundlauf(tmp_path):
    zustand = {"lauf": "Frage", "zeilen": [{"row_id": "r1",
                                            "entscheidung": review.OFFEN}]}
    review.schreibe_review(tmp_path, zustand)
    assert review.lade_review(tmp_path)["zeilen"][0]["row_id"] == "r1"
    review.setze_zeilen_entscheidung(tmp_path, "r1", review.FREIGEGEBEN, "ok")
    assert review.lade_review(tmp_path)["zeilen"][0]["entscheidung"] == \
        review.FREIGEGEBEN


def test_kontext_ausschnitt_ist_start_minus_150():
    text = "x" * 500
    ausschnitt = review.kontext_ausschnitt(text, 200, 210)
    assert ausschnitt["ausschnitt_start"] == 50
    assert ausschnitt["ausschnitt_ende"] == 360
    assert len(ausschnitt["ausschnitt"]) == 310


def test_kontext_ohne_span_bleibt_leer():
    ausschnitt = review.kontext_ausschnitt("Text", -1, -1)
    assert ausschnitt["ausschnitt"] == ""
    assert ausschnitt["hinweis"]


def test_unbekannter_modus_bricht_ab(tmp_path):
    with pytest.raises(ValueError):
        asyncio.run(run_autonomous_meta_analysis(
            "Frage", {"population": "x"}, tmp_path, modus="halbautomatisch"))


def test_bearbeitete_zeile_zaehlt_als_freigabe(db):
    review.speichere_entscheidung(db, "Frage", "r1", review.BEARBEITET, "fix")
    zeilen = [{"row_id": "r1", "source_id": "pmc:1"}]
    behalten, weg = _wende_freigaben(
        zeilen, {"r1": {"entscheidung": review.BEARBEITET}}, "hybrid")
    assert [z["row_id"] for z in behalten] == ["r1"]
    assert behalten[0]["freigabe"] == "mensch"
    assert weg == []


def _workbench(tmp_path):
    """Kleiner Lauf mit Volltext-Cache und zwei Studien (eine Abstinenz)."""
    from research_agent.meta import review_ui

    (tmp_path / "berichte").mkdir(parents=True)
    text = ("Studie 1\nTable 1 Delirium\n"
            "| Delirium incidence | 11 | 14 |\nEnde\n")
    db = Database(str(tmp_path / "lauf.db"))
    # Zwei verschiedene Texte: der Volltext-Cache entdoppelt ueber den Hash,
    # gleicher Text wuerde die Quellzuordnung der zweiten Studie ueberschreiben.
    text2 = "Studie 2\n" + text
    db.save_source_text("t1", text, kind="xml", origin_url="", sections=[])
    db.save_source_text("t2", text2, kind="xml", origin_url="", sections=[])
    start = text.index("| Delirium incidence | 11 | 14 |")
    zustand = {
        "lauf": "Workbench", "modus": "hybrid",
        "status": review.STATUS_WARTET,
        "pico": {"intervention": "Wirkstoff", "comparison": "Placebo",
                 "outcome": "Delirium"},
        "zeilen": [{
            "row_id": "r1", "text_id": "t1", "pmcid": "PMC1",
            "titel": "Studie 1", "outcome": "Delirium",
            "events": 11, "n_treatment": 130, "events_control": 14,
            "n_control": 130, "quote": "| Delirium incidence | 11 | 14 |",
            "quote_start": start, "quote_end": start + 30,
            "verifikation": "ok", "vergleich_gate": "ok",
            "entscheidung": review.OFFEN, "ausschnitt": text,
            "ausschnitt_start": 0, "ausschnitt_ende": len(text)}],
        "abstinenz": [{"source_id": "PMC2", "pmcid": "PMC2",
                       "text_id": "t2", "titel": "Studie 2",
                       "grund": "keine Tabellenzeile"}],
    }
    review.schreibe_review(tmp_path, zustand)
    info = review_ui.starte(tmp_path, None, lauf="Workbench",
                            db_pfad=str(tmp_path / "lauf.db"), port=0,
                            blockierend=False, log=lambda *_: None)
    return tmp_path, text, text2, start, info


def _post(url: str, pfad: str, daten: dict):
    anfrage = urllib.request.Request(
        url + pfad, data=json.dumps(daten).encode("utf-8"), method="POST",
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(anfrage, timeout=5) as antwort:
            return antwort.status, json.loads(antwort.read().decode("utf-8"))
    except urllib.error.HTTPError as fehler:
        return fehler.code, json.loads(fehler.read().decode("utf-8"))


def _get(url: str):
    with urllib.request.urlopen(url, timeout=5) as antwort:
        return json.loads(antwort.read().decode("utf-8"))


def test_workbench_liefert_studie_mit_volltext_und_span(tmp_path):
    from research_agent.meta import review_ui

    basis, text, _text2, start, info = _workbench(tmp_path)
    try:
        daten = _get(info["url"] + "api/studie/r1")
        assert daten["zeile"]["row_id"] == "r1"
        assert daten["text"] == text
        zitat = "| Delirium incidence | 11 | 14 |"
        assert daten["spans"]["quote"] == [start, start + len(zitat)]
        assert "<mark>" in daten["snippet_html"]
        # Abstinenz-Studie: kein zeile-Objekt, aber Volltext fuer die Handarbeit.
        abstinenz = _get(info["url"] + "api/studie/abs:PMC2")
        assert abstinenz["zeile"] is None
        assert abstinenz["text"].startswith("Studie 2")
        assert abstinenz["abstinenz"]["grund"] == "keine Tabellenzeile"
    finally:
        review_ui.stoppe(info.get("server"))


def test_workbench_entscheidet_und_poolt(tmp_path):
    from research_agent.meta import review_ui

    basis, _text, _text2, _start, info = _workbench(tmp_path)
    try:
        status, ergebnis = _post(info["url"], "api/entscheidung", {
            "row_id": "r1", "entscheidung": review.FREIGEGEBEN})
        assert status == 200 and ergebnis["ok"]
        assert ergebnis["geprueft"] == 1 and ergebnis["gesamt"] == 1
        assert ergebnis["pool"]["k"] == 1
        # Bearbeitete Zeile: neue Zahlen, Zitat bleibt belegt.
        status, ergebnis = _post(info["url"], "api/entscheidung", {
            "row_id": "r1", "entscheidung": review.BEARBEITET,
            "events": 12, "n_treatment": 130, "events_control": 14,
            "n_control": 130, "quote": "| Delirium incidence | 11 | 14 |"})
        assert status == 200 and ergebnis["ok"]
    finally:
        review_ui.stoppe(info.get("server"))
    gespeichert = review.lade_review(basis)
    zeile = gespeichert["zeilen"][0]
    assert zeile["entscheidung"] == review.BEARBEITET
    assert zeile["events"] == 12 and zeile["korrigiert"] is True


def test_workbench_lehnt_unbelegtes_zitat_ab(tmp_path):
    from research_agent.meta import review_ui

    basis, _text, _text2, _start, info = _workbench(tmp_path)
    try:
        status, ergebnis = _post(info["url"], "api/zitat", {
            "text_id": "t1", "quote": "diese Zeile steht nicht im Text"})
        assert status == 400 and ergebnis["ok"] is False
        status, ergebnis = _post(info["url"], "api/zitat", {
            "text_id": "t1", "quote": "| Delirium incidence | 11 | 14 |"})
        assert status == 200 and ergebnis["start"] >= 0
    finally:
        review_ui.stoppe(info.get("server"))


def test_workbench_nimmt_zeile_fuer_abstinenz_auf(tmp_path):
    from research_agent.meta import review_ui

    basis, _text, text2, _start, info = _workbench(tmp_path)
    zitat = "| Delirium incidence | 11 | 14 |"
    try:
        status, ergebnis = _post(info["url"], "api/zeile", {
            "source_id": "PMC2", "text_id": "t2", "pmcid": "PMC2",
            "titel": "Studie 2", "outcome": "Delirium",
            "comparison": "Placebo", "events": 11, "n_treatment": 130,
            "events_control": 14, "n_control": 130, "quote": zitat})
        assert status == 200 and ergebnis["ok"], ergebnis
        assert ergebnis["row_id"]
        assert ergebnis["pool"]["k"] == 1
        # Unbelegtes Zitat: keine Zeile.
        status, ergebnis = _post(info["url"], "api/zeile", {
            "source_id": "PMC3", "text_id": "t2", "events": 1,
            "n_treatment": 10, "events_control": 2, "n_control": 10,
            "quote": "steht nicht im Text"})
        assert status == 400 and "fehler" in ergebnis
    finally:
        review_ui.stoppe(info.get("server"))
    gespeichert = review.lade_review(basis)
    assert len(gespeichert["zeilen"]) == 2
    neu = gespeichert["zeilen"][1]
    assert neu["entscheidung"] == review.BEARBEITET
    assert neu["quote"] == zitat
    assert text2[neu["quote_start"]:neu["quote_end"]] == zitat


def test_oberflaeche_zeigt_zeilen_und_speichert_entscheidung(tmp_path):
    from research_agent.meta import review_ui

    (tmp_path / "berichte").mkdir(parents=True)
    text = "Die Studie nennt 2/25 gegen 14/25."
    start = text.index("2/25")
    zustand = {
        "lauf": "Frage", "modus": "hybrid",
        "pico": {"intervention": "Wirkstoff", "comparison": "Placebo"},
        "zeilen": [{
            "row_id": "r1", "source_id": "pmc:1", "pmcid": "1", "jahr": 2020,
            "outcome": "Event", "events": 2, "n_treatment": 25,
            "events_control": 14, "n_control": 25, "est": -1.2, "se": 0.4,
            "quote": "2/25", "quote_start": start, "quote_end": start + 4,
            "verifikation": "ok", "vergleich_gate": "ok",
            "entscheidung": review.OFFEN,
            "ausschnitt": text, "ausschnitt_start": 0,
            "ausschnitt_ende": len(text)}]}
    review.schreibe_review(tmp_path, zustand)

    info = review_ui.starte(tmp_path, None, lauf="Frage", db_pfad="",
                            port=0, blockierend=False, log=lambda *_: None)
    try:
        with urllib.request.urlopen(info["url"], timeout=5) as antwort:
            seite = antwort.read().decode("utf-8")
        assert antwort.status == 200
        assert "r1" in seite
        assert "<mark>" in seite
        daten = urllib.parse.urlencode(
            {"row_id": "r1", "entscheidung": review.FREIGEGEBEN}).encode()
        anfrage = urllib.request.Request(info["url"] + "entscheidung",
                                         data=daten, method="POST")
        with urllib.request.urlopen(anfrage, timeout=5) as antwort:
            antwort.read()
    finally:
        review_ui.stoppe(info.get("server"))
    gespeichert = json.loads(
        (tmp_path / "berichte" / "review.json").read_text(encoding="utf-8"))
    assert gespeichert["zeilen"][0]["entscheidung"] == review.FREIGEGEBEN
