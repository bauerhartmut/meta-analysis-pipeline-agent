"""Waechter des Studios: misst, meldet von selbst und laesst keine falsche Entwarnung stehen."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from research_agent.meta import __main__ as start
from research_agent.meta import literature, projects, studio_ui
from research_agent.meta.copilot import studio_chat as C
from research_agent.meta.copilot import waechter as W

T0 = 1_800_000_000.0


class Faden:
    an = True

    def is_alive(self):
        return self.an


class Lauf:
    """Ein Lauf, dessen Uhr, Dateien und Status der Test stellt."""

    def __init__(self, basis, monkeypatch, name="Schlaf"):
        self.p = projects.neues_projekt(name, basis=basis)
        self.dir = Path(self.p["pfad"]) / "laeufe" / "20260101_000000"
        (self.dir / "berichte").mkdir(parents=True)
        (self.dir / "fulltext").mkdir()
        self.jetzt, self.faden = T0, Faden()
        self.status = projects._leerer_status(self.p)
        self.status.update(lauf_id=self.dir.name, lauf_verzeichnis=str(self.dir), zustand="laeuft",
                           schritt="Suche und Screening", bewegt=T0,
                           gestartet=datetime.fromtimestamp(T0, timezone.utc).isoformat())
        monkeypatch.setattr(projects, "_LAEUFE", {self.p["slug"]: {
            "thread": self.faden, "status": self.status, "pfad": self.p["pfad"], "name": name}})
        self.post = []
        self.w = W.Waechter(basis, self.post.append, uhr=lambda: self.jetzt)

    def bericht(self, datei):
        (self.dir / "berichte" / datei).write_text("x", encoding="utf-8")

    def log(self, text):
        projects._zaehle_fortschritt(self.status, text)
        self.status["bewegt"] = self.jetzt

    def volltexte(self, n):
        for i in range(n):
            (self.dir / "fulltext" / ("PMC%d.txt" % i)).write_text("x", encoding="utf-8")

    def nach(self, sekunden):
        self.jetzt += sekunden
        self.w.pruefe()
        return [m["art"] for m in self.post]


@pytest.fixture()
def basis(tmp_path):
    ordner = tmp_path / "projekte"
    ordner.mkdir()
    return ordner


@pytest.fixture()
def lauf(basis, monkeypatch):
    monkeypatch.setattr(literature, "_NETZ", literature.deque())
    return Lauf(basis, monkeypatch)


def test_haengende_suche_wird_einmal_gemeldet_dann_stillstand_dann_erholung(lauf):
    lauf.bericht("begriffe.json")
    assert lauf.nach(100) == []
    assert lauf.nach(100) == ["langsam"]
    assert lauf.nach(20) == ["langsam"]
    assert "Suche in Europe PMC" in lauf.post[0]["inhalt"] and "kein Fortschritt" in lauf.post[0]["inhalt"]
    assert lauf.nach(700) == ["langsam", "steht"]
    lauf.bericht("01_suche.md")
    assert lauf.nach(20) == ["langsam", "steht", "erholt"]
    zeilen = (lauf.dir / "berichte" / W.PROTOKOLL).read_text(encoding="utf-8").splitlines()
    assert [json.loads(z)["art"] for z in zeilen] == ["start", "langsam", "steht", "erholt"]


def test_europe_pmc_steht_als_messwert_in_der_meldung(lauf):
    lauf.bericht("begriffe.json")
    literature._NETZ.extend([(T0 + 100, 60.0, 150 * 1024, False), (T0 + 150, 40.0, 100 * 1024, True)])
    lauf.nach(200)
    assert "2 Abrufe, davon 1 gescheitert, bei 2,5 KB/s" in lauf.post[0]["inhalt"]


def test_scheitern_fast_alle_abrufe_ist_das_ein_problem(lauf):
    lauf.bericht("begriffe.json")
    literature._NETZ.extend([(T0 + i, 5.0, 0, False) for i in range(4)])
    assert lauf.nach(20) == ["langsam"] and "Fast alle Abrufe" in lauf.post[0]["inhalt"]


def test_zu_langsames_laden_trotz_fortschritt(lauf):
    lauf.bericht("01_suche.md")
    lauf.log("Volltexte: 112 zu laden")
    assert lauf.nach(0) == []
    for n in range(1, 4):
        lauf.volltexte(n)
        arten = lauf.nach(150)
    assert arten == ["langsam"]
    text = lauf.post[0]["inhalt"]
    assert "von 112 Volltexte geladen" in text and "gesch\u00e4tzt" in text and "kein Fortschritt" not in text


def test_fehlende_volltexte_und_gescheiterte_lesungen(lauf):
    lauf.bericht("01_suche.md")
    lauf.log("Volltexte: 100 zu laden")
    lauf.nach(0)
    lauf.log("Volltexte: abruf 60, fehler 40, nachlauf 3")
    lauf.bericht("02_volltexte.md")
    lauf.log("Doppellektuere: 30 Studien zu lesen")
    assert lauf.nach(20) == ["fehlend"] and "40 von 100" in lauf.post[0]["inhalt"]
    lauf.log("PMC1: 4 Zeilen (2 Aufrufe) ")
    for i in (2, 3, 4):
        lauf.log("PMC%d: 0 Zeilen (2 Aufrufe) RuntimeError('500')" % i)
    assert lauf.nach(20) == ["fehlend", "langsam"] and "3 von 4 gelesenen" in lauf.post[1]["inhalt"]


def test_pruefung_und_ende_melden_sich_je_einmal(lauf):
    lauf.nach(0)
    lauf.status["zustand"] = "wartet"
    assert lauf.nach(5000) == lauf.nach(5000) == ["wartet"]
    lauf.status.update(zustand="fertig", ergebnis={"gepoolt": 9})
    lauf.faden.an = False
    assert lauf.nach(20) == lauf.nach(20) == ["wartet", "fertig"]
    assert "9 Studien" in lauf.post[-1]["inhalt"] and lauf.post[-1]["ansicht"]["pfad"] == lauf.p["pfad"]


@pytest.mark.parametrize("zustand, art", [("fehler", "fehler"), ("abgebrochen", "abgebrochen"),
                                          ("laeuft", "unterbrochen")])
def test_jedes_schlechte_ende_wird_gemeldet(lauf, zustand, art):
    lauf.nach(0)
    lauf.status.update(zustand=zustand, fehler="RuntimeError('x')")
    lauf.faden.an = False
    assert lauf.nach(20) == [art] and lauf.post[0]["schwere"] == "problem"


def test_alte_laeufe_werden_nicht_gemeldet(lauf):
    lauf.faden.an = False
    lauf.status["zustand"] = "fertig"
    assert lauf.nach(20) == []


def test_neustart_meldet_den_abgerissenen_lauf_genau_einmal(lauf, monkeypatch):
    lauf.w.lage()                                        # die Seite misst oft vor dem ersten Herzschlag
    monkeypatch.setattr(projects, "_LAEUFE", {})
    neu = W.Waechter(lauf.w.basis, lauf.post.append)
    neu.suche_unterbrochene()
    neu.suche_unterbrochene()
    assert [m["art"] for m in lauf.post] == ["unterbrochen"] and "neu gestartet" in lauf.post[0]["inhalt"]


def _chat(lauf, *antworten):
    folge, gesehen = list(antworten), []

    def llm(msgs):
        gesehen.append(msgs)
        return iter([folge.pop(0)])
    c = C.StudioChat(lauf.w.basis, llm_fn=llm)
    c.waechter.uhr = lambda: lauf.jetzt
    c.gesehen = gesehen
    return c


BESCHOENIGT = ("Doch, es passiert etwas: Der Lauf ist aktiv. Das dauert typischerweise eine Weile.")


def test_der_stand_nennt_dem_modell_stillstand_und_messwerte(lauf):
    lauf.bericht("begriffe.json")
    lauf.jetzt += 400
    c = _chat(lauf, "Die Suche kommt seit 7 Minuten nicht voran.")
    e = c.frage("Wieso passiert nichts?", {"ansicht": "pipeline", "projekt": lauf.p["pfad"]})
    stand = c.gesehen[0][-1]["content"]
    assert "URTEIL DES WAECHTERS: LANGSAM" in stand and "letzter Fortschritt vor 7 Minuten" in stand
    assert e["antwort"] == "Die Suche kommt seit 7 Minuten nicht voran." and len(c.gesehen) == 1


def test_entwarnung_gegen_die_messung_wird_zurueckgewiesen(lauf):
    lauf.bericht("begriffe.json")
    lauf.jetzt += 400
    c = _chat(lauf, BESCHOENIGT, "Der Lauf ist langsam.")
    assert c.frage("Wieso passiert nichts?")["antwort"] == "Der Lauf ist langsam."
    assert "LANGSAM" in c.gesehen[1][-1]["content"]
    c = _chat(lauf, BESCHOENIGT, "Alles in Ordnung.")
    e = c.frage("Wieso passiert nichts?")
    assert "in Ordnung" not in e["antwort"] and "seit 7 Minuten kein Fortschritt" in e["antwort"]


@pytest.mark.parametrize("frage, antwort, greift", [
    ("Passt mein Thema?", "Das Thema sieht gut aus.", False),
    ("L\u00e4uft alles?", "Ja, alles gut.", True),
    ("Passt mein Thema?", "Der Lauf ist v\u00f6llig normal.", True),
    ("Was l\u00e4uft?", "Bei Delir ist kein Problem gemessen.", False),
    ("Was l\u00e4uft?", "Schlaf l\u00e4uft normal.", True),
    ("Ist das normal?", "Nein, das ist nicht normal, der Lauf h\u00e4ngt.", False)])
def test_sperre_greift_nur_bei_entwarnung_fuer_den_lauf(frage, antwort, greift):
    assert C.beruhigt(antwort, frage, ["Schlaf"], ["Delir"]) is greift


def test_ohne_problem_bleibt_die_antwort_stehen(lauf):
    c = _chat(lauf, "Das Thema sieht gut aus.")
    assert c.frage("Passt das?")["antwort"] == "Das Thema sieht gut aus."


def test_meldung_steht_im_chat_und_nie_als_nachricht_des_menschen(lauf):
    c = _chat(lauf, "Ich meinte den Lauf.")
    c.melde_von_selbst({"art": "steht", "schwere": "problem", "inhalt": "Lauf steht.", "lauf_id": "1"})
    seite = c.fuer_seite(0)
    assert [m["inhalt"] for m in seite["verlauf"]] == ["Lauf steht."] and c.fuer_seite(1)["verlauf"] == []
    assert seite["wache"][0]["ampel"] == "ok"
    c.frage("Was heißt das?")
    rollen = [m["role"] for m in c.gesehen[0]]
    assert rollen == ["system", "user", "assistant", "user"]
    assert "Lauf steht." in c.gesehen[0][2]["content"] and "Lauf steht." not in c.gesehen[0][3]["content"]
    assert c.fuer_seite(1)["verlauf"] == []              # eigene Antworten kommen nicht doppelt


def test_abruf_misst_erfolg_und_fehlschlag(monkeypatch):
    monkeypatch.setattr(literature, "_NETZ", literature.deque())
    monkeypatch.setattr(literature.time, "sleep", lambda s: None)

    def kaputt(*a, **k):
        raise OSError("weg")
    monkeypatch.setattr(literature.urllib.request, "urlopen", kaputt)
    with pytest.raises(RuntimeError):
        literature.abrufen("http://x", versuche=2)
    assert literature.netz_lage()["abrufe"] == literature.netz_lage()["fehler"] == 2


def test_studio_startet_den_waechter_nur_im_echten_betrieb(monkeypatch, basis):
    gesehen = {}
    monkeypatch.setattr(studio_ui, "starte", lambda **kw: gesehen.update(kw))
    start.main(["studio", "--port", "1"])
    assert gesehen["waechter"] is True
    assert C.StudioChat(basis).waechter._thread is None


def test_anzeige_folgt_dem_lauf_und_zaehlt_keine_arbeitskopien(lauf):
    def sage(text):
        projects._log(lauf.status, text)
        projects._schritt_aus_log(lauf.status, text)
        return lauf.status["schritt"]
    assert sage("Volltexte: 3 zu laden") == "Volltexte lesen"
    assert sage("Volltexte: abruf 2, fehler 1") == "Volltexte lesen"
    assert sage("Doppellektuere: 2 Studien zu lesen") == "Zahlen auslesen"
    assert sage("PMC1: 4 Zeilen (2 Aufrufe) ") == "Zahlen auslesen"
    assert sage("PMC2: 0 Zeilen (2 Aufrufe) ") == "Gate und Validierung"
    lauf.volltexte(2)
    (lauf.dir / "fulltext" / ("a1" * 16 + ".txt")).write_text("x", encoding="utf-8")
    assert projects.anzahl_volltexte(lauf.dir) == 2
    seite = studio_ui.seite()
    assert all('["%s"' % x in seite for x in ("Volltexte lesen", "Zahlen auslesen", "Gate und Validierung"))
