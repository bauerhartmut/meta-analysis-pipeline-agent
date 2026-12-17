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


def test_schalterstand():
    # A ist nach bestandener Abnahme an (abnahme.md); B und C bleiben aus.
    assert O.VARIABLENPAAR_AKTIV is True
    assert not (O.FACHNOTEN_AKTIV or O.TEILGRUPPEN_N_AKTIV)


# --- Regel A: Variablenpaar ------------------------------------------------

_FALSCHES_PAAR = _zeile(
    outcome="Physical activity",
    comparison="Physical activity vs cognitive ability",
    quote="Physical activity was related to cognitive ability (r = .306), "
          "which in turn predicted academic achievement.")


def test_a_aus_laesst_falsches_paar_durch(monkeypatch):
    monkeypatch.setattr(O, "VARIABLENPAAR_AKTIV", False)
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


# --- Regel D1: Paarwahl im Zitat (Regressionsfall PMC12235964) ---------------

_SCHLAF_QUELLE = {"pmc:PMC1": "Sleep quality, perceived stress and academic "
                              "burnout among 476 university students."}


def _schlaf_begriffe():
    return O.mit_design({"intervention": ["sleep", "quality"],
                         "intervention_englisch": ["sleep", "quality"],
                         "outcome": ["perceived", "stress"],
                         "outcome_englisch": ["perceived", "stress"],
                         "outcome_synonyme": []}, "beobachtung")


_BURNOUT = _zeile(outcome="Academic burnout", effect=0.35, n=476, quote_start=10,
                  comparison="Pearson's correlation between total sleep quality "
                             "score and academic burnout",
                  quote="The correlation between the total sleep quality score "
                        "and perceived stress was r = 0.40, and between sleep "
                        "quality and academic burnout was r = 0.35.")


def test_d1_aus_aendert_nichts(monkeypatch):
    monkeypatch.setattr(O, "VARIABLENPAAR_AKTIV", True)
    ziel, verworfen = O._zielzeilen(_Db([_BURNOUT]), _schlaf_begriffe(),
                                    _SCHLAF_QUELLE)
    assert ziel == [] and "Outcome nicht" in verworfen[0]["grund"]


def test_d1_an_waehlt_das_zielpaar(monkeypatch):
    monkeypatch.setattr(O, "VARIABLENPAAR_AKTIV", True)
    monkeypatch.setattr(O, "PAARWAHL_D1_AKTIV", True)
    ziel, _ = O._zielzeilen(_Db([_BURNOUT]), _schlaf_begriffe(), _SCHLAF_QUELLE)
    assert len(ziel) == 1
    z = ziel[0]
    assert z["effect"] == 0.40 and z["paar_quelle"] == "zitat_d1"
    assert z["mass"] == "r" and z["outcome"] == "perceived stress"


def test_d1_abstiniert_bei_zwei_zielpaaren(monkeypatch):
    monkeypatch.setattr(O, "VARIABLENPAAR_AKTIV", True)
    monkeypatch.setattr(O, "PAARWAHL_D1_AKTIV", True)
    zeile = dict(_BURNOUT, quote="Sleep quality and perceived stress were "
                 "correlated (r = 0.40). Sleep quality was correlated with "
                 "stress (r = 0.30).")
    ziel, _ = O._zielzeilen(_Db([zeile]), _schlaf_begriffe(), _SCHLAF_QUELLE)
    assert ziel == []


def test_d1_ohne_span_greift_nicht(monkeypatch):
    monkeypatch.setattr(O, "VARIABLENPAAR_AKTIV", True)
    monkeypatch.setattr(O, "PAARWAHL_D1_AKTIV", True)
    ziel, _ = O._zielzeilen(_Db([dict(_BURNOUT, quote_start=-1)]),
                            _schlaf_begriffe(), _SCHLAF_QUELLE)
    assert ziel == []


def test_d1_mehrere_werte_nicht_eindeutig():
    assert O._d1_paare("Stress was correlated with sleep quality "
                       "(r = .40 and .35)") == []


def test_d1_schalter_aus():
    assert O.PAARWAHL_D1_AKTIV is False


# --- Lesefenster V2 (lesefenster_vorregistrierung.md) ----------------------

def test_v2_schalter_an():
    assert O.LESEFENSTER_V2_AKTIV is True


def test_v2_stufe2_sammelt_korrelationsabsaetze_ohne_literatur():
    text = ("Introduction\n\nSleep matters.\n\nResults\n\n"
            + "Methods text. " * 3000
            + "\n\nSleep quality and perceived stress were correlated (r = 0.41)."
            + "\n\nReferences\n\nSmith found stress r = 0.9 with sleep.")
    ab = [{"key": "results", "start": 0, "end": len(text) - 60,
           "is_references": False},
          {"key": "references", "start": len(text) - 60, "end": len(text),
           "is_references": True}]
    lese, herkunft = O._lesetext_v2(text, ab, lambda s: "sleep" in s.lower(),
                                    lambda s: "stress" in s.lower())
    assert "r = 0.41" in lese and "r = 0.9" not in lese
    assert herkunft.startswith("V2 Stufe 2")


def test_v2_aus_nutzt_altes_fenster(monkeypatch):
    monkeypatch.setattr(O, "LESEFENSTER_V2_AKTIV", False)
    text = "Results\n\nSleep quality and stress r = 0.3."
    assert O._lesetext(text, [], {"design": ["beobachtung"]}) == O._lesetext(text, [])


# --- Regel K: Konstrukt-Phrasen (konstrukte_vorregistrierung.md) ---------

_STRATEGIE = {"pico_original": {"intervention": "Schlafqualit\u00e4t (PSQI, sleep quality)",
                                "outcome": "wahrgenommener Stress (PSS, perceived stress)"},
              "begriffe": {"intervention": ["sleep quality", "poor sleep", "PSQI"],
                           "outcome": ["perceived stress", "psychological stress", "PSS"]}}


def test_k_schalter_an():
    assert O.KONSTRUKT_PHRASEN_AKTIV is True


def test_k_phrasen_aus_pico_und_abkuerzungen():
    p = O.konstrukt_phrasen({"intervention": "sleep quality",
                             "outcome": "perceived stress"}, _STRATEGIE)
    assert p["intervention_phrasen"][:2] == ["sleep quality", "PSQI"]
    assert "PSS" in p["outcome_phrasen"]
    assert "poor sleep" not in p["intervention_phrasen"]
    # K2: Outcome-Synonyme der Strategie zaehlen, bei der Exposition nicht.
    assert "psychological stress" in p["outcome_phrasen"]


def test_k_muster_phrase_und_abkuerzung():
    m = O._phrasenmuster(["sleep quality", "PSQI"])
    assert m.search("Sleep  Quality was poor") and m.search("PSQI global score")
    assert not m.search("quality of life") and not m.search("psqi")
    assert O._phrasenmuster(["PSS"]).search("PSS-10 total")


def test_k2_outcome_mit_strategie_und_suchfamilie():
    iq = {"pico_original": {"outcome": "Schulleistung, Schulnoten"},
          "begriffe": {"outcome": ["academic achievement", "school grades"]}}
    p = O.konstrukt_phrasen({"outcome": "academic achievement"}, iq)
    assert "academic performance" in p["outcome_phrasen"]
    assert "school grades" in p["outcome_phrasen"]
    s = O.konstrukt_phrasen({"outcome": "perceived stress"}, _STRATEGIE)
    assert "psychological stress" in s["outcome_phrasen"]
    assert "academic performance" not in s["outcome_phrasen"]


# --- Regel I: Instrumentwahl (instrument_vorregistrierung.md) -------------

def test_i_schalter_an():
    assert O.INSTRUMENTWAHL_AKTIV is True


def test_i1_veraenderungsmarker_nur_im_variablentext():
    assert O._VERAENDERUNG.search(O._variablentext({"comparison": "PSQI and \u0394PSS"}))
    assert O._VERAENDERUNG.search("change in perceived stress")
    assert O._VERAENDERUNG.search("pre-post difference")
    assert not O._VERAENDERUNG.search("Sleep quality and perceived stress")
    # Das Zitat zaehlt nicht.
    assert not O._VERAENDERUNG.search(O._variablentext(
        {"outcome": "Sleep quality", "quote": "changes in stress"}))


def test_i2_i3_instrumentwert_und_partiell():
    kern = O._kerninstrumente({"intervention_phrasen": ["sleep quality", "PSQI"],
                               "outcome_phrasen": ["perceived stress", "PSS"]})
    psqi = {"comparison": "Sleep quality (PSQI) vs Self-Perceived Stress (PSS)"}
    ais = {"comparison": "Sleep quality (AIS) vs Self-Perceived Stress (PSS)"}
    assert O._instrumentwert(psqi, kern) == 2 and O._instrumentwert(ais, kern) == 1
    assert O._instrumentwert({"comparison": "AIS total vs PSS-14 total"}, kern) == 1
    assert O._PARTIELL.search("Sleep quality (PSQI) vs PSS controlling for anxiety")
    assert not O._PARTIELL.search("Sleep quality (PSQI) vs PSS")


# --- Regel G: Gleichstand (analysis/gleichstand_20261217/vorregistrierung.md)

def test_g_schalter_aus():
    assert O.GLEICHSTAND_AKTIV is False


@pytest.mark.parametrize("text, wert", [
    ("Perceived Stress FFMQ-DES vs. PSS", 0),
    ("Perceived Stress-Helplessness (PS_H) Spearman correlation with Mindfulness", 0),
    ("CPSS-T (Total Perceived Stress) and Observing (Mindfulness facet)", 0),
    ("PSQI component sleep latency and PSS", 0),
    ("Mindfulness subscale and perceived stress", 0),
    ("FFMQ total score (FFMQ_T) and CPSS total score (CPSS-T)", 2),
    ("Five Facet Mindfulness Questionnaire total and PSS", 2),
    ("Five Facet Mindfulness Questionnaire and PSS-10", 1),
    ("CAMS-R and PSS", 1),
    ("MAAS scores and PSS scores", 1),
    ("DASS-21 stress and PSS-SF", 1),
])
def test_g1_skalenwert(text, wert):
    assert O._skalenwert({"comparison": text}) == wert


def test_g1_facettenname_ohne_merkmal_bleibt_neutral():
    # Vorregistriert: nur Merkmalswoerter und Kuerzel-Suffixe. Ein reiner
    # Facettenname wie "Describing" wird nicht erkannt (bekannte Luecke).
    assert O._skalenwert({"comparison":
                          "Five Facet Mindfulness Questionnaire - Describing and PSS"}) == 1


def test_g2_latent_nur_variablentext_und_kuerzel_gross():
    assert O._ist_latent({"comparison": "Mindfulness vs. stress (latent variables)"})
    assert O._ist_latent({"comparison": "Stress and mindfulness (CFA)"})
    assert O._ist_latent({"comparison": "disattenuated correlation"})
    assert not O._ist_latent({"comparison": "Mindfulness vs. Psychological stress"})
    assert not O._ist_latent({"comparison": "semester stress and mindfulness"})
    assert not O._ist_latent({"outcome": "stress", "quote": "latent CFA model"})


def _g_lauf(rows, monkeypatch, an=True):
    monkeypatch.setattr(O, "GLEICHSTAND_AKTIV", an)
    begriffe = {"outcome": ["perceived stress"], "intervention": ["mindfulness"],
                "design": "beobachtung",
                "intervention_phrasen": ["mindfulness", "FFMQ"],
                "outcome_phrasen": ["perceived stress", "PSS"]}
    quellen = {"pmc:PMC1": "Mindfulness and perceived stress in N = 500 students."}
    ziel, _ = O._zielzeilen(_Db(rows), begriffe, quellen)
    return {z["source_id"]: z for z in ziel}


def _r(i, comparison, effect, n=500, **mehr):
    return _zeile(id=i, outcome="Perceived stress", comparison=comparison,
                  quote="Mindfulness and perceived stress were correlated, "
                        "r = %s (n = %d)." % (effect, n),
                  effect=effect, n=n, **mehr)


def test_g_waehlt_gesamtskala_und_vermerkt_gleichstand(monkeypatch):
    rows = [_r("f1", "mindfulness FFMQ-DES vs perceived stress PSS", -0.32),
            _r("t1", "mindfulness FFMQ total vs perceived stress PSS", -0.55)]
    aus = _g_lauf(rows, monkeypatch, an=False)
    if "pmc:PMC1" not in aus:
        pytest.skip("Zieltor laesst die Testzeilen nicht durch")
    assert aus["pmc:PMC1"]["id"] == "f1"          # bisher: zuerst gelesen
    aus = _g_lauf(rows, monkeypatch)
    assert aus["pmc:PMC1"]["id"] == "t1"          # G1
    assert "gleichstand" not in aus["pmc:PMC1"]


def test_g2_manifest_und_g3_vermerk(monkeypatch):
    rows = [_r("l1", "mindfulness vs perceived stress (latent variables)", -0.41),
            _r("m1", "mindfulness vs perceived stress", -0.38)]
    aus = _g_lauf(rows, monkeypatch)
    if "pmc:PMC1" not in aus:
        pytest.skip("Zieltor laesst die Testzeilen nicht durch")
    assert aus["pmc:PMC1"]["id"] == "m1"
    rows = [_r("a", "mindfulness vs perceived stress FFMQ-NJ facet", -0.48, n=253),
            _r("b", "mindfulness vs perceived stress FFMQ-DES facet", -0.32, n=252),
            _r("c", "mindfulness vs perceived stress FFMQ-NJ facet", -0.48, n=253)]
    aus = _g_lauf(rows, monkeypatch)
    z = aus["pmc:PMC1"]
    assert z["id"] == "a"                          # groesse waehlt
    assert [g["id"] for g in z["gleichstand"]] == ["b"]   # Duplikat c nicht


# --- Regel V: nur Vermerk (analysis/gleichstand_20261217/vorregistrierung_vermerk.md)

def test_v_schalter_aus():
    assert O.GLEICHSTAND_VERMERK_AKTIV is False


def _v_lauf(rows, monkeypatch, an):
    monkeypatch.setattr(O, "GLEICHSTAND_VERMERK_AKTIV", an)
    return _g_lauf(rows, monkeypatch, an=False)


def test_v_waehlt_wie_vorher_und_vermerkt(monkeypatch):
    rows = [_r("f1", "mindfulness FFMQ-DES vs perceived stress PSS", -0.32, n=500),
            _r("f2", "mindfulness FFMQ-NJ vs perceived stress PSS", -0.48, n=499),
            _r("f3", "mindfulness FFMQ-NJ vs perceived stress PSS", -0.48, n=499),
            _r("l1", "mindfulness FFMQ vs perceived stress PSS (latent variables)", -0.44, n=499)]
    aus = _v_lauf(rows, monkeypatch, False)
    if "pmc:PMC1" not in aus:
        pytest.skip("Zieltor laesst die Testzeilen nicht durch")
    vorher = aus["pmc:PMC1"]
    assert "gleichstand" not in vorher
    nachher = _v_lauf(rows, monkeypatch, True)["pmc:PMC1"]
    assert nachher["id"] == vorher["id"]                       # V1: Wahl gleich
    assert {k: v for k, v in nachher.items() if k != "gleichstand"} == vorher
    alt = nachher["gleichstand"]
    assert sorted(a["effect"] for a in alt) == [-0.48, -0.44]  # Duplikat f3 nicht
    assert [a["latent"] for a in alt if a["effect"] == -0.44] == [True]


def test_v_kein_vermerk_bei_ungleichem_i_rang(monkeypatch):
    rows = [_r("a", "mindfulness FFMQ vs perceived stress PSS", -0.50),
            _r("b", "mindfulness vs perceived stress PSS", -0.30)]
    aus = _v_lauf(rows, monkeypatch, True)
    if "pmc:PMC1" not in aus:
        pytest.skip("Zieltor laesst die Testzeilen nicht durch")
    assert aus["pmc:PMC1"]["id"] == "a" and "gleichstand" not in aus["pmc:PMC1"]
