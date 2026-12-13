"""Outcome-Tor: Messbegriffe der Familie gelten als Outcome der Frage.

Anlass Lauf 20261213_203943: 98 gelesene Effektzeilen, 86 davon verworfen mit
Grund "Outcome nennt nicht die Frage". Die Zeilen hiessen `Follow-up WIAT
Math`, `Key Stage 3 points`, `Reading comprehension at t5`. Das ist
Schulleistung, nennt aber den Wortlaut `academic achievement` nicht.
"""

from __future__ import annotations

from research_agent.meta import literature as L
from research_agent.meta import orchestrator as O

BILDUNG = ["academic", "achievement", "school", "performance"]


class _Db:
    def __init__(self, rows):
        self.rows = rows

    def get_study_effects(self):
        return self.rows


def _zeile(**werte):
    basis = {"id": "r1", "source_id": "pmc:PMC1", "extraction_kind": "llm",
             "outcome": "Key Stage 3 points",
             "quote": "| Key Stage 3 points | 41/326 | 160/6625 |",
             "events": 41, "events_control": 160,
             "n_treatment": 326, "n_control": 6625, "disputed": 0}
    basis.update(werte)
    return basis


QUELLE = {"pmc:PMC1": "A curriculum cohort of students compared with a "
                      "control group of the previous cohort."}


def _begriffe(mit_synonymen: bool):
    begriffe = {"outcome": BILDUNG,
                "outcome_englisch": ["academic achievement"],
                "intervention": ["curriculum"],
                "intervention_englisch": ["curriculum"]}
    if mit_synonymen:
        begriffe["outcome_synonyme"] = L.outcome_synonyme(BILDUNG)
    return begriffe


def test_bildung_oeffnet_ihre_messbegriffe():
    synonyme = L.outcome_synonyme(BILDUNG)
    for wort in ("WIAT", "Key Stage", "GPA", "grade", "math", "mathematics",
                 "reading", "spelling", "comprehension", "literacy",
                 "numeracy", "test score", "attainment"):
        assert wort in synonyme, wort


def test_fremde_frage_oeffnet_keine_familie():
    assert L.outcome_synonyme(["mortality", "survival"]) == []
    assert L.outcome_synonyme([]) == []


def test_iq_oeffnet_kognition_und_nicht_bildung():
    synonyme = L.outcome_synonyme(["IQ"])
    assert "MMSE" in synonyme
    assert "Key Stage" not in synonyme
    assert "reading" not in synonyme


def test_delir_oeffnet_die_psychiatrie():
    synonyme = L.outcome_synonyme(["postoperatives Delir"])
    assert "CAM-ICU" in synonyme
    assert "Key Stage" not in synonyme


def test_subtest_zeile_passt_das_tor():
    zeilen, verworfen = O._zielzeilen(_Db([_zeile()]), _begriffe(True), QUELLE)
    assert len(zeilen) == 1, verworfen
    assert zeilen[0]["tor_treffer"] == "outcome-synonym"


def test_ohne_familie_faellt_die_zeile_mit_grund():
    zeilen, verworfen = O._zielzeilen(_Db([_zeile()]), _begriffe(False), QUELLE)
    assert zeilen == []
    assert verworfen[0]["grund"].startswith("Outcome nennt nicht die Frage")


def test_wortlaut_der_frage_bleibt_staerker_als_die_familie():
    zeilen, _ = O._zielzeilen(
        _Db([_zeile(outcome="academic achievement")]), _begriffe(True), QUELLE)
    assert zeilen[0]["tor_treffer"] == "outcome-wortlaut"


def test_familie_trifft_kein_fremdwort():
    # `IQ` als Messbegriff darf nicht in `equation` stecken.
    muster = L.muster_englisch(["IQ"])
    assert muster is None or not muster.search("equation")
