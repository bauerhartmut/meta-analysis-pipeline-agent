"""Tests fuer die Auftrags-Zustandsmaschine (scripts/auftragsstatus.py)."""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import auftragsstatus as Z  # noqa: E402

SCHNELL = Z.Politik(max_versuche=4, leer_max_versuche=2, basis_s=0.0, cap_s=0.0,
                    max_parallel=1, start_parallel=1)


def ohne_warten(_sekunden: float) -> None:
    return None


def test_klassifikation_der_fehlertypen():
    assert Z.klassifiziere({"http_status": 200, "content": "{}"})[0] is Z.Klasse.OK
    assert Z.klassifiziere({"http_status": 200, "content": ""})[0] is Z.Klasse.LEER
    klasse, grund = Z.klassifiziere({"http_status": 200, "content": "", "finish_reason": "length"})
    assert klasse is Z.Klasse.LEER and "length" in grund
    assert Z.klassifiziere({"http_status": 429})[0] is Z.Klasse.VORUEBERGEHEND
    assert Z.klassifiziere({"http_status": 503})[0] is Z.Klasse.VORUEBERGEHEND
    assert Z.klassifiziere({"http_status": 408})[0] is Z.Klasse.VORUEBERGEHEND
    assert Z.klassifiziere({"http_status": 0, "error": "TimeoutError: The read operation timed out"})[0] \
        is Z.Klasse.VORUEBERGEHEND
    assert Z.klassifiziere({"http_status": 401})[0] is Z.Klasse.DAUERHAFT
    assert Z.klassifiziere({"http_status": 400})[0] is Z.Klasse.DAUERHAFT
    assert Z.klassifiziere({"http_status": 404})[0] is Z.Klasse.DAUERHAFT


def test_backoff_bleibt_im_rahmen_und_respektiert_retry_after():
    politik = Z.Politik(basis_s=5.0, cap_s=60.0)
    rnd = random.Random(7)
    for versuch in range(1, 9):
        for _ in range(50):
            w = Z.wartezeit(versuch, None, politik, rnd)
            assert 0.0 <= w <= 60.0
    # Obergrenze waechst exponentiell, bleibt aber unter dem Cap.
    assert Z.wartezeit(1, None, Z.Politik(basis_s=5.0, cap_s=1000.0), random.Random(1)) <= 5.0
    assert Z.wartezeit(5, None, Z.Politik(basis_s=5.0, cap_s=1000.0), random.Random(1)) <= 80.0
    # Ein laengeres Retry-After gewinnt.
    assert Z.wartezeit(1, 30, politik, random.Random(3)) >= 30.0


def test_auftrag_wird_nach_voruebergehenden_fehler_ok():
    folge = [{"http_status": 429, "retry_after": 0}, {"http_status": 500}, {"http_status": 200, "content": "{}"}]
    aufrufe = {"n": 0}

    def ruf(_auftrag):
        aufrufe["n"] += 1
        return folge[min(aufrufe["n"] - 1, len(folge) - 1)]

    auftrag = Z.Auftrag(kennung="r1|v7", record_id="r1", arm="v7")
    bericht = Z.verarbeite([auftrag], ruf, politik=SCHNELL, schlafe=ohne_warten)
    assert bericht.exit_code == 0
    assert auftrag.zustand is Z.Zustand.OK
    assert auftrag.versuche == 3


def test_dauerhafter_fehler_wird_nicht_wiederholt():
    aufrufe = {"n": 0}

    def ruf(_auftrag):
        aufrufe["n"] += 1
        return {"http_status": 401, "content": ""}

    auftrag = Z.Auftrag(kennung="r2|v8", record_id="r2", arm="v8")
    bericht = Z.verarbeite([auftrag], ruf, politik=SCHNELL, schlafe=ohne_warten)
    assert aufrufe["n"] == 1
    assert auftrag.zustand is Z.Zustand.ENDGUELTIG_FEHLGESCHLAGEN
    assert bericht.exit_code == 5


def test_leere_antwort_bekommt_eigenes_limit_und_terminiert():
    """Vier identische Versuche auf HTTP 200 ohne Inhalt sind sinnlos."""
    aufrufe = {"n": 0}

    def ruf(_auftrag):
        aufrufe["n"] += 1
        return {"http_status": 200, "content": "", "finish_reason": "length"}

    auftrag = Z.Auftrag(kennung="r3|v8", record_id="r3", arm="v8")
    bericht = Z.verarbeite([auftrag], ruf, politik=SCHNELL, schlafe=ohne_warten)
    assert aufrufe["n"] == 2  # leer_max_versuche, nicht max_versuche
    assert auftrag.zustand is Z.Zustand.ENDGUELTIG_FEHLGESCHLAGEN
    assert "aufgegeben" in auftrag.grund
    assert bericht.exit_code == 5


def test_ausnahme_wird_zur_klasse_und_nicht_zum_absturz():
    def ruf(_auftrag):
        raise TimeoutError("The read operation timed out")

    auftrag = Z.Auftrag(kennung="r4|v7", record_id="r4", arm="v7")
    Z.verarbeite([auftrag], ruf, politik=SCHNELL, schlafe=ohne_warten)
    assert auftrag.zustand is Z.Zustand.ENDGUELTIG_FEHLGESCHLAGEN
    assert auftrag.versuche == SCHNELL.max_versuche
    assert auftrag.letzte_klasse == Z.Klasse.VORUEBERGEHEND.value
    assert "timeout" in auftrag.grund.lower()


def test_drossel_halbiert_bei_429_und_erholt_langsam():
    d = Z.Drossel(Z.Politik(max_parallel=4, start_parallel=4), erholung_nach=3)
    assert d.ziel == 4
    d.melde(Z.Klasse.VORUEBERGEHEND, 429)
    assert d.ziel == 2
    d.melde(Z.Klasse.VORUEBERGEHEND, 503)
    assert d.ziel == 1
    d.melde(Z.Klasse.VORUEBERGEHEND, 500)
    assert d.ziel == 1  # 500 drosselt nicht und hebt nicht an
    for _ in range(2):
        d.melde(Z.Klasse.OK, 200)
    assert d.ziel == 1
    d.melde(Z.Klasse.OK, 200)
    assert d.ziel == 2


def test_fehlgeschlagene_antwort_wird_beim_neuen_lauf_wieder_geoeffnet(tmp_path: Path):
    """Der alte Runner sah jede geschriebene Zeile als erledigt an."""
    antworten = tmp_path / "antworten.jsonl"
    antworten.write_text(
        json.dumps({"record_id": "a", "arm": "v7", "content": ""}) + "\n"
        + json.dumps({"record_id": "b", "arm": "v7", "content": '{"cells": []}'}) + "\n",
        encoding="utf-8",
    )
    journal = tmp_path / "journal.jsonl"
    journal.write_text(
        json.dumps({"record_id": "a", "arm": "v7", "versuch": 4, "ok": False, "http_status": 0}) + "\n",
        encoding="utf-8",
    )
    zustand = Z.lade_zustand(["a|v7", "b|v7"], journal=journal, antworten=antworten)
    assert zustand["a|v7"]["zustand"] is Z.Zustand.OFFEN
    assert zustand["a|v7"]["versuche_frueher"] == 4
    assert zustand["b|v7"]["zustand"] is Z.Zustand.OK


def test_protokoll_haelt_finish_reason_und_tokens_fest(tmp_path: Path):
    pfad = tmp_path / "aufrufe.jsonl"
    p = Z.Protokoll(pfad)
    auftrag = Z.Auftrag(kennung="r5|v8", record_id="r5", arm="v8", versuche=1)
    p.schreibe(auftrag, {"http_status": 200, "content": "", "finish_reason": "length",
                         "completion_tokens": 8192, "reasoning_tokens": 8000},
               Z.Klasse.LEER, "HTTP 200 ohne Inhalt", naechster_versuch_in_s=0.0, parallelitaet=2)
    zeile = json.loads(pfad.read_text(encoding="utf-8").strip())
    assert zeile["finish_reason"] == "length"
    assert zeile["reasoning_tokens"] == 8000
    assert zeile["completion_tokens"] == 8192
    assert zeile["klasse"] == "leer"
    assert zeile["zustand"] == "offen"
    assert "content" not in zeile and "prompt" not in zeile


def test_inhalt_ohne_lesbares_json_ist_eigener_zustand():
    """Text da, aber kein JSON mit Zellenliste: weder `ok` noch Netzfehler."""
    aufrufe = {"n": 0}

    def liesbar(ergebnis):
        return "{" in str(ergebnis.get("content") or "")

    def ruf(_auftrag):
        aufrufe["n"] += 1
        return {"http_status": 200, "content": "Die Werte sind 12,3 mg gegen 9,8 mg."}

    auftrag = Z.Auftrag(kennung="r6|v8", record_id="r6", arm="v8")
    bericht = Z.verarbeite([auftrag], ruf, politik=SCHNELL, schlafe=ohne_warten,
                           pruefe_inhalt=liesbar)
    assert aufrufe["n"] == 1  # keine identische Wiederholung
    assert auftrag.zustand is Z.Zustand.INHALT_UNLESBAR
    assert auftrag.ist_endgueltig
    assert bericht.exit_code == 7
    zusammenfassung = bericht.als_dict()
    assert zusammenfassung["zaehler"]["inhalt_unlesbar"] == 1
    assert zusammenfassung["unlesbar"][0]["kennung"] == "r6|v8"
    assert zusammenfassung["fehlgeschlagen"] == []


def test_unlesbare_antwort_gilt_beim_start_nicht_als_erledigt(tmp_path: Path):
    antworten = tmp_path / "antworten.jsonl"
    antworten.write_text(
        json.dumps({"record_id": "a", "arm": "v7", "content": "12,3 mg"}) + "\n"
        + json.dumps({"record_id": "b", "arm": "v7", "content": '{"cells": []}'}) + "\n",
        encoding="utf-8",
    )

    def liesbar(ergebnis):
        return "{" in str(ergebnis.get("content") or "")

    zustand = Z.lade_zustand(["a|v7", "b|v7"], antworten=antworten, pruefe_inhalt=liesbar)
    assert zustand["a|v7"]["zustand"] is Z.Zustand.INHALT_UNLESBAR
    assert zustand["b|v7"]["zustand"] is Z.Zustand.OK


def test_journal_replay_klassifiziert_ohne_netz(tmp_path: Path):
    journal = tmp_path / "journal.jsonl"
    zeilen = [
        {"record_id": "a", "arm": "v7", "versuch": 1, "http_status": 0, "ok": False,
         "error": "TimeoutError: The read operation timed out"},
        {"record_id": "a", "arm": "v7", "versuch": 2, "http_status": 200, "ok": False, "error": ""},
        {"record_id": "b", "arm": "v8", "versuch": 1, "http_status": 200, "ok": True, "error": ""},
        {"record_id": "c", "arm": "v8", "versuch": 1, "http_status": 401, "ok": False, "error": ""},
    ]
    journal.write_text("\n".join(json.dumps(z) for z in zeilen) + "\n", encoding="utf-8")
    befund = Z.klassifiziere_journal(journal)
    assert befund["auftraege"] == 3
    assert befund["zaehler"]["ok"] == 1
    assert befund["zaehler"]["leer"] == 1
    assert befund["zaehler"]["dauerhaft"] == 1
