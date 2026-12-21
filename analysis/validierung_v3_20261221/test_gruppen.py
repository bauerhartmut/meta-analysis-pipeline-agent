"""Gruppenregeln an erfundenen Dokumenten."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gruppen as g

A, TEIL = r"(?i)\btea\b", r"(?i)\bitem|subscale"


def dok(zeilen, kopf="<th/><th>Tea</th><th>Running speed</th>", titel="Pearson correlations", text="We studied adults."):
    xml = f"""<article><front><article-meta><title-group><article-title>Study</article-title></title-group></article-meta></front><body><sec><title>R</title><p>{text}</p></sec></body>
<floats-group><table-wrap><label>Table 1</label><caption><p>{titel}</p></caption><table><thead><tr>{kopf}</tr></thead><tbody>{"".join("<tr>" + "".join(f"<td>{c}</td>" for c in z) + "</tr>" for z in zeilen)}</tbody></table></table-wrap></floats-group></article>"""
    return g.regeln.dokument.lade(xml), xml


def ordne(d, *werte, mass="running speed"):
    return g.ordne(*d, "PMC1", [{"effect_id": f"x:{i}", "ri": w, "ni": "", "Columna1": mass} for i, w in enumerate(werte)], A, TEIL)


def test_k1():
    e = ordne(dok([["Running speed", "−0.31", "–"], ["Mood", "0.12", "0.22"]]), "0.31")
    assert e["gruppe"] == "K1" and e["stellen"] == [("T1", 2, 2)]


NUR_EINE = [["Laps per hour", "0.31", "–"], ["Mood", "0.12", "0.22"]]


def test_k2_eine_achse_genuegt():
    e = ordne(dok(NUR_EINE), "0.31")
    assert e["gruppe"] == "K2" and e["stellen"] == [("T1", 2, 2)] and e["probe_k2"] == (0, 4)


@pytest.mark.parametrize("zeilen,wert", [
    ([["Laps", "0.31", "0.31"], ["Mood", "0.12", "0.22"]], "0.31"),                  # Betrag zweimal, nicht gespiegelt
    ([["Laps", "0.3", "–"], ["Mood", "0.12", "0.22"]], "0.3"),                       # zu wenig Nachkommastellen
    ([["Laps subscale", "0.31", "–"], ["Mood", "0.12", "0.22"]], "0.31"),
    ([["Laps T2", "0.31", "–"], ["Mood", "0.12", "0.22"]], "0.31"),
    (NUR_EINE, "0.45"),
])
def test_kein_k2(zeilen, wert):
    assert ordne(dok(zeilen), wert)["gruppe"] != "K2"


def test_k2_braucht_eine_passende_achse_und_erkennt_spiegelung():
    ohne = dok([["Laps", "0.31"], ["Mood", "0.12"]], kopf="<th/><th>Stress</th>")
    assert ordne(ohne, "0.31")["gruppe"] == ""
    spiegel = dok([["Tea", "–", "0.31"], ["Laps", "0.31", "–"]], kopf="<th/><th>Tea</th><th>Laps</th>")
    assert ordne(spiegel, "0.31")["gruppe"] == "K2" and len(ordne(spiegel, "0.31")["stellen"]) == 2
    anders = dok([["Tea", "–", "−0.31"], ["Laps", "0.31", "–"]], kopf="<th/><th>Tea</th><th>Laps</th>")
    assert ordne(anders, "0.31")["gruppe"] != "K2"


def test_betrag_ungleich_an_eindeutiger_stelle_wird_nie_k2():
    assert ordne(dok([["Running speed", "0.45", "–"], ["Mood", "0.31", "0.22"]]), "0.31")["gruppe"] == "F"


def test_o_und_f():
    o = ordne(dok([["Women", "12", "13"]], titel="Sample"), "0.31")
    assert o["gruppe"] == "O"
    f = ordne(dok(NUR_EINE), "0.45")
    assert f["gruppe"] == "F" and f["mass"] in g.FREMD and f["stellen"] == []
    assert ordne(dok([["Laps", "0.31"]], kopf="<th/><th>Stress</th>"), "0.45")["gruppe"] == ""


def test_fremdes_mass_steht_nirgends():
    alle = "gratitude BMI grip perfectionistic religious hypertension impulsive morningness empathic memory humour creative"
    assert g.fremdes_mass(f"<p>{alle}</p>", "PMC1") == ""
    assert g.fremdes_mass(f"<p>{alle.replace('gratitude', '')}</p>", "PMC1") == "gratitude"
    assert g.fremdes_mass("<p>x</p>", "PMC1") == g.fremdes_mass("<p>y</p>", "PMC1")


def test_begrenzung():
    f = [{"pmcid": f"PMC{i}", "gruppe": "K1", "datensatz": "a"} for i in range(20)] + [{"pmcid": f"PMC9{i}", "gruppe": "F", "datensatz": "a"} for i in range(20)]
    aus = g.begrenze(f)
    assert sum(x["gruppe"] == "K1" for x in aus) == 8 and sum(x["gruppe"] == "F" for x in aus) == 5 and aus == g.begrenze(f[::-1])
    viele = [{"pmcid": f"PMC{i}", "gruppe": "K1", "datensatz": str(i)} for i in range(40)]
    assert len(g.begrenze(viele)) == 24


def test_schranken():
    def f(**n):
        return [{"gruppe": k} for k, m in n.items() for _ in range(m)]
    assert g.urteil(f(K1=15, K2=5, O=5, F=7), (2, 100), (5, 100))["erreicht"]
    for n in (dict(K1=14, K2=10, O=5, F=7), dict(K1=15, K2=4, O=5, F=7), dict(K1=20, O=4, F=8), dict(K1=20, O=8, F=4), dict(K1=20, O=5, F=6)):
        assert not g.urteil(f(**n), (0, 100), (0, 100))["erreicht"], n
    assert not g.urteil(f(K1=20, O=5, F=7), (3, 100), (0, 100))["erreicht"]
    e = g.urteil(f(K1=15, K2=5, O=5, F=7), (0, 100), (6, 100))
    assert not e["k2_gilt"] and not e["erreicht"] and "K2" not in e["anzahl"]


def test_suchwoerter_werden_zurueckgesetzt():
    vorher = g.regeln.EINSAM, g.regeln.TEILMASS
    ordne(dok(NUR_EINE), "0.31")
    assert (g.regeln.EINSAM, g.regeln.TEILMASS) == vorher
