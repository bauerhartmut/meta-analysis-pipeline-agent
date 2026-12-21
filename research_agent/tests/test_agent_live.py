"""Tests fuer das Agent-Fenster: Live-Bild, Huelle um das Modell, Endpunkte.

Alles ohne Netz und ohne echtes Modell: die Huelle bekommt ein Fake-LLM, die
Endpunkte laufen gegen ein Projekt in `tmp_path`.
"""

from __future__ import annotations

import asyncio
import json
import sqlite3
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

from research_agent.meta import agent_live, agent_ui, projects, studio_ui


def test_agent_live_schreibt_schnappschuss_und_ereignisse(tmp_path):
    live = agent_live.AgentLive(
        tmp_path, lauf_id="L1", thema="Frage", pico={"outcome": "Schmerz"},
        modell="m1", modus="hybrid")
    live.starte_holen([{"pmcid": "PMC1", "titel": "Erste", "jahr": 2024}])
    live.volltext_geholt("PMC1", True)
    live.starte_lesen([{"pmcid": "PMC1", "titel": "Erste", "jahr": 2024}])
    live.oeffne_studie("PMC1", "tid1", titel="Erste", jahr=2024, zeichen=5000,
                       lesezeichen=1200, leseherkunft="Ergebnisfenster",
                       lese_start=800, lese_ende=2000)
    auftrag = {"system": "Du liest", "user": "Text", "system_zeichen": 9,
               "user_zeichen": 4}
    nr = live.aufruf_start(1, auftrag)
    assert nr == 1
    live.aufruf_ende(nr, {"effects": [{"outcome": "Schmerz", "effect": 0.5,
                                       "quote": "p = 0.01"}]}, dauer_ms=1200)
    live.schliesse_studie("PMC1", [{
        "outcome": "Schmerz", "effect": 0.5, "quote": "p = 0.01",
        "quote_start": 10, "quote_end": 19, "extraction_pass": 1,
        "rejection_reason": "", "disputed": 0}], aufrufe=1)

    daten = json.loads((tmp_path / "berichte" / "agent_live.json")
                       .read_text(encoding="utf-8"))
    assert daten["schema"] == agent_live.SCHEMA
    assert daten["phase"] == "Zahlen auslesen"
    assert daten["studien"][0]["status"] == "gelesen"
    assert daten["studien"][0]["lese_start"] == 800
    assert daten["studien"][0]["lese_ende"] == 2000
    assert daten["studien"][0]["aufrufe"][0]["pass"] == 1
    assert daten["studien"][0]["aufrufe"][0]["zeilen"][0]["outcome"] == "Schmerz"
    assert daten["studien"][0]["gespeichert"][0]["status"] == "belegt"
    assert daten["zaehler"] == {"aufrufe": 1, "gelesen": 1, "zeilen": 1}
    assert daten["aktuell"]["pmcid"] == "PMC1"
    assert len(daten["ereignisse"]) >= 5
    roh = (tmp_path / "berichte" / "agent_live.jsonl").read_text(
        encoding="utf-8").strip().splitlines()
    assert len(roh) == len(daten["ereignisse"])


def test_gespeicherte_zeile_status():
    basis = {"outcome": "X", "quote": "q", "extraction_pass": 2}
    assert agent_live.gespeicherte_zeile(
        dict(basis, quote_start=3, quote_end=4))["status"] == "belegt"
    assert agent_live.gespeicherte_zeile(
        dict(basis, quote_start=-1, quote_end=-1))["status"] == "zitat_fehlt"
    abgelehnt = agent_live.gespeicherte_zeile(
        dict(basis, quote_start=3, quote_end=4, rejection_reason="kein Effekt"))
    assert abgelehnt["status"] == "abgelehnt"
    assert abgelehnt["rejection_reason"] == "kein Effekt"


def test_live_llm_haelt_aufruf_und_rohzeilen_fest(tmp_path):
    live = agent_live.AgentLive(tmp_path)
    live.starte_lesen([{"pmcid": "PMC1", "titel": "T", "jahr": 2020}])
    live.oeffne_studie("PMC1", "tid")

    class FakeLLM:
        def __init__(self):
            self.aufrufe = []

        async def chat_json(self, messages, **kwargs):
            self.aufrufe.append(kwargs)
            return {"effects": [{"outcome": "X", "effect": 1.0, "quote": "q"}]}

    fake = FakeLLM()
    huelle = agent_live.LiveLLM(fake, live)
    msgs = [
        {"role": "system", "content": "You are an INDEPENDENT SECOND READER."},
        {"role": "user", "content": "Text der Studie"},
    ]
    ergebnis = asyncio.run(huelle.chat_json(msgs, temperature=0.4, max_tokens=100))
    assert ergebnis["effects"][0]["outcome"] == "X"
    assert fake.aufrufe[0]["temperature"] == 0.4
    daten = json.loads((tmp_path / "berichte" / "agent_live.json")
                       .read_text(encoding="utf-8"))
    call = daten["aktuell"]["call"]
    assert call["pass"] == 2 and call["status"] == "fertig"
    assert call["zeilen"][0]["outcome"] == "X"
    assert call["zeilen"][0]["status"] == "roh"
    assert call["auftrag"]["user"] == "Text der Studie"
    assert "effects" in call["antwort"]
    assert call["dauer_ms"] is not None

    class Leer:
        async def chat_json(self, messages, **kwargs):
            return []

    huelle_leer = agent_live.LiveLLM(Leer(), live)
    ergebnis_leer = asyncio.run(huelle_leer.chat_json(msgs))
    assert ergebnis_leer == []
    daten = json.loads((tmp_path / "berichte" / "agent_live.json")
                       .read_text(encoding="utf-8"))
    leer_call = daten["studien"][0]["aufrufe"][-1]
    assert leer_call["zeilen"] == []
    assert leer_call["antwort"] == "[]"

    class Boese:
        async def chat_json(self, messages, **kwargs):
            raise RuntimeError("kaputt")

    huelle2 = agent_live.LiveLLM(Boese(), live)
    with pytest.raises(RuntimeError):
        asyncio.run(huelle2.chat_json(msgs))
    daten = json.loads((tmp_path / "berichte" / "agent_live.json")
                       .read_text(encoding="utf-8"))
    assert daten["aktuell"]["call"]["status"] == "fehler"
    assert "kaputt" in daten["aktuell"]["call"]["fehler"]


def test_antwort_text_kuerzt_und_bleibt_lesbar():
    lang = "x" * 3000
    assert agent_live._antwort_text(lang).endswith("…")
    assert len(agent_live._antwort_text(lang)) <= agent_live.MAX_ANTWORT + 2
    assert agent_live._antwort_text(None) == ""
    assert agent_live._antwort_text({"effects": [], "reason": "keine Zahlen"}) == \
        '{"effects": [], "reason": "keine Zahlen"}'


def test_pass_nummer_kommt_aus_dem_systemprompt():
    def msgs(text):
        return [{"role": "system", "content": text}]

    assert agent_live.pass_nummer(msgs("You read effect sizes")) == 1
    assert agent_live.pass_nummer(msgs("You are an INDEPENDENT SECOND READER")) == 2
    assert agent_live.pass_nummer(msgs("You are an INDEPENDENT THIRD READER")) == 3
    assert agent_live.pass_nummer([]) == 1


def test_agent_endpunkte_liefern_stand_volltext_und_seite(tmp_path):
    basis = tmp_path / "projekte"
    basis.mkdir()
    projekt = projects.neues_projekt("Agentprobe", these="Wirkt X?", basis=basis)
    lauf = Path(projekt["pfad"]) / "laeufe" / "20260101_000000"
    (lauf / "berichte").mkdir(parents=True)
    (lauf / "fulltext").mkdir()
    live = agent_live.AgentLive(lauf, lauf_id=lauf.name, thema="Wirkt X?")
    live.starte_lesen([{"pmcid": "PMC123", "titel": "Titel", "jahr": 2024}])
    live.oeffne_studie("PMC123", "tid1", titel="Titel", jahr=2024,
                       zeichen=24, lesezeichen=24)
    conn = sqlite3.connect(str(lauf / "lauf.db"))
    conn.execute("create table source_texts (id text, source_id text, text text)")
    conn.execute("insert into source_texts values (?,?,?)",
                 ("tid1", "pmc:PMC123", "Der Text mit r = 0.30."))
    conn.commit()
    conn.close()

    info = studio_ui.starte(port=0, blockierend=False, basis=basis,
                            secrets_pfad=tmp_path / "s.json")
    kennung = urllib.parse.quote(projekt["slug"], safe="")
    try:
        with urllib.request.urlopen(
                "%sapi/projekte/%s/agent" % (info["url"], kennung), timeout=10) as r:
            stand = json.loads(r.read())
        assert stand["studien"][0]["pmcid"] == "PMC123"
        assert stand["thema"] == "Wirkt X?"
        assert "lauf" in stand
        with urllib.request.urlopen(
                "%sapi/projekte/%s/agent/text?pmcid=PMC123"
                % (info["url"], kennung), timeout=10) as r:
            text = json.loads(r.read())
        assert "r = 0.30" in text["text"]
        assert text["text_id"] == "tid1"
        with urllib.request.urlopen(
                "%sagent/%s" % (info["url"], kennung), timeout=10) as r:
            seite = r.read().decode("utf-8")
        assert "Agent-Fenster" in seite and "mark-anzahl" in seite
        with pytest.raises(urllib.error.HTTPError):
            urllib.request.urlopen(
                "%sapi/projekte/%s/agent/text?pmcid=../../x"
                % (info["url"], kennung), timeout=10)
    finally:
        info["server"].shutdown()


def test_studio_seite_hat_agent_rahmen():
    seite = studio_ui.seite()
    assert 'id="st-agent"' in seite
    assert "/agent/" in seite
    assert "st-agent-hinweis" in seite
    agent_seite = agent_ui.seite("probe")
    assert "ausserhalb" in agent_seite
    assert "lese_start" in agent_seite
