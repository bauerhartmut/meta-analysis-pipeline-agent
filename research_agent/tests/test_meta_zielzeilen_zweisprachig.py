"""Zielzeilen und PICO-Sprache: englische Outcomes duerfen nicht wegfallen.

Anlass Lauf 20261213_190602: 188 gelesene Werte, 0 Zielzeilen. Der Filter
pruefte nur die deutschen PICO-Woerter (`Schulleistung`), die Studien
schreiben englisch (`academic achievement`). Die Zeile verschwand ohne Grund.
"""

from __future__ import annotations

import asyncio

from research_agent.meta import literature as L
from research_agent.meta.orchestrator import _zielzeilen

PICO = {"population": "Kinder im Schulalter",
        "intervention": "fruehkindlicher IQ (kognitive Faehigkeiten)",
        "comparison": "niedrigerer IQ",
        "outcome": "Schulleistung, Schulnoten"}


class _Modell:
    """Modellantwort ohne Netz; zaehlt die Aufrufe."""

    def __init__(self, antwort: str):
        self.antwort = antwort
        self.aufrufe = 0

    async def chat(self, messages, **_kwargs):
        self.aufrufe += 1
        return self.antwort


class _Db:
    def __init__(self, rows):
        self.rows = rows

    def get_study_effects(self):
        return self.rows


def _zeile(**werte):
    basis = {"id": "r1", "source_id": "pmc:PMC1", "extraction_kind": "llm",
             "outcome": "academic achievement",
             "quote": "| Academic achievement | 41/326 | 160/6625 |",
             "events": 41, "events_control": 160,
             "n_treatment": 326, "n_control": 6625, "disputed": 0}
    basis.update(werte)
    return basis


QUELLE = {"pmc:PMC1": "Curriculum-sampling tests and academic achievement "
                      "in a cohort of students compared with the control "
                      "group of the previous cohort."}


def test_uebersetzung_ohne_modell_nutzt_die_wortliste():
    begriffe = asyncio.run(L.zweisprachige_begriffe(PICO, None))
    assert "Schulleistung" in begriffe["outcome"]
    assert "academic achievement" in begriffe["outcome_englisch"]
    assert begriffe["uebersetzung"][0] == "kein-modell"


def test_modell_uebersetzt_einmal_und_der_cache_traegt(tmp_path):
    modell = _Modell('{"outcome": ["academic achievement", "school grades"], '
                     '"intervention": ["early childhood intelligence"]}')
    cache = tmp_path / L.UEBERSETZUNG_CACHE
    erst = asyncio.run(L.zweisprachige_begriffe(PICO, modell, cache))
    assert modell.aufrufe == 1
    assert erst["uebersetzung"][0] == "modell"
    assert "early childhood intelligence" in erst["intervention_englisch"]
    assert cache.is_file()
    zweit = asyncio.run(L.zweisprachige_begriffe(PICO, modell, cache))
    assert modell.aufrufe == 1, "der zweite Lauf darf kein Modell fragen"
    assert zweit["outcome_englisch"] == erst["outcome_englisch"]


def test_englische_pico_kostet_keinen_modellaufruf():
    modell = _Modell('{"outcome": ["academic achievement"]}')
    pico_en = {"population": "school-age children",
               "intervention": "early childhood IQ",
               "comparison": "IQ", "outcome": "academic achievement"}
    begriffe = asyncio.run(L.zweisprachige_begriffe(pico_en, modell))
    assert modell.aufrufe == 0
    assert begriffe["uebersetzung"][0] == "pico-englisch"
    assert "academic" in begriffe["outcome_englisch"] or \
        "academic achievement" in begriffe["outcome_englisch"]


def test_deutsche_pico_erkennt_die_sprache():
    assert L.sieht_deutsch_aus("Kinder im Schulalter")
    assert L.sieht_deutsch_aus("frühkindlicher IQ")
    assert not L.sieht_deutsch_aus("school-age children")
    assert not L.sieht_deutsch_aus("academic achievement")


def test_cache_gilt_nur_fuer_dieselbe_pico(tmp_path):
    cache = tmp_path / L.UEBERSETZUNG_CACHE
    asyncio.run(L.zweisprachige_begriffe(PICO, None, cache))
    andere = dict(PICO, outcome="Depression")
    gelesen = L.lese_uebersetzung(cache, andere)
    assert gelesen == {}


def test_zielzeile_findet_englisches_outcome():
    begriffe = {"outcome": ["Schulleistung"],
                "outcome_englisch": ["academic achievement"]}
    kandidaten, verworfen = _zielzeilen(_Db([_zeile()]), begriffe, QUELLE)
    assert len(kandidaten) == 1
    assert verworfen == []


def test_weggeworfene_zeile_zaehlt_ihren_grund():
    begriffe = {"outcome": ["Schulleistung"],
                "outcome_englisch": ["academic achievement"]}
    kandidaten, verworfen = _zielzeilen(
        _Db([_zeile(outcome="Enrollment", quote="| Enrollment | 12 | 20 |")]),
        begriffe, QUELLE)
    assert kandidaten == []
    assert len(verworfen) == 1
    assert "Outcome nennt nicht die Frage" in verworfen[0]["grund"]
    assert verworfen[0]["outcome"] == "Enrollment"


def test_zeile_mit_deutschem_outcome_bleibt():
    begriffe = {"outcome": ["Schulleistung"]}
    kandidaten, _verworfen = _zielzeilen(
        _Db([_zeile(outcome="Schulleistung")]), begriffe, QUELLE)
    assert len(kandidaten) == 1


def test_ohne_outcome_woerter_bleibt_der_filter_aus():
    kandidaten, _verworfen = _zielzeilen(_Db([_zeile(outcome="irgendwas")]),
                                         {}, QUELLE)
    assert len(kandidaten) == 1


def test_englisches_muster_verlangt_die_ganze_phrase():
    muster = L.muster_englisch(["school achievement"])
    assert muster is not None and muster.search("School  achievement in 2024")
    assert muster.search("school") is None


def test_ohne_englische_outcomes_bleibt_die_liste_leer():
    assert L.muster_englisch([]) is None
    assert L.muster_englisch(["xy"]) is None


def test_abkuerzung_zaehlt_ganz():
    muster = L.muster_englisch(["GPA"])
    assert muster is not None and muster.search("First year GPA (FYGPA)")
    assert L.muster_englisch(["IQ"]).search("IQ test")
