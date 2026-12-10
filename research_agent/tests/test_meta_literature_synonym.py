"""Tests der zweistufigen Suche: Zusammenfuehrung und Deduplizierung."""

from __future__ import annotations

import asyncio

from research_agent.meta.literature import baue_synonym_suchstring, suche_zweistufig


def _k(pmcid=None, doi=None, pmid=None, titel="", jahr=2020):
    return {"pmcid": pmcid, "doi": doi, "pmid": pmid, "title": titel,
            "year": jahr}


def test_dedupliziert_ueber_pmcid_ohne_acht_auf_schreibweise():
    q1 = {"query": "A", "treffer_gesamt": 2,
          "kandidaten": [_k(pmcid="PMC1"), _k(pmcid="PMC2")]}
    q2 = {"query": "B", "treffer_gesamt": 2,
          "kandidaten": [_k(pmcid="pmc1"), _k(pmcid="PMC3")]}
    gesamt = suche_zweistufig(q1, q2)
    assert [k["pmcid"] for k in gesamt["kandidaten"]] == ["PMC1", "PMC2", "PMC3"]
    assert gesamt["ueberschneidung"] == 1
    assert gesamt["nach_deduplizierung"] == 3
    assert gesamt["q1"]["uebernommen"] == 2
    assert gesamt["q2"]["uebernommen"] == 1
    # Die Summe der Rohtreffer bleibt sichtbar, auch wenn sie doppelt zaehlt.
    assert gesamt["treffer_gesamt"] == 4
    assert gesamt["kandidaten"][0]["herkunft"] == "q1+q2"


def test_dedupliziert_ueber_doi_wenn_eine_abfrage_keinen_pmcid_hat():
    # Eine Abfrage findet den Datensatz mit DOI, die andere mit PMCID: es ist
    # dieselbe Publikation und darf nicht zweimal gescreent werden.
    q1 = {"query": "A", "treffer_gesamt": 1,
          "kandidaten": [_k(doi="10.1000/ABC")]}
    q2 = {"query": "B", "treffer_gesamt": 1,
          "kandidaten": [_k(pmcid="PMC9", doi="10.1000/abc")]}
    gesamt = suche_zweistufig(q1, q2)
    assert len(gesamt["kandidaten"]) == 1
    einziger = gesamt["kandidaten"][0]
    assert einziger["pmcid"] == "PMC9"      # fehlendes Feld wird ergaenzt
    assert einziger["doi"] == "10.1000/ABC"  # erster Wert bleibt
    assert einziger["herkunft"] == "q1+q2"
    assert gesamt["ueberschneidung"] == 1


def test_dedupliziert_ueber_pmid():
    q1 = {"query": "A", "treffer_gesamt": 1, "kandidaten": [_k(pmid="123")]}
    q2 = {"query": "B", "treffer_gesamt": 1, "kandidaten": [_k(pmid="123")]}
    gesamt = suche_zweistufig(q1, q2)
    assert len(gesamt["kandidaten"]) == 1
    assert gesamt["nach_deduplizierung"] == 1


def test_titel_ist_der_letzte_schluessel():
    q1 = {"query": "A", "treffer_gesamt": 1,
          "kandidaten": [_k(titel="A Trial  Of Ondansetron")]}
    q2 = {"query": "B", "treffer_gesamt": 1,
          "kandidaten": [_k(titel="a trial of ondansetron")]}
    gesamt = suche_zweistufig(q1, q2)
    assert len(gesamt["kandidaten"]) == 1
    assert gesamt["ueberschneidung"] == 1


def test_verschiedene_publikationen_bleiben_getrennt():
    q1 = {"query": "A", "treffer_gesamt": 1, "kandidaten": [_k(pmcid="PMC1")]}
    q2 = {"query": "B", "treffer_gesamt": 1, "kandidaten": [_k(pmcid="PMC2")]}
    gesamt = suche_zweistufig(q1, q2)
    assert [k["herkunft"] for k in gesamt["kandidaten"]] == ["q1", "q2"]
    assert gesamt["ueberschneidung"] == 0


def test_ohne_zweite_abfrage_bleibt_die_erste():
    q1 = {"query": "A", "treffer_gesamt": 2,
          "kandidaten": [_k(pmcid="PMC1"), _k(pmcid="PMC2")]}
    gesamt = suche_zweistufig(q1, {"query": "", "kandidaten": [],
                                   "treffer_gesamt": 0})
    assert gesamt["nach_deduplizierung"] == 2
    assert gesamt["q2"]["treffer_gesamt"] == 0
    assert gesamt["q2"]["uebernommen"] == 0
    assert gesamt["treffer_gesamt"] == 2


def test_synonym_abfrage_ohne_modell_erfindet_nichts():
    ergebnis = asyncio.run(baue_synonym_suchstring(None, "Frage", {}))
    assert ergebnis["query"] == ""
    assert ergebnis["quelle"] == "keine"
    assert "kein Modell" in ergebnis["hinweis"]


def test_synonym_abfrage_verwirft_unbrauchbare_antwort():
    class _Modell:
        async def chat(self, *args, **kwargs):
            return "keine Ahnung"

    ergebnis = asyncio.run(baue_synonym_suchstring(_Modell(), "Frage", {}))
    assert ergebnis["query"] == ""
    assert "verworfen" in ergebnis["hinweis"]


def test_synonym_abfrage_nimmt_eine_gefeldete_abfrage():
    class _Modell:
        async def chat(self, *args, **kwargs):
            return ("OPEN_ACCESS:Y AND HAS_FT:Y AND "
                    "PUB_TYPE:\"Randomized Controlled Trial\" AND "
                    "TITLE_ABS:(\"5-HT3\" OR zofran) AND TITLE_ABS:placebo")

    ergebnis = asyncio.run(baue_synonym_suchstring(_Modell(), "Frage", {}))
    assert ergebnis["quelle"] == "modell"
    assert "TITLE_ABS:" in ergebnis["query"]
