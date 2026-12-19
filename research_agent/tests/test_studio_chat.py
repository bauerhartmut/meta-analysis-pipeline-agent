"""Chat des Studios: Auftraege, Grenzen und Routen (Attrappe statt Modell)."""
from __future__ import annotations

import json
import shutil
import subprocess
import urllib.error
import urllib.request

import pytest

from research_agent.meta import projects, studio_ui
from research_agent.meta.copilot import studio_chat as C
from research_agent.meta.copilot import studio_chat_ui

THEMA = {"name": "Schlaf und Noten", "these": "Wie hängt Schlafqualität mit Noten bei Studierenden zusammen?",
         "population": "Studierende", "intervention": "Schlafqualität", "outcome": "Noten", "max_studien": 20,
         "suchbegriffe": {"population": "university students", "intervention": "sleep quality",
                          "outcome": "academic performance, grades"}}


def _ruf(text, *aufrufe):
    if not aufrufe:
        return text
    return "%s\n@@AKTIONEN\n%s" % (text, json.dumps([{"tool": t, "args": a} for t, a in aufrufe]))


def _chat(basis, *antworten, **kw):
    folge, gesehen = list(antworten), []

    def llm(msgs):
        gesehen.append(msgs)
        return iter([folge.pop(0)])
    c = C.StudioChat(basis, llm_fn=llm, **kw)
    c.gesehen = gesehen
    return c


@pytest.fixture()
def basis(tmp_path):
    ordner = tmp_path / "projekte"
    ordner.mkdir()
    return ordner


def _ordner(basis):
    return sorted(p.name for p in basis.iterdir() if p.is_dir())


def test_oeffnen_findet_das_projekt_und_meldet_die_ansicht(basis):
    p = projects.neues_projekt("Achtsamkeit und Stress", basis=basis)
    c = _chat(basis, _ruf("", ("open_project", {"projekt": "achtsamkeit"})), "Ist offen.")
    e = c.frage("öffne Achtsamkeit")
    assert e["ansicht"] == {"ansicht": "projekt", "pfad": p["pfad"], "titel": p["name"]} and "Ist offen." in e["antwort"]


def test_tippfehler_legt_keinen_ordner_an(basis):
    projects.neues_projekt("Achtsamkeit", basis=basis)
    c = _chat(basis, _ruf("", ("open_project", {"projekt": "achtsamkiet"})), "Das finde ich nicht.")
    e = c.frage("öffne achtsamkiet")
    assert e["ansicht"] is None and _ordner(basis) == ["achtsamkeit"]
    assert "kein Projekt passt" in e["abgelehnt"][0]["grund"]


def test_gleiche_namen_fuehren_zur_rueckfrage(basis):
    for _ in range(2):
        projects.neues_projekt("IQ und Schule", basis=basis)
    c = _chat(basis, _ruf("", ("open_project", {"projekt": "IQ und Schule"})),
              _ruf("", ("frage_nutzer", {"frage": "Welches?", "optionen": ["iq-und-schule", "iq-und-schule-2"]})))
    e = c.frage("öffne IQ")
    assert e["ansicht"] is None and e["frage"]["optionen"][1] == "iq-und-schule-2"
    assert "mehrere Projekte" in c.gesehen[1][-1]["content"]


def test_projekt_zum_thema_wird_vollstaendig_angelegt(basis):
    satz = "mach ein Projekt zu Schlaf und Noten"
    c = _chat(basis, _ruf("", ("create_project", dict(THEMA, auftrag=satz))), "Steht.")
    e = c.frage(satz)
    p = projects.lade_projekt("schlaf-und-noten", basis)
    assert p["pico"]["outcome"] == "Noten" and p["max_studien"] == 20 and p["modus"] == "hybrid"
    s = projects.suchstrategie_fuer_anzeige(p)
    assert s["quelle"] == "bearbeitet" and s["begriffe"]["intervention"] == ["sleep quality"]
    assert s["design"] == "beobachtung"
    assert e["ansicht"]["pfad"] == p["pfad"] and "Projekt angelegt" in e["antwort"]
    assert "academic performance" in c.gesehen[1][-1]["content"]        # das Modell sieht den Stand danach


@pytest.mark.parametrize("satz, auftrag", [
    ("Was hältst du von Schlaf und Noten?", "leg es an"),
    ("Lass uns erstmal über ein Projekt zu Schlaf reden", "Projekt zu Schlaf")])
def test_ohne_auftrag_wird_nichts_angelegt(basis, satz, auftrag):
    c = _chat(basis, _ruf("", ("create_project", dict(THEMA, auftrag=auftrag))), "Gern, reden wir.")
    e = c.frage(satz)
    assert _ordner(basis) == [] and e["ausgefuehrt"] == [] and e["abgelehnt"]


@pytest.mark.parametrize("feld", ["basis", "pfad", "slug"])
def test_pfade_sind_kein_argument(feld):
    assert "unbekannte Felder" in C.pruefe_aufruf("create_project", dict(THEMA, auftrag="x y", **{feld: "C:/x"}))[1]


def test_aendern_nur_genannte_felder_und_falsche_werte_fallen_durch(basis):
    projects.neues_projekt("Delir", basis=basis, these="alt")
    auf = {"projekt": "delir", "auftrag": "nimm 50 Studien"}
    c = _chat(basis, _ruf("", ("configure_project", dict(auf, max_studien=500)),
                          ("configure_project", dict(auf, max_studien=50))), "50 eingestellt.")
    e = c.frage("nimm 50 Studien")
    p = projects.lade_projekt("delir", basis)
    assert p["max_studien"] == 50 and p["these"] == "alt" and len(e["abgelehnt"]) == 1


def test_einzelner_suchbegriff_laesst_die_anderen_stehen(basis):
    satz = "leg das Projekt an"
    _chat(basis, _ruf("", ("create_project", dict(THEMA, auftrag=satz))), "ok").frage(satz)
    c = _chat(basis, _ruf("", ("configure_project", {"projekt": "schlaf-und-noten", "auftrag": "nimm GPA",
                                                     "suchbegriffe": {"outcome": "GPA"}})), "ok")
    c.frage("nimm GPA")
    b = projects.suchstrategie_fuer_anzeige(projects.lade_projekt("schlaf-und-noten", basis))["begriffe"]
    assert b["outcome"] == ["GPA"] and b["intervention"] == ["sleep quality"]


@pytest.mark.parametrize("satz, ja", [
    ("Starte den Lauf", True), ("Lauf für Delir starten", True), ("leg los", True),
    ("Kannst du den Lauf starten?", False), ("starte ihn noch nicht", False), ("wie starte ich einen Lauf", False),
    ("Ja", False), ("Wann wurde der Lauf gestartet", False), ("mach ein Projekt zu Startups", False)])
def test_start_braucht_einen_klaren_befehl(satz, ja):
    assert C.start_verlangt(satz) is ja


def test_lauf_startet_nur_auf_befehl(basis, monkeypatch):
    projects.neues_projekt("Delir", basis=basis, these="Senkt X das Delir?")
    starts = []
    monkeypatch.setattr(projects, "starte_lauf", lambda p, b=None: starts.append(p) or {"lauf_id": "L1"})
    ruf = lambda satz: _ruf("", ("start_run", {"projekt": "delir", "auftrag": satz}))   # noqa: E731
    _chat(basis, ruf("Ja"), "Soll ich?").frage("Ja")
    assert starts == []
    e = _chat(basis, ruf("Starte den Lauf"), ruf("Starte den Lauf"), "Läuft.").frage("Starte den Lauf")
    assert len(starts) == 1 and "gestartet" in e["ausgefuehrt"][0]       # Wiederholung zaehlt nicht


def test_treffer_zaehlen_ohne_projekt(basis):
    abfragen = []
    c = _chat(basis, _ruf("", ("check_hits", {"these": THEMA["these"], "suchbegriffe": THEMA["suchbegriffe"]})),
              "Es gibt 42 Treffer.", zaehle=lambda q: abfragen.append(q) or 42)
    e = c.frage("Gibt es dazu genug?")
    assert "sleep quality" in abfragen[0] and e["ok"] and _ordner(basis) == []


def test_behauptung_ohne_aufruf_wird_nachgefragt(basis):
    c = _chat(basis, "Ich habe das Projekt angelegt.", "Ich habe das Projekt angelegt.")
    e = c.frage("leg ein Projekt an")
    assert "nichts ausgeführt" in e["antwort"] and len(c.gesehen) == 2
    ruhig = _chat(basis, "Für Delir wurde noch kein Lauf gestartet. Soll ich ihn starten?")
    assert "Hinweis" not in ruhig.frage("Stand?")["antwort"]


@pytest.mark.parametrize("satz, ja", [
    ("Ich habe die maximale Studienzahl für das Projekt auf 40 gesetzt.", True),
    ("Die maximale Studienzahl wurde auf **40** gesetzt.", True), ("Ich lege das Projekt an.", True),
    ("Soll ich das so eintragen?", False), ("Das Projekt wurde schon angelegt.", False),
    ("Ich würde die These schärfen.", False)])
def test_behauptungen_erkennen(satz, ja):
    assert C.behauptet_tat(satz) is ja


@pytest.mark.parametrize("satz, ja", [
    ("Gibt es dazu überhaupt genug Studien?", True), ("Was würdest du an Achtsamkeit ändern?", True),
    ("Kannst du ein Projekt dazu anlegen?", False), ("Legst du das bitte an?", False),
    ("Passt das? Dann leg es an.", False)])
def test_blosse_frage_ist_kein_auftrag(basis, satz, ja):
    assert C.nur_frage(satz) is ja
    e = _chat(basis, _ruf("", ("create_project", dict(THEMA, auftrag=satz))), "ok").frage(satz)
    assert bool(e["ausgefuehrt"]) is not ja


def test_leere_antwort_wird_einmal_wiederholt(basis):
    assert _chat(basis, "", "Hallo.").frage("Hi")["antwort"] == "Hallo."
    assert _chat(basis, "", "").frage("Hi")["ok"] is False


def test_fehler_nach_dem_anlegen_verschweigt_nichts(basis):
    satz = "leg das Projekt an"
    e = _chat(basis, _ruf("", ("create_project", dict(THEMA, auftrag=satz)))).frage(satz)    # zweiter Aufruf scheitert
    assert e["ok"] and "Projekt angelegt" in e["antwort"] and "Modellaufruf fehlgeschlagen" in e["antwort"]


def test_ausgelasteter_server_wird_abgewartet(basis, monkeypatch):
    pausen, rufe = [], []
    monkeypatch.setattr(C.time, "sleep", pausen.append)

    def llm(msgs):
        rufe.append(1)
        if len(rufe) < 3:
            raise RuntimeError("der Modellserver antwortet mit Status 429")
        return iter(["Da bin ich."])
    assert C.StudioChat(basis, llm_fn=llm).frage("Hi")["antwort"] == "Da bin ich." and pausen == [10, 25]


def test_stand_nennt_offenes_projekt_und_ungespeichertes(basis):
    p = projects.neues_projekt("Delir", basis=basis)
    t = C.stand({"ansicht": "pipeline", "projekt": p["pfad"], "ungespeichert": ["These", "<b>"]}, basis)
    assert "Auf dem Bildschirm offen" in t and "nicht gespeichert" in t and "<b>" not in t
    assert "Projektuebersicht" in C.stand({"projekt": "C:/fremd"}, basis)


def test_protokoll_ohne_wortlaut(basis):
    c = _chat(basis, "Hallo.")
    c.frage("geheimes Thema")
    log = (basis / C.LOG_DATEI).read_text(encoding="utf-8")
    assert "geheim" not in log and json.loads(log)["ok"] is True


def test_modellzugang_laesst_den_laufenden_prozess_in_ruhe(tmp_path, monkeypatch):
    monkeypatch.setattr(projects, "wende_provider_an", lambda *a, **k: pytest.fail("aendert die Konfiguration"))
    rufe = C.modell_fn("gibt-es-nicht", tmp_path / "leer.json")
    assert rufe.modell == C.D.CHAT_MODELLE[0]


def test_routen(basis, tmp_path, monkeypatch):
    info = studio_ui.starte(port=0, blockierend=False, basis=basis, secrets_pfad=tmp_path / "s.json",
                            log=lambda t: None)

    def sende(pfad, rumpf, art="application/json"):
        with urllib.request.urlopen(urllib.request.Request(
                info["url"] + pfad, data=rumpf, headers={"Content-Type": art}), timeout=10) as a:
            return a.read().decode("utf-8")
    try:
        monkeypatch.setattr(C, "modell_fn", lambda *a: lambda msgs: iter(["Hallo ", "du."]))
        with pytest.raises(urllib.error.HTTPError) as f:
            sende("api/chat", b"text=x", "application/x-www-form-urlencoded")
        assert f.value.code == 415
        ereignisse = [json.loads(z) for z in sende("api/chat", b'{"text": "Hi"}').splitlines()]
        assert ereignisse[-1]["typ"] == "ende" and ereignisse[-1]["antwort"] == "Hallo du."
        verlauf = json.loads(urllib.request.urlopen(info["url"] + "api/chat", timeout=10).read())["verlauf"]
        assert [m["rolle"] for m in verlauf] == ["nutzer", "modell"] and "modell" not in verlauf[1]
        sende("api/chat/neu", b"{}")
        assert json.loads(urllib.request.urlopen(info["url"] + "api/chat", timeout=10).read())["verlauf"] == []
    finally:
        studio_ui.stoppe(info["server"])


def test_seite_traegt_den_chat_ausserhalb_der_ansicht():
    seite = studio_ui.seite()
    assert seite.index('id="chat"') > seite.index("</main>")
    assert "__CHAT" not in seite and "__MODELLE__" not in seite and 'id="chatknopf"' in seite
    assert "prefers-reduced-motion" in seite            # Uebergaenge lassen sich abschalten
    if shutil.which("node"):
        p = subprocess.run(["node", "--check", "-"], input=studio_ui.JS + studio_chat_ui.JS, text=True,
                           encoding="utf-8", capture_output=True, timeout=20)
        assert p.returncode == 0, p.stderr
