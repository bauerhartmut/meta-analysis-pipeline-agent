"""Korrelationspfad fuer beobachtende Fragen (design = beobachtung).

Anlass Lauf 20261214_151250 (IQ und Schulleistung): 277 gelesene Zeilen,
77 davon Korrelationen r, 0 Ereigniszahlen. Das Zieltor verlangte eine
2x2-Tafel und eine Kontrollbedingung; jede Zeile fiel heraus
(analysis/iq_schule_extraktion_20261214).
"""

from __future__ import annotations

import math

from research_agent.meta import orchestrator as O
from research_agent.meta.pooling import SCALE_Z, standardize
from research_agent.meta.reading import gedruckte_korrelationen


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


# Kein Kontrollwort: eine Kohorte hat keinen Kontrollarm.
QUELLE = {"pmc:PMC1": "Early IQ and later academic achievement in a "
                      "birth cohort of school children."}


def _begriffe(design="beobachtung"):
    return O.mit_design({"outcome": ["academic", "achievement"],
                         "outcome_englisch": ["academic achievement"],
                         "outcome_synonyme": ["math"],
                         "intervention": ["early", "childhood", "IQ"],
                         "intervention_englisch": ["IQ"]}, design)


def test_korrelation_mit_n_passiert_das_zieltor():
    ziel, verworfen = O._zielzeilen(_Db([_zeile()]), _begriffe(), QUELLE)
    assert [z["id"] for z in ziel] == ["r1"]
    assert verworfen == []


def test_rct_pfad_bleibt_unveraendert():
    ziel, verworfen = O._zielzeilen(_Db([_zeile()]), _begriffe("rct"), QUELLE)
    assert ziel == []
    assert verworfen[0]["grund"].startswith(
        "Studie nennt keine Kontrollbedingung")


def test_beta_bleibt_draussen_mit_grund():
    ziel, verworfen = O._zielzeilen(
        _Db([_zeile(effect_type="beta", effect=0.3)]), _begriffe(), QUELLE)
    assert ziel == []
    assert "Effekttyp 'beta'" in verworfen[0]["grund"]


def test_korrelation_ohne_n_bleibt_draussen():
    ziel, verworfen = O._zielzeilen(
        _Db([_zeile(n=None)]), _begriffe(), QUELLE)
    assert ziel == []
    assert verworfen[0]["grund"] == O.GRUND_KORRELATION


def test_korrelation_ohne_exposition_in_der_zeile():
    zeile = _zeile(outcome="Math achievement", comparison="BMI vs math",
                   quote="BMI correlated with math achievement, r = .10.")
    ziel, verworfen = O._zielzeilen(_Db([zeile]), _begriffe(), QUELLE)
    assert ziel == []
    assert "Exposition" in verworfen[0]["grund"]


def test_je_quelle_die_groesste_fallzahl():
    a = _zeile(id="a", n=100)
    b = _zeile(id="b", n=400)
    ziel, _ = O._zielzeilen(_Db([a, b]), _begriffe(), QUELLE)
    assert [z["id"] for z in ziel] == ["b"]


def test_standardize_bringt_r_auf_fisher_z():
    est, se, skala, grund = standardize(
        _zeile(quote_start=0, quote_end=10))
    assert grund == ""
    assert skala == SCALE_Z
    assert math.isclose(est, math.atanh(0.45))
    assert math.isclose(se, 1 / math.sqrt(207))


def test_als_r_transformiert_zurueck():
    aus = O._als_r({"k": 2, "pooled": math.atanh(0.3), "ci_low": None,
                    "ci_high": math.atanh(0.5), "hksj_low": None,
                    "hksj_high": None})
    assert math.isclose(aus["r"], 0.3)
    assert math.isclose(aus["ci_high"], 0.5)
    assert aus["ci_low"] is None


def test_gatekeeper_erkennt_gedruckte_korrelation():
    text = ("Results\nIQ was related to grades, r = .32, p < .001.\n"
            "Model fit R2 = .40 only.\nr(405) = -0.19 for attention.\n")
    treffer = gedruckte_korrelationen(text, ["grades"])
    assert len(treffer) == 2
    for t in treffer:
        assert text[t["start"]:t["end"]] == t["quote"]
    assert treffer[0]["direkt"] is True


def test_protokoll_folgt_dem_design():
    rct = O._protokoll_text("Frage", {"outcome": "x"}, "q")
    beob = O._protokoll_text("Frage", {"outcome": "x"}, "q",
                             design="beobachtung")
    assert "randomisierte kontrollierte Studie" in rct
    assert "randomisierte" not in beob
    assert "Fisher-z" in beob


def test_zeitwort_traegt_keine_exposition():
    # PMC10850557: `early tracking` ist Bildungspolitik, kein frueher IQ.
    zeile = _zeile(outcome="Math achievement at young age",
                   comparison="State cognitive ability vs early tracking",
                   quote="cognitive ability and early tracking, grades r = .65")
    ziel, verworfen = O._zielzeilen(_Db([zeile]), _begriffe(), QUELLE)
    assert ziel == []
    assert "Exposition" in verworfen[0]["grund"]


def test_expositionswoerter_ohne_zeitangabe():
    assert O._expositionswoerter(_begriffe()) == ["IQ"]
    assert O._expositionswoerter({"intervention": ["early"]}) == ["early"]


def test_gatekeeper_erkennt_korrelationstabelle():
    # PMC5175510 Table 5: r nur als Tabellenwert, kein `r =`.
    text = ("Correlations of academic achievement test scores and IQ\n"
            + "|Variable||Arabic|Arithmetic\n"
            + "|IQ|IQ percentile|0.299 **|0.186 **\n"
            + "\n" * 20
            + "|Later table|12|0.45\n")
    treffer = gedruckte_korrelationen(text, ["academic"])
    assert [t["art"] for t in treffer] == ["korrelationstabelle"]
    assert "0.299" in treffer[0]["quote"]


def test_erwaehnung_oeffnet_keine_tabelle():
    text = ("We computed Pearson correlations between all measures.\n"
            "|Age (yrs.)| |9.77 \u00b1 1.4|8.78 \u00b1 1.34|0.06\n")
    assert gedruckte_korrelationen(text) == []
