"""Studio-Suche: Beobachtungserkennung, gemischte Felder, eigene Begriffe.

Anlass: Projekt schlafqualitaet (15.12.2026). "haengt ... zusammen" galt als
RCT-Frage, `wahrgenommener` landete unuebersetzt in der engen Query, und eigene
Begriffe liessen sich in der Oberflaeche nicht eintragen.
"""
import json

from research_agent.meta import projects as P
from research_agent.meta.literature import erkenne_design

THESE = ("Wie stark haengt eine schlechte Schlafqualitaet mit dem "
         "wahrgenommenen Stressniveau bei Studierenden zusammen?")
PICO = {"population": "Studierende (university students)",
        "intervention": "Schlafqualit\u00e4t (PSQI, sleep quality)",
        "comparison": "",
        "outcome": "wahrgenommener Stress (PSS, perceived stress)"}


def test_haengt_zusammen_ist_beobachtung():
    assert erkenne_design(THESE, {})["design"] == "beobachtung"
    assert erkenne_design("H\u00e4ngt Rauchen mit Lungenkrebs zusammen?", {})[
        "design"] == "beobachtung"


def test_zusammen_mit_bleibt_rct():
    assert erkenne_design("Senkt Ondansetron zusammen mit Dexamethason die "
                          "PONV-Rate?", {})["design"] == "rct"


def test_englische_klammer_gewinnt():
    s = P.erzeuge_englische_suchstrategie(THESE, PICO, mit_modell=False)
    assert s["begriffe"]["outcome"] == ["PSS", "perceived stress"]
    assert "wahrgenommen" not in s["query_eng"] + s["query_weit"]
    assert "Randomized" not in s["query_eng"]


def test_deutsches_feld_wird_weiter_uebersetzt():
    assert P._englische_begriffe("postoperatives Delir") is None
    assert P._englische_begriffe("sleep quality, PSQI") == ["sleep quality", "PSQI"]


def test_eigene_begriffe_speichern_und_zuruecksetzen(tmp_path):
    projekt = P.neues_projekt("Schlaf", "", basis=tmp_path, these=THESE)
    P.konfiguriere(projekt["slug"], pico=PICO, basis=tmp_path)
    s = P.setze_eigene_begriffe(projekt["slug"], {
        "population": "university students",
        "intervention": "sleep quality, PSQI",
        "outcome": "perceived stress, PSS"}, basis=tmp_path)
    assert s["quelle"] == "bearbeitet" and s["design"] == "beobachtung"
    assert '"sleep quality"' in s["query_eng"]
    gespeichert = json.loads((tmp_path / projekt["slug"] / "projekt.json")
                             .read_text(encoding="utf-8"))["suchstrategie"]
    assert gespeichert["signatur"] == P._signatur(THESE, PICO)
    anzeige = P.suchstrategie_fuer_anzeige(P.lade_projekt(projekt["slug"], tmp_path))
    assert anzeige["quelle"] == "bearbeitet"
    leer = P.setze_eigene_begriffe(projekt["slug"], {}, basis=tmp_path)
    assert leer.get("quelle") != "bearbeitet"


def test_population_block_nur_auf_wunsch():
    from research_agent.meta.literature import fallback_query
    b = {"intervention": ["sleep quality"], "outcome": ["perceived stress"]}
    ohne = fallback_query(b, mit_design=False, design="beobachtung")
    mit = fallback_query(b, mit_design=False, design="beobachtung",
                         population=["students", "undergraduates"])
    assert "students" not in ohne
    assert mit.replace(' AND (TITLE_ABS:"students" OR TITLE_ABS:"undergraduates")',
                       "") == ohne


def test_strategie_population_flag():
    from research_agent.meta import projects as P
    b = {"population": "students", "intervention": "sleep quality",
         "comparison": "", "outcome": "perceived stress"}
    ohne = P.strategie_aus_begriffen(b, {}, frage="Wie haengt X mit Y zusammen?")
    mit = P.strategie_aus_begriffen(b, {"population_in_query": True},
                                    frage="Wie haengt X mit Y zusammen?")
    assert "students" not in ohne["query_eng"]
    assert 'TITLE_ABS:"students"' in mit["query_eng"]
    assert 'TITLE_ABS:"students"' in mit["query_weit"]
