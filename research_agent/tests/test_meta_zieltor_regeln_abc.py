"""Regeln A-C aus dem IQ-Projekt (analysis/schlaf_regeln_20261216/vorregistrierung.md).

Regressionstests an den Fehlfaellen PMC13230833, PMC5175510 und PMC12470879.
Sie zeigen nur, dass die Regeln diese Faelle treffen; eine Validierung sind
sie nicht (die Regeln wurden an ihnen entworfen). Alle Schalter stehen im
Code auf aus.
"""

from __future__ import annotations

import pytest

from research_agent.meta import orchestrator as O


class _Db:
    def __init__(self, rows):
        self.rows = rows

    def get_study_effects(self):
        return self.rows


def _zeile(**werte):
    basis = {"id": "r1", "source_id": "pmc:PMC1", "extraction_kind": "llm",
             "outcome": "Math achievement",
             "comparison": "IQ vs math achievement",
             "quote": "IQ correlated with math achievement, r = .45 (n = 210).",
             "effect_type": "r", "effect": 0.45, "n": 210,
             "events": None, "events_control": None,
             "n_treatment": None, "n_control": None, "disputed": 0}
    basis.update(werte)
    return basis


QUELLE = {"pmc:PMC1": "Cognitive ability, IQ and academic achievement in "
                      "N = 695 school children."}


def _begriffe():
    return O.mit_design({"outcome": ["academic", "achievement"],
                         "outcome_englisch": ["academic achievement"],
                         "outcome_synonyme": ["math"],
                         "intervention": ["IQ"],
                         "intervention_englisch": ["IQ", "cognitive ability"]},
                        "beobachtung")


def test_schalter_stehen_auf_aus():
    assert not (O.VARIABLENPAAR_AKTIV or O.FACHNOTEN_AKTIV
                or O.TEILGRUPPEN_N_AKTIV)


# --- Regel A: Variablenpaar ------------------------------------------------

_FALSCHES_PAAR = _zeile(
    outcome="Physical activity",
    comparison="Physical activity vs cognitive ability",
    quote="Physical activity was related to cognitive ability (r = .306), "
          "which in turn predicted academic achievement.")


def test_a_aus_laesst_falsches_paar_durch():
    ziel, _ = O._zielzeilen(_Db([_FALSCHES_PAAR]), _begriffe(), QUELLE)
    assert [z["id"] for z in ziel] == ["r1"]


def test_a_an_verwirft_falsches_paar(monkeypatch):
    monkeypatch.setattr(O, "VARIABLENPAAR_AKTIV", True)
    ziel, verworfen = O._zielzeilen(_Db([_FALSCHES_PAAR]), _begriffe(), QUELLE)
    assert ziel == []
    assert verworfen[0]["grund"] == "Korrelation nennt das Outcome nicht (Zeile)"


def test_a_an_behaelt_richtiges_paar(monkeypatch):
    monkeypatch.setattr(O, "VARIABLENPAAR_AKTIV", True)
    ziel, _ = O._zielzeilen(_Db([_zeile()]), _begriffe(), QUELLE)
    assert [z["id"] for z in ziel] == ["r1"]


# --- Regel B: Fachnoten ----------------------------------------------------

_FACHNOTE = _zeile(outcome="Mid-year Arabic score",
                   comparison="IQ vs Mid-year Arabic score",
                   quote="IQ and Mid-year Arabic score: r = .41")


def test_b_aus_verwirft_fachnote():
    ziel, _ = O._zielzeilen(_Db([_FACHNOTE]), _begriffe(), QUELLE)
    assert ziel == []


def test_b_an_rettet_fachnote(monkeypatch):
    monkeypatch.setattr(O, "FACHNOTEN_AKTIV", True)
    ziel, _ = O._zielzeilen(_Db([_FACHNOTE]), _begriffe(), QUELLE)
    assert [z["id"] for z in ziel] == ["r1"]


@pytest.mark.parametrize("text", ["sleep quality score", "stress score",
                                  "grade 5"])
def test_b_keine_fachnote(text):
    assert not O._FACHNOTEN.search(text)


# --- Regel C: Teilgruppen-Schutz -------------------------------------------

_TEILGRUPPE = _zeile(n=None,
                     comparison="IQ vs math achievement (migration background)",
                     quote="Students with migration background: r = .31")


def test_c_aus_nimmt_gesamt_n():
    ziel, _ = O._zielzeilen(_Db([_TEILGRUPPE]), _begriffe(), QUELLE)
    assert ziel[0]["n"] == 695 and ziel[0]["n_quelle"] == "abstract"


def test_c_an_blockiert_gesamt_n(monkeypatch):
    monkeypatch.setattr(O, "TEILGRUPPEN_N_AKTIV", True)
    ziel, verworfen = O._zielzeilen(_Db([_TEILGRUPPE]), _begriffe(), QUELLE)
    assert ziel == []
    assert "migration background" in verworfen[0]["grund"]


def test_c_an_laesst_gesamtstichprobe_durch(monkeypatch):
    monkeypatch.setattr(O, "TEILGRUPPEN_N_AKTIV", True)
    ziel, _ = O._zielzeilen(_Db([_zeile(n=None)]), _begriffe(), QUELLE)
    assert ziel[0]["n"] == 695
