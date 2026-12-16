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
                   comparison="State school policy vs early tracking",
                   quote="cognitive ability and early tracking, grades r = .65")
    # v2: `cognitive ability` zaehlt als Exposition, aber nur in den Variablen
    # der Zeile; das Zitat traegt sie nicht mehr. Aggregatzeilen haelt die
    # Auswahlregel `_AGGREGAT` fern.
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


def _kandidat(titel, abstract="", treffer=0, jahr=2020, pmcid="PMC1"):
    return {"pmcid": pmcid, "title": titel, "abstract": abstract,
            "anzahl_treffer": treffer, "year": jahr}


def test_relevanz_titel_vor_trefferzahl():
    b = _begriffe()
    viel = _kandidat("Music education and executive functions", treffer=31,
                     pmcid="PMC2")
    nah = _kandidat("IQ and academic achievement in primary school", treffer=1,
                    pmcid="PMC3")
    for e in (viel, nah):
        e["relevanz"] = O._relevanz(e, [], b)
    assert sorted([viel, nah], key=O._rang_beobachtung)[0]["pmcid"] == "PMC3"


def test_relevanz_zaehlt_korrelation_mit_expositionswort():
    b = _begriffe()
    e = _kandidat("Children in school")
    treffer = [{"quote": "|IQ|IQ percentile|0.299 **", "kopf": ""},
               {"quote": "|Age|0.12", "kopf": "Correlations of IQ and grades"},
               {"quote": "|Age|0.12", "kopf": "Correlations of age"}]
    r = O._relevanz(e, treffer, b)
    assert r["K"] == 2


def test_uebersicht_wird_nicht_ausgewaehlt():
    r = O._relevanz(_kandidat("IQ and academic achievement: a meta-analysis"),
                    [], _begriffe())
    assert r["uebersicht"] is True and "Uebersicht" in r["grund"]


def test_gatekeeper_tabelle_rct_unveraendert():
    zeilen = O._gatekeeper_tabelle([{"pmcid": "PMC1", "year": 2020,
                                     "vorpruefung": "pruefen",
                                     "anzahl_treffer": 2, "fenster_zeichen": 10,
                                     "befund": "2x2-Zahlen gedruckt"}], False)
    assert zeilen == ["| PMCID | Jahr | Treffer | Fenster (Zeichen) | Entscheidung |",
                      "|---|---|---|---|---|",
                      "| PMC1 | 2020 | 2 | 10 | 2x2-Zahlen gedruckt |"]


def test_v2_caption_direkt_vor_tabelle():
    # PMC9583534: Caption beginnt nicht mit `Correlation`.
    text = ("Means, standard deviations, and intercorrelations for variables.\n"
            "| |M|SD|1|2|3\n"
            "|1.MA|106.5|13.4|1| |\n"
            "|2.IPA|105.2|11.4|0.478 **|1|\n"
            "|3.RA|107.9|6.8|0.431 **|0.463 **|1\n")
    treffer = gedruckte_korrelationen(text)
    assert [t["art"] for t in treffer] == ["korrelationstabelle"] * 2
    assert "0.478" in treffer[0]["quote"]


def test_v2_fliesstext_mit_correlation_oeffnet_keine_ferne_tabelle():
    text = ("We report correlations below in a later section of the paper.\n"
            "\n\n\n"
            "|Age|9.7|0.06\n")
    assert gedruckte_korrelationen(text) == []


def test_v2_spearman_rs_und_rho():
    assert len(gedruckte_korrelationen("Ranks agreed, rs = .41, p < .01.\n")) == 1
    assert len(gedruckte_korrelationen("We found \u03c1 = 0.33.\n")) == 1
    assert gedruckte_korrelationen("The R2 = .40 of the model.\n") == []


def test_aggregat_bundeslaender_wird_nicht_ausgewaehlt():
    r = O._relevanz(_kandidat(
        "Why are there differences across German states in achievement?",
        "Intelligence patterns were analyzed at the level of\n16 states."),
        [], _begriffe())
    assert r["aggregat"] and "16 states" in r["grund"]


def test_aggregat_formeln():
    for text in ("An Ecological Study of Food Deserts and Achievement",
                 "results were aggregated to the country level",
                 "we used country-level data from PISA",
                 "risk was assessed at the census tract level"):
        assert O._relevanz(_kandidat("T", text), [], _begriffe())["aggregat"], text


def test_laendernennung_ist_kein_aggregat():
    # Unsicher heisst nicht ausschliessen: PISA-Individualdaten, Laendervergleich
    # mit Kindern als Einheit, oekologische Validitaet, Schulebene als Zufallseffekt.
    for text in ("Evidence from PISA 2018 using data from 77 countries",
                 "schoolchildren from Russia and Kyrgyzstan, two countries",
                 "settings that lack the ecological validity of a classroom",
                 "variance at the school level was modelled as a random effect",
                 "policy at the national level"):
        r = O._relevanz(_kandidat("T", text), [], _begriffe())
        assert not r["aggregat"] and r["grund"] == "", text


def test_v2_n_aus_abstract_nur_eindeutig():
    assert O._n_aus_quelle("To this end, 212 university students, 154 females") == 212
    assert O._n_aus_quelle("The study included 221 adolescents with high BMI") == 221
    assert O._n_aus_quelle("N = 221 at T1 and 300 children at T2") is None
    assert O._n_aus_quelle("no sample size here") is None


def test_v2_exposition_nur_in_variablen():
    b = O.mit_design({"intervention": ["IQ"], "outcome": ["academic achievement"]},
                     "beobachtung")
    m = O._expositionsmuster_zeile(b)
    zeile = {"effect_type": "r", "effect": 0.315, "n": 221,
             "outcome": "T2 academic performance",
             "comparison": "T1 extracurricular physical activity vs T2 academic performance",
             "quote": "|T2 academic performance|0.315|0.439 cognitive abilities"}
    assert O._korrelation_grund(zeile, lambda t: bool(m.search(t))) != ""
    zeile["comparison"] = "T2 cognitive abilities vs T2 academic performance"
    assert O._korrelation_grund(zeile, lambda t: bool(m.search(t))) == ""
    assert not m.search("cognitive flexibility")


# --- Review: n einer Korrelationszeile von Hand korrigieren ---------------

def _r_zeile():
    return {"row_id": "z1", "text_id": "t1", "effect_type": "r",
            "effect": 0.39, "n": 1964, "n_quelle": "abstract"}


def _mit_text(monkeypatch, text):
    from research_agent import database
    monkeypatch.setattr(database.Database, "__init__", lambda self, p: None)
    monkeypatch.setattr(database.Database, "read_source_text",
                        lambda self, tid: text)


def test_review_n_korrektur_mit_textbeleg(monkeypatch):
    from research_agent.meta import review_ui
    _mit_text(monkeypatch, "|9: Secondary GPA (T3)|421|0.39 **|")
    zeile = _r_zeile()
    assert review_ui._wende_korrektur(zeile, {"n": "421"}, "x.db") == ""
    assert zeile["n"] == 421 and zeile["n_quelle"] == "hand"
    assert zeile["korrigiert"] is True
    assert O._korrekturen({"zeilen": [zeile]})["z1"]["n"] == 421


def test_review_n_korrektur_ohne_beleg_abgelehnt(monkeypatch):
    from research_agent.meta import review_ui
    # 4210 und 0.421 sind kein Beleg fuer 421.
    _mit_text(monkeypatch, "N = 4210 and r = 0.421")
    zeile = _r_zeile()
    assert "nicht im Volltext" in review_ui._wende_korrektur(zeile, {"n": "421"}, "x.db")
    assert zeile["n"] == 1964 and not zeile.get("korrigiert")
    assert review_ui._wende_korrektur(zeile, {"n": "3"}, "x.db")


def test_review_n_feld_nur_fuer_korrelationen(monkeypatch):
    from research_agent.meta import review_ui
    _mit_text(monkeypatch, "n = 50")
    zeile = {"row_id": "z2", "text_id": "t1", "effect_type": "OR", "n": 10}
    assert review_ui._wende_korrektur(zeile, {"n": "50"}, "x.db") == ""
    assert zeile["n"] == 10 and not zeile.get("korrigiert")
    # Ohne Handkorrektur reist kein n in die Korrekturen.
    assert O._korrekturen({"zeilen": [dict(_r_zeile(), korrigiert=True)]})["z1"]["n"] is None


# --- Tabellenregel fuer n (tabellen_n_vorregistrierung.md) ---------------

_MATRIX = ("Text davor.\n"
           "| |N|1|2|3\n"
           "|1: Cognitive ability (T1)|1940| | | \n"
           "|2: Curiosity (T1)|1662|0.27 **| | \n"
           "|3: Secondary GPA (T3)|421|0.39 **|0.20 **| \n"
           "Text danach.")


def _start(text, stueck):
    return text.index(stueck)


def test_tabelle_paar_nimmt_das_kleinere_n():
    assert O._n_aus_tabelle(_MATRIX, _start(_MATRIX, "|3: Secondary"), 0.39) \
        == (421, "tabelle_paar")
    # Partner Zeile 1 hat 1940, Zeile 2 hat 1662: min mit 421 bleibt 421;
    # umgekehrt bestimmt der Partner das n.
    assert O._n_aus_tabelle(_MATRIX, _start(_MATRIX, "|2: Curiosity"), 0.27) \
        == (1662, "tabelle_paar")


def test_tabelle_mehrdeutiger_r_wert_gibt_obergrenze():
    text = _MATRIX.replace("0.20 **", "0.39 **")
    assert O._n_aus_tabelle(text, _start(text, "|3: Secondary"), 0.39) \
        == (421, "tabelle_zeile")


def test_tabelle_abstiniert_ohne_eindeutige_n_spalte():
    ohne = _MATRIX.replace("| |N|", "| |M|")
    assert O._n_aus_tabelle(ohne, _start(ohne, "|3: Secondary"), 0.39) is None
    doppelt = _MATRIX.replace("| |N|1|2|3", "| |N|n|2|3")
    assert O._n_aus_tabelle(doppelt, _start(doppelt, "|3: Secondary"), 0.39) is None
    # Zitat im Fliesstext: keine Tabellenzeile, keine Tabellenregel.
    assert O._n_aus_tabelle(_MATRIX, 0, 0.39) is None
    assert O._n_aus_tabelle(_MATRIX, _start(_MATRIX, "| |N|"), 0.39) is None


# --- Filter v3 (filter_v3_vorregistrierung.md) -----------------------------

def _eng(design="beobachtung"):
    return O.mit_design({"outcome": ["academic", "achievement"],
                         "outcome_englisch": ["academic achievement"],
                         "outcome_synonyme": ["math"],
                         "intervention": ["IQ"],
                         "intervention_englisch": ["early childhood", "IQ"]},
                        design)


def test_v3_interventionsfilter_kennt_die_expositionsfamilie():
    quelle = {"pmc:PMC1": "Cognitive ability and curiosity predict academic "
                          "achievement in a five-year longitudinal study."}
    zeile = _zeile(comparison="Cognitive ability T1 vs academic achievement T3",
                   quote="Achievement was predicted by cognitive ability, r = .39 (n = 421).")
    ziel, verworfen = O._zielzeilen(_Db([zeile]), _eng(), quelle)
    assert [z["id"] for z in ziel] == ["r1"], verworfen


def test_v3_interventionsfilter_rct_pfad_unveraendert():
    quelle = {"pmc:PMC1": "Cognitive ability and academic achievement."}
    _, verworfen = O._zielzeilen(_Db([_zeile()]), _eng("rct"), quelle)
    assert any("Intervention" in v["grund"] for v in verworfen)


class _RandDb:
    """Minimal-DB fuer _zitatrand: eine Zeile, ein Volltext."""

    def __init__(self, zeile, text):
        import sqlite3
        self.text = text
        self.con = sqlite3.connect(":memory:")
        self.con.execute("create table study_effects (id text, quote text, "
                         "quote_start int, quote_end int)")
        self.con.execute("insert into study_effects values (?,?,?,?)",
                         (zeile["id"], zeile["quote"], -1, -1))
        self.zeile = zeile

    def get_study_effects(self):
        return [self.zeile]

    def get_source_text_for_source(self, sid):
        return {"id": "t1"}

    def read_source_text(self, tid):
        return self.text

    def _conn(self):
        return self.con

    def gespeichert(self):
        return self.con.execute("select quote, quote_start, quote_end "
                                "from study_effects").fetchone()


_TABELLE = "Kopf\n|IQ|IQ percentile|0.299 **|0.186 **\n|Attention|-0.4|-0.2\n"


def test_v3_zitatrand_rettet_eindeutigen_treffer():
    db = _RandDb({"id": "z1", "source_id": "pmc:PMC1", "effect": 0.299,
                  "quote": "|IQ percentile|0.299 **|0.186 **| ",
                  "quote_start": -1, "rejection_reason": ""}, _TABELLE)
    gerettet = O._zitatrand(db)
    kurz = "IQ percentile|0.299 **|0.186 **"
    assert [g["id"] for g in gerettet] == ["z1"]
    start = _TABELLE.index(kurz)
    assert db.gespeichert() == (kurz, start, start + len(kurz))


def test_v3_zitatrand_aendert_nie_das_innere_und_braucht_den_wert():
    # Inneres abweichend: kein Treffer, keine Rettung.
    db = _RandDb({"id": "z1", "source_id": "pmc:PMC1", "effect": 0.299,
                  "quote": "|IQ percentile| 0.299 **|0.186 **|",
                  "quote_start": -1, "rejection_reason": ""}, _TABELLE)
    assert O._zitatrand(db) == []
    # Wert steht nicht im gekuerzten Zitat: keine Rettung.
    db = _RandDb({"id": "z1", "source_id": "pmc:PMC1", "effect": 0.5,
                  "quote": "|IQ percentile|0.299 **|0.186 **|",
                  "quote_start": -1, "rejection_reason": ""}, _TABELLE)
    assert O._zitatrand(db) == []
    # Mehrdeutig (zweimal im Text): keine Rettung.
    db = _RandDb({"id": "z1", "source_id": "pmc:PMC1", "effect": 0.299,
                  "quote": "|IQ percentile|0.299 **|0.186 **|",
                  "quote_start": -1, "rejection_reason": ""}, _TABELLE * 2)
    assert O._zitatrand(db) == []


# --- Review: r korrigieren (Wert im Zitat) und Fundstelle von n -----------

def test_review_r_korrektur_nur_mit_wert_im_zitat(monkeypatch):
    from research_agent.meta import review_ui
    _mit_text(monkeypatch, "|r| |0.531|0.498|")
    zeile = dict(_r_zeile(), effect=0.441, quote="|r|0.723|0.441|0.670|")
    # Wert nicht im Zitat: abgelehnt, nichts geaendert.
    assert "nicht im Zitat" in review_ui._wende_korrektur(zeile, {"r": "0.531"}, "x.db")
    assert zeile["effect"] == 0.441 and not zeile.get("korrigiert")
    # Neues Zitat und r in einem Schritt: angenommen.
    monkeypatch.setattr(review_ui, "_pruefe_zitat", lambda db, tid, q: (0, len(q), ""))
    assert review_ui._wende_korrektur(
        zeile, {"r": "0.531", "quote": "|r| |0.531|0.498|"}, "x.db") == ""
    assert zeile["effect"] == 0.531 and zeile["r_quelle"] == "hand"
    assert zeile["effect_modell"] == 0.441 and zeile["korrigiert"] is True
    assert O._korrekturen({"zeilen": [zeile]})["z1"]["effect"] == 0.531


def test_review_r_vorzeichen_und_bereich(monkeypatch):
    from research_agent.meta import review_ui
    _mit_text(monkeypatch, "")
    zeile = dict(_r_zeile(), effect=0.2, quote="r = -0.35 and r = .41")
    assert "nicht im Zitat" in review_ui._wende_korrektur(zeile, {"r": "0.35"}, "x.db")
    assert review_ui._wende_korrektur(zeile, {"r": "-0.35"}, "x.db") == ""
    assert zeile["effect"] == -0.35
    zeile = dict(_r_zeile(), effect=0.2, quote="r = .41")
    assert review_ui._wende_korrektur(zeile, {"r": "0.41"}, "x.db") == ""
    assert review_ui._wende_korrektur(dict(_r_zeile()), {"r": "1.2"}, "x.db")
    # Unveraendertes r ist keine Korrektur.
    zeile = dict(_r_zeile(), quote="r = 0.39")
    assert review_ui._wende_korrektur(zeile, {"r": "0.39"}, "x.db") == ""
    assert not zeile.get("korrigiert")
    assert O._korrekturen({"zeilen": [dict(_r_zeile(), korrigiert=True)]})["z1"]["effect"] is None


def test_n_beleg_bevorzugt_etikett_und_tausender():
    from research_agent.meta import review_ui
    text = ("We had 300 forms. ... Fig. 2 matrix (n = 300). Among 1,297 students; "
            "total 13000.")
    b = review_ui._n_beleg(text, 300, anker=0)
    assert b["anzahl"] == 2 and b["art"].startswith("mit Etikett")
    assert text[b["span"][0]:b["span"][1]] == "300" and "n = 300" in b["kontext"]
    b = review_ui._n_beleg(text, 1297)
    assert b["anzahl"] == 1 and text[b["span"][0]:b["span"][1]] == "1,297"
    assert review_ui._n_beleg(text, 130)["anzahl"] == 0


def test_review_r_korrektur_haelt_est_se_passend(monkeypatch):
    import math
    from research_agent.meta import review_ui
    _mit_text(monkeypatch, "")
    zeile = dict(_r_zeile(), effect=0.2, n=103, est=0.2027, se=0.1, quote="r = .41")
    assert review_ui._wende_korrektur(zeile, {"r": "0.41"}, "x.db") == ""
    assert abs(zeile["est"] - math.atanh(0.41)) < 1e-12
    assert abs(zeile["se"] - 0.1) < 1e-12
