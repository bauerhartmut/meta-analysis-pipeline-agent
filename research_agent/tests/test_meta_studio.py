"""Tests fuer das Meta-Analysis Studio: Projekte, Toggles, Secrets, Uploads.

Alle Tests laufen ohne Netz und ohne Modell: die Projektbasis und der
Secrets-Pfad liegen in `tmp_path`, damit kein echter Projektordner und kein
echter Schluessel beruehrt wird.
"""

from __future__ import annotations

import json
import urllib.request

import pytest

from research_agent.meta import projects, studio_ui


@pytest.fixture()
def basis(tmp_path):
    ordner = tmp_path / "projekte"
    ordner.mkdir()
    return ordner


@pytest.fixture()
def secrets_pfad(tmp_path):
    return tmp_path / "secrets" / ".studio_secrets.json"


def test_neues_projekt_legt_ordner_und_datei_an(basis):
    projekt = projects.neues_projekt("Ondansetron PONV", "Kurz", basis=basis)
    ordner = basis / "ondansetron-ponv"
    assert ordner.is_dir()
    for unter in ("uploads", "volltexte", "berichte", "laeufe"):
        assert (ordner / unter).is_dir()
    daten = json.loads((ordner / "projekt.json").read_text(encoding="utf-8"))
    assert daten["name"] == "Ondansetron PONV"
    assert daten["modus"] == "hybrid"
    assert daten["max_studien"] == 8
    assert set(daten["schritte"]) == set(projects.SCHRITT_KEYS)
    assert projekt["slug"] == "ondansetron-ponv"


def test_zweites_projekt_gleichen_namens_bekommt_eigenen_ordner(basis):
    erst = projects.neues_projekt("Test", basis=basis)
    zweit = projects.neues_projekt("Test", basis=basis)
    assert erst["slug"] != zweit["slug"]
    assert len(projects.liste_projekte(basis)) == 2


def test_projekt_oeffnen_liefert_gespeicherte_these(basis):
    projects.neues_projekt("Delir", these="Delir unter Propofol",
                           basis=basis)
    daten = projects.lade_projekt("delir", basis)
    assert daten["these"] == "Delir unter Propofol"
    with pytest.raises(FileNotFoundError):
        projects.lade_projekt("gibt-es-nicht", basis)


def test_schritt_toggles_werden_gespeichert(basis):
    projects.neues_projekt("Delir", basis=basis)
    daten = projects.konfiguriere(
        "delir", basis=basis, these="Frage", max_studien=3, modus="review",
        pico={"population": "Erwachsene", "intervention": "Propofol",
              "comparison": "Placebo", "outcome": "Delir"},
        schritte={"autonome_suche": False,
                  "r_metafor_abgleich": False})
    assert daten["schritte"]["autonome_suche"] is False
    assert daten["schritte"]["r_metafor_abgleich"] is False
    # Nicht genannte Schritte bleiben auf ihrem Standardwert.
    assert daten["schritte"]["komparator_gate"] is True
    assert daten["modus"] == "review"
    assert daten["max_studien"] == 3
    assert daten["pico"]["outcome"] == "Delir"
    erneut = projects.lade_projekt("delir", basis)
    assert erneut["schritte"]["autonome_suche"] is False


def test_unbekannter_schritt_und_modus_werden_abgelehnt(basis):
    projects.neues_projekt("Delir", basis=basis)
    with pytest.raises(ValueError):
        projects.konfiguriere("delir", basis=basis,
                              schritte={"zauberschritt": True})
    with pytest.raises(ValueError):
        projects.konfiguriere("delir", basis=basis, modus="halbautomatisch")


def test_entdeckte_laeufe_findet_vorhandene_laufordner(tmp_path):
    nachbau = tmp_path / "meta_nachbau"
    (nachbau / "lauf_a" / "berichte").mkdir(parents=True)
    (nachbau / "lauf_a" / "lauf.db").write_bytes(b"")
    (nachbau / "lauf_a" / "berichte" / "review.json").write_text(
        json.dumps({"status": "awaiting_human_review",
                    "zeilen": [{"row_id": "r1"}, {"row_id": "r2"}]}),
        encoding="utf-8")
    (nachbau / "kein_lauf").mkdir()
    laeufe = projects.entdeckte_laeufe(nachbau=nachbau)
    assert [e["name"] for e in laeufe] == ["lauf_a"]
    assert laeufe[0]["status"] == "awaiting_human_review"
    assert laeufe[0]["zeilen"] == 2


def test_api_config_maskiert_schluessel_und_leakt_nicht(basis, secrets_pfad):
    projekt = projects.neues_projekt("Delir", basis=basis)
    geheim = "sk-test-1234567890abcd"
    oeffentlich = projects.setze_einstellungen(
        {"aktiv": "eigene",
         "eigene": {"name": "OpenRouter", "base_url": "https://example.test/v1",
                    "api_key": geheim, "modell": "test/modell"}},
        secrets_pfad)
    assert oeffentlich["aktiv"] == "eigene"
    assert oeffentlich["eigene"]["key_gesetzt"] is True
    assert geheim not in json.dumps(oeffentlich)
    assert oeffentlich["eigene"]["api_key"] != geheim
    assert "\u2026" in oeffentlich["eigene"]["api_key"]
    # Der echte Schluessel liegt nur in der Secrets-Datei.
    roh = secrets_pfad.read_text(encoding="utf-8")
    assert geheim in roh
    projekt_text = (projekt["pfad"] + "/projekt.json")
    assert geheim not in open(projekt_text, encoding="utf-8").read()
    assert "api_key" not in json.load(open(projekt_text, encoding="utf-8"))


def test_maskierter_schluessel_bleibt_erhalten(secrets_pfad):
    projects.setze_einstellungen(
        {"hrz": {"api_key": "sk-alt-11112222"}}, secrets_pfad)
    sichtbar = projects.setze_einstellungen(
        {"hrz": {"api_key": "sk-\u20262222"}}, secrets_pfad)
    assert sichtbar["hrz"]["key_gesetzt"] is True
    assert projects.aktiver_provider(secrets_pfad)["api_key"] == "sk-alt-11112222"
    leer = projects.setze_einstellungen({"hrz": {"api_key": ""}}, secrets_pfad)
    assert leer["hrz"]["key_gesetzt"] is True


def test_modell_je_rolle(secrets_pfad):
    projects.setze_einstellungen(
        {"eigene": {"base_url": "https://example.test/v1", "modell": "allg",
                    "modell_extraktion": "ex", "modell_komparator": "ko"}},
        secrets_pfad)
    provider = projects.aktiver_provider(secrets_pfad, "eigene")
    assert projects.modell_fuer("extraktion", provider) == "ex"
    assert projects.modell_fuer("komparator", provider) == "ko"
    provider["modell_extraktion"] = ""
    assert projects.modell_fuer("extraktion", provider) == "allg"


def test_verbindungstest_meldet_modell_und_latenz(monkeypatch, secrets_pfad):
    projects.setze_einstellungen(
        {"hrz": {"api_key": "sk-123456789", "modell": "gwdg/test"}},
        secrets_pfad)

    def fake_http(url, key="", payload=None, timeout=30):
        assert url.endswith("/chat/completions")
        assert key == "sk-123456789"
        assert payload["model"] == "gwdg/test"
        return 200, {"model": "gwdg/test-antwort"}

    monkeypatch.setattr(projects, "_http_json", fake_http)
    ergebnis = projects.teste_verbindung(
        projects.aktiver_provider(secrets_pfad, "hrz"))
    assert ergebnis["ok"] is True
    assert ergebnis["modell"] == "gwdg/test-antwort"
    assert isinstance(ergebnis["latenz_ms"], int)
    assert "sk-123456789" not in json.dumps(ergebnis)


def test_verbindungstest_ohne_schluessel_meldet_grund(secrets_pfad):
    provider = projects.aktiver_provider(secrets_pfad, "eigene")
    ergebnis = projects.teste_verbindung(provider)
    assert ergebnis["ok"] is False
    assert "Base-URL" in ergebnis["fehler"] or "Schluessel" in ergebnis["fehler"]


def test_upload_wird_abgelegt_und_in_volltexte_uebernommen(basis):
    projects.neues_projekt("Delir", basis=basis)
    text = ("# Studie 1\n\nDelir unter Propofol gegen Placebo.\n"
            "| Delir | 11 | 14 |\n")
    projects.speichere_upload("delir", "studie1.md", text.encode("utf-8"),
                              basis)
    dateien = projects.projekt_dateien("delir", "uploads", basis)
    assert [d["name"] for d in dateien] == ["studie1.md"]
    bericht = projects.importiere_uploads("delir", basis)
    assert [e["datei"] for e in bericht["uebernommen"]] == ["studie1.md"]
    ziel = basis / "delir" / "volltexte" / "studie1.txt"
    assert ziel.is_file() and "Delir unter Propofol" in ziel.read_text(
        encoding="utf-8")
    # Zweiter Aufruf liest nicht neu.
    zweit = projects.importiere_uploads("delir", basis)
    assert [e["datei"] for e in zweit["unveraendert"]] == ["studie1.md"]


def test_upload_lehnt_fremde_endung_ab(basis):
    projects.neues_projekt("Delir", basis=basis)
    with pytest.raises(ValueError):
        projects.speichere_upload("delir", "schaedlich.exe", b"MZ", basis)


def test_lauf_status_ohne_lauf_ist_leerlauf(basis):
    projects.neues_projekt("Delir", basis=basis)
    status = projects.lauf_status("delir", basis)
    assert status["zustand"] == "leerlauf"
    assert status["laeuft"] is False


def test_studio_seite_ist_ohne_cdn_und_zeigt_die_ansichten():
    html_seite = studio_ui.seite()
    for wort in ("API &amp; Modelle", "Projekt &amp; Pipeline", "/api/projekte",
                 "/api/config", "Review-Workbench", "Projekt &amp; Pipeline"):
        assert wort in html_seite
    for fremd in ("cdn.", "cdnjs", "googleapis", "unpkg", "jsdelivr"):
        assert fremd not in html_seite


def test_studio_bindet_nur_an_localhost():
    with pytest.raises(ValueError):
        studio_ui.starte(host="0.0.0.0", blockierend=False)


def test_studio_server_liefert_projektliste(basis, secrets_pfad):
    projects.neues_projekt("Delir", basis=basis)
    info = studio_ui.starte(port=0, blockierend=False, basis=basis,
                            secrets_pfad=secrets_pfad, log=lambda t: None)
    try:
        with urllib.request.urlopen(info["url"] + "api/projekte", timeout=10) as a:
            daten = json.loads(a.read().decode("utf-8"))
        assert [p["slug"] for p in daten["projekte"]] == ["delir"]
        with urllib.request.urlopen(info["url"] + "api/config", timeout=10) as a:
            config = json.loads(a.read().decode("utf-8"))
        assert config["secrets_datei"] == str(secrets_pfad)
        with urllib.request.urlopen(info["url"], timeout=10) as a:
            seite = a.read().decode("utf-8")
        assert "Meta-Analysis" in seite
    finally:
        studio_ui.stoppe(info["server"])


def test_cli_studio_befehl_startet_die_oberflaeche(monkeypatch):
    from research_agent.meta import __main__ as cli

    aufrufe = {}

    def fake_starte(port=8765, basis=None, waechter=False):
        aufrufe["port"] = port
        aufrufe["basis"] = basis
        return {"url": "", "offen": False}

    monkeypatch.setattr(studio_ui, "starte", fake_starte)
    assert cli.main(["studio", "--port", "8799"]) == 0
    assert aufrufe["port"] == 8799


# ------------------------------------------------------- Suchstrategie DE -> EN
DE_PICO = {
    "population": "Erwachsene nach Operation",
    "intervention": "Dexmedetomidin",
    "comparison": "Placebo",
    "outcome": "postoperatives Delir",
}


def test_suchstrategie_uebersetzt_deutsch_ohne_modell():
    strategie = projects.erzeuge_englische_suchstrategie(
        "Senkt Dexmedetomidin gegen Placebo die Rate an postoperativem Delir?",
        DE_PICO, mit_modell=False)
    assert strategie["deutsch"] is True
    assert strategie["quelle"] == "lexikon"
    assert strategie["intervention_en"][0] == "dexmedetomidine"
    assert "precedex" in strategie["intervention_en"]
    assert strategie["outcome_en"][0] == "postoperative delirium"
    assert "POD" in strategie["outcome_en"]
    assert 'TITLE_ABS:"dexmedetomidine"' in strategie["query_eng"]
    assert "precedex" not in strategie["query_eng"]
    assert "precedex" in strategie["query_weit"]
    assert strategie["query_eng"] != strategie["query_weit"]


def test_suchstrategie_laesst_englische_eingaben_stehen():
    strategie = projects.erzeuge_englische_suchstrategie(
        "Does dexmedetomidine reduce delirium?",
        {"population": "adults", "intervention": "dexmedetomidine",
         "comparison": "placebo", "outcome": "postoperative delirium"},
        mit_modell=False)
    assert strategie["deutsch"] is False
    assert strategie["intervention_en"] == ["dexmedetomidine"]
    assert strategie["outcome_en"] == ["postoperative delirium"]


def test_synonym_fallback_wenn_stufe_eins_zu_wenig_treffer_hat():
    strategie = projects.erzeuge_englische_suchstrategie(
        "Senkt Dexmedetomidin gegen Placebo die Rate an postoperativem Delir?",
        DE_PICO, mit_modell=False)
    gesehen = []

    def zaehle(query):
        gesehen.append(query)
        return 0 if "precedex" not in query else 41

    gewaehlt = projects.waehle_suchstrategie(strategie, zaehle=zaehle)
    assert gewaehlt["gewaehlt"] == "weit"
    assert gewaehlt["treffer_eng"] == 0
    assert gewaehlt["treffer_weit"] == 41
    assert gesehen == [strategie["query_eng"], strategie["query_weit"]]
    assert gewaehlt["query"] == strategie["query_weit"]
    assert "precedex" in gewaehlt["pico_aktiv"]["intervention"]


def test_enge_query_bleibt_bei_genug_treffern():
    strategie = projects.erzeuge_englische_suchstrategie(
        "Senkt Dexmedetomidin gegen Placebo die Rate an postoperativem Delir?",
        DE_PICO, mit_modell=False)
    gesehen = []

    def zaehle(query):
        gesehen.append(query)
        return 12

    gewaehlt = projects.waehle_suchstrategie(strategie, zaehle=zaehle)
    assert gewaehlt["gewaehlt"] == "eng"
    assert gewaehlt["treffer_eng"] == 12
    assert gesehen == [strategie["query_eng"]]
    assert gewaehlt["query"] == strategie["query_eng"]


def test_trefferpruefung_ohne_netz_behaelt_die_enge_query():
    strategie = projects.erzeuge_englische_suchstrategie(
        "Senkt Dexmedetomidin gegen Placebo die Rate an postoperativem Delir?",
        DE_PICO, mit_modell=False)
    meldungen = []

    def zaehle(query):
        raise RuntimeError("kein Netz")

    gewaehlt = projects.waehle_suchstrategie(strategie, zaehle=zaehle,
                                             log=meldungen.append)
    assert gewaehlt["gewaehlt"] == "eng"
    assert gewaehlt["treffer_eng"] is None
    assert any("fehlgeschlagen" in m for m in meldungen)


def test_bearbeitete_begriffe_bauen_die_query_neu():
    strategie = projects.erzeuge_englische_suchstrategie(
        "Senkt Dexmedetomidin gegen Placebo die Rate an postoperativem Delir?",
        DE_PICO, mit_modell=False)
    neu = projects.strategie_aus_begriffen(
        {"population": "adults", "intervention": "dexmedetomidine, precedex",
         "comparison": "placebo", "outcome": "delirium"}, strategie)
    assert neu["quelle"] == "bearbeitet"
    assert neu["intervention_en"] == ["dexmedetomidine", "precedex"]
    assert "precedex" in neu["query_weit"]
    assert "precedex" not in neu["query_eng"]


def test_suchstrategie_wird_im_projekt_gespeichert(basis):
    projekt = projects.neues_projekt("Delir", basis=basis,
                                     these="Senkt Dexmedetomidin das Delir?")
    strategie = projects.erzeuge_englische_suchstrategie(
        projekt["these"], DE_PICO, mit_modell=False)
    gespeichert = projects.setze_suchstrategie(projekt["pfad"], strategie)
    assert gespeichert["suchstrategie"]["query_eng"] == strategie["query_eng"]
    erneut = projects.lade_projekt(projekt["pfad"])
    assert erneut["suchstrategie"]["deutsch"] is True
    assert erneut["suchstrategie"]["signatur"] == strategie["signatur"]


def test_anzeige_leitet_englisch_aus_deutscher_pico_ab(basis):
    projekt = projects.neues_projekt("Delir", basis=basis,
                                     these="Senkt Dexmedetomidin das Delir?")
    projekt = projects.konfiguriere(projekt["pfad"], pico=DE_PICO, basis=basis)
    strategie = projects.suchstrategie_fuer_anzeige(projekt)
    assert strategie["quelle"] == "lexikon"
    assert strategie["query_eng"]
    assert strategie["intervention_en"][0] == "dexmedetomidine"
    # Die Anzeige leitet nur ab; gespeichert wird erst auf Knopfdruck.
    assert not (projects.lade_projekt(projekt["pfad"]).get("suchstrategie") or {})


def test_anzeige_behaelt_eigene_begriffe(basis):
    projekt = projects.neues_projekt("Delir", basis=basis,
                                     these="Senkt Dexmedetomidin das Delir?")
    projekt = projects.konfiguriere(projekt["pfad"], pico=DE_PICO, basis=basis)
    eigene = projects.strategie_aus_begriffen(
        {"population": "adults", "intervention": "dexmedetomidine, precedex",
         "comparison": "placebo", "outcome": "delirium"},
        projects.erzeuge_englische_suchstrategie(
            projekt["these"], DE_PICO, mit_modell=False))
    projekt = projects.setze_suchstrategie(projekt["pfad"], eigene)
    assert projects.suchstrategie_fuer_anzeige(projekt)["begriffe"]["intervention"] == [
        "dexmedetomidine", "precedex"]


def test_anzeige_erneuert_ableitung_bei_geaenderter_pico(basis):
    projekt = projects.neues_projekt("Delir", basis=basis,
                                     these="Senkt Dexmedetomidin das Delir?")
    projekt = projects.konfiguriere(projekt["pfad"], pico=DE_PICO, basis=basis)
    alt = projects.erzeuge_englische_suchstrategie(
        projekt["these"], DE_PICO, mit_modell=False)
    projekt = projects.setze_suchstrategie(projekt["pfad"], alt)
    projekt = projects.konfiguriere(projekt["pfad"], pico={
        "population": "Erwachsene nach Operation",
        "intervention": "Ondansetron",
        "comparison": "Placebo",
        "outcome": "Uebelkeit"}, basis=basis)
    neu = projects.suchstrategie_fuer_anzeige(projekt)
    assert neu["signatur"] != alt["signatur"]
    assert neu["query_eng"] != alt["query_eng"]


def test_doppelte_pico_gruppe_erscheint_nicht_zweimal():
    strategie = projects.erzeuge_englische_suchstrategie(
        "Wie stark beeinflusst fruehkindlicher IQ die Schulleistung?",
        {"population": "Kinder",
         "intervention": "fr\u00fchkindlicher IQ",
         "comparison": "niedrigerer fr\u00fchkindlicher IQ",
         "outcome": "Schulleistung"}, mit_modell=False)
    assert strategie["intervention_en"] == ["early childhood IQ",
                                            "early cognitive ability"]
    assert strategie["comparison_en"] == []
    # Richtungswort raus, Vergleich kein Block, Prognosefrage ohne RCT-Filter
    # (Diagnose 20261213). Seit Query-Builder 3 fallen in der
    # Beobachtungssuche auch die Zeitwoerter: `early childhood IQ` -> `IQ`
    # (analysis/iq_schule_extraktion_20261214).
    assert strategie["query_eng"] == (
        'TITLE_ABS:"IQ" AND '
        '(TITLE_ABS:"academic achievement" OR '
        '(TITLE_ABS:academic AND TITLE_ABS:achievement)) AND '
        'OPEN_ACCESS:Y AND HAS_FT:Y')
    assert strategie["design"] == "beobachtung"
    assert strategie["rct_filter"] is False
    assert "comparison wiederholt" in strategie["hinweis"]


def test_phrasen_bleiben_in_der_query_zusammen():
    from research_agent.meta.literature import fallback_query, pico_phrasen
    phrasen = pico_phrasen({"intervention": "early childhood IQ, cognitive ability",
                            "comparison": "",
                            "outcome": "academic achievement; school grades"})
    assert phrasen["intervention"] == ["early childhood IQ", "cognitive ability"]
    assert phrasen["outcome"] == ["academic achievement", "school grades"]
    query = fallback_query(phrasen)
    assert 'TITLE_ABS:"early childhood IQ"' in query
    assert "TITLE_ABS:\"early\" " not in query
    assert "OPEN_ACCESS:Y" in query and "HAS_FT:Y" in query


def test_woerterbuch_entwurf_wird_frisch_abgeleitet(basis):
    projekt = projects.neues_projekt("Delir", basis=basis,
                                     these="Senkt Dexmedetomidin das Delir?")
    projekt = projects.konfiguriere(projekt["pfad"], pico=DE_PICO, basis=basis)
    alt = projects.erzeuge_englische_suchstrategie(
        projekt["these"], DE_PICO, mit_modell=False)
    alt["begriffe"]["population"] = ["adults", "Schulalter"]
    projekt = projects.setze_suchstrategie(projekt["pfad"], alt)
    frisch = projects.suchstrategie_fuer_anzeige(projekt)
    assert "Schulalter" not in frisch["begriffe"]["population"]


# ------------------------------------------------ Query-Builder (Diagnose 20261213)
IQ_PICO = {
    "population": "Kinder und Jugendliche im Schulalter",
    "intervention": "hoher frühkindlicher IQ (kognitive Fähigkeiten)",
    "comparison": "niedrigerer frühkindlicher IQ",
    "outcome": "Schulleistung, Schulnoten, Schulabschluss",
}
IQ_FRAGE = ("Wie stark beeinflusst ein hoher frühkindlicher IQ die Chance einen "
            "guten Schulabschluss zu haben und in welchen Schulfächern "
            "schneidet man besser ab.")


def test_richtungswort_faellt_aus_dem_begriff():
    from research_agent.meta.literature import begriff_varianten, ohne_richtungswoerter
    assert ohne_richtungswoerter("high early childhood IQ") == "early childhood IQ"
    assert ohne_richtungswoerter("niedrigerer frühkindlicher IQ") == \
        "frühkindlicher IQ"
    varianten = " ".join(begriff_varianten("high early childhood IQ"))
    assert "high" not in varianten
    assert 'TITLE_ABS:"early childhood IQ"' in varianten


def test_richtungswoerter_stehen_nicht_in_der_query():
    strategie = projects.erzeuge_englische_suchstrategie(
        IQ_FRAGE, IQ_PICO, mit_modell=False)
    query = strategie["query_eng"].lower()
    for wort in ("high", "low", "hoher", "hohe", "niedrigerer"):
        assert 'title_abs:"%s' % wort not in query
        assert " %s " % wort not in query
    # Beobachtungsfrage: Zeitwoerter fallen, der Kernbegriff bleibt.
    assert strategie["query_eng"].startswith('TITLE_ABS:"IQ" AND')


def test_vergleichsgruppe_ist_kein_eigener_und_block():
    strategie = projects.erzeuge_englische_suchstrategie(
        "Senkt Dexmedetomidin gegen Placebo die Rate an postoperativem Delir?",
        DE_PICO, mit_modell=False)
    query = strategie["query_eng"]
    assert "placebo" not in query.lower()          # Standardvergleich: draussen
    # Zwei Suchbloecke (Intervention, Outcome), danach die Filter.
    assert query.startswith('TITLE_ABS:"dexmedetomidine" AND (')
    from research_agent.meta.literature import query_problem
    assert query_problem(query) == ""


def test_fachlicher_vergleich_ist_nur_oder_variante():
    from research_agent.meta.literature import fallback_query
    query = fallback_query({"intervention": "dexmedetomidine",
                            "comparison": "clonidine",
                            "outcome": "delirium"})
    # Beide Wirkstoffe in einer ODER-Gruppe, kein zweiter UND-Block.
    assert "(TITLE_ABS:\"dexmedetomidine\" OR TITLE_ABS:\"clonidine\")" in query
    assert query.count(" AND ") == 4               # 2 Gruppen + RCT + 2 Filter


def test_phrase_ueber_drei_woerter_wird_zerlegt():
    from research_agent.meta.literature import begriff_varianten
    lang = "postoperative delirium after cardiac surgery"
    varianten = begriff_varianten(lang)
    assert varianten, "lange Phrase darf nicht leer werden"
    assert not any(v.startswith('TITLE_ABS:"') for v in varianten)
    assert varianten[0].startswith("(TITLE_ABS:postoperative AND")
    assert "TITLE_ABS:after" not in varianten[0]    # Stoppwort faellt weg


def test_klammerpruefung_verwirft_kaputte_queries():
    from research_agent.meta.literature import query_problem
    assert query_problem('(TITLE_ABS:"a" AND (TITLE_ABS:"b"') == \
        "Klammern nicht ausgeglichen"
    assert query_problem('TITLE_ABS:"a" AND TITLE_ABS:"b" OR TITLE_ABS:"c"') == \
        "UND und ODER ohne Klammern"
    assert query_problem('(TITLE_ABS:"a" OR TITLE_ABS:"b") AND OPEN_ACCESS:Y') == ""
    assert query_problem('TITLE_ABS:"high early childhood IQ"') == \
        "Richtungswort in der Phrase"
    assert query_problem("") == "Abfrage ist leer"


def test_klinische_frage_behaelt_den_rct_filter():
    strategie = projects.erzeuge_englische_suchstrategie(
        "Senkt Dexmedetomidin gegen Placebo die Rate an postoperativem Delir?",
        DE_PICO, mit_modell=False)
    assert strategie["design"] == "rct"
    assert strategie["rct_filter"] is True
    assert 'PUB_TYPE:"Randomized Controlled Trial"' in strategie["query_eng"]


def test_prognosefrage_ohne_rct_filter_mit_hinweis():
    strategie = projects.erzeuge_englische_suchstrategie(
        IQ_FRAGE, IQ_PICO, mit_modell=False)
    assert strategie["design"] == "beobachtung"
    assert strategie["rct_filter"] is False
    assert 'PUB_TYPE:"Randomized Controlled Trial"' not in strategie["query_eng"]
    assert "2x2" in strategie["design_hinweis"]


def test_neue_builder_version_verwirft_gespeicherte_strategie(basis):
    projekt = projects.neues_projekt("Delir", basis=basis,
                                     these="Senkt Dexmedetomidin das Delir?")
    projekt = projects.konfiguriere(projekt["pfad"], pico=DE_PICO, basis=basis)
    alt = projects.erzeuge_englische_suchstrategie(
        projekt["these"], DE_PICO, mit_modell=False)
    alt["query_eng"] = 'TITLE_ABS:"alte query" AND OPEN_ACCESS:Y'
    alt["qb"] = projects.QUERY_BUILDER_VERSION - 1
    projekt = projects.setze_suchstrategie(projekt["pfad"], alt)
    frisch = projects.suchstrategie_fuer_anzeige(projekt)
    assert frisch["qb"] == projects.QUERY_BUILDER_VERSION
    assert "alte query" not in (frisch.get("query_eng") or "")



def test_vergleich_als_teilmenge_der_intervention_faellt_weg():
    from research_agent.meta.literature import fallback_query
    # Modellantwort im Lauf 20261213_190602: comparison = "IQ" zu
    # intervention = "early childhood IQ". Das ist keine zweite Gruppe.
    query = fallback_query({"intervention": ["early childhood IQ"],
                            "comparison": ["IQ"],
                            "outcome": ["academic achievement"]}, mit_design=False)
    assert 'TITLE_ABS:"IQ"' not in query
    assert 'TITLE_ABS:"early childhood IQ"' in query


def test_volltexte_und_gefunde_studien_werden_gezaehlt(tmp_path):
    import sqlite3
    lauf = tmp_path / "lauf"
    (lauf / "fulltext").mkdir(parents=True)
    (lauf / "berichte").mkdir()
    for name in ("PMC1.txt", "PMC2.txt", "PMC3.xml"):
        (lauf / "fulltext" / name).write_text("x", encoding="utf-8")
    conn = sqlite3.connect(str(lauf / "lauf.db"))
    conn.execute("create table screening (id integer primary key, decision text)")
    conn.executemany("insert into screening (decision) values (?)",
                     [("include",), ("exclude",), ("include",), ("exclude",)])
    conn.commit()
    conn.close()
    kennzahlen = studio_ui._review_kennzahlen({"lauf_verzeichnis": str(lauf)})
    assert kennzahlen["volltexte"] == 2
    assert kennzahlen["gefunden"] == 4


def test_statuskarte_hat_kacheln_fuer_gefunden_und_geladen():
    html = studio_ui.seite()
    assert "st-gefunden" in html and "Studien gefunden" in html
    assert "st-geladen" in html and "davon heruntergeladen" in html


def test_projektliste_findet_projekte_neben_der_basis(tmp_path):
    # Das IQ-Projekt liegt in data/IQundSchule/<slug>, nicht in data/projekte.
    basis = tmp_path / "data" / "projekte"
    basis.mkdir(parents=True)
    thema = tmp_path / "data" / "IQundSchule"
    thema.mkdir()
    direkt = projects.neues_projekt("Direkt", basis=basis)
    daneben = projects.neues_projekt("Daneben", basis=thema)
    slugs = {p["slug"] for p in projects.liste_projekte(basis)}
    assert direkt["slug"] in slugs
    assert daneben["slug"] in slugs


# -------------------- Lauf und Vorschau senden dieselbe Abfrage (20261214)
def test_lauf_sendet_die_abfrage_der_vorschau(basis, monkeypatch):
    """Vorschau und Lauf muessen dieselbe Abfrage und denselben rct_filter nutzen.

    Lauf 20261214_101944: die Vorschau zeigte 61 Treffer, der Lauf fand 0, weil
    das Modell die Abfrage neu erfand und einen RCT-Filter anhaengte.
    """
    from research_agent.meta import orchestrator

    projekt = projects.neues_projekt("IQ und Schule", basis=basis)
    projekt = projects.konfiguriere(
        projekt["pfad"], these=IQ_FRAGE, pico=IQ_PICO, basis=basis,
        schritte={"doppellektuere_extraktion": False,
                  "komparator_gate": False})
    vorschau = projects.suchstrategie_fuer_anzeige(projekt)
    assert vorschau["rct_filter"] is False
    monkeypatch.setattr(projects, "_trefferzahl", lambda query, **kw: 61)

    gesehen = {}

    async def fake_run(frage, pico, verzeichnis, **kwargs):
        gesehen.update(kwargs)
        gesehen["frage"] = frage
        return {}

    monkeypatch.setattr(orchestrator, "run_autonomous_meta_analysis", fake_run)
    status = projects._leerer_status(projekt)
    lauf = basis / "lauf"
    lauf.mkdir()
    projects._such_lauf(projekt, lauf, status)

    plan = gesehen["suchstrategie"]
    assert plan["query"] in (vorschau["query_eng"], vorschau["query_weit"])
    assert plan["rct_filter"] is False
    assert "PUB_TYPE" not in plan["query"]


def test_rct_filter_false_entfernt_pub_type_aus_der_abfrage():
    from research_agent.meta import orchestrator

    strategie = {
        "query": ('TITLE_ABS:"early childhood IQ" AND '
                  'PUB_TYPE:"Randomized Controlled Trial" AND OPEN_ACCESS:Y'),
        "query_eng": "", "query_weit": "", "gewaehlt": "eng",
        "rct_filter": False, "design": "beobachtung",
    }
    plan = orchestrator._suchplan_aus_strategie(strategie)
    assert plan["entfernt"] is True
    assert "PUB_TYPE" not in plan["query"]
    # Eine Interventionsfrage behaelt ihren RCT-Filter.
    strategie["rct_filter"] = True
    assert 'PUB_TYPE:"Randomized Controlled Trial"' in \
        orchestrator._suchplan_aus_strategie(strategie)["query"]


def test_zweite_stufe_laeuft_als_zweite_abfrage_mit():
    from research_agent.meta import orchestrator

    plan = orchestrator._suchplan_aus_strategie({
        "query_eng": 'TITLE_ABS:"a" AND OPEN_ACCESS:Y',
        "query_weit": 'TITLE_ABS:"b" AND OPEN_ACCESS:Y',
        "gewaehlt": "weit", "rct_filter": True, "design": "rct"})
    assert plan["query"] == 'TITLE_ABS:"b" AND OPEN_ACCESS:Y'
    assert plan["zweit"] == 'TITLE_ABS:"a" AND OPEN_ACCESS:Y'


def test_berichte_lassen_sich_herunterladen(basis, secrets_pfad):
    import urllib.error
    from pathlib import Path
    from urllib.parse import quote

    projekt = projects.neues_projekt("Ladeprobe", basis=basis)
    b = Path(projekt["pfad"]) / "laeufe" / "L1" / "berichte"
    b.mkdir(parents=True)
    (b / "bericht.md").write_text("# Titel\n" + "x" * 250000, encoding="utf-8")
    info = studio_ui.starte(port=0, blockierend=False, basis=basis, secrets_pfad=secrets_pfad)

    def hole(pfad, art):
        return urllib.request.urlopen("%sapi/projekte/%s/bericht?laden=%s&pfad=%s" % (
            info["url"], projekt["slug"], art, quote(pfad, safe="")), timeout=10)
    try:
        a = hole("laeufe/L1/berichte/bericht.md", "1")
        assert a.headers["Content-Disposition"] == 'attachment; filename="bericht.md"'
        assert len(a.read()) > 250000        # ganz, nicht nur die Vorschau
        a = hole("laeufe/L1/berichte/bericht.md", "html")
        assert 'bericht.html' in a.headers["Content-Disposition"] and b"<h1" in a.read()
        for falsch in ("projekt.json", "laeufe/../berichte/x.md"):
            with pytest.raises(urllib.error.HTTPError):
                hole(falsch, "1")
    finally:
        info["server"].shutdown()
