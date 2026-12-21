"""Tests der Erweiterung an erfundenen Arbeiten."""
import pytest

import auswahl_erweitert as w
from auswahl_erweitert import regeln


def doku(*zeilen):
    kopf, *rest = [z.split("|") for z in zeilen]
    t = "<thead><tr>" + "".join(f"<th>{c}</th>" for c in kopf) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in z) + "</tr>" for z in rest) + "</tbody>"
    return regeln.dokument.lade(f"<article><front/><body><p>We asked adults.</p><table-wrap><label>Table 1</label><caption><p>Pearson correlations</p></caption><table>{t}</table></table-wrap></body></article>")


@pytest.mark.parametrize("roh, soll", [("0,47", "0.47"), ("0.35999999999999999", "0.36"), ("-0.28999999999999998", "-0.29"), ("9.9999999999999992E-2", "0.1"), (" r = 0.470 ", "0.470"), ("−0.3", "-0.3"),
                                       ("0.31 (P1), 0.32 (P2)", ""), ("NR", ""), (None, ""), ("0.47 (with PSQI)", "")])
def test_zahl(roh, soll):
    assert w.zahl(roh) == soll


@pytest.mark.parametrize("satz, name, mass", [("flow", "Flow proneness", "Extraversion"), ("metakognition_positiv", "Positive metacognitive beliefs", "health anxiety"), ("rueckenmark", "Pain intensity", "depression"),
                                              ("arbeit", "Workplace loneliness", "Burnout"), ("lesen", "Mind wandering", "reading comprehension"), ("fuehrung", "Servant leadership", "adaptive performance"),
                                              ("kreativ", "Intelligence", "creative achievement"), ("aufschieben_stress", "Bedtime procrastination", "stress")])
def test_jeder_datensatz_findet_genau_sein_paar(satz, name, mass):
    d = doku(f"Variable|{name}|Age", f"{mass}|-0.47|0.33", "Gender|0.21|0.81")
    vorher = regeln.EINSAM, regeln.TEILMASS
    with w.suchwoerter(w.SAETZE[satz]):
        assert regeln.suche_k(d, mass, "0.47") == ([("T1", 2, 2)], "")
        assert regeln.suche_k(d, mass, "0.33")[0] == []
    assert (regeln.EINSAM, regeln.TEILMASS) == vorher
    if satz != "arbeit":
        assert regeln.suche_k(d, mass, "0.47")[0] == []


@pytest.mark.parametrize("satz, name, mass", [("flow", "Flow: sense of control", "Openness"), ("kreativ", "Emotional intelligence", "creative achievement"), ("rueckenmark", "Pain catastrophizing", "depression")])
def test_teilmasse_fallen_heraus(satz, name, mass):
    with w.suchwoerter(w.SAETZE[satz]):
        assert "Teilmaß" in regeln.suche_k(doku(f"Variable|{name}", f"{mass}|0.47"), mass, "0.47")[1]


def test_zeilen_filter_und_schluessel():
    z = {"Title": "An <i>Invented</i> Study", "Flow": "Flow", "Personality": "Openness", "r": "0.47", "N": "90"}
    aus = w.zeilen("flow", w.SAETZE["flow"], [{**z, "Flow": "Concentration"}, z, {**z, "r": "NA"}])
    assert aus == {"aninventedstudy": [{"effect_id": "flow:3", "ri": "0.47", "ni": "90", "Columna1": "Openness"}]}
    s = w.SAETZE["metakognition_positiv"]
    m = {"author": "Müller et al. (2021)", "year": "2021", "corr_posMC_IA1": "0.47"}
    assert list(w.zeilen("m", s, [m, {**m, "corr_posMC_IA2": "0.33"}])) == ["muller|2021"] and len(w.zeilen("m", s, [m, {**m, "corr_posMC_IA2": "0.33"}])["muller|2021"]) == 1
    assert w.schluessel(w.SAETZE["rueckenmark"], {"StudyID": "Nicholson Perry 2009a"}) == "nicholson|2009"
