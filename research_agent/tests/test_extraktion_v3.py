"""Extraktion Version 3: Das Modell benennt, der Code liest. Nur erfundene Tabellen. Ohne Netz, ohne Modell."""
import ast
import json
from pathlib import Path

import pytest

from research_agent.meta.extraktion_skills import dokument
from research_agent.meta.extraktion_skills.v2 import lader as lader2
from research_agent.meta.extraktion_skills.v3 import ablesen, auswertung, lader

WURZEL = Path(__file__).resolve().parents[2]
PAKET = WURZEL / "research_agent/meta/extraktion_skills"
PAAR = ("tea consumption", "reading speed")


def tabelle(kopf, *zeilen, titel="Pearson correlations", fuss="", kopfzeilen=1):
    return dokument.Tabelle("T1", "Table 1", titel, fuss, [list(z) for z in ([kopf] if kopfzeilen == 1 else kopf)] + [list(z) for z in zeilen], kopfzeilen)


UNTEN = tabelle(["Variable", "1", "2", "3"], ["1. Tea", "–", "", ""], ["2. Reading", "−0.310**", "–", ""], ["3. Mood", "0.12", "0.45**", "–"])
OBEN = tabelle(["", "2", "3", "4"], ["1. Tea", "−.31", ".12", ".07"], ["2. Reading", "", ".45", ".08"], ["3. Mood", "", "", ".09"], ["4. Age", "", "", ""])


def lies(t, a, b, *w):
    e = ablesen.lies_tabelle(t, a, b, w)
    return e.wert if e.zustand == "gelesen" else "offen: " + e.grund


# --- Zeile und Spalte ----------------------------------------------------------------

@pytest.mark.parametrize("a,b", [("Tea", "Reading"), ("Reading", "Tea"), ("1. Tea", "2. Reading"), ("TEA", "reading ")])
def test_beide_richtungen_treffen_dieselbe_zelle(a, b):
    assert lies(UNTEN, a, b) == "-0.310"
    assert ablesen.lies_tabelle(UNTEN, a, b).zellen == [(3, 2)]
    assert lies(OBEN, a, b) == "-.31"


def test_verschobener_kopf_wird_ueber_die_nummer_gelesen():
    assert (lies(OBEN, "Reading", "Mood"), lies(OBEN, "Tea", "Age"), lies(OBEN, "Age", "Mood")) == (".45", ".07", ".09")


@pytest.mark.parametrize("form", ["{}", "{}.", "({})"])
def test_nummernformen_auch_zweistellig(form):
    n = 11
    zeilen = [[f"{form.format(i)} Item{chr(96 + i)}"] + [f"0.{i:02d}{j:02d}" if j < i else "–" if i == j else "" for j in range(1, n + 1)] for i in range(1, n + 1)]
    t = tabelle(["Variable"] + [form.format(i) for i in range(1, n + 1)], *zeilen)
    assert lies(t, "Itema", "Itemk") == "0.1101" and lies(t, "Itemj", "Itemk") == "0.1110"


def test_nummer_in_eigener_spalte():
    t = tabelle(["", "", "M", "1", "2"], ["1.", "Tea", "2.10", "–", ""], ["2.", "Reading", "3.20", "0.22", "–"])
    assert lies(t, "Tea", "Reading") == "0.22"


def test_diagonale_ersetzt_fehlende_zeilennummern():
    t = tabelle(["", "1", "2", "3"], ["Tea", "1", "", ""], ["Reading", "0.31", "1", ""], ["Mood", "0.12", "0.45", "1"])
    assert (lies(t, "Tea", "Reading"), lies(t, "Tea", "Mood"), lies(t, "Mood", "Reading")) == ("0.31", "0.12", "0.45")


@pytest.mark.parametrize("zeilen", [
    [["Tea", "", "", ""], ["Reading", "0.31", "", ""], ["Mood", "0.12", "0.45", ""]],                    # keine Diagonale
    [["Tea", "–", "–", "–"], ["Reading", "0.31", "–", "–"], ["Mood", "0.12", "0.45", "–"]],              # Striche auch in leeren Feldern
    [["Tea", "1", "", ""], ["Reading", "0.31", "1", ""], ["Mood", "1.00", "0.45", "1"]],                 # zwei Marken in einer Spalte
    [["Tea", "1", "", ""], ["Mood", "0.12", "", "1"], ["Reading", "0.31", "1", ""]],                     # keine Treppe
])
def test_reihenfolge_allein_ist_kein_nachweis(zeilen):
    assert "ohne Nachweis" in lies(tabelle(["", "1", "2", "3"], *zeilen), "Tea", "Reading")


def test_nummer_und_diagonale_widersprechen_sich():
    t = tabelle(["", "1", "2", "3"], ["2. Tea", "1", "", ""], ["1. Reading", "0.31", "1", ""], ["3. Mood", "0.12", "0.45", "1"])
    assert "widersprechen" in lies(t, "Tea", "Reading")


def test_doppelte_oder_fehlende_nummern():
    doppelt = tabelle(["", "1", "2"], ["1. Tea", "–", ""], ["2. Reading", "0.31", "–"], ["1. Mood", "0.50", "0.60"])
    fehlt = tabelle(["", "1", "2", "3"], ["1. Tea", "–", "", ""], ["2. Reading", "0.31", "–", ""], ["Mood", "0.50", "0.60", "–"])
    kopf = tabelle(["", "1", "1"], ["1. Tea", "–", ""], ["2. Reading", "0.31", "–"])
    assert all("nicht eindeutig" in lies(t, "Tea", "Reading") for t in (doppelt, fehlt)) and "mehrfach" in lies(kopf, "Tea", "Reading")


# --- Eindeutigkeit -------------------------------------------------------------------

def test_doppelter_zeilenname_auch_wenn_nur_eine_zelle_gefuellt_ist():
    t = tabelle(["", "Reading"], ["Tea", "0.31"], ["Tea", ""], ["Mood", "0.2"])
    assert "mehreren Zellen" in lies(t, "Tea", "Reading")
    s = tabelle(["", "Reading", "Reading"], ["Tea", "0.31", ""], ["Mood", "0.2", "0.1"])
    assert "mehreren Zellen" in lies(s, "Tea", "Reading")


def test_plus_und_minus_im_namen_sind_verschieden():
    t = tabelle(["", "Reading"], ["Affect+", "0.31"], ["Affect-", "0.20"], ["Mood", "0.2"])
    assert lies(t, "Affect+", "Reading") == "0.31"


def test_haelften_gleich_und_verschieden():
    def t(x):
        return tabelle(["", "Tea", "Reading"], ["Tea", "–", x], ["Reading", "0.31**", "–"])
    assert lies(t("0.31"), "Tea", "Reading") == "0.31" and "verschiedene" in lies(t("0.25"), "Tea", "Reading") and "verschiedene" in lies(t("−0.31"), "Tea", "Reading")
    assert "kein eindeutiger" in lies(t("0.31 (0.02)"), "Tea", "Reading")


def test_weitere_beschriftung_macht_eindeutig():
    t = tabelle([["", "Women", "Women", "Men", "Men"], ["", "Tea", "Mood", "Tea", "Mood"]], ["Reading", "0.31", "0.1", "0.45", "0.2"], kopfzeilen=2)
    assert lies(t, "Tea", "Reading", "Men") == "0.45" and "mehreren" in lies(t, "Tea", "Reading") and "nicht in der Tabelle" in lies(t, "Tea", "Reading", "Children")


def test_welle():
    t = tabelle(["", "Tea T1", "Tea T2"], ["Reading T1", "0.31", "0.11"], ["Reading T2", "0.12", "0.45"])
    assert lies(t, "Tea T1", "Reading T1") == "0.31" and lies(t, "Tea", "Reading").startswith("offen")


def test_variable_nur_im_titel():
    t = tabelle([["Group", "Reading", "Reading", "Reading"], ["Group", "N", "r", "P value"]], ["All", "400", "0.52", "0.001"], ["Men", "180", "0.48", "0.002"], kopfzeilen=2)
    assert lies(t, None, "Reading", "All") == "0.52" and lies(t, None, "Reading", "Men", "r") == "0.48"
    assert lies(t, None, "Reading", "r").startswith("offen") and "keiner Zelle" in lies(t, None, "Reading") and lies(t, None, "Reading", "All", "P value") == "offen: passt nur ohne die weitere Beschriftung: P value"


# --- Beschriftungen --------------------------------------------------------------------

@pytest.mark.parametrize("name", ["Tea drinking", "Te", "1", "(1)", "Reading fluency", "", None])
def test_umschriebene_oder_blosse_nummern_werden_nicht_erraten(name):
    assert lies(UNTEN, name, "Mood").startswith("offen")


def test_gleiche_beschriftung_zweimal():
    assert "gleich" in lies(UNTEN, "Tea", "tea")


def test_fussnotenmarke_nur_wenn_alle_zeilen_sie_tragen():
    alle = tabelle(["", "Tea", "Reading"], ["Tea 3", "1", ""], ["Reading 3", "0.31", "1"], ["Mood 3", "0.1", "0.2"])
    eine = tabelle(["", "Tea", "Reading"], ["Tea", "1", ""], ["Reading 3", "0.31", "1"], ["Mood", "0.1", "0.2"])
    zwei = tabelle(["", "Tea", "Reading"], ["Tea 3", "1", ""], ["Reading 3", "0.31", "1"])
    assert lies(zwei, "Tea", "Reading").startswith("offen")
    for _ in range(3):
        assert ablesen._marke(eine) == "" and ablesen._marke(alle) == "3"
    assert lies(alle, "Tea", "Mood") == "0.1" and lies(eine, "Tea", "Reading").startswith("offen")


# --- Was gelesen werden darf --------------------------------------------------------------

def test_p_zeilen_und_andere_statistiken():
    t = tabelle(["", "", "1", "2"], ["Tea", "r", "1", ".31"], ["Tea", "P", "", ".002"], ["Reading", "r", ".31", "1"], ["Reading", "P", ".002", ""])
    assert lies(t, "Tea", "Reading").startswith("offen")                       # zwei Spalten genuegen nicht als Diagonale
    n = tabelle(["", "", "Tea", "Reading"], ["Tea", "r", "1", ".31"], ["Tea", "P", "", ".002"], ["Reading", "r", ".31", "1"], ["Reading", "P", ".002", ""])
    assert lies(n, "Tea", "Reading") == ".31" and lies(n, "Tea P", "Reading").startswith("offen")
    f = tabelle(["Factor", "r", "p", "β"], ["Tea", "0.20", "0.04", "0.3"])
    assert lies(f, "Tea", None, "r") == "0.20" and lies(f, "Tea", None, "p").startswith("offen") and lies(f, "Tea", None, "β").startswith("offen")


def test_ohne_hinweis_auf_korrelationen_wird_nicht_gelesen():
    zeilen = [["Tea", "0.31"], ["Mood", "0.2"]]
    assert "nicht als Korrelationstabelle" in lies(tabelle(["", "Reading"], *zeilen, titel="Results"), "Tea", "Reading")
    for titel in ("Heterotrait-monotrait ratio of correlations", "Partial correlations", "HTMT and correlations"):
        assert "nicht als Korrelationstabelle" in lies(tabelle(["", "Reading"], *zeilen, titel=titel), "Tea", "Reading")
    assert lies(tabelle(["", "Reading"], *zeilen, titel="Results", fuss="Values are Spearman coefficients"), "Tea", "Reading") == "0.31"


@pytest.mark.parametrize("zelle,wert", [("0.160 **", "0.160"), ("−.36***", "-.36"), ("– 0.14**", "-0.14"), ("0,30*", "0,30"), ("0.250a", "0.250"), ("r = 0.31, p < 0.001", "0.31"), ("0.36 (<0.001)", "0.36"),
                                        ("1.00", "1.00"), ("0.36 (0.12)", None), ("32.04(11.2)", None), ("1.24", None), ("0.31 0.22", None), ("12", None), ("0", None), ("–", None), ("", None),
                                        ("0.45–0.58", None), ("<0.001", None), ("0.31 ± 0.1", None), ("n.s.", None)])
def test_zellformen(zelle, wert):
    assert ablesen.gedruckt(zelle) == wert


def test_zelle_mit_anderem_inhalt_leer_oder_mit_angeklebter_ziffer():
    def t(x):
        return tabelle(["", "Reading"], ["Mood", "0.22"], ["Age", "0.10"], ["Tea", x])
    assert "kein eindeutiger" in lies(t("0.31 (0.02)"), "Tea", "Reading") and "leer" in lies(t(""), "Tea", "Reading") and "leer" in lies(t("–"), "Tea", "Reading")
    assert "Fußnotenziffer" in lies(t("0.313"), "Tea", "Reading") and lies(t("0.310"), "Tea", "Reading") == "0.310" and lies(t("0.3"), "Tea", "Reading") == "0.3"


# --- Antwort des Modells --------------------------------------------------------------------

XML = """<article><front><article-meta><title-group><article-title>Tea and reading</article-title></title-group><abstract><p>We studied adults.</p></abstract></article-meta></front>
<body><sec><title>Results</title><p>Tea consumption correlated with reading speed (r = 0.31, p &lt; 0.01).</p><p>Mood was good.</p></sec></body><floats-group>
<table-wrap><label>Table 1</label><caption><p>Pearson correlations</p></caption><table><thead><tr><th>Variable</th><th>Tea consumption</th><th>Mood</th></tr></thead><tbody>
<tr><td>Reading speed</td><td>0.310**</td><td>0.25*</td></tr><tr><td>Reading comprehension</td><td>0.22*</td><td>0.10</td></tr></tbody></table></table-wrap>
<table-wrap><label>Table 2</label><caption><p>Pearson correlations of components</p></caption><table><thead><tr><th rowspan="2">Variable</th><th colspan="3">Reading speed</th></tr>
<tr><th>Words</th><th>Pages</th><th>Total</th></tr></thead><tbody><tr><td>Tea consumption</td><td>0.11</td><td>0.12</td><td>0.13</td></tr></tbody></table></table-wrap></floats-group></article>"""
DOK = dokument.lade(XML)


def antwort(status="found", a="Tea consumption", b="Reading speed", tab="T1", weitere=(), **mehr):
    return json.dumps({"correlation": {"status": status, "location": {"table": tab, "label_a": a, "label_b": b, "other_labels": list(weitere), **mehr}, "type": "not_reported", "type_evidence": None, "reason": ""}})


def frei(status, ort=None, **mehr):
    return json.dumps({"correlation": {"status": status, "location": ort, **{"reason": "", **mehr}}})


def test_gelesen_und_als_antwort_der_version_2():
    e = auswertung.pruefe(DOK, antwort(), *PAAR)
    assert (e["zustand"], e["wert"], e["stelle"]["zellen"], e["freigabe"]) == ("gelesen", "0.310", [[2, 2]], "offen")
    je = {b["pruefung"]: b["ergebnis"] for b in e["pruefung"]["befunde"]["correlation"]}
    assert je["wert"] == je["beschriftung"] == je["variablenpaar"] == "bestätigt"


def test_fehlt_behauptet_obwohl_gedruckt_ist_fraglich_und_nie_ein_ergebnis():
    for status in ("not_reported", "unclear"):
        e = auswertung.pruefe(DOK, antwort(status), *PAAR)
        assert e["zustand"] == "fraglich" and e["wert"] is None and e["kandidaten"] == [{"tabelle": "T1", "zellen": [[2, 2]], "wert": "0.310"}], e
        assert e["pruefung"]["teile"]["correlation"] != "bestätigt"


def test_enthaltung_ohne_stelle_wird_nachgesehen():
    e = auswertung.lies(DOK, frei("not_reported"), *PAAR)
    assert e["zustand"] == "fraglich" and e["wert"] is None and [k["wert"] for k in e["kandidaten"]] == ["0.310", "0.13"] and e["form_v2"]["correlation"]["status"] == "not_reported"
    f = auswertung.lies(DOK, frei("not_reported"), "tea consumption", "shoe size")
    assert f["zustand"] == "enthalten" and f["kandidaten"] == []


GRUND = dokument.lade(XML.replace("Reading speed</td><td>0.310**", "Speed</td><td>0.310**").replace('colspan="3">Reading speed', 'colspan="3">Scores'))
LANG = ("tea consumption", "average reading speed per minute")


@pytest.mark.parametrize("grund,zustand", [
    ("Table 1, Row 2, Column 2 holds a coefficient, but not for this pair.", "fraglich"),
    ("See T1 R2 C2.", "fraglich"),
    ("The paper relates tea consumption to Speed, not to average reading speed.", "fraglich"),
    ("See T1 R2 C3.", "enthalten"),                          # nur B passt, die Spalte ist eine fremde Variable
    ("See T1 R3 C3.", "enthalten"),
    ("See T1 R3 C1.", "enthalten"),                          # keine Wertzelle
    ("See T9 R2 C2 and T1 R9 C9.", "enthalten"),
    ("Tea consumption is correlated with Mood only.", "enthalten"),
    ("Only speedy readers drink tea consumption goods.", "enthalten"),
    ("", "enthalten")])
def test_begruendung_zeigt_auf_eine_gefuellte_zelle(grund, zustand):
    e = auswertung.lies(GRUND, frei("not_reported", reason=grund), *LANG)
    assert (e["zustand"], e["wert"], e["form_v2"]["correlation"]["status"]) == (zustand, None, "not_reported"), e
    if zustand == "fraglich":
        assert "Begründung" in e["grund"] and len(e["kandidaten"]) == 1


def test_begruendung_auf_leere_zelle_bleibt_enthaltung():
    leer = dokument.lade(XML.replace("Reading speed</td><td>0.310**", "Speed</td><td>").replace('colspan="3">Reading speed', 'colspan="3">Scores'))
    for grund in ("See T1 R2 C2.", "Tea consumption and Speed are both listed."):
        assert auswertung.lies(leer, frei("not_reported", reason=grund), *LANG)["zustand"] == "enthalten"


def test_begruendung_auf_leere_spiegelzelle_und_auf_ein_fremdes_paar():
    d = dokument.lade(XML)
    d.tabellen = {"T1": UNTEN}
    e = auswertung.lies(d, frei("not_reported", reason="T1 R3 C4 is empty."), "reading fluency", "low mood")
    assert e["zustand"] == "fraglich" and e["kandidaten"][0]["zellen"] == [[4, 3]]
    for paar in (("reading fluency", "shoe size"), ("shoe size", "reading fluency")):
        assert auswertung.lies(d, frei("not_reported", reason="Only Reading and Mood are correlated."), *paar)["zustand"] == "enthalten"


def test_richtige_enthaltung_mit_zitierter_zelle_der_anderen_variable_ist_kein_fehlalarm():
    d = dokument.lade(XML)
    d.tabellen = {"T1": UNTEN}
    for grund in ("Table 1, Row 3, Column 2 relates Reading to Tea; perfectionism is not reported.", "T1 R4 C3 is Mood and Reading.", "Reading correlates with Tea and Mood only."):
        for paar in (("reading fluency", "perfectionism"), ("perfectionism", "reading fluency")):
            e = auswertung.lies(d, frei("not_reported", reason=grund), *paar)
            assert (e["zustand"], e["kandidaten"]) == ("enthalten", []), grund


def test_offen_wird_nie_gefuellt():
    for a in (antwort(a="Tea drinking"), antwort(tab="T9"), antwort(weitere=["Men"]), antwort(coefficient="0.25"), antwort(a=3), antwort(weitere=[4]), frei("found"), frei("ja"),
              frei("found", {"table": "T1", "label_a": "Tea consumption", "label_b": "Reading speed", "other_labels": "Men"})):
        e = auswertung.lies(DOK, a, *PAAR)
        assert (e["zustand"], e["wert"], e["form_v2"]["correlation"]["status"]) == ("offen", None, "unclear"), a
    assert auswertung.lies(DOK, antwort(coefficient=".31"), *PAAR)["zustand"] == "gelesen"
    assert auswertung.pruefe(DOK, "kaputt", *PAAR)["zustand"] == "technisch"


def test_teilwert_unter_der_variable():
    e = auswertung.lies(DOK, antwort(tab="T2", b="Pages"), *PAAR)
    assert e["zustand"] == "offen" and "Teilwert: Pages" in e["grund"] and e["wert"] is None
    assert auswertung.lies(DOK, antwort(tab="T2", b="Total"), *PAAR)["wert"] == "0.13"
    assert auswertung.lies(DOK, antwort("not_reported", tab="T2", b="Pages"), *PAAR)["wert"] is None


def test_text():
    def e(zitat, wert, p="P2"):
        x = auswertung.lies(DOK, frei("found", {"paragraph": p, "quote": zitat, "coefficient": wert}), *PAAR)
        return x["zustand"], x["wert"]
    satz = "Tea consumption correlated with reading speed (r = 0.31, p < 0.01)."
    assert e(satz, "0.31") == ("gelesen", "0.31")
    assert e(satz, "-0.31") == e(satz, "0.25") == e(satz, None) == e(satz, "0.31", "P3") == e("Tea correlated (r = 0.31)", "0.31") == ("offen", None)


def test_antwort_bleibt_unveraendert():
    a = antwort()
    x = json.loads(a)
    auswertung.pruefe(DOK, a, *PAAR)
    assert json.loads(a) == x and "coefficient" not in x["correlation"]


# --- Schalter und Grenzen ---------------------------------------------------------------------

def test_standard_ist_aus():
    alt = [{"role": "user", "content": "bisher"}]
    assert lader.nachrichten(alt, DOK, *PAAR) is alt
    for x in (False, 1, "ja", None):
        assert lader.nachrichten(alt, DOK, *PAAR, einstellung=lader.Einstellung(x)) is alt
    n = lader.nachrichten(alt, DOK, *PAAR, welle="T1", einstellung=lader.Einstellung(True))
    assert n[0]["content"] == lader.anweisung() and "measurement time: T1" in n[1]["content"] and DOK.ansicht() in n[1]["content"]
    with pytest.raises(ValueError):
        lader.nachrichten(alt, DOK, "", "x", einstellung=lader.Einstellung(True))


def test_nur_aufgabe_a_ist_anders_als_in_version_2():
    neu, alt = lader.anweisung(), lader2.anweisung()
    assert neu[neu.index("B. measurement_time:"):neu.index("Answer with one JSON")] == alt[alt.index("B. measurement_time:"):alt.index("Answer with one JSON")]
    assert neu[neu.index(' "measurement_time": {'):] == alt[alt.index(' "measurement_time": {'):]
    assert "row R" not in neu and '"row"' not in neu


def test_nirgends_angeschlossen_und_ohne_netz():
    for p in (WURZEL / "research_agent").rglob("*.py"):
        if PAKET / "v3" not in p.parents and PAKET / "v3s" not in p.parents and "tests" not in p.parts:     # v3s: eigener Waechter in test_extraktion_v3s.py
            text = p.read_text(encoding="utf-8", errors="replace")
            assert "extraktion_skills.v3" not in text and not (PAKET in p.parents and "v3" in text), p
    for p in (PAKET / "v3").glob("*.py"):
        for k in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            namen = [a.name for a in k.names] if isinstance(k, ast.Import) else [k.module or ""] if isinstance(k, ast.ImportFrom) and not k.level else []
            assert set(namen) <= {"__future__", "collections", "copy", "dataclasses", "hashlib", "json", "pathlib", "re", "typing"}, (p.name, namen)


# --- Nach dem Probelauf: Ueberschrift und ueberfluessige weitere Beschriftung ------------------------

TITEL = tabelle([["Group", "Reading", "Reading", "Reading"], ["Group", "N", "r", "P value"]], ["All", "400", "0.52", "0.001"], ["Men", "180", "0.48", "0.002"],
                titel="Correlation between tea consumption and reading", kopfzeilen=2)


def test_beschriftung_nur_in_der_ueberschrift_gilt_wie_null():
    assert lies(TITEL, "Tea consumption", "Reading", "All", "r") == lies(TITEL, None, "Reading", "All", "r") == "0.52"
    e = ablesen.lies_tabelle(TITEL, "Tea consumption", "Reading", ["Men", "r"])
    assert e.wert == "0.48" and "nur in der Überschrift: Tea consumption" in e.grund
    assert lies(TITEL, "Tea consumption", "Reading").startswith("offen")                   # ohne weitere Beschriftung keine Achse
    assert "nur in der Überschrift" in lies(TITEL, "Tea consumption", "between tea", "All")
    assert "nicht in der Tabelle" in lies(TITEL, "Coffee", "Reading", "All", "r")           # weder Tabelle noch Ueberschrift
    assert "nicht in der Tabelle" in lies(TITEL, "consum", "Reading", "All", "r")           # nur ein Wortteil der Ueberschrift


def test_ueberschrift_zaehlt_nicht_wenn_die_beschriftung_in_der_tabelle_steht():
    t = tabelle(["", "Tea", "Reading"], ["Tea", "–", ""], ["Reading", "0.31", "–"], titel="Correlations of tea and reading")
    assert lies(t, "Tea", "Reading") == "0.31"


SPALTEN = tabelle([["", "Components", "Components", "Total"], ["", "Words", "Pages", "Total"]], ["Tea", "0.11", "0.12", "0.13"], ["Mood", "0.21", "0.22", "0.23"], kopfzeilen=2)


def test_ueberfluessige_weitere_beschriftung_wird_gezeigt_nie_gelesen():
    assert lies(SPALTEN, "Tea", "Total") == "0.13"
    e = ablesen.lies_tabelle(SPALTEN, "Tea", "Total", ["Components"])
    assert (e.zustand, e.wert, e.zellen) == ("offen", None, [(3, 4)]) and "ohne die weitere Beschriftung: Components" in e.grund
    assert "keiner Zelle" in lies(SPALTEN, "Tea", "Total", "Components", "Words")           # zwei stoeren: kein Hinweis
    assert "mehreren" in lies(SPALTEN, "Tea", "Components")
    leer = tabelle([["", "Components", "Total"], ["", "Words", "Total"]], ["Tea", "0.11", ""], kopfzeilen=2)
    assert "keiner Zelle" in lies(leer, "Tea", "Total", "Components")                       # leere Zelle wird nicht gezeigt


def test_hinweis_landet_in_den_kandidaten_und_nie_im_ergebnis():
    d = dokument.lade(XML.replace("<th>Total</th></tr></thead>", "<th>Total</th></tr></thead>"))
    e = auswertung.lies(d, antwort(tab="T2", b="Total", weitere=["Words"]), *PAAR)
    assert (e["zustand"], e["wert"], e["form_v2"]["correlation"]["status"]) == ("offen", None, "unclear")
    assert e["kandidaten"] == [{"tabelle": "T2", "zellen": [[3, 4]], "wert": "0.13"}]


def test_anweisung_verlangt_eine_gemeinsame_zelle():
    assert "one of its cells belongs to both variables" in lader.anweisung() and "directly at that cell" in lader.anweisung()
