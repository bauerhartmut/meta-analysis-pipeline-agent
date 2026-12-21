"""Tests der Auswahl an erfundenen Arbeiten. `python -m pytest test_auswahl.py`"""
import pytest

import auswahl as w


def doku(tabelle="", titel="Pearson correlations", text="We asked adults.", fuss=""):
    t = f"<table-wrap><label>Table 1</label><caption><p>{titel}</p></caption><table>{tabelle}</table><table-wrap-foot>{fuss}</table-wrap-foot></table-wrap>" if tabelle else ""
    return w.dokument.lade(f"<article><front><article-meta><title-group><article-title>Invented</article-title></title-group></article-meta></front><body><p>{text}</p>{t}</body></article>")


def gitter(*zeilen):
    kopf, *rest = [z.split("|") for z in zeilen]
    return "<thead><tr>" + "".join(f"<th>{c}</th>" for c in kopf) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in z) + "</tr>" for z in rest) + "</tbody>"


EINFACH = gitter("Variable|1|2|3", "1. Loneliness|1|-0.47**|0.81", "2. Sleep quality|-0.47**|1|0.62", "3. Age|0.81|0.62|1")


def test_betrag_aus_csv_zelle_mit_spiegel_und_nummerierter_spalte():
    assert w.suche_k(doku(EINFACH), "Pittsburgh sleep quality index (PSQI)", "0.47") == ([("T1", 2, 3), ("T1", 3, 2)], "")


@pytest.mark.parametrize("tabelle, mass, betrag, grund", [
    (EINFACH, "sleep", "0.62", "Betrag"), (EINFACH, "body fat", "0.47", "kein Feld"), (EINFACH, "general health score", "0.47", "kein Feld"),
    (gitter("Variable|Loneliness", "Sleep quality|0.47", "Sleep duration|0.33"), "sleep", "0.47", "mehrere Felder"),
    (gitter("Variable|Loneliness men|Loneliness women", "Sleep|0.47|0.33"), "sleep", "0.47", "mehrere Felder"),
    (gitter("Variable|Emotional loneliness", "Sleep|0.47"), "sleep", "0.47", "Teilmaß"), (gitter("Variable|Loneliness T2", "Sleep|0.47"), "sleep", "0.47", "Messzeitpunkt"),
    (gitter("Variable|Loneliness", "Sleep|0.47 (0.33)"), "sleep", "0.47", "mehrere Werte"), (gitter("Variable|1|2", "Loneliness|1|0.47", "Sleep|0.47|1"), "sleep", "0.47", "kein Feld")])
def test_mehrdeutiges_faellt_heraus(tabelle, mass, betrag, grund):
    stellen, g = w.suche_k(doku(tabelle), mass, betrag)
    assert stellen == [] and grund in g


def test_werte_ueber_und_unter_der_diagonale_verschieden():
    t = gitter("Variable|1|2", "1. Loneliness|1|0.47", "2. Sleep|0.33|1")
    assert "Teilmaß" not in w.suche_k(doku(t), "sleep", "0.47")[1] and w.suche_k(doku(t), "sleep", "0.47")[0] == []


@pytest.mark.parametrize("titel, zahl", [("Regression with correlations", 0), ("Partial correlations", 0), ("Characteristics", 0), ("Spearman correlations", 1)])
def test_nur_einfache_korrelationstabellen(titel, zahl):
    assert len(w.korrelationstabellen(doku(gitter("Variable|Loneliness", "Sleep|0.47"), titel))) == zahl


def test_kuerzel_nur_wenn_im_artikel_eingefuehrt():
    t = gitter("Variable|Loneliness", "SRH|0.47")
    assert w.suche_k(doku(t, text="We measured self-rated health (SRH)."), "self-rated health", "0.47")[0]
    assert not w.suche_k(doku(t), "self-rated health", "0.47")[0]


@pytest.mark.parametrize("text, tabelle, ohne", [("Adults were asked.", "", True), ("It was r = .31.", "", False), ("Loneliness correlated with sleep (0.31).", "", False), ("Loneliness correlated with sleep.", "", True),
                                                 ("The correlation coefficient was high.", "", False), ("Adults.", EINFACH, False), ("The OR was 1.31.", "", True), ("Mean for 0.31 of men.", "", True)])
def test_ohne_korrelation(text, tabelle, ohne):
    assert w.ohne_korrelation(doku(tabelle, text=text)) is ohne


def test_weitere_fundstelle_nur_mit_einsamkeit_und_vorzeichen():
    d = doku(text="Loneliness and sleep: r = -0.47. Age and sleep: 0.31.")
    assert (w.absaetze_mit(d, "-0.47"), w.absaetze_mit(d, "0.47"), w.absaetze_mit(d, "0.31")) == (["P1"], [], [])


@pytest.mark.parametrize("mass, ok", [("sleep quality index (PSQI)", True), ("sleep (includes all aspects)", False), ("x" * 61, False), ("", False)])
def test_wortlaut_des_masses(mass, ok):
    assert w.mass_ok(mass) is ok


def test_csv_zeilen():
    z = {"effect_id": "7", "ri": "0.47", "ni": "90", "notes": "", "Columna1": "sleep", "Columna2": ""}
    assert w.gute_zeilen([z], [z]) == [z]
    for neu in ({"Columna2": "Delete: reason"}, {"notes": "delete?"}, {"effect_id": ""}, {"ri": "x"}, {"ri": "0.48"}):
        assert w.gute_zeilen([{**z, **neu}], [z]) == []
    assert w.gute_zeilen([z, z], [z]) == []


def test_gegenprobe_wird_mitgezaehlt():
    z = {"effect_id": "7", "ri": "-0.47", "Columna1": "sleep"}
    assert w.pruefe_studie(doku(EINFACH), [z]) == ("K", z, [("T1", 2, 3), ("T1", 3, 2)], "", 0, 4)
    assert w.verschoben("0.4") == ["0.47", "0.51", "0.53", "0.33"]
